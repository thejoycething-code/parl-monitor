# Netherlands 5CA: readings to sign

Drafted by `tools/country_5ca.py` (src/country5ca.py) from the store's watched and tier-1 votes, by rules, never by a model. **Nothing here places anyone until it is confirmed**: automatically on Chris's delegation when every check passes (11 October 2026, `--auto-confirm`), otherwise by a named person. Most votes are by show of hands: each member is given the fractie's vote (X5).

**To amend any reading** (a signer for nl in `config/stance_signers.yaml`): `python3 tools/country_5ca.py --cc nl --amend KEY --yea N --nay N --by NAME --why "..."`, or `--take-out` instead of the values to put it out of play. An amended reading is never touched by the automation again.

**How to sign.** Tick `[x]` on each reading you accept as drafted, then run `python3 tools/country_5ca.py --cc nl --sign-from-doc --by NAME` (it sets `status: confirmed` with `confirmed_by` and `confirmed_on` in `config/nl_stance.yaml`). To change a value, edit the stance file first. A reading that needs reading has no box: write `yea:`/`nay:` in the stance file, set `status: draft`, then confirm it.

Counts: 0 proposed, 9 procedural (evidence only), 275 need reading, 82 confirmed (63 automatically). 514 more are collated only (an area excluded from the 5CA, e.g. migration): they place nobody and need no one.

## Procedural (evidence only once confirmed)

### [ ] `fd965227-bad2-405a-ac36-8a92568c2006` Amendement: Amendement van de leden Westerveld en Rooderkerk ter vervanging van nr. 15 over het vastleggen van de preventieve taak van leerplichtambtenaren

- 2026-04-07; Not scored (amendment reading, 2026-10-12): Sets out the preventive role of truancy officers; administrative, no CitizenGO stake.
- Meaning: **Voor** = to adopt amendment 15 to 36663 (enforcement of compulsory schooling, watched for its reach into exemptions and home education. 22 matched…); **Tegen** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `d18f4e65-0df2-43e8-9b99-9a0feb36c483` Amendement: Amendement van het lid Ceder over het behouden van de mogelijkheid van een bij ministeriële regeling gelijkgestelde pedagogen en psychologen met een

- 2026-04-07; Not scored (amendment reading, 2026-10-12): Keeps the option of equivalent non-university educators issuing exemption statements; administrative, no clear CitizenGO stake.
- Meaning: **Voor** = to adopt the amendment or part put to the vote (“Amendement: Amendement van het lid Ceder over het behouden van de…”) on 36663 (enforcement of compulsory schooling, watched for its reach into exemptions and home education. 22 matched…); **Tegen** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `b9de8bb2-282f-4460-953d-99f557287f93` Amendement: Amendement van het lid Ceder over een beperkte tussentijdse evaluatie drie jaar na inwerkingtreding

- 2026-04-07; Not scored (amendment reading, 2026-10-12): Adds an interim evaluation of the truancy law after three years; procedural, no CitizenGO stake.
- Meaning: **Voor** = to adopt the amendment or part put to the vote (“Amendement: Amendement van het lid Ceder over een beperkte…”) on 36663 (enforcement of compulsory schooling, watched for its reach into exemptions and home education. 22 matched…); **Tegen** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `b0673bed-112a-4e70-8634-64ec39340ab6` Amendement: Amendement van het lid Stoffer over een register van artsen, pedagogen en psychologen met specifieke bekwaamheid op het terrein van kinderen en onde

- 2026-04-07; Not scored (amendment reading, 2026-10-12): Creates a register of qualified doctors, educators and psychologists for assessing school-attendance exemptions; technical, no clear CitizenGO stake.
- Meaning: **Voor** = to adopt the amendment or part put to the vote (“Amendement: Amendement van het lid Stoffer over een register van…”) on 36663 (enforcement of compulsory schooling, watched for its reach into exemptions and home education. 22 matched…); **Tegen** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `4032c64f-eb75-4d40-bc86-987bedb807e7` Amendement: Amendement van het lid Ceder over een verplichting om in het verzuimbeleid ook duidelijk te maken hoe langdurig verzuim wordt tegengegaan

- 2026-04-07; Not scored (amendment reading, 2026-10-12): Requires absence policy to state how long-term absence is tackled; administrative, no CitizenGO stake.
- Meaning: **Voor** = to adopt the amendment or part put to the vote (“Amendement: Amendement van het lid Ceder over een verplichting om in…”) on 36663 (enforcement of compulsory schooling, watched for its reach into exemptions and home education. 22 matched…); **Tegen** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `3787e385-452e-4d24-b632-6549362616c7` Amendement: Gewijzigd amendement van het lid Ceder ter vervanging van nr. 13 over het uiterlijk na drie jaar vernietigen van de persoonsgegevens

- 2026-04-07; Not scored (amendment reading, 2026-10-12): Requires the pupil data held by the ministry to be destroyed after three years; a data-retention detail with no clear CitizenGO stake.
- Meaning: **Voor** = to adopt amendment 13 to 36663 (enforcement of compulsory schooling, watched for its reach into exemptions and home education. 22 matched…); **Tegen** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `16305e24-21be-4d20-b687-6b27a9f17cb4` Amendement: Amendement van het lid Stoffer over het beperken van de registratieplicht tot grotere scholen

- 2026-04-07; Not scored (amendment reading, 2026-10-12): Limits the pupil registration duty to schools with at least 150 pupils; an administrative burden question with no clear CitizenGO stake.
- Meaning: **Voor** = to adopt the amendment or part put to the vote (“Amendement: Amendement van het lid Stoffer over het beperken van de…”) on 36663 (enforcement of compulsory schooling, watched for its reach into exemptions and home education. 22 matched…); **Tegen** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `1431ea25-d907-49fe-896a-03ec8f065291` Amendement: Amendement van de leden Ceder en Westerveld over een voorhang bij de inwerkingtredingsbepaling

- 2026-04-07; Not scored (amendment reading, 2026-10-12): Parliamentary pre-approval (voorhang) before the truancy law enters into force; procedural, no direct CitizenGO stake.
- Meaning: **Voor** = to adopt the amendment or part put to the vote (“Amendement: Amendement van de leden Ceder en Westerveld over een…”) on 36663 (enforcement of compulsory schooling, watched for its reach into exemptions and home education. 22 matched…); **Tegen** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `51531803-37ed-4021-90e1-929e8a2a752b` Amendement: Amendement van de leden Bikker en Diederik van Dijk ter vervanging van nr. 15 over inwerkingtreding gelijktijdig met de Wijziging van de Embryowet n

- 2025-12-09; Not scored (amendment reading, 2026-10-12): Ties entry into force to the separate Embryowet evaluation bill so the embryo definition is clear; a timing and coordination amendment.
- Meaning: **Voor** = to adopt amendment 15 to 36416 (Initiative bill (Paternotte, Bevers) lifting the temporary ban on creating embryos for research); **Tegen** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

## Needs reading (no box: write the values first)

- `4053c9c9-bd3b-4faa-b0fc-560970fd4b3a` 2026-10-14 Motie: Gewijzigde motie van het lid Dassen over bij de Europese Commissie aandringen op stevigere handhaving v [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2026Z22281: CitizenGO's position on '[]' needs a human reading. Add a `bill_directions` line or write yea/nay here.
  - Meaning: **Voor** = to adopt the motion “Motie: Gewijzigde motie van het lid Dassen over bij de Europese Commissie aandringen op…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `0e8ac16c-af58-46ee-ace2-1ce4cff49464` 2026-10-13 Amendement: Amendement van het lid El Abassi over expliciteren dat overtuigingen niet kwalificeren als gedragi [amendment]: An amendment, an article or one point ('Amendement: Amendement van het lid El Abassi over expliciteren dat overtuigingen niet kwalificeren als gedragingen noch '): which side is ours depends on its text, which the store 
  - Meaning: **Voor** = to adopt the amendment or part put to the vote (“Amendement: Amendement van het lid El Abassi over expliciteren dat…”) on the text “["Wijziging van de Tijdelijke wet bestuurlijke maatregelen terrorismebestrijding in…”; **Tegen** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `3d25b030-97a4-470f-b995-995a515f73a4` 2026-10-06 Amendement: Amendement van het lid Faber over mensensmokkel ongeacht het motief strafbaar stellen [amendment]: An amendment, an article or one point ('Amendement: Amendement van het lid Faber over mensensmokkel ongeacht het motief strafbaar stellen'): which side is ours depends on its text, which the store does not hold. Read it,
  - **Read, side unclear:** Criminalises people smuggling regardless of humanitarian or ideal motive; this is a migration measure that pulls both ways on charity and church help versus anti-trafficking. (text: https://www.tweedekamer.nl/kamerstukken/amendementen/detail?id=2026Z19550)
  - Meaning: **Voor** = to adopt the amendment or part put to the vote (“Amendement: Amendement van het lid Faber over mensensmokkel ongeacht…”) on the text “["Implementatie van Richtlijn (EU) 2024/1712 van het Europees Parlement en de Raad van 13…”; **Tegen** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `111360c7-7eec-4831-ae9b-edae78c5da2a` 2026-10-06 Motie: Motie van het lid Podt over totstandkoming van Europese wetgeving die minimumvoorschriften vaststelt vo [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2026Z20617, 30420: CitizenGO's position on '["Emancipatiebeleid"]' needs a human reading. Add a `bill_directions` line or write yea/nay 
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van het lid Podt over totstandkoming van Europese wetgeving die…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `b71a979e-4662-4084-a00c-1a19352befa8` 2026-06-23 Motie: Motie van de leden Kostić en Zalinyan over zich met medestanders in de EU inzetten voor een verbod op p [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2026Z13568, 28089: CitizenGO's position on '["Gezondheid en milieu"]' needs a human reading. Add a `bill_directions` line or write yea/n
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van de leden Kostić en Zalinyan over zich met medestanders in de EU inzetten…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `3f35abc6-e420-4a10-bee1-7cc687a1eed7` 2026-06-23 Motie: Motie van het lid Diederik van Dijk c.s. over het onderzoeken van de situatie van Syrische christenen [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2026Z13492, 19637: CitizenGO's position on '["Vreemdelingenbeleid"]' needs a human reading. Add a `bill_directions` line or write yea/na
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van het lid Diederik van Dijk c.s. over het onderzoeken van de situatie van…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `3631dfb6-2a3c-40cd-9af7-176e9b8b21a9` 2026-06-09 Motie: Motie van het lid Flach over een brede agenda voor de toekomst van onze arbeidsmarkt en economie [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2026Z12111, 36800-XV: CitizenGO's position on '["Vaststelling van de begrotingsstaten van het Ministerie van Sociale Zaken en Werkgelege
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van het lid Flach over een brede agenda voor de toekomst van onze…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `ee12c14f-66c0-40ef-a616-c27095202707` 2026-06-02 Amendement: Amendement van het lid Diederik van Dijk over een onderscheid tussen embryo's en embryoachtige ent [amendment]: An amendment, an article or one point ('Amendement: Amendement van het lid Diederik van Dijk over een onderscheid tussen embryo's en embryoachtige entiteiten'): which side is ours depends on its text, which the store doe
  - **Read, side unclear:** Creates a separate category of embryo-like entities treated like embryos unless stated otherwise; protective in application but removes them from the embryo definition, so it pulls both ways. (text: https://www.tweedekamer.nl/kamerstukken/amendementen/detail?id=2026Z07871)
  - Meaning: **Voor** = to adopt the amendment or part put to the vote (“Amendement: Amendement van het lid Diederik van Dijk over een…”) on 36677 (the vehicle for amendments on creating embryos and on IVG gametes (17 matched items this Kamer)); **Tegen** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `0002070a-63dc-4e8e-a8c0-e81eacad230a` 2026-06-02 Amendement: Gewijzigd amendement van het lid Claassen ter vervanging van nr. 17 over modelembryo's onderbrenge [amendment]: An amendment, an article or one point ('Amendement: Gewijzigd amendement van het lid Claassen ter vervanging van nr. 17 over modelembryo's onderbrengen onder de'): which side is ours depends on its text, which the store 
  - **Read, side unclear:** Narrows the embryo definition to naturally formed gametes and moves embryo models to the body-material law while keeping core bans; protective intent but removes models from the Embryowet, so it pulls both ways. (text: https://www.tweedekamer.nl/kamerstukken/amendementen/detail?id=2026Z10184)
  - Meaning: **Voor** = to adopt amendment 17 to 36677 (the vehicle for amendments on creating embryos and on IVG gametes (17 matched items this Kamer)); **Tegen** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `a074682f-5720-4a9d-984c-ab4baf4d20d8` 2026-05-26 Amendement: Amendement van het lid Stoffer over het schrappen van het inhoudelijke voorafgaande toezicht door  [amendment]: An amendment, an article or one point ('Amendement: Amendement van het lid Stoffer over het schrappen van het inhoudelijke voorafgaande toezicht door de inspect'): which side is ours depends on its text, which the store 
  - Meaning: **Voor** = to adopt the amendment or part put to the vote (“Amendement: Amendement van het lid Stoffer over het schrappen van het…”) on the text “["Wijziging van diverse wetten op het terrein van het funderend onderwijs in verband met…”; **Tegen** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `56614c1f-b7f9-458e-a523-5f569a2f3ae8` 2026-03-24 Amendement: Amendement van het lid Kröger over herstel van het afgeschafte Civic Space Fund [amendment]: An amendment, an article or one point ('Amendement: Amendement van het lid Kröger over herstel van het afgeschafte Civic Space Fund'): which side is ours depends on its text, which the store does not hold. Read it, then 
  - Meaning: **Voor** = to adopt the amendment or part put to the vote (“Amendement: Amendement van het lid Kröger over herstel van het…”) on the text “["Vaststelling van de begrotingsstaat voor Buitenlandse Handel en Ontwikkelingshulp…”; **Tegen** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `292781a5-99f4-4862-a734-f1c1ed6c4d71` 2026-03-24 Amendement: Amendement van het lid Diederik van Dijk c.s. ter vervanging van nr. 33 over aanvullende middelen  [amendment]: An amendment, an article or one point ('Amendement: Amendement van het lid Diederik van Dijk c.s. ter vervanging van nr. 33 over aanvullende middelen voor de De'): which side is ours depends on its text, which the store 
  - Meaning: **Voor** = to adopt amendment 33 to the text “["Vaststelling van de begrotingsstaten van het Ministerie van Justitie en Veiligheid (VI)…”; **Tegen** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `7690d096-7d0f-4ea5-9d42-b50ff154047d` 2026-03-03 Motie: Motie van het lid Boomsma over meer ruimte voor ongebonden onderzoek [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2026Z03188, 36800-VIII: CitizenGO's position on '["Vaststelling van de begrotingsstaten van het Ministerie van Onderwijs, Cultuur en Wet
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van het lid Boomsma over meer ruimte voor ongebonden onderzoek”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `e655d02e-3190-431c-bae5-b56fc599d024` 2026-02-10 Motie: Motie van de leden Ceulemans en Clemminck over op geen enkele wijze medewerking verlenen aan de totstan [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2026Z02408, 19637: CitizenGO's position on '["Vreemdelingenbeleid"]' needs a human reading. Add a `bill_directions` line or write yea/na
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van de leden Ceulemans en Clemminck over op geen enkele wijze medewerking…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `55a453b5-f39e-4f45-8a8f-38f93cbec206` 2026-02-04 Motie: Motie van het lid Ceder over uiterlijk per 24 april niet meer spreken van "de kwestie van de Armeense g [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2026Z01724, 36800-V: CitizenGO's position on '["Vaststelling van de begrotingsstaat van het Ministerie van Buitenlandse Zaken (V) voor h
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van het lid Ceder over uiterlijk per 24 april niet meer spreken van "de…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `e9b935ec-c7d6-4125-b9ef-2351559e21cd` 2025-10-02 Motie: Motie van het lid Ceder over landen met de doodstraf voor godslastering of afvalligheid weren uit de VN [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2025Z18122, 32735: CitizenGO's position on '["Mensenrechten in het buitenlands beleid"]' needs a human reading. Add a `bill_directions` 
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van het lid Ceder over landen met de doodstraf voor godslastering of…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `e67c369a-2bf2-45ac-94d5-8bc8be169b95` 2025-10-02 Motie: Motie van de leden Buijsse en Rajkowski over sociale media aan de Digital Services Act houden [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2025Z18557, 30950: CitizenGO's position on '["Racisme en Discriminatie"]' needs a human reading. Add a `bill_directions` line or write y
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van de leden Buijsse en Rajkowski over sociale media aan de Digital Services…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `e3b94928-7537-4838-b906-866ac0db5d36` 2025-10-02 Motie: Motie van het lid Flach c.s. over concrete beleidsopties voor een integrale aanpak rondom jeugd en gezi [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2025Z18532, 29544: CitizenGO's position on '["Arbeidsmarktbeleid"]' needs a human reading. Add a `bill_directions` line or write yea/nay
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van het lid Flach c.s. over concrete beleidsopties voor een integrale aanpak…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `b3a6cf16-0910-4145-862e-e5b4d90e99c4` 2025-10-02 Motie: Motie van het lid Diederik van Dijk c.s. over aansluiten bij het initiatief om leeftijdsgrenzen en verp [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2025Z18237, 21501-33: CitizenGO's position on '["Raad voor Vervoer, Telecommunicatie en Energie"]' needs a human reading. Add a `bill_di
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van het lid Diederik van Dijk c.s. over aansluiten bij het initiatief om…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `a10da565-7bff-462b-b35a-ed56b6964187` 2025-10-02 Motie: Gewijzigde motie van het lid Stoffer c.s. over zich actief verzetten tegen pogingen om abortus als mens [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2025Z18595, 36247: CitizenGO's position on '["Initiatiefnota van de leden Sjoerdsma en Paulusma over toegang tot abortus is een mensenre
  - Meaning: **Voor** = to adopt the motion “Motie: Gewijzigde motie van het lid Stoffer c.s. over zich actief verzetten tegen…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `73100562-d9b8-4e0f-bf4f-5c1e04414d1e` 2025-10-02 Motie: Motie van het lid Stultiens over de academische vrijheid beter in de wet borgen [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2025Z18358, 31288: CitizenGO's position on '["Hoger Onderwijs-, Onderzoek- en Wetenschapsbeleid"]' needs a human reading. Add a `bill_di
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van het lid Stultiens over de academische vrijheid beter in de wet borgen”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `0aa9f45e-f9f8-4ef5-a6a9-128e3981950f` 2025-10-02 Motie: Motie van de leden Boswijk en Krul over altijd een substantiële vorm van menselijke controle bij conten [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2025Z18474, 29754: CitizenGO's position on '["Terrorismebestrijding"]' needs a human reading. Add a `bill_directions` line or write yea/
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van de leden Boswijk en Krul over altijd een substantiële vorm van…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `07832c95-3a22-4140-b32a-ea5462bc55de` 2025-10-02 Motie: Motie van het lid Dobbe over een vergoeding voor de abortuszorg van niet Wlz-gerechtigde vrouwen [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2025Z18394, 32793: CitizenGO's position on '["Preventief gezondheidsbeleid"]' needs a human reading. Add a `bill_directions` line or wri
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van het lid Dobbe over een vergoeding voor de abortuszorg van niet…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `1294989b-610a-46dc-abe2-75a094c58deb` 2025-09-30 Motie: Motie van het lid Koops over concrete voorstellen voor een versterkte aanpak van online intolerantie [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2025Z17657, 30950: CitizenGO's position on '["Racisme en Discriminatie"]' needs a human reading. Add a `bill_directions` line or write y
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van het lid Koops over concrete voorstellen voor een versterkte aanpak van…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `ef172bc3-dae8-4a6b-a322-84cbabdec60e` 2025-09-23 Motie: Gewijzigde motie van het lid Hirsch c.s. over een overgangsregeling voor maatschappelijke organisaties  [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2025Z17436, 36247: CitizenGO's position on '["Initiatiefnota van de leden Sjoerdsma en Paulusma over toegang tot abortus is een mensenre
  - Meaning: **Voor** = to adopt the motion “Motie: Gewijzigde motie van het lid Hirsch c.s. over een overgangsregeling voor…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `dfc8b57b-c6d5-4aa5-bf53-f0f5dbbded6a` 2025-09-23 Motie: Motie van het lid Dobbe c.s. over zorg voor slachtoffers van seksueel geweld standaard onderdeel maken  [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2025Z16321, 36247: CitizenGO's position on '["Initiatiefnota van de leden Sjoerdsma en Paulusma over toegang tot abortus is een mensenre
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van het lid Dobbe c.s. over zorg voor slachtoffers van seksueel geweld…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `df76a21c-9cb1-4aa6-b299-5e507cd78557` 2025-09-23 Motie: Motie van de leden Dobbe en Hirsch over de bezuinigingen op vrouwenrechten en SRGR terugdraaien [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2025Z16323, 36247: CitizenGO's position on '["Initiatiefnota van de leden Sjoerdsma en Paulusma over toegang tot abortus is een mensenre
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van de leden Dobbe en Hirsch over de bezuinigingen op vrouwenrechten en SRGR…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `c1d6163d-a662-490a-b95b-e4c981612c58` 2025-09-23 Motie: Motie van het lid Paternotte c.s. over pleiten voor het vastleggen van het recht op abortus in het Hand [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2025Z16320, 36247: CitizenGO's position on '["Initiatiefnota van de leden Sjoerdsma en Paulusma over toegang tot abortus is een mensenre
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van het lid Paternotte c.s. over pleiten voor het vastleggen van het recht…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `9b1a1db4-0c8b-4ce1-ab69-b9ab7337d64c` 2025-09-23 Motie: Motie van de leden Bikker en Stoffer over vermindering van het aantal abortussen als expliciet doel [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2025Z16313, 36247: CitizenGO's position on '["Initiatiefnota van de leden Sjoerdsma en Paulusma over toegang tot abortus is een mensenre
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van de leden Bikker en Stoffer over vermindering van het aantal abortussen…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `7378878f-4952-43b3-ac68-a87f841131d2` 2025-09-23 Motie: Motie van de leden Bikker en Stoffer over nationaal en internationaal voorzien in extra hulp voor vrouw [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2025Z16314, 36247: CitizenGO's position on '["Initiatiefnota van de leden Sjoerdsma en Paulusma over toegang tot abortus is een mensenre
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van de leden Bikker en Stoffer over nationaal en internationaal voorzien in…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `51d3baff-36c4-400d-9f29-63a4093fe338` 2025-09-23 Motie: Motie van het lid Hirsch c.s. over het weer voeren van een feministisch buitenlandbeleid [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2025Z16327, 36247: CitizenGO's position on '["Initiatiefnota van de leden Sjoerdsma en Paulusma over toegang tot abortus is een mensenre
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van het lid Hirsch c.s. over het weer voeren van een feministisch…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `40cf10e5-297f-4b5d-90a9-127aa1431bfa` 2025-09-23 Motie: Motie van de leden Van Meijeren en Stoffer over het heroverwegen van de abortustermijn [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2025Z16324, 36247: CitizenGO's position on '["Initiatiefnota van de leden Sjoerdsma en Paulusma over toegang tot abortus is een mensenre
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van de leden Van Meijeren en Stoffer over het heroverwegen van de…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `14350e8f-2feb-43c0-8193-e86824e934fb` 2025-09-23 Motie: Motie van de leden Dobbe en Hirsch over een regeling om de kosten voor reproductieve gezondheidszorg vo [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2025Z16322, 36247: CitizenGO's position on '["Initiatiefnota van de leden Sjoerdsma en Paulusma over toegang tot abortus is een mensenre
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van de leden Dobbe en Hirsch over een regeling om de kosten voor…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `43135bca-8145-4044-a58e-1ab056b4d8f7` 2025-09-18 Motie: Motie van de leden Bikker en Stoffer over christenvervolging tot een vast gespreksonderwerp van diploma [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2025Z17250, 36800: CitizenGO's position on '["Nota over de toestand van ’s Rijks Financiën"]' needs a human reading. Add a `bill_directi
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van de leden Bikker en Stoffer over christenvervolging tot een vast…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `ed802fbe-421f-4acd-9887-72978abce150` 2025-09-09 Motie: Gewijzigde motie van het lid Mutluer over de Kamer zo snel mogelijk de inventarisatie aangaande de beho [final]: A motion tabled in the dossier of 36178 (against): its own text decides which side is ours, not the bill's direction. Read it, then write yea/nay.
  - Meaning: **Voor** = to adopt the motion 36178 (criminalises conversion practices, explicitly including gender identity and expression); **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `ed614a5b-c9c5-411c-8d04-48bdd723d83c` 2025-09-09 Motie: Motie van de leden Diederik van Dijk en Bikker over de nota van wijziging aan de Raad van State voorleg [final]: A motion tabled in the dossier of 36178 (against): its own text decides which side is ours, not the bill's direction. Read it, then write yea/nay.
  - Meaning: **Voor** = to adopt the motion 36178 (criminalises conversion practices, explicitly including gender identity and expression); **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `b95e4244-735c-42a9-95b8-65f58beeb5f9` 2025-09-09 Amendement: Gewijzigd amendement van het lid Wijen-Nass ter vervanging van nr. 12 over een strafuitzondering v [amendment]: A motion tabled in the dossier of 36178 (against): its own text decides which side is ours, not the bill's direction. Read it, then write yea/nay.
  - Meaning: **Voor** = to adopt amendment 12 to 36178 (criminalises conversion practices, explicitly including gender identity and expression); **Tegen** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `3a952183-8e77-4f6c-ba69-ac0ef86752bc` 2025-09-09 Amendement: Nader gewijzigd amendement van het lid Six Dijkstra ter vervanging van nr. 17 over handelingen die [amendment]: A motion tabled in the dossier of 36178 (against): its own text decides which side is ours, not the bill's direction. Read it, then write yea/nay.
  - Meaning: **Voor** = to adopt amendment 17 to 36178 (criminalises conversion practices, explicitly including gender identity and expression); **Tegen** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `b9d0a8e6-7be4-433b-8a8e-34bdbb18cee1` 2025-07-03 Motie: Motie van de leden Van der Velde en Emiel van Dijk over vaststellen dat personen in detentie met XY-chr [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2025Z13839, 30420: CitizenGO's position on '["Emancipatiebeleid"]' needs a human reading. Add a `bill_directions` line or write yea/nay 
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van de leden Van der Velde en Emiel van Dijk over vaststellen dat personen…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `4dff5585-a6a4-478b-90fb-37ed1f50afd7` 2025-07-03 Amendement: Amendement van de leden Diederik van Dijk en Flach over een 'Moeder en Kind'-fonds [amendment]: An amendment, an article or one point ('Amendement: Amendement van de leden Diederik van Dijk en Flach over een 'Moeder en Kind'-fonds'): which side is ours depends on its text, which the store does not hold. Read it, th
  - Meaning: **Voor** = to adopt the amendment or part put to the vote (“Amendement: Amendement van de leden Diederik van Dijk en Flach over…”) on the text “["Wijziging van de begrotingsstaten van het Ministerie van Volksgezondheid, Welzijn en…”; **Tegen** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `af1e0aba-a989-49e5-b6ab-984098d569c7` 2025-06-25 Motie: Motie van het lid Boomsma c.s. over meer onderzoek naar euthanasieverzoeken van jonge mensen tot 30 jaa [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2025Z12328, 36624: CitizenGO's position on '["Initiatiefnota van het lid De Korte over een kritische reflectie op euthanasie bij psychis
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van het lid Boomsma c.s. over meer onderzoek naar euthanasieverzoeken van…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `a8903a0e-cd23-4e45-94a2-eade1c09d19b` 2025-06-25 Motie: Motie van het lid Boomsma c.s. over een moratorium van drie jaar op euthanasie bij mensen tot 30 jaar d [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2025Z12325, 36624: CitizenGO's position on '["Initiatiefnota van het lid De Korte over een kritische reflectie op euthanasie bij psychis
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van het lid Boomsma c.s. over een moratorium van drie jaar op euthanasie bij…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `938d68a1-0f16-44bf-bcc0-f6e4a9a7c9da` 2025-06-25 Motie: Motie van de leden Bikker en Diederik van Dijk over een noodventiel in de Wet toetsing levensbeëindigin [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2025Z12329, 36624: CitizenGO's position on '["Initiatiefnota van het lid De Korte over een kritische reflectie op euthanasie bij psychis
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van de leden Bikker en Diederik van Dijk over een noodventiel in de Wet…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `86d46a44-69f0-4a4f-8b1d-10a6faad5686` 2025-06-25 Motie: Motie van het lid Westerveld c.s. over een financieringsregeling voor het onderzoeksdeel, de organisati [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2025Z12335, 36624: CitizenGO's position on '["Initiatiefnota van het lid De Korte over een kritische reflectie op euthanasie bij psychis
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van het lid Westerveld c.s. over een financieringsregeling voor het…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `7b2e845b-de2b-4937-8c05-74c986771f12` 2025-06-25 Motie: Motie van het lid Boomsma c.s. over een commissie van wijzen aanstellen voor advies over euthanasie bij [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2025Z12326, 36624: CitizenGO's position on '["Initiatiefnota van het lid De Korte over een kritische reflectie op euthanasie bij psychis
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van het lid Boomsma c.s. over een commissie van wijzen aanstellen voor…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `5eee0936-a154-4802-bd6e-10f340fda52d` 2025-06-25 Motie: Motie van het lid Bikker c.s. over onderzoeken of de mediarichtlijn van Expertisecentrum Euthanasie het [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2025Z12331, 36624: CitizenGO's position on '["Initiatiefnota van het lid De Korte over een kritische reflectie op euthanasie bij psychis
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van het lid Bikker c.s. over onderzoeken of de mediarichtlijn van…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `427c35af-4875-467f-bc1a-895958589e35` 2025-06-25 Motie: Motie van het lid Boomsma c.s. over de invloed van de staat van de ggz op euthanasieverzoeken van patië [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2025Z12327, 36624: CitizenGO's position on '["Initiatiefnota van het lid De Korte over een kritische reflectie op euthanasie bij psychis
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van het lid Boomsma c.s. over de invloed van de staat van de ggz op…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `2de1567b-7777-4a25-b1f9-b5534765a495` 2025-06-25 Motie: Motie van het lid Westerveld c.s. over betere hulp en nazorg voor betrokkenen bij mensen die de wens he [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2025Z12336, 36624: CitizenGO's position on '["Initiatiefnota van het lid De Korte over een kritische reflectie op euthanasie bij psychis
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van het lid Westerveld c.s. over betere hulp en nazorg voor betrokkenen bij…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `29cf1e7d-29b6-442d-a41d-6a8b55095e4e` 2025-06-25 Motie: Motie van de leden Diederik van Dijk en Bikker over juridisch advies over de vraag of de huidige euthan [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2025Z12334, 36624: CitizenGO's position on '["Initiatiefnota van het lid De Korte over een kritische reflectie op euthanasie bij psychis
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van de leden Diederik van Dijk en Bikker over juridisch advies over de vraag…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `28ecc559-1b44-427a-90bc-3f15b31c80ea` 2025-06-25 Motie: Motie van de leden Paulusma en Westerveld over de financiering van ThaNet met een jaar verlengen en Tha [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2025Z12333, 36624: CitizenGO's position on '["Initiatiefnota van het lid De Korte over een kritische reflectie op euthanasie bij psychis
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van de leden Paulusma en Westerveld over de financiering van ThaNet met een…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `8cdfae28-0e77-4d01-a28a-d23b605df150` 2025-06-19 Motie: Motie van het lid Ceder c.s. over pleiten voor een gezamenlijke en duidelijke veroordeling van het aanh [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2025Z12657, 21501-20: CitizenGO's position on '["Europese Raad"]' needs a human reading. Add a `bill_directions` line or write yea/nay h
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van het lid Ceder c.s. over pleiten voor een gezamenlijke en duidelijke…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `47d6d09f-0d60-4b6b-b8cd-653331e889b0` 2025-06-17 Motie: Motie van het lid Diederik van Dijk over een spoedige benoeming van een nieuwe EU-gezant voor de godsdi [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2025Z12098, 36715: CitizenGO's position on '["Staat van de Europese Unie 2025"]' needs a human reading. Add a `bill_directions` line or 
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van het lid Diederik van Dijk over een spoedige benoeming van een nieuwe…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `fd5bfdd2-43cf-47fa-800c-835cdd075e7d` 2025-06-10 Motie: Motie van de leden Boomsma en Ceder over een coördinatiecommissie instellen voor een eenduidige landeli [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2025Z11512, 36547: CitizenGO's position on '["Wijziging van het Wetboek van Strafrecht en het Wetboek van Strafrecht BES en andere wette
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van de leden Boomsma en Ceder over een coördinatiecommissie instellen voor…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `f8aa7635-faa7-4081-a280-89c769f923c3` 2025-06-10 Amendement: Amendement van de leden Wijen-Nass en Diederik van Dijk ter vervanging van nr. 16 over het explici [amendment]: An amendment, an article or one point ('Amendement: Amendement van de leden Wijen-Nass en Diederik van Dijk ter vervanging van nr. 16 over het expliciet opnemen'): which side is ours depends on its text, which the store 
  - Meaning: **Voor** = to adopt amendment 16 to the text “["Wijziging van het Wetboek van Strafrecht en het Wetboek van Strafrecht BES en andere…”; **Tegen** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `ee5ce912-ce63-468c-8e80-514cf3e797ee` 2025-06-10 Motie: Gewijzigde motie van de leden Van Nispen en Boomsma over een regeling ter bescherming van achtergelaten [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2025Z11622, 36547: CitizenGO's position on '["Wijziging van het Wetboek van Strafrecht en het Wetboek van Strafrecht BES en andere wette
  - Meaning: **Voor** = to adopt the motion “Motie: Gewijzigde motie van de leden Van Nispen en Boomsma over een regeling ter…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `ebb0313a-7afe-4e1d-aab6-80f4cda2985d` 2025-06-10 Amendement: Amendement van de leden Verkuijlen en Bikker ter vervanging van nr. 20 over een aangifteplicht voo [amendment]: An amendment, an article or one point ('Amendement: Amendement van de leden Verkuijlen en Bikker ter vervanging van nr. 20 over een aangifteplicht voor het deli'): which side is ours depends on its text, which the store 
  - Meaning: **Voor** = to adopt amendment 20 to the text “["Wijziging van het Wetboek van Strafrecht en het Wetboek van Strafrecht BES en andere…”; **Tegen** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `e6262910-ed91-4c1a-bd13-51c3b3252138` 2025-06-10 Amendement: Amendement van de leden Van Nispen en Boomsma ter vervanging van nr. 11 over het ook opnemen van m [amendment]: An amendment, an article or one point ('Amendement: Amendement van de leden Van Nispen en Boomsma ter vervanging van nr. 11 over het ook opnemen van misleiding '): which side is ours depends on its text, which the store 
  - Meaning: **Voor** = to adopt amendment 11 to the text “["Wijziging van het Wetboek van Strafrecht en het Wetboek van Strafrecht BES en andere…”; **Tegen** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `cf7a56a7-6630-4b10-b2cc-1e12bb75b42c` 2025-06-10 Motie: Motie van het lid Diederik van Dijk c.s. over niet-bestraffing onder de aandacht brengen bij het OM en  [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2025Z11521, 36547: CitizenGO's position on '["Wijziging van het Wetboek van Strafrecht en het Wetboek van Strafrecht BES en andere wette
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van het lid Diederik van Dijk c.s. over niet-bestraffing onder de aandacht…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `bef0a1ff-9051-4e7b-aa1a-b84d1a9f4dde` 2025-06-10 Motie: Gewijzigde motie van het lid Boomsma c.s. over preventie, signalering en consulaire en juridische onder [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2025Z11626, 36547: CitizenGO's position on '["Wijziging van het Wetboek van Strafrecht en het Wetboek van Strafrecht BES en andere wette
  - Meaning: **Voor** = to adopt the motion “Motie: Gewijzigde motie van het lid Boomsma c.s. over preventie, signalering en…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `bd89c528-0856-429f-bd5a-59605b956b3b` 2025-06-10 Motie: Motie van de leden Ceder en Bikker over een jaarlijkse monitoring van de toepassing van het non-punishm [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2025Z11516, 36547: CitizenGO's position on '["Wijziging van het Wetboek van Strafrecht en het Wetboek van Strafrecht BES en andere wette
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van de leden Ceder en Bikker over een jaarlijkse monitoring van de…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `bbc7662e-9cda-4c19-ba75-265fb89c903c` 2025-06-10 Motie: Motie van het lid Ceder c.s. over een wettelijke verplichting voor aanbieders van seksadvertenties om d [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2025Z11514, 36547: CitizenGO's position on '["Wijziging van het Wetboek van Strafrecht en het Wetboek van Strafrecht BES en andere wette
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van het lid Ceder c.s. over een wettelijke verplichting voor aanbieders van…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `b3bfb7b0-0d1b-43ba-8308-a6d62dd8c471` 2025-06-10 Amendement: Amendement van het lid Wijen-Nass over een verhoging van de strafmaat naar acht jaar voor ernstige [amendment]: An amendment, an article or one point ('Amendement: Amendement van het lid Wijen-Nass over een verhoging van de strafmaat naar acht jaar voor ernstige benadelin'): which side is ours depends on its text, which the store 
  - Meaning: **Voor** = to adopt the amendment or part put to the vote (“Amendement: Amendement van het lid Wijen-Nass over een verhoging van…”) on the text “["Wijziging van het Wetboek van Strafrecht en het Wetboek van Strafrecht BES en andere…”; **Tegen** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `af36751b-ff1c-4618-89d1-25aeb1df81a1` 2025-06-10 Motie: Gewijzigde motie van het lid Ceder c.s. over de nota van wijziging op de Wrs zo snel mogelijk naar de K [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2025Z11663, 36547: CitizenGO's position on '["Wijziging van het Wetboek van Strafrecht en het Wetboek van Strafrecht BES en andere wette
  - Meaning: **Voor** = to adopt the motion “Motie: Gewijzigde motie van het lid Ceder c.s. over de nota van wijziging op de Wrs zo…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `a648887e-c2cf-41e6-889b-c3d70bd42c34` 2025-06-10 Motie: Motie van het lid Boomsma c.s. over de oorzaken van de afname van meldingen ten aanzien van minderjarig [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2025Z11509, 36547: CitizenGO's position on '["Wijziging van het Wetboek van Strafrecht en het Wetboek van Strafrecht BES en andere wette
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van het lid Boomsma c.s. over de oorzaken van de afname van meldingen ten…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `9797273e-efe2-4b47-8573-c8abe6aebbf3` 2025-06-10 Motie: Motie van het lid Diederik van Dijk c.s. over de zichtbaarheid van uitstaporganisaties bevorderen [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2025Z11522, 36547: CitizenGO's position on '["Wijziging van het Wetboek van Strafrecht en het Wetboek van Strafrecht BES en andere wette
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van het lid Diederik van Dijk c.s. over de zichtbaarheid van…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `90a52dd5-684c-410d-91f6-9eb491d7d44f` 2025-06-10 Amendement: Amendement van de leden Bikker en Boomsma over de veronderstelling van overwicht of misbruik van e [amendment]: An amendment, an article or one point ('Amendement: Amendement van de leden Bikker en Boomsma over de veronderstelling van overwicht of misbruik van een kwetsba'): which side is ours depends on its text, which the store 
  - Meaning: **Voor** = to adopt amendment 21 to the text “["Wijziging van het Wetboek van Strafrecht en het Wetboek van Strafrecht BES en andere…”; **Tegen** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `878a0f56-00eb-456a-ab90-1972deecae96` 2025-06-10 Amendement: Nader gewijzigd amendement van het lid Diederik van Dijk c.s. ter vervanging van nr. 12 over het o [amendment]: An amendment, an article or one point ('Amendement: Nader gewijzigd amendement van het lid Diederik van Dijk c.s. ter vervanging van nr. 12 over het ook als men'): which side is ours depends on its text, which the store 
  - Meaning: **Voor** = to adopt amendment 12 to the text “["Wijziging van het Wetboek van Strafrecht en het Wetboek van Strafrecht BES en andere…”; **Tegen** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `7cce07ac-530b-458d-8ef8-6556ffe0feaa` 2025-06-10 Motie: Motie van de leden Ceder en Bikker over een meerjarig pakket om de effectiviteit van de strafrechtelijk [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2025Z11517, 36547: CitizenGO's position on '["Wijziging van het Wetboek van Strafrecht en het Wetboek van Strafrecht BES en andere wette
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van de leden Ceder en Bikker over een meerjarig pakket om de effectiviteit…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `7844ac3b-62b8-4ff2-9b12-611190820389` 2025-06-10 Motie: Motie van de leden Boomsma en Van Nispen over één centrale financieringsstructuur voor de opvang van sl [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2025Z11507, 36547: CitizenGO's position on '["Wijziging van het Wetboek van Strafrecht en het Wetboek van Strafrecht BES en andere wette
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van de leden Boomsma en Van Nispen over één centrale financieringsstructuur…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `71239ede-db2f-4dca-8cec-eced3dee812e` 2025-06-10 Motie: Motie van het lid Verkuijlen over misbruik van de B8/3-regeling tegengaan [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2025Z11513, 36547: CitizenGO's position on '["Wijziging van het Wetboek van Strafrecht en het Wetboek van Strafrecht BES en andere wette
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van het lid Verkuijlen over misbruik van de B8/3-regeling tegengaan”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `66738dc5-8550-4825-b089-231fb1ee5a61` 2025-06-10 Amendement: Amendement van het lid Van Nispen c.s. ter vervanging van nr. 9 over verankering van het beginsel  [amendment]: An amendment, an article or one point ('Amendement: Amendement van het lid Van Nispen c.s. ter vervanging van nr. 9 over verankering van het beginsel dat door s'): which side is ours depends on its text, which the store 
  - Meaning: **Voor** = to adopt amendment 9 to the text “["Wijziging van het Wetboek van Strafrecht en het Wetboek van Strafrecht BES en andere…”; **Tegen** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `5e8b0eaf-dff4-477a-818a-708808c01098` 2025-06-10 Amendement: Amendement van de leden Verkuijlen en Dral over het spreekrecht bij de delicten van ernstige benad [amendment]: An amendment, an article or one point ('Amendement: Amendement van de leden Verkuijlen en Dral over het spreekrecht bij de delicten van ernstige benadeling, voo'): which side is ours depends on its text, which the store 
  - Meaning: **Voor** = to adopt the amendment or part put to the vote (“Amendement: Amendement van de leden Verkuijlen en Dral over het…”) on the text “["Wijziging van het Wetboek van Strafrecht en het Wetboek van Strafrecht BES en andere…”; **Tegen** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `59d11bea-a58c-4691-85c2-578726ebec1c` 2025-06-10 Motie: Motie van de leden Boomsma en Van Nispen over de controlepraktijk bij arbeidsuitbuiting verschuiven naa [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2025Z11511, 36547: CitizenGO's position on '["Wijziging van het Wetboek van Strafrecht en het Wetboek van Strafrecht BES en andere wette
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van de leden Boomsma en Van Nispen over de controlepraktijk bij…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `453b17fb-616e-492e-a1cc-5e64f9c84c11` 2025-06-10 Motie: Motie van het lid Tseggai c.s. over onderzoek naar de vervolging van klanten die tegen betaling seks he [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2025Z11520, 36547: CitizenGO's position on '["Wijziging van het Wetboek van Strafrecht en het Wetboek van Strafrecht BES en andere wette
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van het lid Tseggai c.s. over onderzoek naar de vervolging van klanten die…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `3fc579a5-d070-46a4-b4ff-82fbd4c23568` 2025-06-10 Amendement: Gewijzigd amendement van het lid Wijen-Nass ter vervanging van nr. 17 over een strafverzwaring met [amendment]: An amendment, an article or one point ('Amendement: Gewijzigd amendement van het lid Wijen-Nass ter vervanging van nr. 17 over een strafverzwaring met een derde'): which side is ours depends on its text, which the store 
  - Meaning: **Voor** = to adopt amendment 17 to the text “["Wijziging van het Wetboek van Strafrecht en het Wetboek van Strafrecht BES en andere…”; **Tegen** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `33888750-2ceb-454b-a844-7e2a46d2f912` 2025-06-10 Motie: Motie van het lid Krul c.s. over de positie van personen die werkzaam zijn in de porno-industrie meenem [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2025Z11518, 36547: CitizenGO's position on '["Wijziging van het Wetboek van Strafrecht en het Wetboek van Strafrecht BES en andere wette
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van het lid Krul c.s. over de positie van personen die werkzaam zijn in de…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `2a4b8f93-8f21-457f-a2c6-cf63b21f1313` 2025-06-10 Wetgeving: Wijziging van het Wetboek van Strafrecht en het Wetboek van Strafrecht BES en andere wetten in verb [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2024Z07703, 36547: CitizenGO's position on '["Wijziging van het Wetboek van Strafrecht en het Wetboek van Strafrecht BES en andere wette
  - Meaning: **Voor** = to pass the text “["Wijziging van het Wetboek van Strafrecht en het Wetboek van Strafrecht BES en andere…” as a whole; **Tegen** = against passing it. _(by rule, from the vote's wording and the bill)_
- `1f55cefd-2a58-4df0-b15d-804157004e3b` 2025-06-10 Motie: Motie van het lid Boomsma over een duidelijke normatieve afbakening tussen mensenhandel en ernstige ben [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2025Z11508, 36547: CitizenGO's position on '["Wijziging van het Wetboek van Strafrecht en het Wetboek van Strafrecht BES en andere wette
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van het lid Boomsma over een duidelijke normatieve afbakening tussen…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `c89a8474-c995-4270-94bf-afa5b2f290e2` 2025-06-03 Motie: Motie van de leden Dassen en Nordkamp over verkennen of ontslagen Amerikaanse transgender militairen in [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2025Z10667, 28676: CitizenGO's position on '["NAVO"]' needs a human reading. Add a `bill_directions` line or write yea/nay here.
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van de leden Dassen en Nordkamp over verkennen of ontslagen Amerikaanse…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `3570d22f-9fed-448e-a5a1-9333d7d8a9b9` 2025-05-20 Motie: Motie van het lid Ram over ngo's die een rol spelen als schakel binnen mensensmokkel verbieden en/of ui [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2025Z09526, 21501-04: CitizenGO's position on '["Ontwikkelingsraad"]' needs a human reading. Add a `bill_directions` line or write yea/n
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van het lid Ram over ngo's die een rol spelen als schakel binnen…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `0dabd513-72e6-46e2-a8d6-0c0156b92275` 2025-05-13 Motie: Motie van de leden Dral en Michon-Derkzen over een snellere notice-and-take-downprocedure bij zeer erns [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2025Z07575, 36264: CitizenGO's position on '["Wijziging van de Uitvoeringswet Algemene verordening gegevensbescherming en enkele andere 
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van de leden Dral en Michon-Derkzen over een snellere…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `b8eea955-0068-42a6-bd4c-b1d9b907475c` 2025-04-08 Motie: Motie van de leden Sneller en Tseggai over nog dit jaar een voorstel indienen voor erkenning van meerou [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2025Z06460, 33836: CitizenGO's position on '["Personen- en familierecht"]' needs a human reading. Add a `bill_directions` line or write 
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van de leden Sneller en Tseggai over nog dit jaar een voorstel indienen voor…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `54f200da-4a71-47e4-8eab-36245ab18447` 2025-04-08 Motie: Motie van het lid Michon-Derkzen c.s. over de nota naar aanleiding van het verslag van de Wet kind, dra [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2025Z06456, 33836: CitizenGO's position on '["Personen- en familierecht"]' needs a human reading. Add a `bill_directions` line or write 
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van het lid Michon-Derkzen c.s. over de nota naar aanleiding van het verslag…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `322b18a0-a79f-48cf-be0c-f0b7f906190a` 2025-04-08 Motie: Motie van het lid Sneller over wetteksten en beleidsregels zo formuleren dat ze alvast geschikt zijn vo [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2025Z06461, 33836: CitizenGO's position on '["Personen- en familierecht"]' needs a human reading. Add a `bill_directions` line or write 
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van het lid Sneller over wetteksten en beleidsregels zo formuleren dat ze…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `ea834abc-f354-4fc7-99d0-2672dd4db9d2` 2025-03-04 Motie: Motie van het lid Boswijk over een Team Ondermijning Luchthaven instellen op Nederlandse burgerluchthav [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2025Z03183, 29911: CitizenGO's position on '["Bestrijding georganiseerde criminaliteit"]' needs a human reading. Add a `bill_directions`
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van het lid Boswijk over een Team Ondermijning Luchthaven instellen op…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `d31cc401-9e0b-4e50-b61a-85f497644eb4` 2025-03-04 Motie: Motie van de leden De Korte en Bikker over de evaluatie van de Wet afbreking zwangerschap binnen twee j [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2025Z03234, 36600-XVI: CitizenGO's position on '["Vaststelling van de begrotingsstaten van het Ministerie van Volksgezondheid, Welzijn e
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van de leden De Korte en Bikker over de evaluatie van de Wet afbreking…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `ae17a53b-ce8d-4f44-9354-dc9a5d7b9a09` 2025-03-04 Motie: Motie van het lid Paulusma over uitspreken dat er geen onderscheid mag worden gemaakt in de redenen om  [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2025Z03235, 36600-XVI: CitizenGO's position on '["Vaststelling van de begrotingsstaten van het Ministerie van Volksgezondheid, Welzijn e
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van het lid Paulusma over uitspreken dat er geen onderscheid mag worden…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `6d39b260-1be0-4726-b45f-1e8a107fca5e` 2025-03-04 Motie: Motie van de leden Bikker en Diederik van Dijk over een maatschappelijke dialoog over de veertiendageng [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2025Z03221, 36600-XVI: CitizenGO's position on '["Vaststelling van de begrotingsstaten van het Ministerie van Volksgezondheid, Welzijn e
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van de leden Bikker en Diederik van Dijk over een maatschappelijke dialoog…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `5f1ced7e-05b2-48d6-aef8-aaa82886f8af` 2025-03-04 Motie: Motie van het lid Diederik van Dijk c.s. over een onderzoek naar de afschaffing van de verplichte beden [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2025Z03220, 36600-XVI: CitizenGO's position on '["Vaststelling van de begrotingsstaten van het Ministerie van Volksgezondheid, Welzijn e
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van het lid Diederik van Dijk c.s. over een onderzoek naar de afschaffing…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `4fdd10d0-b70f-4598-a534-05fedb796cba` 2025-03-04 Motie: Motie van het lid Diederik van Dijk c.s. over factoren en motieven voor een abortusverzoek voortaan reg [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2025Z03219, 36600-XVI: CitizenGO's position on '["Vaststelling van de begrotingsstaten van het Ministerie van Volksgezondheid, Welzijn e
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van het lid Diederik van Dijk c.s. over factoren en motieven voor een…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `4250e0e4-5823-4bb8-8ff7-af508cf85f99` 2025-03-04 Motie: Motie van het lid Dobbe over onderzoek naar de toegang tot abortuszorg voor niet Wlz-gerechtigde vrouwe [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2025Z03227, 36600-XVI: CitizenGO's position on '["Vaststelling van de begrotingsstaten van het Ministerie van Volksgezondheid, Welzijn e
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van het lid Dobbe over onderzoek naar de toegang tot abortuszorg voor niet…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `a33256e7-9352-4977-a539-cf0360d61f44` 2025-02-18 Amendement: Amendement van het lid Flach over een uitzondering voor kerkgenootschappen [amendment]: An amendment, an article or one point ('Amendement: Amendement van het lid Flach over een uitzondering voor kerkgenootschappen'): which side is ours depends on its text, which the store does not hold. Read it, then write
  - Meaning: **Voor** = to adopt the amendment or part put to the vote (“Amendement: Amendement van het lid Flach over een uitzondering voor…”) on the text “["Wijziging van de Handelsregisterwet 2007 en de Implementatiewet registratie…”; **Tegen** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `7ce72a3e-0715-4ada-9cf6-a3cd5da858b5` 2025-01-28 Motie: Motie van het lid El Abassi over onderzoeken waarom demonstraties tegen asielzoekerscentra vaak gepaard [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2025Z01011, 34324: CitizenGO's position on '["Evaluatie Wet openbare manifestaties"]' needs a human reading. Add a `bill_directions` lin
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van het lid El Abassi over onderzoeken waarom demonstraties tegen…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `3553c1e9-d31f-447a-8871-5bd8be482acb` 2025-01-28 Motie: Motie van het lid Eerdmans over met de hogeronderwijsinstellingen een plan maken met daarin concrete ma [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2025Z01167, 29240: CitizenGO's position on '["Veiligheid op school"]' needs a human reading. Add a `bill_directions` line or write yea/n
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van het lid Eerdmans over met de hogeronderwijsinstellingen een plan maken…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `53f0b05d-48af-436f-91ed-90b3262d34d6` 2025-01-21 Motie: Motie van het lid Flach c.s. over het in kaart brengen van mogelijkheden voor een positief gezinsbeleid [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2025Z00573, 36410: CitizenGO's position on '["Nota over de toestand van ’s Rijks Financiën"]' needs a human reading. Add a `bill_directi
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van het lid Flach c.s. over het in kaart brengen van mogelijkheden voor een…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `5ae71f79-6997-434c-addf-327c2dd9c398` 2024-12-19 Amendement: Gewijzigd amendement van het lid El Abassi ter vervanging van nr. 14 over het algeheel verhogen va [amendment]: An amendment, an article or one point ('Amendement: Gewijzigd amendement van het lid El Abassi ter vervanging van nr. 14 over het algeheel verhogen van de straf'): which side is ours depends on its text, which the store 
  - Meaning: **Voor** = to adopt amendment 14 to the text “["Voorstel van wet van de leden Timmermans en Bikker tot wijziging van het Wetboek van…”; **Tegen** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `d2e34f44-47d0-4df2-81d2-fe5255a7e346` 2024-12-18 Motie: Motie van het lid Ceder over tijdens de Raad aandringen op het garanderen van de veiligheid van (geloof [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2024Z21419, 21501-20: CitizenGO's position on '["Europese Raad"]' needs a human reading. Add a `bill_directions` line or write yea/nay h
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van het lid Ceder over tijdens de Raad aandringen op het garanderen van de…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `89587de2-8aef-476c-ac18-476cc367b816` 2024-12-17 Motie: Motie van het lid Bevers c.s. over de leeftijdsgrenzen in de Wet donorgegevens kunstmatige bevruchting  [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2024Z20775, 30486: CitizenGO's position on '["Evaluatie Embryowet"]' needs a human reading. Add a `bill_directions` line or write yea/na
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van het lid Bevers c.s. over de leeftijdsgrenzen in de Wet donorgegevens…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `80943be5-8ea3-4493-af0f-c5a63e193b44` 2024-12-17 Motie: Motie van het lid Paulusma over toewerken naar het loslaten van leeftijdsgrenzen binnen de Wet donorgeg [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2024Z20773, 30486: CitizenGO's position on '["Evaluatie Embryowet"]' needs a human reading. Add a `bill_directions` line or write yea/na
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van het lid Paulusma over toewerken naar het loslaten van leeftijdsgrenzen…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `7df38504-315c-41d4-823e-9b77921fd4b1` 2024-12-17 Motie: Motie van het lid Slagt-Tichelman over registratie mogelijk maken van en door wensouders bij gametendon [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2024Z20774, 30486: CitizenGO's position on '["Evaluatie Embryowet"]' needs a human reading. Add a `bill_directions` line or write yea/na
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van het lid Slagt-Tichelman over registratie mogelijk maken van en door…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `e283e288-ae85-4d40-836a-9ee6f52ae636` 2024-12-12 Amendement: Amendement van het lid Diederik van Dijk over middelen voor een onderzoek naar detransitie [amendment]: An amendment, an article or one point ('Amendement: Amendement van het lid Diederik van Dijk over middelen voor een onderzoek naar detransitie'): which side is ours depends on its text, which the store does not hold. Rea
  - Meaning: **Voor** = to adopt the amendment or part put to the vote (“Amendement: Amendement van het lid Diederik van Dijk over middelen…”) on the text “["Vaststelling van de begrotingsstaten van het Ministerie van Volksgezondheid, Welzijn en…”; **Tegen** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `cdf3d0fc-bfa6-4f9e-a29b-82e1997a47e0` 2024-12-12 Amendement: Amendement van het lid Bamenga over middelen voor kennis over- en toegang tot veilige abortus [amendment]: An amendment, an article or one point ('Amendement: Amendement van het lid Bamenga over middelen voor kennis over- en toegang tot veilige abortus'): which side is ours depends on its text, which the store does not hold. 
  - Meaning: **Voor** = to adopt the amendment or part put to the vote (“Amendement: Amendement van het lid Bamenga over middelen voor kennis…”) on the text “["Vaststelling van de begrotingsstaat voor Buitenlandse Handel en Ontwikkelingshulp…”; **Tegen** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `9e453648-d645-45d7-8aad-089b91bbd72e` 2024-12-12 Amendement: Amendement van het lid Bikker over het verhogen van het budget voor het Actieplan Samen tegen Mens [amendment]: An amendment, an article or one point ('Amendement: Amendement van het lid Bikker over het verhogen van het budget voor het Actieplan Samen tegen Mensenhandel'): which side is ours depends on its text, which the store do
  - Meaning: **Voor** = to adopt the amendment or part put to the vote (“Amendement: Amendement van het lid Bikker over het verhogen van het…”) on the text “["Vaststelling van de begrotingsstaten van het Ministerie van Justitie en Veiligheid (VI)…”; **Tegen** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `845fe4a7-2834-4940-926e-853ec2cfff14` 2024-12-12 Amendement: Amendement van de leden Bikker en Tseggai over middelen voor opvang van slachtoffers van mensenhan [amendment]: An amendment, an article or one point ('Amendement: Amendement van de leden Bikker en Tseggai over middelen voor opvang van slachtoffers van mensenhandel met mu'): which side is ours depends on its text, which the store 
  - Meaning: **Voor** = to adopt the amendment or part put to the vote (“Amendement: Amendement van de leden Bikker en Tseggai over middelen…”) on the text “["Vaststelling van de begrotingsstaten van het Ministerie van Volksgezondheid, Welzijn en…”; **Tegen** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `7584f7fa-2404-4efd-b51f-f54f721b0fc2` 2024-12-12 Amendement: Amendement van het lid Diederik van Dijk over extra middelen voor de decentralisatie-uitkering voo [amendment]: An amendment, an article or one point ('Amendement: Amendement van het lid Diederik van Dijk over extra middelen voor de decentralisatie-uitkering voor uitstapp'): which side is ours depends on its text, which the store 
  - Meaning: **Voor** = to adopt the amendment or part put to the vote (“Amendement: Amendement van het lid Diederik van Dijk over extra…”) on the text “["Vaststelling van de begrotingsstaten van het Ministerie van Justitie en Veiligheid (VI)…”; **Tegen** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `65da51b6-777f-4eea-b0ea-eef3940412e7` 2024-12-12 Amendement: Amendement van het lid Flach ter vervanging van nr. 35 over middelen voor de organisatie van een n [amendment]: An amendment, an article or one point ('Amendement: Amendement van het lid Flach ter vervanging van nr. 35 over middelen voor de organisatie van een nationale g'): which side is ours depends on its text, which the store 
  - Meaning: **Voor** = to adopt amendment 35 to the text “["Vaststelling van de begrotingsstaten van het Ministerie van Sociale Zaken en…”; **Tegen** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `ad2389d7-3e64-4dcb-99b7-5328a98800ae` 2024-12-03 Motie: Motie van het lid Stoffer c.s. over de subsidie voor relationele en seksuele vorming ook beschikbaar st [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2024Z19718, 36600-VIII: CitizenGO's position on '["Vaststelling van de begrotingsstaten van het Ministerie van Onderwijs, Cultuur en Wet
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van het lid Stoffer c.s. over de subsidie voor relationele en seksuele…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `e9bd89bb-af84-4143-9b78-39291a40e3ad` 2024-11-26 Motie: Motie van het lid Emiel van Dijk over een voorstel om ngo's die als schakel binnen de mensensmokkel- en [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2024Z19116, 36600-VI: CitizenGO's position on '["Vaststelling van de begrotingsstaten van het Ministerie van Justitie en Veiligheid (VI)
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van het lid Emiel van Dijk over een voorstel om ngo's die als schakel binnen…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `b7949d9e-c6a3-4d6d-bfae-16ef8b8adac9` 2024-11-26 Motie: Motie van het lid Boswijk c.s. over in kaart brengen in welke gemeenten waar ondermijning en uitbuiting [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2024Z19127, 36600-VI: CitizenGO's position on '["Vaststelling van de begrotingsstaten van het Ministerie van Justitie en Veiligheid (VI)
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van het lid Boswijk c.s. over in kaart brengen in welke gemeenten waar…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `67d4b9e2-f320-49e0-bc83-41e769cefa28` 2024-11-26 Motie: Motie van het lid Stoffer c.s. over het vaker ontmoeten van christenen tijdens werkbezoeken aan landen  [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2024Z19064, 36600-V: CitizenGO's position on '["Vaststelling van de begrotingsstaat van het Ministerie van Buitenlandse Zaken (V) voor h
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van het lid Stoffer c.s. over het vaker ontmoeten van christenen tijdens…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `0d2215b4-c687-4fd8-8840-1225d137c144` 2024-11-26 Motie: Motie van het lid Ceder c.s. over in de kabinetsvisie op sekswerk ingaan op mogelijkheden voor het tege [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2024Z19146, 36600-VI: CitizenGO's position on '["Vaststelling van de begrotingsstaten van het Ministerie van Justitie en Veiligheid (VI)
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van het lid Ceder c.s. over in de kabinetsvisie op sekswerk ingaan op…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `d062d763-ec35-4bf7-9ea0-f1f6d970507f` 2024-10-15 Motie: Motie van de leden Krul en Ceder over initiatief nemen voor een kopgroep met gelijkgestemde landen om m [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2024Z15373, 36531: CitizenGO's position on '["Uitvoering van verordening (EU) 2022/2065 van het Europees Parlement en de Raad van 19 okt
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van de leden Krul en Ceder over initiatief nemen voor een kopgroep met…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `299ce33e-b479-4484-a532-3a35cd767935` 2024-10-15 Amendement: Amendement van het lid Six Dijkstra c.s. ter vervanging van nr. 8 over het toezicht op de naleving [amendment]: An amendment, an article or one point ('Amendement: Amendement van het lid Six Dijkstra c.s. ter vervanging van nr. 8 over het toezicht op de naleving van artik'): which side is ours depends on its text, which the store 
  - Meaning: **Voor** = to adopt amendment 8 to the text “["Uitvoering van verordening (EU) 2022/2065 van het Europees Parlement en de Raad van 19…”; **Tegen** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `14000375-2145-423f-975b-1d1a3ad29eeb` 2024-10-15 Motie: Motie van de leden Ceder en Six Dijkstra over het wettelijk borgen van privacyvriendelijke en betrouwba [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2024Z15376, 36531: CitizenGO's position on '["Uitvoering van verordening (EU) 2022/2065 van het Europees Parlement en de Raad van 19 okt
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van de leden Ceder en Six Dijkstra over het wettelijk borgen van…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `ae030005-d058-40a5-80f0-bb505324562c` 2024-09-19 Motie: Motie van het lid Stoffer c.s. over de aanpak van christenvervolging hoge prioriteit geven [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2024Z13893, 36600: CitizenGO's position on '["Nota over de toestand van ’s Rijks Financiën"]' needs a human reading. Add a `bill_directi
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van het lid Stoffer c.s. over de aanpak van christenvervolging hoge…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `c97342f6-f681-4a9d-9dc1-93c920801503` 2024-06-25 Motie: Gewijzigde motie van de leden Ceder en Stoffer over in Europees verband het standpunt uitdragen dat bij [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2024Z11138, 32735: CitizenGO's position on '["Mensenrechten in het buitenlands beleid"]' needs a human reading. Add a `bill_directions` 
  - Meaning: **Voor** = to adopt the motion “Motie: Gewijzigde motie van de leden Ceder en Stoffer over in Europees verband het…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `b2e45f85-c302-49dd-8bdb-6874d800baa6` 2024-06-25 Amendement: Amendement van het lid Tseggai over middelen voor de opvang van slachtoffers van mensenhandel met  [amendment]: An amendment, an article or one point ('Amendement: Amendement van het lid Tseggai over middelen voor de opvang van slachtoffers van mensenhandel met multiprobl'): which side is ours depends on its text, which the store 
  - Meaning: **Voor** = to adopt the amendment or part put to the vote (“Amendement: Amendement van het lid Tseggai over middelen voor de…”) on the text “["Wijziging van de begrotingsstaten van het Ministerie van Volksgezondheid, Welzijn en…”; **Tegen** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `5ac17bf1-3577-4b2a-a40a-e9881ab7694d` 2024-06-18 Motie: Gewijzigde motie van het lid Zeedijk c.s. over ideële of charitatieve instellingen en loterijen die afd [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2024Z10748, 27879: CitizenGO's position on '["Versterking van de positie van de consument"]' needs a human reading. Add a `bill_directio
  - Meaning: **Voor** = to adopt the motion “Motie: Gewijzigde motie van het lid Zeedijk c.s. over ideële of charitatieve instellingen…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `0b412bc7-ae78-4160-a0f9-28bfcdbe371c` 2024-06-18 Motie: Motie van het lid Rooderkerk over uitspreken dat er in Nederland reeds neutrale seksuele voorlichting p [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2024Z10139, 36560-VIII: CitizenGO's position on '["Jaarverslag en slotwet Ministerie van Onderwijs, Cultuur en Wetenschap 2023"]' needs 
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van het lid Rooderkerk over uitspreken dat er in Nederland reeds neutrale…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `1bc7440f-d509-4eb1-8fd6-2e498d62a88a` 2024-06-04 Motie: Motie van de leden Six Dijkstra en Ceder over zich in Europees verband maximaal inzetten voor snelle ui [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2024Z09448, 30821: CitizenGO's position on '["Nationale Veiligheid"]' needs a human reading. Add a `bill_directions` line or write yea/n
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van de leden Six Dijkstra en Ceder over zich in Europees verband maximaal…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `005b891e-fcf7-44ce-909f-232a3e0ab7ad` 2024-05-21 Motie: Motie van het lid Ceder c.s. over zich richting de huidige en nieuwe Europese Commissie hardmaken voor  [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2024Z08386, 36476: CitizenGO's position on '["Staat van de Europese Unie 2024"]' needs a human reading. Add a `bill_directions` line or 
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van het lid Ceder c.s. over zich richting de huidige en nieuwe Europese…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `e4495a2f-7299-41bd-a2e8-0e19f0d4967e` 2024-04-23 Motie: Motie van het lid Kostić c.s. over het op korte termijn beantwoorden van de vragen en het adresseren va [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2024Z06322, 33836: CitizenGO's position on '["Personen- en familierecht"]' needs a human reading. Add a `bill_directions` line or write 
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van het lid Kostić c.s. over het op korte termijn beantwoorden van de vragen…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `889ab2b8-1567-49ce-bec8-8828ca666c9a` 2024-04-16 Motie: Motie van het lid Bikker over digitale verstrekking van medicatie aan patiënten in andere EU-lidstaten  [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2024Z05982, 36317: CitizenGO's position on '["Initiatiefnota van het lid Slagt-Tichelman over Toegang tot veilige en legale abortuszorg 
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van het lid Bikker over digitale verstrekking van medicatie aan patiënten in…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `357a8875-dc25-4941-b66c-71cafd002169` 2024-04-16 Motie: Motie van de leden Diederik van Dijk en Bikker over het op afstand verstrekken van abortuspillen uitzon [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2024Z05981, 36317: CitizenGO's position on '["Initiatiefnota van het lid Slagt-Tichelman over Toegang tot veilige en legale abortuszorg 
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van de leden Diederik van Dijk en Bikker over het op afstand verstrekken van…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `a86e95a9-3323-4540-9edd-080cca7e7db6` 2024-03-19 Motie: Motie van het lid Van Nispen over uitspreken dat de vrijheid van godsdienst niet de vrijheid met zich m [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2024Z04090, 34843: CitizenGO's position on '["Seksuele intimidatie en geweld"]' needs a human reading. Add a `bill_directions` line or w
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van het lid Van Nispen over uitspreken dat de vrijheid van godsdienst niet…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `f8e48100-4d11-4bd0-8828-847c33cdfd8f` 2024-02-27 Motie: Motie van het lid Tielen over bredere zorgprotocollen voor transgenderzorg aan jongeren [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2024Z02607, 31016: CitizenGO's position on '["Ziekenhuiszorg"]' needs a human reading. Add a `bill_directions` line or write yea/nay her
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van het lid Tielen over bredere zorgprotocollen voor transgenderzorg aan…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `77d7016f-e186-4117-9533-b1c60e1b02c7` 2024-02-27 Motie: Motie van de leden Diederik van Dijk en Bikker over bij de doorontwikkeling van het kwaliteitskader nad [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2024Z02609, 31016: CitizenGO's position on '["Ziekenhuiszorg"]' needs a human reading. Add a `bill_directions` line or write yea/nay her
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van de leden Diederik van Dijk en Bikker over bij de doorontwikkeling van…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `4ffc9916-1154-41a5-8d9f-517707195339` 2024-02-27 Motie: Motie van het lid Hertzberger over een onderzoek naar de fysieke en mentale gezondheidsuitkomsten na be [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2024Z02611, 31016: CitizenGO's position on '["Ziekenhuiszorg"]' needs a human reading. Add a `bill_directions` line or write yea/nay her
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van het lid Hertzberger over een onderzoek naar de fysieke en mentale…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `0f557c68-f0ba-4a49-9faa-2827f367735f` 2024-02-27 Motie: Motie van de leden Diederik van Dijk en Bikker over nauwe betrokkenheid van zorgverzekeraars bij de her [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2024Z02608, 31016: CitizenGO's position on '["Ziekenhuiszorg"]' needs a human reading. Add a `bill_directions` line or write yea/nay her
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van de leden Diederik van Dijk en Bikker over nauwe betrokkenheid van…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `c586bf35-3f3e-4b0a-a49a-808a42d27c20` 2024-02-15 Amendement: Amendement van het lid Bikker over extra middelen voor de aanpak Samen tegen mensenhandel [amendment]: An amendment, an article or one point ('Amendement: Amendement van het lid Bikker over extra middelen voor de aanpak Samen tegen mensenhandel'): which side is ours depends on its text, which the store does not hold. Read
  - Meaning: **Voor** = to adopt the amendment or part put to the vote (“Amendement: Amendement van het lid Bikker over extra middelen voor de…”) on the text “["Vaststelling van de begrotingsstaten van het Ministerie van Justitie en Veiligheid (VI)…”; **Tegen** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `95d0876f-3ebc-4113-9d99-fd9711eb436f` 2024-02-13 Motie: Motie van de leden Ellian en Wilders over vanaf 2025 het budget van de DJI structureel met 2 miljoen eu [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2024Z02107, 36410-VI: CitizenGO's position on '["Vaststelling van de begrotingsstaten van het Ministerie van Justitie en Veiligheid (VI)
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van de leden Ellian en Wilders over vanaf 2025 het budget van de DJI…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `b33fd99b-8c02-4ab3-8c64-4ae791d90cc9` 2024-01-30 Motie: Motie van het lid Bikker c.s. over een onafhankelijk onderzoek naar de oorzaken van de absolute en rela [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2024Z01156, 36410-XVI: CitizenGO's position on '["Vaststelling van de begrotingsstaten van het Ministerie van Volksgezondheid, Welzijn e
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van het lid Bikker c.s. over een onafhankelijk onderzoek naar de oorzaken…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `a68a0faf-2eed-4b1e-bf14-340e6b9ca4f5` 2024-01-30 Motie: Motie van de leden Diederik van Dijk en Bikker over redenen voor een abortus of een abortusverzoek regi [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2024Z01175, 36410-XVI: CitizenGO's position on '["Vaststelling van de begrotingsstaten van het Ministerie van Volksgezondheid, Welzijn e
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van de leden Diederik van Dijk en Bikker over redenen voor een abortus of…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `962eac9e-a697-4ac1-a3bf-829f7b60084e` 2024-01-30 Motie: Motie van het lid Diederik van Dijk over een advies van de Gezondheidsraad over in hoeverre de huidige  [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2024Z01174, 36410-XVI: CitizenGO's position on '["Vaststelling van de begrotingsstaten van het Ministerie van Volksgezondheid, Welzijn e
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van het lid Diederik van Dijk over een advies van de Gezondheidsraad over in…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `f2308fd8-5bec-42b9-92f4-65feb3be7890` 2023-12-21 Motie: Motie van de leden Krul en Bikker over in het nieuwe programma een expliciet hoofdstuk wijden aan concr [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2023Z20871, 28638: CitizenGO's position on '["Mensenhandel"]' needs a human reading. Add a `bill_directions` line or write yea/nay here.
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van de leden Krul en Bikker over in het nieuwe programma een expliciet…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `d2d5a01f-b30b-4c3e-80fc-39d618eca7ef` 2023-12-21 Motie: Motie van het lid Mutluer c.s. over onderzoeken hoe een landelijke aansturing en coördinatie van mensen [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2023Z20873, 28638: CitizenGO's position on '["Mensenhandel"]' needs a human reading. Add a `bill_directions` line or write yea/nay here.
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van het lid Mutluer c.s. over onderzoeken hoe een landelijke aansturing en…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `abaf42ce-17a9-43b6-9fdb-6cbb9e722199` 2023-12-21 Amendement: Amendement van het lid Grinwis c.s. over middelen voor de bestrijding van mensenhandel [amendment]: An amendment, an article or one point ('Amendement: Amendement van het lid Grinwis c.s. over middelen voor de bestrijding van mensenhandel'): which side is ours depends on its text, which the store does not hold. Read it
  - Meaning: **Voor** = to adopt the amendment or part put to the vote (“Amendement: Amendement van het lid Grinwis c.s. over middelen voor de…”) on the text “["Wijziging van de begrotingsstaten van het Ministerie van Justitie en Veiligheid (VI)…”; **Tegen** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `85cc7120-1293-4f5e-bd4c-10b1e1a8e3c0` 2023-12-21 Motie: Motie van het lid Veltman over voor de invoering van het actieplan meer aandacht schenken aan het smart [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2023Z20869, 28638: CitizenGO's position on '["Mensenhandel"]' needs a human reading. Add a `bill_directions` line or write yea/nay here.
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van het lid Veltman over voor de invoering van het actieplan meer aandacht…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `6d6f4bbc-45f8-4cf5-9cea-d831eefffb1f` 2023-12-21 Motie: Motie van de leden Podt en Van Nispen over de beleidswijziging van de B8/3-regeling terugdraaien [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2023Z20867, 28638: CitizenGO's position on '["Mensenhandel"]' needs a human reading. Add a `bill_directions` line or write yea/nay here.
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van de leden Podt en Van Nispen over de beleidswijziging van de…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `569df188-d23b-41e0-9987-3f32adf89a71` 2023-12-21 Motie: Motie van het lid Mutluer c.s. over met betrokken gemeenten en de VNG overleggen op welke wijze de cont [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2023Z20874, 28638: CitizenGO's position on '["Mensenhandel"]' needs a human reading. Add a `bill_directions` line or write yea/nay here.
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van het lid Mutluer c.s. over met betrokken gemeenten en de VNG overleggen…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `4313b8b6-b02b-4c20-b4f1-011f0e9ce147` 2023-12-21 Motie: Motie van het lid Helder c.s. over in het kader van het beschermen van de lichamelijke integriteit van  [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2023Z20872, 28638: CitizenGO's position on '["Mensenhandel"]' needs a human reading. Add a `bill_directions` line or write yea/nay here.
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van het lid Helder c.s. over in het kader van het beschermen van de…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `3ff479d1-f5f1-4d4a-a697-1f430c2e81f9` 2023-12-21 Motie: Motie van de leden Veltman en Bikker over bevorderen dat in het wetsvoorstel modernisering 273f wordt b [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2023Z20870, 28638: CitizenGO's position on '["Mensenhandel"]' needs a human reading. Add a `bill_directions` line or write yea/nay here.
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van de leden Veltman en Bikker over bevorderen dat in het wetsvoorstel…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `22375a64-96fd-4c6c-8b17-5c9871e8a854` 2023-12-21 Motie: Motie van het lid Bikker c.s. over in goed overleg komen tot een fundamentele herziening van het actiep [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2023Z20866, 28638: CitizenGO's position on '["Mensenhandel"]' needs a human reading. Add a `bill_directions` line or write yea/nay here.
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van het lid Bikker c.s. over in goed overleg komen tot een fundamentele…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `fd917ec9-36aa-46a7-8b13-85deef4a9555` 2023-10-26 Motie: Motie van de leden Bisschop en Drost over onderzoek doen naar de inhoud en het functioneren van bestaan [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2023Z18403, 36410-VIII: CitizenGO's position on '["Vaststelling van de begrotingsstaten van het Ministerie van Onderwijs, Cultuur en Wet
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van de leden Bisschop en Drost over onderzoek doen naar de inhoud en het…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `ed94ac4a-bed8-4c82-a86b-4817577e55a3` 2023-10-26 Motie: Motie van het lid Grinwis c.s. over onderzoek naar de oorzaak en achtergrond van de sterke stijging van [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2023Z18420, 32279: CitizenGO's position on '["Zorg rond zwangerschap en geboorte"]' needs a human reading. Add a `bill_directions` line 
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van het lid Grinwis c.s. over onderzoek naar de oorzaak en achtergrond van…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `bbb36458-5dd8-491c-81bb-d109e4a5ac71` 2023-10-26 Motie: Motie van het lid Van Houwelingen over ook voorlichting geven over de mogelijke psychologische en emoti [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2023Z18416, 32279: CitizenGO's position on '["Zorg rond zwangerschap en geboorte"]' needs a human reading. Add a `bill_directions` line 
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van het lid Van Houwelingen over ook voorlichting geven over de mogelijke…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `74ebd136-2c94-45a4-9ca7-53eaa03f1267` 2023-10-26 Motie: Motie van het lid Paulusma over de consultatiefunctie van het Expertisecentrum Euthanasie structureel o [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2023Z18431, 36410-XVI: CitizenGO's position on '["Vaststelling van de begrotingsstaten van het Ministerie van Volksgezondheid, Welzijn e
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van het lid Paulusma over de consultatiefunctie van het Expertisecentrum…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `4f36a41a-e574-4ae9-92bf-5e3f6b3a66e6` 2023-10-26 Motie: Motie van de leden Slootweg en Bisschop over een pilot waarin gewerkt wordt conform de beoogde wettelij [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2023Z18406, 36410-VIII: CitizenGO's position on '["Vaststelling van de begrotingsstaten van het Ministerie van Onderwijs, Cultuur en Wet
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van de leden Slootweg en Bisschop over een pilot waarin gewerkt wordt…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `453d4e03-f7c8-4764-81d7-b40ba64e5b1b` 2023-10-26 Motie: Motie van het lid Grinwis c.s. over ten spoedigste voorkomen dat een zelfmoordmiddel wordt verstrekt vi [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2023Z18433, 36410-XVI: CitizenGO's position on '["Vaststelling van de begrotingsstaten van het Ministerie van Volksgezondheid, Welzijn e
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van het lid Grinwis c.s. over ten spoedigste voorkomen dat een…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `1408488b-b6ed-4794-8685-3abc1af28d39` 2023-10-26 Motie: Motie van de leden Palland en Dijk over onderzoek naar de oorzaken van de stijging van het aantal eutha [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2023Z18434, 36410-XVI: CitizenGO's position on '["Vaststelling van de begrotingsstaten van het Ministerie van Volksgezondheid, Welzijn e
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van de leden Palland en Dijk over onderzoek naar de oorzaken van de stijging…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `0b1e9e64-b17a-4324-a905-513f94555609` 2023-10-26 Motie: Motie van het lid Van Houwelingen over ook gedetailleerde informatie verschaffen over de uitvoering van [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2023Z18417, 32279: CitizenGO's position on '["Zorg rond zwangerschap en geboorte"]' needs a human reading. Add a `bill_directions` line 
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van het lid Van Houwelingen over ook gedetailleerde informatie verschaffen…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `93758b33-b92b-4cd8-a259-10640c2d98f8` 2023-10-18 Motie: Motie van het lid Van Weerdenburg over opheldering vragen aan de Eurocommissaris voor de interne markt  [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2023Z17675, 21501-33: CitizenGO's position on '["Raad voor Vervoer, Telecommunicatie en Energie"]' needs a human reading. Add a `bill_di
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van het lid Van Weerdenburg over opheldering vragen aan de Eurocommissaris…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `04450f90-dafe-43c1-91d5-6d013d3f9c05` 2023-10-17 Motie: Motie van het lid Stoffer over in EU- en VN-verband steun uitspreken voor het Israëlische recht op zelf [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2023Z17214, 21501-02: CitizenGO's position on '["Raad Algemene Zaken en Raad Buitenlandse Zaken"]' needs a human reading. Add a `bill_di
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van het lid Stoffer over in EU- en VN-verband steun uitspreken voor het…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `db1687da-a37f-4805-bcfa-f76f7a945515` 2023-10-03 Motie: Motie van de leden Mutluer en Verkuijlen over de versterking en training van eerstelijnsprofessionals e [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2023Z16025, 28638: CitizenGO's position on '["Mensenhandel"]' needs a human reading. Add a `bill_directions` line or write yea/nay here.
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van de leden Mutluer en Verkuijlen over de versterking en training van…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `d30dfd4b-b70a-4ab2-9030-cae846c2dbf5` 2023-10-03 Motie: Gewijzigde motie van de leden Bikker en Kuik over uitwerken welke varianten denkbaar zijn om het kopen  [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2023Z16483, 28638: CitizenGO's position on '["Mensenhandel"]' needs a human reading. Add a `bill_directions` line or write yea/nay here.
  - Meaning: **Voor** = to adopt the motion “Motie: Gewijzigde motie van de leden Bikker en Kuik over uitwerken welke varianten…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `7c8d6259-62ad-41e5-90fd-0373e5cd6088` 2023-10-03 Motie: Motie van de leden Bikker en Mutluer over het wettelijk verankeren van het non-punishmentbeginsel [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2023Z16029, 28638: CitizenGO's position on '["Mensenhandel"]' needs a human reading. Add a `bill_directions` line or write yea/nay here.
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van de leden Bikker en Mutluer over het wettelijk verankeren van het…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `7b7f0959-541a-467b-9887-822efe29c16d` 2023-10-03 Motie: Motie van de leden Verkuijlen en Bikker over bij opsporings- en handhavingsorganisaties aantoonbaar de  [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2023Z16030, 28638: CitizenGO's position on '["Mensenhandel"]' needs a human reading. Add a `bill_directions` line or write yea/nay here.
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van de leden Verkuijlen en Bikker over bij opsporings- en…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `5294903e-522e-4c2f-aee0-e9128bee87d1` 2023-10-03 Motie: Motie van de leden Verkuijlen en Bikker over bevorderen dat officieren van justitie bij daders van seks [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2023Z16031, 28638: CitizenGO's position on '["Mensenhandel"]' needs a human reading. Add a `bill_directions` line or write yea/nay here.
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van de leden Verkuijlen en Bikker over bevorderen dat officieren van…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `21d1a5ce-0759-4720-8e0f-cbf025c4df44` 2023-10-03 Motie: Motie van het lid Mutluer c.s. over een landelijk systeem inrichten met als doel een effectievere en un [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2023Z16022, 28638: CitizenGO's position on '["Mensenhandel"]' needs a human reading. Add a `bill_directions` line or write yea/nay here.
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van het lid Mutluer c.s. over een landelijk systeem inrichten met als doel…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `1f2600c3-a34f-4ff0-93fa-8cbacbc9e7f8` 2023-10-03 Motie: Motie van de leden Kuik en Bikker over bij de evaluatie van uitstapprogramma's inzichtelijk maken hoe d [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2023Z16027, 28638: CitizenGO's position on '["Mensenhandel"]' needs a human reading. Add a `bill_directions` line or write yea/nay here.
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van de leden Kuik en Bikker over bij de evaluatie van uitstapprogramma's…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `1c4cabfd-7cf9-46a4-ab4c-4c81359b7264` 2023-10-03 Motie: Motie van het lid Mutluer c.s. over het opnemen van Victim Navigators in het programma Samen tegen Mens [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2023Z16023, 28638: CitizenGO's position on '["Mensenhandel"]' needs a human reading. Add a `bill_directions` line or write yea/nay here.
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van het lid Mutluer c.s. over het opnemen van Victim Navigators in het…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `a8c4e267-31d7-4846-909c-393bd7702cf3` 2023-09-26 Motie: Motie van het lid Baudet over behandelingen met puberteitsremmers en hormoonblokkers verbieden voor min [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2023Z15681, 36410: CitizenGO's position on '["Nota over de toestand van ’s Rijks Financiën"]' needs a human reading. Add a `bill_directi
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van het lid Baudet over behandelingen met puberteitsremmers en…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `ba5e833e-76c1-49e8-8605-3e24e6bd7274` 2023-07-06 Motie: Motie van het lid Van Haga over inzichtelijk maken bij welke trusted flaggers van social media, onlinep [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2023Z13353, 30821: CitizenGO's position on '["Nationale Veiligheid"]' needs a human reading. Add a `bill_directions` line or write yea/n
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van het lid Van Haga over inzichtelijk maken bij welke trusted flaggers van…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `23e07464-2467-4c74-b32e-0d942b8c3e65` 2023-07-06 Motie: Gewijzigde motie van het lid Baudet over een nieuw AIVD-rapport om duidelijk te maken welke ideeën en u [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2023Z13297, 29924: CitizenGO's position on '["Toezichtsverslagen AIVD en MIVD"]' needs a human reading. Add a `bill_directions` line or 
  - Meaning: **Voor** = to adopt the motion “Motie: Gewijzigde motie van het lid Baudet over een nieuw AIVD-rapport om duidelijk te…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `6dfe6a50-43ff-48b1-b1e1-107dd6335243` 2023-07-04 Motie: Motie van de leden Kuik en Bikker over erkennen dat klanten een van de kernoorzaken vormen van mensenha [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2023Z12268, 36222: CitizenGO's position on '["Wijziging van het Wetboek van Strafrecht en andere wetten in verband met de modernisering 
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van de leden Kuik en Bikker over erkennen dat klanten een van de…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `3185d805-432e-40f4-8cb0-339c4ea5a4e5` 2023-07-04 Motie: Motie van de leden Bikker en Kuik over bij alle partijen in de keten helder laten zijn dat dat de Wet s [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2023Z12265, 36222: CitizenGO's position on '["Wijziging van het Wetboek van Strafrecht en andere wetten in verband met de modernisering 
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van de leden Bikker en Kuik over bij alle partijen in de keten helder laten…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `8496b973-9ab6-4600-a3b6-12161822c787` 2023-06-27 Motie: Motie van het lid Mutluer over onderzoek naar een doorlopende lijn van aanpak en leren aangaande relati [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2023Z11738, 34843: CitizenGO's position on '["Seksuele intimidatie en geweld"]' needs a human reading. Add a `bill_directions` line or w
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van het lid Mutluer over onderzoek naar een doorlopende lijn van aanpak en…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `b6c39c2d-6b01-437b-974f-5c4097e830dc` 2023-06-06 Motie: Motie van het lid Van Meijeren over alle vormen van censuur van uitingen in de media die niet in strijd [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2023Z09881, 31777: CitizenGO's position on '["Persbeleid"]' needs a human reading. Add a `bill_directions` line or write yea/nay here.
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van het lid Van Meijeren over alle vormen van censuur van uitingen in de…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `a343c268-01ff-4354-aa9e-583716742428` 2023-06-06 Motie: Gewijzigde motie van het lid Sjoerdsma c.s. over socialemediabedrijven verplichten tot het hebben van e [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2023Z10027, 31777: CitizenGO's position on '["Persbeleid"]' needs a human reading. Add a `bill_directions` line or write yea/nay here.
  - Meaning: **Voor** = to adopt the motion “Motie: Gewijzigde motie van het lid Sjoerdsma c.s. over socialemediabedrijven verplichten…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `3abf7ee5-ae40-42b2-a356-4fb8a196a1be` 2023-06-06 Motie: Motie van de leden Mohandis en Van Strien over het aansporen van grote socialmediaplatforms om zich aan [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2023Z09875, 31777: CitizenGO's position on '["Persbeleid"]' needs a human reading. Add a `bill_directions` line or write yea/nay here.
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van de leden Mohandis en Van Strien over het aansporen van grote…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `348bb5e6-0cb9-47f8-9e28-b4c2a52479f0` 2023-06-06 Motie: Gewijzigde motie van het lid Sjoerdsma over zorg dragen dat de digitale dienstencoördinator operationee [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2023Z10078, 31777: CitizenGO's position on '["Persbeleid"]' needs a human reading. Add a `bill_directions` line or write yea/nay here.
  - Meaning: **Voor** = to adopt the motion “Motie: Gewijzigde motie van het lid Sjoerdsma over zorg dragen dat de digitale…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `d7c68d6b-7e8e-4e8d-8397-a86a15342acc` 2023-05-30 Motie: Motie van het lid Van Houwelingen over uitspreken dat elke abortus een tragedie is [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2023Z09194, 36326: CitizenGO's position on '["Burgerinitiatief “Abortus is geen misdaad”"]' needs a human reading. Add a `bill_direction
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van het lid Van Houwelingen over uitspreken dat elke abortus een tragedie is”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `1580a459-ac72-421a-80e9-328774f6ab38` 2023-05-30 Motie: Motie van het lid Ellemeet c.s. over uitspreken dat abortus geen misdaad is [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2023Z09191, 36326: CitizenGO's position on '["Burgerinitiatief “Abortus is geen misdaad”"]' needs a human reading. Add a `bill_direction
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van het lid Ellemeet c.s. over uitspreken dat abortus geen misdaad is”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `0a677769-9e35-4051-aa81-8d97f4826e4b` 2023-05-30 Motie: Gewijzigde motie van het lid Dijk over in kaart brengen wat de mogelijke gevolgen zijn als artikel 296  [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2023Z09498, 36326: CitizenGO's position on '["Burgerinitiatief “Abortus is geen misdaad”"]' needs a human reading. Add a `bill_direction
  - Meaning: **Voor** = to adopt the motion “Motie: Gewijzigde motie van het lid Dijk over in kaart brengen wat de mogelijke gevolgen…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `f0600c85-c773-43a1-9049-c0be693cdc19` 2023-05-09 Amendement: Amendement van de leden Bikker en Van der Staaij over een maximumaantal geslaagde verwekkingen per [amendment]: An amendment, an article or one point ('Amendement: Amendement van de leden Bikker en Van der Staaij over een maximumaantal geslaagde verwekkingen per donor'): which side is ours depends on its text, which the store does
  - Meaning: **Voor** = to adopt the amendment or part put to the vote (“Amendement: Amendement van de leden Bikker en Van der Staaij over een…”) on the text “["Wijziging van de Wet donorgegevens kunstmatige bevruchting in verband met de tweede…”; **Tegen** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `d7974df0-1cf7-4aae-99a2-4c37fcf71dcb` 2023-05-09 Motie: Motie van het lid Bikker over verkennen wat andere landen met een verbod op anonieme donatie doen om ac [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2023Z06570, 35870: CitizenGO's position on '["Wijziging van de Wet donorgegevens kunstmatige bevruchting in verband met de tweede evalua
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van het lid Bikker over verkennen wat andere landen met een verbod op…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `d020a693-f6c3-47ba-8539-668899f26a80` 2023-05-09 Motie: Motie van het lid Paulusma over in kaart brengen welke redenen ten grondslag liggen aan de tekorten aan [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2023Z06568, 35870: CitizenGO's position on '["Wijziging van de Wet donorgegevens kunstmatige bevruchting in verband met de tweede evalua
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van het lid Paulusma over in kaart brengen welke redenen ten grondslag…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `c5674531-af94-452a-827e-1976ce748309` 2023-05-09 Motie: Motie van de leden Ellemeet en Bikker over in Europees verband richtlijnen afspreken over toezicht op h [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2023Z06572, 35870: CitizenGO's position on '["Wijziging van de Wet donorgegevens kunstmatige bevruchting in verband met de tweede evalua
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van de leden Ellemeet en Bikker over in Europees verband richtlijnen…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `bd53128e-9569-4466-8750-c79681e08253` 2023-05-09 Amendement: Gewijzigd amendement van het lid Paulusma c.s. ter vervanging van nr. 13 over het vervallen van de [amendment]: An amendment, an article or one point ('Amendement: Gewijzigd amendement van het lid Paulusma c.s. ter vervanging van nr. 13 over het vervallen van de leeftijds'): which side is ours depends on its text, which the store 
  - Meaning: **Voor** = to adopt amendment 13 to the text “["Wijziging van de Wet donorgegevens kunstmatige bevruchting in verband met de tweede…”; **Tegen** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `a37dd8a5-f520-4edc-880e-ff9d7164735a` 2023-05-09 Amendement: Amendement van de leden Bushoff en Ellemeet over zeker stellen dat donorkinderen geïnformeerd word [amendment]: An amendment, an article or one point ('Amendement: Amendement van de leden Bushoff en Ellemeet over zeker stellen dat donorkinderen geïnformeerd worden over ee'): which side is ours depends on its text, which the store 
  - Meaning: **Voor** = to adopt the amendment or part put to the vote (“Amendement: Amendement van de leden Bushoff en Ellemeet over zeker…”) on the text “["Wijziging van de Wet donorgegevens kunstmatige bevruchting in verband met de tweede…”; **Tegen** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `6b22e074-50af-43b9-9689-ed3f7d3dc1bb` 2023-05-09 Amendement: Amendement van de leden Bushoff en Ellemeet over het informeren van het donorkind over erfelijke a [amendment]: An amendment, an article or one point ('Amendement: Amendement van de leden Bushoff en Ellemeet over het informeren van het donorkind over erfelijke aandoeninge'): which side is ours depends on its text, which the store 
  - Meaning: **Voor** = to adopt the amendment or part put to the vote (“Amendement: Amendement van de leden Bushoff en Ellemeet over het…”) on the text “["Wijziging van de Wet donorgegevens kunstmatige bevruchting in verband met de tweede…”; **Tegen** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `617579a6-430e-4464-8fb5-f9cf1c0f1a08` 2023-05-09 Amendement: Amendement van de leden Bikker en Van der Staaij over een vijfjaarlijkse evaluatie van de Wet dono [amendment]: An amendment, an article or one point ('Amendement: Amendement van de leden Bikker en Van der Staaij over een vijfjaarlijkse evaluatie van de Wet donorgegevens '): which side is ours depends on its text, which the store 
  - Meaning: **Voor** = to adopt the amendment or part put to the vote (“Amendement: Amendement van de leden Bikker en Van der Staaij over een…”) on the text “["Wijziging van de Wet donorgegevens kunstmatige bevruchting in verband met de tweede…”; **Tegen** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `4cd8f611-73b3-4858-b226-79feef78eb82` 2023-05-09 Motie: Motie van het lid Ellemeet c.s. over onderzoeken hoe het maximumaantal gezinnen ook van toepassing kan  [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2023Z06571, 35870: CitizenGO's position on '["Wijziging van de Wet donorgegevens kunstmatige bevruchting in verband met de tweede evalua
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van het lid Ellemeet c.s. over onderzoeken hoe het maximumaantal gezinnen…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `30acaf3e-6567-43c7-a587-b33729dbcd07` 2023-05-09 Wetgeving: Wijziging van de Wet donorgegevens kunstmatige bevruchting in verband met de tweede evaluatie van d [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2021Z11707, 35870: CitizenGO's position on '["Wijziging van de Wet donorgegevens kunstmatige bevruchting in verband met de tweede evalua
  - Meaning: **Voor** = to pass the text “["Wijziging van de Wet donorgegevens kunstmatige bevruchting in verband met de tweede…” as a whole; **Tegen** = against passing it. _(by rule, from the vote's wording and the bill)_
- `21371f30-6781-4e13-9839-7decc60222f3` 2023-05-09 Motie: Motie van het lid Paulusma over wensouders die in de privésfeer op zoek gaan naar een geslachtsceldonor [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2023Z06567, 35870: CitizenGO's position on '["Wijziging van de Wet donorgegevens kunstmatige bevruchting in verband met de tweede evalua
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van het lid Paulusma over wensouders die in de privésfeer op zoek gaan naar…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `cdc8b104-0cfb-4669-9b63-e477a3755b6e` 2023-04-18 Motie: Nader gewijzigde motie van de leden Sjoerdsma en Van Wijngaarden over de vergaande abortussenwetten en  [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2023Z06999, 21501-02: CitizenGO's position on '["Raad Algemene Zaken en Raad Buitenlandse Zaken"]' needs a human reading. Add a `bill_di
  - Meaning: **Voor** = to adopt the motion “Motie: Nader gewijzigde motie van de leden Sjoerdsma en Van Wijngaarden over de vergaande…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `f3a21680-90f9-4e6d-af54-fc0bd6ad6ac6` 2023-02-21 Motie: Gewijzigde motie van het lid Omtzigt c.s. over in het Reglement van Orde een amenderende motie op Europ [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2023Z03005, 36305: CitizenGO's position on '["Interpellatie-Leijten over het negeren van een Kamermeerderheid inzake de Nederlandse posi
  - Meaning: **Voor** = to adopt the motion “Motie: Gewijzigde motie van het lid Omtzigt c.s. over in het Reglement van Orde een…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `f3a1f7fd-f82f-4c6b-a319-9ac23c76c8e6` 2023-02-21 Motie: Motie van het lid Leijten over het experimenteren met de Nederlandse e-wallet pauzeren [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2023Z02746, 36305: CitizenGO's position on '["Interpellatie-Leijten over het negeren van een Kamermeerderheid inzake de Nederlandse posi
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van het lid Leijten over het experimenteren met de Nederlandse e-wallet…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `cc857e23-a976-456c-a47a-f4718802ed48` 2023-02-21 Motie: Motie van het lid Leijten over de Kamer periodiek informeren over de onderhandelingen over de Europese  [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2023Z02745, 36305: CitizenGO's position on '["Interpellatie-Leijten over het negeren van een Kamermeerderheid inzake de Nederlandse posi
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van het lid Leijten over de Kamer periodiek informeren over de…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `c18ce3d1-1581-45e2-acc9-1a340144ce5c` 2023-02-21 Motie: Motie van de leden Ephraim en Eppink over het afkeuren van de handelwijze van de staatssecretaris [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2023Z02753, 36305: CitizenGO's position on '["Interpellatie-Leijten over het negeren van een Kamermeerderheid inzake de Nederlandse posi
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van de leden Ephraim en Eppink over het afkeuren van de handelwijze van de…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `8d743e1c-2fb3-4758-affe-b42e523d866e` 2023-02-21 Motie: Gewijzigde motie van het lid Drost over de Europese voorstellen inzake digitalisering scherper en kriti [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2023Z02944, 36305: CitizenGO's position on '["Interpellatie-Leijten over het negeren van een Kamermeerderheid inzake de Nederlandse posi
  - Meaning: **Voor** = to adopt the motion “Motie: Gewijzigde motie van het lid Drost over de Europese voorstellen inzake…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `e140d560-5244-42e0-a18b-f0eee8352350` 2022-12-22 Amendement: Amendement van het lid Leijten over het onder andere regelen dat er een beroepsmogelijkheid komt b [amendment]: An amendment, an article or one point ('Amendement: Amendement van het lid Leijten over het onder andere regelen dat er een beroepsmogelijkheid komt bij de Auto'): which side is ours depends on its text, which the store 
  - Meaning: **Voor** = to adopt the amendment or part put to the vote (“Amendement: Amendement van het lid Leijten over het onder andere…”) on the text “["Regels ter uitvoering van Verordening (EU) 2021/784 van het Europees Parlement en de…”; **Tegen** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `c255a676-a5a5-473f-8321-8d2179b50471` 2022-12-22 Motie: Motie van de leden Grinwis en Van Weyenberg over een meldpunt voor binnenlandse PEP's over onjuiste toe [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2022Z17917, 32545: CitizenGO's position on '["Wet- en regelgeving financiële markten"]' needs a human reading. Add a `bill_directions` l
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van de leden Grinwis en Van Weyenberg over een meldpunt voor binnenlandse…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `5fa9c748-10e1-4158-b7b4-9de144c9b3c8` 2022-12-22 Amendement: Amendement van het lid Leijten over een evaluatie drie jaar na inwerkingtreding [amendment]: An amendment, an article or one point ('Amendement: Amendement van het lid Leijten over een evaluatie drie jaar na inwerkingtreding'): which side is ours depends on its text, which the store does not hold. Read it, then 
  - Meaning: **Voor** = to adopt the amendment or part put to the vote (“Amendement: Amendement van het lid Leijten over een evaluatie drie…”) on the text “["Regels ter uitvoering van Verordening (EU) 2021/784 van het Europees Parlement en de…”; **Tegen** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `b8c74e0a-ac20-4ade-809b-6af5a0fb2041` 2022-12-20 Motie: Motie van het lid Van Houwelingen over te allen tijde met alle mogelijke middelen voorkomen dat de Euro [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2022Z25097, 27863: CitizenGO's position on '["Betalingsverkeer"]' needs a human reading. Add a `bill_directions` line or write yea/nay h
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van het lid Van Houwelingen over te allen tijde met alle mogelijke middelen…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `e09522b9-389f-4e09-a8a7-a844b92d9ae9` 2022-12-08 Motie: Motie van het lid Beertema over uitspreken dat seksuele opvoeding nadrukkelijk een taak is van ouders e [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2022Z24088, 36200-VIII: CitizenGO's position on '["Vaststelling van de begrotingsstaten van het Ministerie van Onderwijs, Cultuur en Wet
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van het lid Beertema over uitspreken dat seksuele opvoeding nadrukkelijk een…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `2da446d6-a5d6-4937-9f52-e35fdfff3ae1` 2022-12-08 Motie: Motie van het lid Bisschop over het thema prostitutie opnemen in de Emancipatienota en de voortgangsrap [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2022Z24084, 36200-VIII: CitizenGO's position on '["Vaststelling van de begrotingsstaten van het Ministerie van Onderwijs, Cultuur en Wet
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van het lid Bisschop over het thema prostitutie opnemen in de…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `08509423-c6a9-4050-b878-fb0695a4faa5` 2022-12-08 Amendement: Amendement van het lid Bikker c.s. ter vervanging van nr. 47 over extra middelen voor het Team Bes [amendment]: An amendment, an article or one point ('Amendement: Amendement van het lid Bikker c.s. ter vervanging van nr. 47 over extra middelen voor het Team Bestrijding K'): which side is ours depends on its text, which the store 
  - Meaning: **Voor** = to adopt amendment 47 to the text “["Vaststelling van de begrotingsstaten van het Ministerie van Justitie en Veiligheid (VI)…”; **Tegen** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `4bc29ad1-4ea4-46aa-b363-c65b2acca4d8` 2022-12-06 Motie: Motie van het lid Stoffer c.s. over het alsnog starten van een breed en integraal onderzoek naar de sit [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2022Z23836, 36200-XV: CitizenGO's position on '["Vaststelling van de begrotingsstaten van het Ministerie van Sociale Zaken en Werkgelege
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van het lid Stoffer c.s. over het alsnog starten van een breed en integraal…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `f3ab6631-fa34-43e4-af6b-b92915c3de7b` 2022-12-01 Motie: Motie van het lid Ceder over inzetten op heropening van de onderhandelingen over het raamwerk voor een  [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2022Z23593, 21501-33: CitizenGO's position on '["Raad voor Vervoer, Telecommunicatie en Energie"]' needs a human reading. Add a `bill_di
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van het lid Ceder over inzetten op heropening van de onderhandelingen over…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `4f685b91-431c-47ed-969f-1fe5f425c7c1` 2022-12-01 Motie: Motie van het lid Leijten over niet instemmen met de Raadsconclusie over de Europese digitale identitei [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2022Z23596, 21501-33: CitizenGO's position on '["Raad voor Vervoer, Telecommunicatie en Energie"]' needs a human reading. Add a `bill_di
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van het lid Leijten over niet instemmen met de Raadsconclusie over de…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `1235e443-9ea4-4667-983d-7acf17dfcd35` 2022-11-22 Motie: Motie van het lid Sylvana Simons over sekswerk beschouwen en beschermen als volwaardige branche en de a [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2022Z22397, 36200-VI: CitizenGO's position on '["Vaststelling van de begrotingsstaten van het Ministerie van Justitie en Veiligheid (VI)
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van het lid Sylvana Simons over sekswerk beschouwen en beschermen als…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `0f77aede-99ee-4de3-87d7-83a855f77c5d` 2022-11-22 Motie: Motie van de leden Van der Staaij en Bikker over een duurzame oplossing voor het uitvoeren van forensis [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2022Z22381, 36200-VI: CitizenGO's position on '["Vaststelling van de begrotingsstaten van het Ministerie van Justitie en Veiligheid (VI)
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van de leden Van der Staaij en Bikker over een duurzame oplossing voor het…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `17771597-1203-4abc-a2eb-9cfb3ee7d6cc` 2022-11-08 Motie: Motie van het lid Hammelburg c.s. over het standaard ondersteunen van seksuele-gezondheidszorg en abort [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2022Z20882, 36200-XVII: CitizenGO's position on '["Vaststelling van de begrotingsstaat van Buitenlandse Handel en Ontwikkelingssamenwerk
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van het lid Hammelburg c.s. over het standaard ondersteunen van…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `e16d42f7-5b69-4145-967e-417b3307f6f3` 2022-07-05 Motie: Motie van het lid Jansen over onderzoek naar draagvlak voor een Europese digitale identiteit [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2022Z13712, 26643: CitizenGO's position on '["Informatie- en communicatietechnologie (ICT)"]' needs a human reading. Add a `bill_directi
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van het lid Jansen over onderzoek naar draagvlak voor een Europese digitale…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `b73df83e-af0f-4a69-b53c-a3528c7acca3` 2022-07-05 Motie: Motie van het lid Beertema over een meldpunt ten behoeve van academici die zich belemmerd voelen in hun [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2022Z13253, 36100-VIII: CitizenGO's position on '["Jaarverslag en slotwet Ministerie van Onderwijs, Cultuur en Wetenschap 2021"]' needs 
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van het lid Beertema over een meldpunt ten behoeve van academici die zich…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `39c08350-f9dc-4dda-a336-f98840125db5` 2022-07-05 Motie: Gewijzigde motie van de leden De Hoop en Westerveld over afwegen of gelet op de academische vrijheid ee [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2022Z13733, 35920: CitizenGO's position on '["Wijziging van een aantal onderwijswetten in verband met onder andere de uitbreiding van he
  - Meaning: **Voor** = to adopt the motion “Motie: Gewijzigde motie van de leden De Hoop en Westerveld over afwegen of gelet op de…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `2d1fbe38-ed9f-40f1-9bc9-3f07bef50f45` 2022-07-05 Motie: Motie van het lid Jansen over alles in het werk stellen om de invoering van een Europese digitale ident [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2022Z13713, 26643: CitizenGO's position on '["Informatie- en communicatietechnologie (ICT)"]' needs a human reading. Add a `bill_directi
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van het lid Jansen over alles in het werk stellen om de invoering van een…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `00a27c1a-4038-4a43-8a1b-048a5d9ab9ca` 2022-06-21 Motie: Gewijzigde motie van de leden Van Ginneken en Ellian over een werkgroep die de doorwerking van meeroude [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2022Z12497, 33836: CitizenGO's position on '["Personen- en familierecht"]' needs a human reading. Add a `bill_directions` line or write 
  - Meaning: **Voor** = to adopt the motion “Motie: Gewijzigde motie van de leden Van Ginneken en Ellian over een werkgroep die de…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `80a9a988-c37f-4cf5-835d-761e191ddb87` 2022-06-02 Motie: Motie van de leden Ceder en Dekker-Abdulaziz over de inzet voor het voorstel voor een raamwerk voor een [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2022Z11047, 21501-33: CitizenGO's position on '["Raad voor Vervoer, Telecommunicatie en Energie"]' needs a human reading. Add a `bill_di
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van de leden Ceder en Dekker-Abdulaziz over de inzet voor het voorstel voor…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `2aa06cb1-80d6-4031-ab0e-4e91ddb1af56` 2022-04-19 Motie: Motie van de leden Kuik en Bikker over de aangiftebereidheid onder minderjarigen vergroten [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2022Z07608, 31015: CitizenGO's position on '["Kindermishandeling"]' needs a human reading. Add a `bill_directions` line or write yea/nay
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van de leden Kuik en Bikker over de aangiftebereidheid onder minderjarigen…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `e7011dac-4c06-42c7-9ddd-f346f0d3b64b` 2022-03-15 Motie: Motie van de leden Palland en Bikker over bezien hoe het aantal herhaalabortussen kan worden verminderd [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2022Z04532, 34891: CitizenGO's position on '["Voorstel van wet van de leden Ellemeet, Ploumen, Paternotte en Van Wijngaarden tot wijzigi
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van de leden Palland en Bikker over bezien hoe het aantal herhaalabortussen…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `d01f4dec-ebb8-4d9f-9aea-2ac164a6f554` 2022-03-15 Motie: Motie van het lid Simons over een onderzoek naar de mogelijke bijdrage aan het parlementaire debat van  [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2022Z04456, 35992: CitizenGO's position on '["Versterking functies Tweede Kamer"]' needs a human reading. Add a `bill_directions` line o
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van het lid Simons over een onderzoek naar de mogelijke bijdrage aan het…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `c4dbc709-af43-4463-b710-4a7d5776e81c` 2022-03-15 Motie: Motie van het lid Westerveld c.s. over de begrotingssystematiek voor de subsidieregeling abortuskliniek [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2022Z04522, 34891: CitizenGO's position on '["Voorstel van wet van de leden Ellemeet, Ploumen, Paternotte en Van Wijngaarden tot wijzigi
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van het lid Westerveld c.s. over de begrotingssystematiek voor de…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `8fe3853b-04b1-4553-b55f-4395849cb182` 2022-03-15 Initiatiefwetgeving: Voorstel van wet van de leden Ellemeet, Ploumen, Paternotte en Van Wijngaarden tot wijzig [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2018Z03305, 34891: CitizenGO's position on '["Voorstel van wet van de leden Ellemeet, Ploumen, Paternotte en Van Wijngaarden tot wijzigi
  - Meaning: **Voor** = to pass the text “["Voorstel van wet van de leden Ellemeet, Ploumen, Paternotte en Van Wijngaarden tot…” as a whole; **Tegen** = against passing it. _(by rule, from the vote's wording and the bill)_
- `6199d204-2478-4a11-836d-45deb41fd9df` 2022-03-15 Amendement: Nader gewijzigd amendement van het lid Palland ter vervanging van nr. 15 over een zevenjaarlijkse  [amendment]: An amendment, an article or one point ('Amendement: Nader gewijzigd amendement van het lid Palland ter vervanging van nr. 15 over een zevenjaarlijkse evaluatie '): which side is ours depends on its text, which the store 
  - Meaning: **Voor** = to adopt amendment 15 to the text “["Voorstel van wet van de leden Ellemeet, Ploumen, Paternotte en Van Wijngaarden tot…”; **Tegen** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `57b64388-a52a-4f43-af84-29bf6665e45c` 2022-03-15 Motie: Motie van de leden Stoffer en Ceder over zich maximaal inspannen voor veilige humanitaire corridors naa [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2022Z04592, 36045: CitizenGO's position on '["Situatie in Oekraïne"]' needs a human reading. Add a `bill_directions` line or write yea/n
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van de leden Stoffer en Ceder over zich maximaal inspannen voor veilige…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `490ae9f2-9887-4ec1-ad80-22af11bc5b57` 2022-03-15 Motie: Gewijzigde motie van het lid Hijink over de (financiële) effecten van het initiatiefwetsvoorstel op de  [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2022Z04831, 34891: CitizenGO's position on '["Voorstel van wet van de leden Ellemeet, Ploumen, Paternotte en Van Wijngaarden tot wijzigi
  - Meaning: **Voor** = to adopt the motion “Motie: Gewijzigde motie van het lid Hijink over de (financiële) effecten van het…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `42141cdb-0c00-4f2c-93a8-7bda2fd5160d` 2022-03-15 Amendement: Gewijzigd amendement van het lid Palland ter vervanging van nr. 16 over de medicamenteuze afbrekin [amendment]: An amendment, an article or one point ('Amendement: Gewijzigd amendement van het lid Palland ter vervanging van nr. 16 over de medicamenteuze afbreking van de z'): which side is ours depends on its text, which the store 
  - Meaning: **Voor** = to adopt amendment 16 to the text “["Voorstel van wet van de leden Ellemeet, Ploumen, Paternotte en Van Wijngaarden tot…”; **Tegen** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `29d1b64b-bcbf-4bb3-a43e-6a7772c8249d` 2022-03-15 Motie: Gewijzigde motie van de leden Stoffer en Bikker over overleg met de IGJ over toezicht op en handhaving  [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2022Z04840, 34891: CitizenGO's position on '["Voorstel van wet van de leden Ellemeet, Ploumen, Paternotte en Van Wijngaarden tot wijzigi
  - Meaning: **Voor** = to adopt the motion “Motie: Gewijzigde motie van de leden Stoffer en Bikker over overleg met de IGJ over…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `ff2cae4f-93fc-4282-b7d6-57c6c28da409` 2022-02-10 Motie: Motie van het lid Hijink over abortuszorg in het ziekenhuis vrijstellen van het eigen risico [final]: A motion tabled in the dossier of 35737 (against): its own text decides which side is ours, not the bill's direction. Read it, then write yea/nay.
  - Meaning: **Voor** = to adopt the motion 35737 (Initiative bill abolishing the compulsory minimum reflection period (beraadtermijn) for abortion); **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `f911d9b3-9a20-4d8b-9649-8a6d10391dfb` 2022-02-10 Motie: Motie van het lid Bikker c.s. over uitgewerkt beleid om het aantal abortussen en ongewenste zwangerscha [final]: A motion tabled in the dossier of 35737 (against): its own text decides which side is ours, not the bill's direction. Read it, then write yea/nay.
  - Meaning: **Voor** = to adopt the motion 35737 (Initiative bill abolishing the compulsory minimum reflection period (beraadtermijn) for abortion); **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `e0625cb1-e8d6-41b8-b977-47d4564c9e31` 2022-02-10 Motie: Motie van het lid Stoffer c.s. over abortusklinieken verplichten de reden voor een abortus(verzoek) te  [final]: A motion tabled in the dossier of 35737 (against): its own text decides which side is ours, not the bill's direction. Read it, then write yea/nay.
  - Meaning: **Voor** = to adopt the motion 35737 (Initiative bill abolishing the compulsory minimum reflection period (beraadtermijn) for abortion); **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `b7c004a5-dfc9-4d3f-9bf7-92bcd0f7da52` 2022-02-10 Motie: Gewijzigde motie van het lid Ploumen c.s. over anticonceptie gratis ter beschikking stellen aan vrouwen [final]: A motion tabled in the dossier of 35737 (against): its own text decides which side is ours, not the bill's direction. Read it, then write yea/nay.
  - Meaning: **Voor** = to adopt the motion 35737 (Initiative bill abolishing the compulsory minimum reflection period (beraadtermijn) for abortion); **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `9cc61909-1fec-4234-aad9-2f9802efbef6` 2022-02-10 Motie: Motie van het lid Stoffer c.s. over een verdiepend onderzoek naar de redenen voor en ervaringen met abo [final]: A motion tabled in the dossier of 35737 (against): its own text decides which side is ours, not the bill's direction. Read it, then write yea/nay.
  - Meaning: **Voor** = to adopt the motion 35737 (Initiative bill abolishing the compulsory minimum reflection period (beraadtermijn) for abortion); **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `8ca3d24d-b832-4265-bb6a-3156307f36db` 2022-02-10 Motie: Motie van de leden Westerveld en Ploumen over een uitwerking van het begrip "kwetsbaar" [final]: A motion tabled in the dossier of 35737 (against): its own text decides which side is ours, not the bill's direction. Read it, then write yea/nay.
  - Meaning: **Voor** = to adopt the motion 35737 (Initiative bill abolishing the compulsory minimum reflection period (beraadtermijn) for abortion); **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `7cf1de64-0848-42a3-bfe0-5d42d5e1cc46` 2022-02-10 Motie: Motie van de leden Pouw-Verweij en Van der Plas over de vraag of aanpassingen van de richtlijnen nodig  [final]: A motion tabled in the dossier of 35737 (against): its own text decides which side is ours, not the bill's direction. Read it, then write yea/nay.
  - Meaning: **Voor** = to adopt the motion 35737 (Initiative bill abolishing the compulsory minimum reflection period (beraadtermijn) for abortion); **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `391696ff-04c6-4fe4-8b1b-75055b088874` 2022-02-10 Amendement: Gewijzigd amendement van het lid Van Houwelingen ter vervanging van nr. 11 over het door de ouders [amendment]: A motion tabled in the dossier of 35737 (against): its own text decides which side is ours, not the bill's direction. Read it, then write yea/nay.
  - Meaning: **Voor** = to adopt amendment 11 to 35737 (Initiative bill abolishing the compulsory minimum reflection period (beraadtermijn) for abortion); **Tegen** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `20481f04-006a-4c4d-8ec8-9b88b7916fd5` 2022-02-10 Amendement: Gewijzigd amendement van het lid Palland c.s. ter vervanging van nr. 15 over een bedenktermijn van [amendment]: A motion tabled in the dossier of 35737 (against): its own text decides which side is ours, not the bill's direction. Read it, then write yea/nay.
  - Meaning: **Voor** = to adopt amendment 15 to 35737 (Initiative bill abolishing the compulsory minimum reflection period (beraadtermijn) for abortion); **Tegen** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `10130e78-78bc-453d-b889-7d3820f41bbb` 2022-02-10 Motie: Motie van het lid Van Houwelingen over abortus enkel toestaan tot en met 18 weken [final]: A motion tabled in the dossier of 35737 (against): its own text decides which side is ours, not the bill's direction. Read it, then write yea/nay.
  - Meaning: **Voor** = to adopt the motion 35737 (Initiative bill abolishing the compulsory minimum reflection period (beraadtermijn) for abortion); **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `1460509e-d48f-4dfd-9a09-1521bf69e150` 2021-12-16 Motie: Motie van de leden Ellemeet en Kathmann over onderzoeken of de taken van de Nationaal rapporteur mensen [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2021Z23854, 28684: CitizenGO's position on '["Naar een veiliger samenleving"]' needs a human reading. Add a `bill_directions` line or wr
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van de leden Ellemeet en Kathmann over onderzoeken of de taken van de…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `d036e117-6b2c-4794-b4ff-f12f823feb4f` 2021-12-07 Amendement: Amendement van de leden Simons en Gündoğan over middelen voor genderzorg [amendment]: An amendment, an article or one point ('Amendement: Amendement van de leden Simons en Gündoğan over middelen voor genderzorg'): which side is ours depends on its text, which the store does not hold. Read it, then write y
  - Meaning: **Voor** = to adopt the amendment or part put to the vote (“Amendement: Amendement van de leden Simons en Gündoğan over middelen…”) on the text “["Vaststelling van de begrotingsstaten van het Ministerie van Volksgezondheid, Welzijn en…”; **Tegen** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `afc5e3e3-271e-4fea-82ca-55142c97e8b9` 2021-12-07 Amendement: Amendement van het lid Ceder c.s. over middelen voor het beschermen en ondersteunen van slachtoffe [amendment]: An amendment, an article or one point ('Amendement: Amendement van het lid Ceder c.s. over middelen voor het beschermen en ondersteunen van slachtoffers van rel'): which side is ours depends on its text, which the store 
  - Meaning: **Voor** = to adopt the amendment or part put to the vote (“Amendement: Amendement van het lid Ceder c.s. over middelen voor het…”) on the text “["Vaststelling van de begrotingsstaat van het Ministerie van Buitenlandse Zaken (V) voor…”; **Tegen** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `a9d1adca-5fb9-4aaf-ac29-c2ad06b08c80` 2021-12-07 Amendement: Gewijzigd amendement van het lid Ellemeet ter vervanging van nr. 18 over middelen voor scholing, o [amendment]: An amendment, an article or one point ('Amendement: Gewijzigd amendement van het lid Ellemeet ter vervanging van nr. 18 over middelen voor scholing, onderzoek e'): which side is ours depends on its text, which the store 
  - Meaning: **Voor** = to adopt amendment 18 to the text “["Vaststelling van de begrotingsstaten van het Ministerie van Volksgezondheid, Welzijn en…”; **Tegen** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `9e578e47-b75d-47f7-b969-9bfca38015ec` 2021-12-07 Motie: Motie van het lid Beertema over universiteitsbestuurders verzoeken om de vrijheid van meningsuiting en  [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2021Z22693, 35925-VIII: CitizenGO's position on '["Vaststelling van de begrotingsstaten van het Ministerie van Onderwijs, Cultuur en Wet
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van het lid Beertema over universiteitsbestuurders verzoeken om de vrijheid…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `542ed5ba-85b9-4e5b-9a87-075da6b5614a` 2021-12-07 Motie: Motie van de leden Palland en Ceder over onderzoeken ten behoeve van een nieuwe nota Gezinsbeleid [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2021Z22348, 35925-XV: CitizenGO's position on '["Vaststelling van de begrotingsstaten van het Ministerie van Sociale Zaken en Werkgelege
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van de leden Palland en Ceder over onderzoeken ten behoeve van een nieuwe…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `2898527f-d147-43e9-91c7-f72643cbd7ef` 2021-12-07 Motie: Motie van het lid Simons c.s. over het onderbrengen van het onderwerp "sekswerk" bij het ministerie van [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2021Z22369, 35925-XV: CitizenGO's position on '["Vaststelling van de begrotingsstaten van het Ministerie van Sociale Zaken en Werkgelege
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van het lid Simons c.s. over het onderbrengen van het onderwerp "sekswerk"…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `6e60554a-83d0-4d7a-a03a-fb68e54e0c18` 2021-11-30 Motie: Motie van het lid Stoffer over geen drang en dwang bij abortussen die door Nederland gefinancierd worde [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2021Z21545, 35925-XVII: CitizenGO's position on '["Vaststelling van de begrotingsstaat van Buitenlandse Handel en Ontwikkelingssamenwerk
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van het lid Stoffer over geen drang en dwang bij abortussen die door…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `653f1beb-45d0-4e38-87e6-5d80cae84a2e` 2021-11-30 Motie: Motie van het lid Koekkoek c.s. over het instellen van lhbti-units in azc's [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2021Z21651, 35925-VI: CitizenGO's position on '["Vaststelling van de begrotingsstaten van het Ministerie van Justitie en Veiligheid (VI)
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van het lid Koekkoek c.s. over het instellen van lhbti-units in azc's”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `542cbf9b-9056-4cf3-97a0-d85eccabab81` 2021-11-30 Motie: Gewijzigde motie van het lid Ceder over een gezamenlijke bestrijding van mensenhandel in het Caribisch  [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2021Z21560, 35925-IV: CitizenGO's position on '["Vaststelling van de begrotingsstaten van Koninkrijksrelaties (IV) en het BES-fonds (H) 
  - Meaning: **Voor** = to adopt the motion “Motie: Gewijzigde motie van het lid Ceder over een gezamenlijke bestrijding van…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `7e9d9245-89e4-47fd-b304-2733ce6dcd6b` 2021-11-23 Motie: Motie van het lid Sjoerdsma over middelen voor lhbti- en vrouwenrechten in het Mensenrechtenfonds [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2021Z20820, 35925-V: CitizenGO's position on '["Vaststelling van de begrotingsstaat van het Ministerie van Buitenlandse Zaken (V) voor h
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van het lid Sjoerdsma over middelen voor lhbti- en vrouwenrechten in het…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `16b2b04a-720d-46f1-b960-00f027e2dc74` 2021-11-02 Motie: Gewijzigde motie van de leden Simons en Gündoğan over de opdracht aan de Kwartiermaker Transgenderzorg  [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2021Z19183, 35925-XVI: CitizenGO's position on '["Vaststelling van de begrotingsstaten van het Ministerie van Volksgezondheid, Welzijn e
  - Meaning: **Voor** = to adopt the motion “Motie: Gewijzigde motie van de leden Simons en Gündoğan over de opdracht aan de…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `b805c525-5003-4fd5-aaa2-6d7c1ec52614` 2021-10-05 Motie: Motie van het lid Bisschop over preventie van abortus wereldwijd en het tegengaan van sekseselectie [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2021Z16482, 35624: CitizenGO's position on '["Initiatiefnota van het lid Stoffer over “Dwang tegen vrouwen rond liefde, lijf en leven: m
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van het lid Bisschop over preventie van abortus wereldwijd en het tegengaan…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `782d3c35-559c-4350-b72c-0c763cd30116` 2021-10-05 Motie: Motie van de leden Gündoğan en Simons over het afschaffen van identiteitsverklaringen over seksuele ger [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2021Z16921, 31289: CitizenGO's position on '["Voortgezet Onderwijs"]' needs a human reading. Add a `bill_directions` line or write yea/n
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van de leden Gündoğan en Simons over het afschaffen van…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `73e191bd-b995-448e-9d2a-a69287de9f7c` 2021-10-05 Motie: Motie van het lid Van der Plas over geen euthanasie van slachtwaardige varkens [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2021Z16629, 28286: CitizenGO's position on '["Dierenwelzijn"]' needs a human reading. Add a `bill_directions` line or write yea/nay here
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van het lid Van der Plas over geen euthanasie van slachtwaardige varkens”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `58c8cd83-3fc5-4a28-a7fe-b2f29deb6234` 2021-10-05 Motie: Motie van het lid Bisschop over een internationaal onderzoek naar drang en dwang tegen vrouwen om een a [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2021Z16481, 35624: CitizenGO's position on '["Initiatiefnota van het lid Stoffer over “Dwang tegen vrouwen rond liefde, lijf en leven: m
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van het lid Bisschop over een internationaal onderzoek naar drang en dwang…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `3dc86c3a-1fbd-495f-a2d7-e00a74738e1d` 2021-10-05 Motie: Gewijzigde motie van de leden Klink en Hammelburg over het bevorderen van de keuzevrijheid van vrouwen  [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2021Z17048, 35624: CitizenGO's position on '["Initiatiefnota van het lid Stoffer over “Dwang tegen vrouwen rond liefde, lijf en leven: m
  - Meaning: **Voor** = to adopt the motion “Motie: Gewijzigde motie van de leden Klink en Hammelburg over het bevorderen van de…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `f3297a75-6a80-4f32-9167-6894aa37c35b` 2021-07-08 Motie: Gewijzigde motie van het lid Simons over decentralisatie van de transgenderzorg (t.v.v. 31765-600) [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2021Z13409, 31765: CitizenGO's position on '["Kwaliteit van zorg"]' needs a human reading. Add a `bill_directions` line or write yea/nay
  - Meaning: **Voor** = to adopt the motion “Motie: Gewijzigde motie van het lid Simons over decentralisatie van de transgenderzorg…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `b929afc1-47ef-46ce-9ba1-ad2fb3214fff` 2021-07-08 Motie: Gewijzigde motie van het lid Simons c.s. over het belang van de ervaringsdeskundigheid in de transgende [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2021Z13405, 31765: CitizenGO's position on '["Kwaliteit van zorg"]' needs a human reading. Add a `bill_directions` line or write yea/nay
  - Meaning: **Voor** = to adopt the motion “Motie: Gewijzigde motie van het lid Simons c.s. over het belang van de…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `49ec5233-5a50-410b-968f-a887c0e4517a` 2021-07-08 Motie: Gewijzigde motie van het lid Ellemeet over een belangrijker rol voor huisartsen bij hormoontherapie en  [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2021Z13374, 31765: CitizenGO's position on '["Kwaliteit van zorg"]' needs a human reading. Add a `bill_directions` line or write yea/nay
  - Meaning: **Voor** = to adopt the motion “Motie: Gewijzigde motie van het lid Ellemeet over een belangrijker rol voor huisartsen…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `242008b0-b037-4a45-bc70-2625871b53c9` 2021-07-08 Motie: Motie van het lid Simons c.s. over transgenderzorg uit de derdelijns- naar de tweedelijnszorg halen [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2021Z13319, 31765: CitizenGO's position on '["Kwaliteit van zorg"]' needs a human reading. Add a `bill_directions` line or write yea/nay
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van het lid Simons c.s. over transgenderzorg uit de derdelijns- naar de…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `e4186a51-24a2-4600-9697-30b107806aaa` 2021-06-29 Motie: Motie van de leden Bisschop en Bikker over in het prostitutiebeleid prioriteit geven aan uitstapprogram [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2021Z11464, 28638: CitizenGO's position on '["Mensenhandel"]' needs a human reading. Add a `bill_directions` line or write yea/nay here.
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van de leden Bisschop en Bikker over in het prostitutiebeleid prioriteit…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `dff61525-3ff2-4822-ae4d-8e9ccb655394` 2021-06-29 Motie: Motie van het lid Bisschop over het uit de lucht halen van onlineplatforms waar grootschalige prostitut [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2021Z11465, 28638: CitizenGO's position on '["Mensenhandel"]' needs a human reading. Add a `bill_directions` line or write yea/nay here.
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van het lid Bisschop over het uit de lucht halen van onlineplatforms waar…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `ad0ae80f-19b9-4698-ab66-a07e42028151` 2021-06-29 Motie: Gewijzigde motie van het lid Wiersma c.s. over verplichte leeftijdsidentificatie en meldplicht voor onl [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2021Z12042, 28638: CitizenGO's position on '["Mensenhandel"]' needs a human reading. Add a `bill_directions` line or write yea/nay here.
  - Meaning: **Voor** = to adopt the motion “Motie: Gewijzigde motie van het lid Wiersma c.s. over verplichte leeftijdsidentificatie…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `9737e980-b99f-49ef-bf07-d6521407c404` 2021-06-29 Motie: Motie van de leden Bikker en Kuiken over uiterlijk dit najaar lokprofielen en de webcrawler inzetten [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2021Z11458, 28638: CitizenGO's position on '["Mensenhandel"]' needs a human reading. Add a `bill_directions` line or write yea/nay here.
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van de leden Bikker en Kuiken over uiterlijk dit najaar lokprofielen en de…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `8ed1d100-2f8c-41cc-bf6c-1a9ceceaf449` 2021-06-29 Motie: Motie van de leden Van Nispen en Simons over de sociale en juridische positie van sekswerkers verbetere [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2021Z11462, 28638: CitizenGO's position on '["Mensenhandel"]' needs a human reading. Add a `bill_directions` line or write yea/nay here.
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van de leden Van Nispen en Simons over de sociale en juridische positie van…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `32ac8382-184a-4c82-a9ab-c51d73749f04` 2021-06-29 Motie: Motie van het lid Wiersma over een wettelijke grondslag voor het verwerken van persoonsgegevens van sek [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2021Z11461, 28638: CitizenGO's position on '["Mensenhandel"]' needs a human reading. Add a `bill_directions` line or write yea/nay here.
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van het lid Wiersma over een wettelijke grondslag voor het verwerken van…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `1bc39148-1392-4d84-828b-23175d044e83` 2021-06-29 Motie: Motie van de leden Kuik en Bikker over het verbeteren van de registratie van gevallen van seksueel gewe [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2021Z11466, 28638: CitizenGO's position on '["Mensenhandel"]' needs a human reading. Add a `bill_directions` line or write yea/nay here.
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van de leden Kuik en Bikker over het verbeteren van de registratie van…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `bf85e6b2-3f2f-4523-8b5d-267894ad5350` 2021-06-22 Amendement: Amendement van het lid Kwint over openbare instellingen als uitgangspunt bij bestuursoverdracht [amendment]: An amendment, an article or one point ('Amendement: Amendement van het lid Kwint over openbare instellingen als uitgangspunt bij bestuursoverdracht'): which side is ours depends on its text, which the store does not hold
  - Meaning: **Voor** = to adopt the amendment or part put to the vote (“Amendement: Amendement van het lid Kwint over openbare instellingen…”) on the text “["Wijziging van de Wet educatie en beroepsonderwijs en de Wet op het voortgezet onderwijs…”; **Tegen** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `ee13d49d-8f42-4d71-aa5b-45f3f0eb6347` 2021-06-08 Motie: Gewijzigde motie van het lid Bisschop c.s. over gerechtvaardigd onderscheid tussen religieuze groepen o [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2021Z09625, 35719: CitizenGO's position on '["Initiatiefnota van de leden Peters, Van der Staaij en Ceder over “Christenvervolging – Sch
  - Meaning: **Voor** = to adopt the motion “Motie: Gewijzigde motie van het lid Bisschop c.s. over gerechtvaardigd onderscheid tussen…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `ba755c8d-5a1a-4021-9139-d3874ac8cbe7` 2021-06-08 Motie: Motie van het lid Simons c.s. over inkomenssteun voor alle zelfstandige sekswerkers [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2021Z09661, 35420: CitizenGO's position on '["Noodpakket banen en economie"]' needs a human reading. Add a `bill_directions` line or wri
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van het lid Simons c.s. over inkomenssteun voor alle zelfstandige sekswerkers”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `31d214eb-9c70-4a7e-b31a-75645bb19ed2` 2021-06-08 Motie: Motie van het lid Segers c.s. over zich inzetten voor een VN-resolutie voor afschaffing van de doodstra [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2021Z09407, 35719: CitizenGO's position on '["Initiatiefnota van de leden Peters, Van der Staaij en Ceder over “Christenvervolging – Sch
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van het lid Segers c.s. over zich inzetten voor een VN-resolutie voor…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `2f31558c-3f2f-4205-8892-e2ec38363246` 2021-06-08 Motie: Motie van de leden Bisschop en Segers over mensenrechten zwaar meewegen bij het onder exportcontrole br [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2021Z09406, 35719: CitizenGO's position on '["Initiatiefnota van de leden Peters, Van der Staaij en Ceder over “Christenvervolging – Sch
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van de leden Bisschop en Segers over mensenrechten zwaar meewegen bij het…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `16d34fd9-5658-41f4-ad12-032b0bb9f699` 2021-06-08 Motie: Motie van het lid Simons c.s. over inkomensregelingen openstellen voor sekswerkers die onder een opting [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2021Z09662, 35420: CitizenGO's position on '["Noodpakket banen en economie"]' needs a human reading. Add a `bill_directions` line or wri
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van het lid Simons c.s. over inkomensregelingen openstellen voor sekswerkers…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `b377e402-6e46-49b7-b124-2854276c8d30` 2021-05-18 Motie: Motie van het lid Bikker c.s. over de steunmaatregelen voor sekswerkers toegankelijk houden wanneer zij [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2021Z08000, 25295: CitizenGO's position on '["Infectieziektenbestrijding"]' needs a human reading. Add a `bill_directions` line or write
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van het lid Bikker c.s. over de steunmaatregelen voor sekswerkers…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `17318192-b9ab-4d8a-afc1-2d8266d29daa` 2021-05-11 Motie: Motie van de leden Westerveld en Simons over belangen van ouders en kinderen beter waarborgen [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2021Z06626, 31497: CitizenGO's position on '["Passend onderwijs"]' needs a human reading. Add a `bill_directions` line or write yea/nay 
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van de leden Westerveld en Simons over belangen van ouders en kinderen beter…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `e30fa521-152d-49ef-85ff-609b0cd78cec` 2021-02-25 Motie: Motie van het lid Van Gerven over per direct een actieteam inschakelen voor het probleem van de wachtti [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2021Z03809, 31016: CitizenGO's position on '["Ziekenhuiszorg"]' needs a human reading. Add a `bill_directions` line or write yea/nay her
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van het lid Van Gerven over per direct een actieteam inschakelen voor het…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `daf9a1eb-93e7-416c-a23f-bd4aa13ed6e7` 2021-02-25 Motie: Motie van de leden Ellemeet en Ploumen over afschaffen van de beraadtermijn van 5 dagen voor abortus [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2021Z03816, 29323: CitizenGO's position on '["Prenatale screening"]' needs a human reading. Add a `bill_directions` line or write yea/na
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van de leden Ellemeet en Ploumen over afschaffen van de beraadtermijn van 5…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `69755ebc-4c98-4611-b922-444f70845a96` 2021-02-25 Motie: Motie van het lid Van Gerven over met kinderartsen in gesprek gaan over de wachttijden in de transgende [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2021Z03808, 31016: CitizenGO's position on '["Ziekenhuiszorg"]' needs a human reading. Add a `bill_directions` line or write yea/nay her
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van het lid Van Gerven over met kinderartsen in gesprek gaan over de…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `3b14ba2f-e88d-4632-8a6d-17425c4186dd` 2021-02-25 Motie: Motie van het lid Bergkamp over in gesprek gaan met de VNG over jongeren met genderissues [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2021Z03806, 31016: CitizenGO's position on '["Ziekenhuiszorg"]' needs a human reading. Add a `bill_directions` line or write yea/nay her
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van het lid Bergkamp over in gesprek gaan met de VNG over jongeren met…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `359e14ae-9535-4812-8d55-9dec7e9737f7` 2021-02-25 Motie: Motie van de leden Van den Hul en Bergkamp over nader onderzoek naar factoren, risicogroepen, daderkenm [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2021Z03884, 28345: CitizenGO's position on '["Aanpak huiselijk geweld"]' needs a human reading. Add a `bill_directions` line or write ye
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van de leden Van den Hul en Bergkamp over nader onderzoek naar factoren…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `0c57a9bb-8f72-4608-bd7a-ca4fbaa03c6f` 2021-02-25 Motie: Motie van het lid Bergkamp over evaluatie van de Kwaliteitsstandaard Transgenderzorg Somatisch [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2021Z03804, 31016: CitizenGO's position on '["Ziekenhuiszorg"]' needs a human reading. Add a `bill_directions` line or write yea/nay her
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van het lid Bergkamp over evaluatie van de Kwaliteitsstandaard…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `4e9d1101-69ba-41c1-8a04-36c19abcf681` 2021-02-02 Motie: Motie van de leden Kwint en Rudmer Heerema over de inzet van studenten voor thuisonderwijs [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2021Z01341, 35570-VIII: CitizenGO's position on '["Vaststelling van de begrotingsstaten van het Ministerie van Onderwijs, Cultuur en Wet
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van de leden Kwint en Rudmer Heerema over de inzet van studenten voor…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `789602b2-ed4f-4eee-8993-d7d47ecb06c8` 2021-01-26 Motie: Gewijzigde motie van het lid Bergkamp c.s. over het strafbaar stellen van homogenezings- of conversieth [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2021Z01059, 35570-XVI: CitizenGO's position on '["Vaststelling van de begrotingsstaten van het Ministerie van Volksgezondheid, Welzijn e
  - Meaning: **Voor** = to adopt the motion “Motie: Gewijzigde motie van het lid Bergkamp c.s. over het strafbaar stellen van…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- `3b288ddc-bedf-4b32-ad2d-e2c4f91ac557` 2021-01-20 Motie: Motie van het lid Ploumen c.s. over een nationaal plan onderwijs [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 2021Z00519, 25295: CitizenGO's position on '["Infectieziektenbestrijding"]' needs a human reading. Add a `bill_directions` line or write
  - Meaning: **Voor** = to adopt the motion “Motie: Motie van het lid Ploumen c.s. over een nationaal plan onderwijs”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_

## Confirmed

### [x] `65d66131-e28d-4817-bdc7-5c651e761f98` Motie: Motie van het lid Piri c.s. over aanstaande zondag de regenboogvlag boven het Kamergebouw hijsen

- Voor -2 / Tegen +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Voor** = to adopt the motion 2026Z21728 (Motion (Piri c.s.) to fly the rainbow flag over the Kamer building; roll-call vote of 8 October 2026, adopted…); **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_

### [x] `dea0c3a9-7670-4310-92d3-2ce955370f5a` Motie: Motie van de leden Diederik van Dijk en Bikker over een integraal actieplan tegen seksualisering in de samenleving

- Voor +2 / Tegen -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Voor** = to adopt the motion “Motie: Motie van de leden Diederik van Dijk en Bikker over een integraal actieplan tegen…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_

### [x] `cd0dd87e-561e-4898-9209-88c3bb946a6d` Motie: Motie van het lid Van Houwelingen over uitspreken dat in sommige gevallen voor kinderen thuisonderwijs de meest passende vorm van onderwijs is

- Voor +2 / Tegen -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Voor** = to adopt the motion “Motie: Motie van het lid Van Houwelingen over uitspreken dat in sommige gevallen voor…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_

### [x] `be0c784e-4eff-4589-b988-12d5f62574ae` Amendement: Nader gewijzigd amendement van de leden Faber en Diederik van Dijk ter vervanging van nr. 24 over het trapsgewijs verhogen van de leeftijd voor pros

- Voor +2 / Tegen -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Voor** = to adopt amendment 24 to the text “["Implementatie van Richtlijn (EU) 2024/1712 van het Europees Parlement en de Raad van 13…”; **Tegen** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `a889171b-546c-4176-82ce-b537c9881ff4` Amendement: Amendement van de leden Faber en Diederik van Dijk over expliciteren dat ook commercieel draagmoederschap tussen particulieren verboden is

- Voor +2 / Tegen -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Voor** = to adopt the amendment or part put to the vote (“Amendement: Amendement van de leden Faber en Diederik van Dijk over…”) on the text “["Implementatie van Richtlijn (EU) 2024/1712 van het Europees Parlement en de Raad van 13…”; **Tegen** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `a77a8f88-5161-436c-b882-108589699648` Amendement: Gewijzigd amendement van het lid Faber ter vervanging van nr. 8 over het met het oog op verkrijgen van asiel vooruitsturen van minderjarige kinderen

- Voor +2 / Tegen -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Voor** = to adopt amendment 8 to the text “["Implementatie van Richtlijn (EU) 2024/1712 van het Europees Parlement en de Raad van 13…”; **Tegen** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `9e23d9da-8587-4356-9717-452bd456a227` Motie: Motie van de leden Kröger en Vliegenthart over de beschikbaarheid van abortuszorg en noodanticonceptie waarborgen in conflictgebieden

- Voor -2 / Tegen +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Voor** = to adopt the motion “Motie: Motie van de leden Kröger en Vliegenthart over de beschikbaarheid van abortuszorg…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_

### [x] `98cbb7b7-3433-484d-95b7-21f4684d83c4` Amendement: Nader gewijzigd amendement van het lid Boomsma c.s. ter vervanging van nr. 23 over het expliciteren van relationele uitbuiting als vorm van mensenha

- Voor +2 / Tegen -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Voor** = to adopt amendment 23 to the text “["Implementatie van Richtlijn (EU) 2024/1712 van het Europees Parlement en de Raad van 13…”; **Tegen** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `82c2a55c-f5d1-4db3-abf6-13d4a4340b62` Motie: Motie van de leden Diederik van Dijk en Bikker over waarborgen dat contractuele afspraken waar draagmoeders op terugkomen nooit mogen leiden tot feitelij

- Voor +2 / Tegen -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Voor** = to adopt the motion “Motie: Motie van de leden Diederik van Dijk en Bikker over waarborgen dat contractuele…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_

### [x] `69dedf01-f60c-4e9e-b609-e22cb9e57f18` Amendement: Amendement van de leden Boomsma en Bikker over het introduceren van een meld- en informatieplicht voor online platforms met seksadvertenties

- Voor +2 / Tegen -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Voor** = to adopt the amendment or part put to the vote (“Amendement: Amendement van de leden Boomsma en Bikker over het…”) on the text “["Implementatie van Richtlijn (EU) 2024/1712 van het Europees Parlement en de Raad van 13…”; **Tegen** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `667ca506-d259-4884-9956-b220432f4262` Amendement: Nader gewijzigd amendement van de leden Faber en Diederik van Dijk ter vervanging van nr. 27 over het schrappen van 'oogmerk' als bestanddeel van de

- Voor +2 / Tegen -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Voor** = to adopt amendment 27 to the text “["Implementatie van Richtlijn (EU) 2024/1712 van het Europees Parlement en de Raad van 13…”; **Tegen** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `5416a403-cc30-48f3-a092-b9781ce6b303` Motie: Motie van het lid Bikker c.s. over terugdringing van de vraag naar diensten van slachtoffers van mensenhandel als thema opnemen in de voortzetting van he

- Voor +2 / Tegen -2; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Voor** = to adopt the motion “Motie: Motie van het lid Bikker c.s. over terugdringing van de vraag naar diensten van…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_

### [x] `5154f09b-7e72-40c1-843c-4df884e51752` Motie: Gewijzigde motie van het lid Bikker c.s. over wettelijke verankering van het Nationaal Verwijsmechanisme (t.v.v. 36835-19)

- Voor +2 / Tegen -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Voor** = to adopt the motion “Motie: Gewijzigde motie van het lid Bikker c.s. over wettelijke verankering van het…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_

### [x] `2d5c9c42-272a-4de5-b34d-81ca4306fd86` Wetgeving: Implementatie van Richtlijn (EU) 2024/1712 van het Europees Parlement en de Raad van 13 juni 2024 tot wijziging van Richtlijn 2011/36/EU inzake de vo

- Voor +2 / Tegen -2; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Voor** = to pass the text “["Implementatie van Richtlijn (EU) 2024/1712 van het Europees Parlement en de Raad van 13…” as a whole; **Tegen** = against passing it. _(by rule, from the vote's wording and the bill)_

### [x] `1dde8cc9-9219-4968-907e-7b8cec1e3f1a` Amendement: Gewijzigd amendement van het lid Faber ter vervanging van nr. 13 over het behulpzaam zijn bij mensenhandel ongeacht het motief strafbaar stellen

- Voor +2 / Tegen -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Voor** = to adopt amendment 13 to the text “["Implementatie van Richtlijn (EU) 2024/1712 van het Europees Parlement en de Raad van 13…”; **Tegen** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `1c22e792-8fdf-4a33-ad1c-d6c4f30be509` Amendement: Gewijzigd amendement van het lid Faber ter vervanging van nr. 11 over uitbuiting begaan door een ambtenaar als specifieke strafverzwarende omstandig

- Voor +2 / Tegen -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Voor** = to adopt amendment 11 to the text “["Implementatie van Richtlijn (EU) 2024/1712 van het Europees Parlement en de Raad van 13…”; **Tegen** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `0a84bedd-8776-456c-84cc-d416ef56b401` Motie: Motie van het lid Boomsma c.s. over een pilot met België en Duitsland gericht op gezamenlijke signalering en doorverwijzing van jonge slachtoffers van me

- Voor +2 / Tegen -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Voor** = to adopt the motion “Motie: Motie van het lid Boomsma c.s. over een pilot met België en Duitsland gericht op…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_

### [x] `c9eb8823-d284-4a23-9765-d6563c37d4f7` Motie: Motie van de leden Belhirch en Bikkers over bezien welke aanvullende inzet nodig is tegen illegaliteit en uitbuiting binnen sekswerk

- Voor +2 / Tegen -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Voor** = to adopt the motion “Motie: Motie van de leden Belhirch en Bikkers over bezien welke aanvullende inzet nodig…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_

### [x] `ac4cd044-c6dc-457d-aeda-d8c7938a60c1` Motie: Motie van het lid Mohandis over onafhankelijk onderzoek naar de effecten van een verhoging van de minimumleeftijd voor sekswerk naar 21 jaar

- Voor -2 / Tegen +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Voor** = to adopt the motion “Motie: Motie van het lid Mohandis over onafhankelijk onderzoek naar de effecten van een…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_

### [x] `945c669f-c08d-4467-83a9-b643f4a3ea77` Motie: Motie van de leden Bikker en Boomsma over de invulling van de taak als nationaal coördinator mensenhandel ook cijfermatig onderbouwen

- Voor +2 / Tegen -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Voor** = to adopt the motion “Motie: Motie van de leden Bikker en Boomsma over de invulling van de taak als nationaal…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_

### [x] `8e51a39c-31f9-41e7-a8df-0cf8131dad7c` Motie: Motie van het lid Boomsma c.s. over een afzonderlijke route voor minderjarige slachtoffers in het nationaal verwijzingsmechanisme

- Voor +2 / Tegen -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Voor** = to adopt the motion “Motie: Motie van het lid Boomsma c.s. over een afzonderlijke route voor minderjarige…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_

### [x] `80790582-ded3-450a-ba38-5c2db40d7382` Motie: Gewijzigde motie van het lid Ceder over inventariseren welke aanvullende maatregelen nodig zijn om de signalering, registratie, bescherming van slachtoff

- Voor +2 / Tegen -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Voor** = to adopt the motion “Motie: Gewijzigde motie van het lid Ceder over inventariseren welke aanvullende…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_

### [x] `724c7991-2907-4dab-a2eb-0f7e761a1965` Motie: Motie van het lid Faber over verplichten dat een sekswerker in loondienst is of werkt als zzp'er

- Voor -2 / Tegen +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Voor** = to adopt the motion “Motie: Motie van het lid Faber over verplichten dat een sekswerker in loondienst is of…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_

### [x] `714640ac-f7b8-4297-8f79-6d1c16cf5b93` Motie: Motie van de leden Boomsma en Bikker over in ieder geval dit jaar nog een nieuwe actiedag met lokprofielen op onlineplatforms organiseren

- Voor +2 / Tegen -2; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Voor** = to adopt the motion “Motie: Motie van de leden Boomsma en Bikker over in ieder geval dit jaar nog een nieuwe…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_

### [x] `6f7d5d9e-e487-4785-99cc-da14a0905280` Motie: Motie van het lid Belhirch over de opting-inregeling voor sekswerkers herzien

- Voor -2 / Tegen +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Voor** = to adopt the motion “Motie: Motie van het lid Belhirch over de opting-inregeling voor sekswerkers herzien”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_

### [x] `5da71df8-46a3-4fe6-9a1a-9a21a6f3f239` Motie: Gewijzigde motie van het lid Bikker c.s. over alles op alles zetten om minderjarige slachtoffers van mensenhandel voldoende passende hulp en opvang te ge

- Voor +2 / Tegen -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Voor** = to adopt the motion “Motie: Gewijzigde motie van het lid Bikker c.s. over alles op alles zetten om…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_

### [x] `54eb8375-3cf8-4da8-b6df-67a3ea0aa3e8` Motie: Motie van het lid Tijs van den Brink over de minimumleeftijd ook voor sekswerk verhogen naar 21 jaar

- Voor +2 / Tegen -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Voor** = to adopt the motion “Motie: Motie van het lid Tijs van den Brink over de minimumleeftijd ook voor sekswerk…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_

### [x] `2f39fc12-c53b-42f8-bc88-a8a4ca292781` Motie: Motie van de leden Boomsma en Bikker over ook voor klanten van prostitutie een wettelijke minimumleeftijd van in ieder geval 18 jaar vaststellen

- Voor +2 / Tegen -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Voor** = to adopt the motion “Motie: Motie van de leden Boomsma en Bikker over ook voor klanten van prostitutie een…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_

### [x] `0aeafe65-0b06-42e6-a6ff-d87d09b3c91e` Motie: Motie van het lid Faber over opbrengsten van opgelegde boetes en afgenomen verdiensten uitkeren aan het betreffende slachtoffer

- Voor +2 / Tegen -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Voor** = to adopt the motion “Motie: Motie van het lid Faber over opbrengsten van opgelegde boetes en afgenomen…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_

### [x] `98b7ea91-7600-4791-a8d2-7b1544cccd03` Motie: Motie van het lid Clemminck over geen steun geven aan bindende EU-verplichtingen op het terrein van onderwijs, gezinsbeleid en familierecht die verder ga

- Voor +2 / Tegen -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Voor** = to adopt the motion “Motie: Motie van het lid Clemminck over geen steun geven aan bindende EU-verplichtingen…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_

### [x] `506b27d1-a7de-4ecd-b615-5802d9b3ae37` Motie: Motie van het lid Podt c.s. over signalen van discriminerende lhbtiq+-content door grote onlineplatforms betrekken bij het toezicht op de naleving van de

- Voor -2 / Tegen +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Voor** = to adopt the motion “Motie: Motie van het lid Podt c.s. over signalen van discriminerende lhbtiq+-content door…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_

### [x] `0d48a664-8d9d-49ff-b7cd-7509faf14ef1` Motie: Motie van de leden Ceder en Stoffer over zich actief inzetten voor verbetering van de positie van religieuze minderheden in Egypte

- Voor +2 / Tegen -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Voor** = to adopt the motion “Motie: Motie van de leden Ceder en Stoffer over zich actief inzetten voor verbetering van…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_

### [x] `fd44bdac-3416-4671-b83e-5c7e3cf10451` Motie: Motie van het lid Diederik van Dijk over verkennen bij welke wetgeving er een nadere weging noodzakelijk is om de fundamentele rechten van moeders en hun

- Voor +2 / Tegen -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Voor** = to adopt the motion “Motie: Motie van het lid Diederik van Dijk over verkennen bij welke wetgeving er een…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_

### [x] `f7a92313-659d-4066-9fdf-86c2a9862fb4` Motie: Motie van het lid Vliegenthart over de Embryowet binnen twee jaar evalueren en daarbij expliciet de toekomstbestendigheid meenemen

- Voor -2 / Tegen +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Voor** = to adopt the motion 36677 (the vehicle for amendments on creating embryos and on IVG gametes (17 matched items this Kamer)); **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_

### [x] `ee37aad2-1dbc-42a9-8e6f-ee320bd67efa` Amendement: Gewijzigd amendement van de leden Diederik van Dijk en Bikker ter vervanging van nr. 12 over een verbod op andere manieren van totstandbrengen voor 

- Voor +2 / Tegen -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Voor** = to adopt amendment 12 to 36677 (the vehicle for amendments on creating embryos and on IVG gametes (17 matched items this Kamer)); **Tegen** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `d86f4cb2-1ff8-4cd3-9df8-39edf0b88177` Amendement: Gewijzigd amendement van de leden Diederik van Dijk en Bikker ter vervanging van nr. 11 over een verbod op het tot stand brengen van een embryo met 

- Voor +2 / Tegen -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Voor** = to adopt amendment 11 to 36677 (the vehicle for amendments on creating embryos and on IVG gametes (17 matched items this Kamer)); **Tegen** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `c0f3ac8d-d325-4023-aee6-bdefdc7d1089` Motie: Motie van het lid Bikker over de CCMO laten rapporteren over het aantal en de aard van de onderzoeken met intacte ELS

- Voor +2 / Tegen -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Voor** = to adopt the motion 36677 (the vehicle for amendments on creating embryos and on IVG gametes (17 matched items this Kamer)); **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_

### [x] `bc4292cf-fbc0-4999-8bff-f273fa9894f1` Amendement: Amendement van de leden Bikker en Diederik van Dijk over een verbod of het bevorderen van verboden handelingen

- Voor +2 / Tegen -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Voor** = to adopt the amendment or part put to the vote (“Amendement: Amendement van de leden Bikker en Diederik van Dijk over…”) on 36677 (the vehicle for amendments on creating embryos and on IVG gametes (17 matched items this Kamer)); **Tegen** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `ba6e2dfc-ab90-47d3-b071-a2238a16ea94` Motie: Motie van het lid Bikker over een ethische reflectie door de Gezondheidsraad op nieuwe technieken om een embryo tot stand te brengen

- Voor +2 / Tegen -2; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Voor** = to adopt the motion 36677 (the vehicle for amendments on creating embryos and on IVG gametes (17 matched items this Kamer)); **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_

### [x] `99306983-cd0d-4e47-83e6-99699d4cf2be` Wetgeving: Wijziging van de Embryowet naar aanleiding van de derde wetsevaluatie

- Voor -2 / Tegen +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Voor** = to pass 36677 (the vehicle for amendments on creating embryos and on IVG gametes (17 matched items this Kamer)) as a whole; **Tegen** = against passing it. _(by rule, from the vote's wording and the bill)_

### [x] `8da3cb4b-a267-496a-a815-0269bd896dfc` Amendement: Gewijzigd amendement van de leden Diederik van Dijk en Bikker ter vervanging van nr. 10 over een verbod op het gebruiken van bij zwangerschapsafbrek

- Voor +2 / Tegen -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Voor** = to adopt amendment 10 to 36677 (the vehicle for amendments on creating embryos and on IVG gametes (17 matched items this Kamer)); **Tegen** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `7fb67251-bbe4-44d7-a44f-60fae6849e10` Motie: Motie van het lid Vliegenthart over onafhankelijk onderzoek naar misstanden bij donorconceptie

- Voor +2 / Tegen -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Voor** = to adopt the motion 36677 (the vehicle for amendments on creating embryos and on IVG gametes (17 matched items this Kamer)); **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_

### [x] `6635723a-e3cc-4550-a6b8-6b46bff4d84d` Motie: Motie van het lid Bikker over in Europees verband zicht houden op internationale ontwikkelingen op het terrein van embryo-onderzoek

- Voor +2 / Tegen -2; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Voor** = to adopt the motion 36677 (the vehicle for amendments on creating embryos and on IVG gametes (17 matched items this Kamer)); **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_

### [x] `4df30700-56ad-45bb-a916-167b6541228a` Amendement: Amendement van de leden Bikker en Diederik van Dijk over een verbod op het speciaal tot stand brengen van ELS

- Voor +2 / Tegen -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Voor** = to adopt the amendment or part put to the vote (“Amendement: Amendement van de leden Bikker en Diederik van Dijk over…”) on 36677 (the vehicle for amendments on creating embryos and on IVG gametes (17 matched items this Kamer)); **Tegen** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `3d482c1d-5a9c-4b42-9bab-09988f57997d` Motie: Motie van de leden Kostić en Mutluer over no-regretstappen verkennen voor praktische implementatie van meerouderschap

- Voor -2 / Tegen +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Voor** = to adopt the motion “Motie: Motie van de leden Kostić en Mutluer over no-regretstappen verkennen voor…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_

### [x] `42e7902b-cea5-4fca-abb4-efce6b2c36ae` Motie: Motie van het lid El Abassi over uitspreken dat ongefundeerde beschuldigingen van antisemitisme leiden tot zelfcensuur, polarisatie en aantasting van de 

- out of play: No CitizenGO stake (Chris, 12 Oct 2026): a declaration in the Israel-Gaza campus-antisemitism debate, no measure; confirmed by Christopher Joyce on 2026-10-12
- Meaning: **Voor** = to adopt the motion “Motie: Motie van het lid El Abassi over uitspreken dat ongefundeerde beschuldigingen van…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_

### [x] `1e80a454-c86b-47a3-ba42-b3011cbf3462` Motie: Motie van de leden Abdi en Rooderkerk over in het brede onderzoek naar academische vrijheid institutionele autonomie meenemen als factor van belang

- out of play: No CitizenGO stake (Chris, 12 Oct 2026): incidental to the area; confirmed by Christopher Joyce on 2026-10-12
- Meaning: **Voor** = to adopt the motion “Motie: Motie van de leden Abdi en Rooderkerk over in het brede onderzoek naar academische…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_

### [x] `f7f12681-e8da-47a9-80a4-dd96ee6bb78b` Motie: Motie van het lid Faber over geen transgender vrouwen plaatsen in de vrouwengevangenis

- Voor +2 / Tegen -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Voor** = to adopt the motion “Motie: Motie van het lid Faber over geen transgender vrouwen plaatsen in de…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_

### [x] `c0087829-a008-41cf-91b0-8c4dfc3e12e5` Motie: Motie van het lid Ceder over jaarlijks in beeld brengen hoeveel kinderen en jongeren geen of geen volwaardig onderwijs krijgen

- out of play: No CitizenGO stake (Chris, 12 Oct 2026): incidental to the area; confirmed by Christopher Joyce on 2026-10-12
- Meaning: **Voor** = to adopt the motion 36663 (enforcement of compulsory schooling, watched for its reach into exemptions and home education. 22 matched…); **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_

### [x] `af4418a8-5524-4f69-ae39-296c81e4ab36` Motie: Gewijzigde motie van het lid Claassen over in wet- en regelgeving verduidelijken dat vrijstellingen op lichamelijke of psychische gronden steeds tijdelij

- out of play: No CitizenGO stake (Chris, 12 Oct 2026): May narrow exemptions some families rely on; incidental unless it affects home education; confirmed by Christopher Joyce on 2026-10-12
- Meaning: **Voor** = to adopt the motion 36663 (enforcement of compulsory schooling, watched for its reach into exemptions and home education. 22 matched…); **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_

### [x] `ac610554-dfd6-498c-aaf9-709b1b693300` Wetgeving: Wijziging van de Leerplichtwet 1969 en enige andere onderwijswetten in verband met het voorkomen en het terugdringen van verzuim in het funderend ond

- out of play: No CitizenGO stake (Chris, 12 Oct 2026): incidental to the area; check whether it narrows leerplicht exemptions (e.g. art. 5b religious objection) used by parents; confirmed by Christopher Joyce on 2026-10-12
- Meaning: **Voor** = to pass 36663 (enforcement of compulsory schooling, watched for its reach into exemptions and home education. 22 matched…) as a whole; **Tegen** = against passing it. _(by rule, from the vote's wording and the bill)_

### [x] `a3d50515-5f11-4a42-8a34-7a5c8c7b3e25` Motie: Motie van de leden Westerveld en Ceder over wetgeving en een uitvoeringsagenda om passend onderwijs te garanderen voor alle thuiszitters

- out of play: No CitizenGO stake (Chris, 12 Oct 2026): incidental to the area; confirmed by Christopher Joyce on 2026-10-12
- Meaning: **Voor** = to adopt the motion 36663 (enforcement of compulsory schooling, watched for its reach into exemptions and home education. 22 matched…); **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_

### [x] `9f1782a6-f2bc-4bc6-939b-475a402d16e0` Motie: Motie van het lid Rooderkerk c.s. over leerplichtambtenaren actief ondersteunen bij hun preventieve taak

- out of play: No CitizenGO stake (Chris, 12 Oct 2026): incidental to the area; confirmed by Christopher Joyce on 2026-10-12
- Meaning: **Voor** = to adopt the motion 36663 (enforcement of compulsory schooling, watched for its reach into exemptions and home education. 22 matched…); **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_

### [x] `9a875c28-9d55-43ea-b17c-e8f8a4aa4967` Motie: Motie van de leden Ceder en Stoffer over een ambitieuze invulling van de rol van de speciaal gezant voor godsdienstvrijheid

- Voor +2 / Tegen -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Voor** = to adopt the motion “Motie: Motie van de leden Ceder en Stoffer over een ambitieuze invulling van de rol van…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_

### [x] `85b66610-96c3-4a17-861b-5496a98a6799` Motie: Motie van het lid Ceder over beter borgen dat er effectief actie wordt ondernomen bij geoorloofd verzuim door ziekte

- out of play: No CitizenGO stake (Chris, 12 Oct 2026): incidental to the area; confirmed by Christopher Joyce on 2026-10-12
- Meaning: **Voor** = to adopt the motion 36663 (enforcement of compulsory schooling, watched for its reach into exemptions and home education. 22 matched…); **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_

### [x] `7fda9159-0202-48b9-959e-b1a256dfce72` Motie: Motie van het lid Beckerman over borgen dat het geld voor leerlingen die aan het begin van het schooljaar veel afwezig zijn ook aan die groep wordt beste

- out of play: No CitizenGO stake (Chris, 12 Oct 2026): incidental to the area; confirmed by Christopher Joyce on 2026-10-12
- Meaning: **Voor** = to adopt the motion 36663 (enforcement of compulsory schooling, watched for its reach into exemptions and home education. 22 matched…); **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_

### [x] `7e84b94a-c15f-429f-b1d6-429c5e21655e` Motie: Motie van het lid Ceulemans over erkennen van de islam als prominente factor bij de wereldwijde christenvervolging

- Voor +2 / Tegen -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Voor** = to adopt the motion “Motie: Motie van het lid Ceulemans over erkennen van de islam als prominente factor bij…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_

### [x] `6ba4be32-fa6c-4267-a9d1-6e6542740001` Motie: Motie van de leden Stoffer en Ceulemans over best practices in de aanpak van wereldwijde christenvervolging actief uitwisselen met de VS

- Voor +2 / Tegen -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Voor** = to adopt the motion “Motie: Motie van de leden Stoffer en Ceulemans over best practices in de aanpak van…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_

### [x] `46085a3e-ec40-488f-8dec-a2c33ee7180a` Motie: Motie van de leden Westerveld en Ceder over in de route naar inclusief onderwijs specifiek de rol en functie van samenwerkingsverbanden tegen het licht h

- out of play: No CitizenGO stake (Chris, 12 Oct 2026): incidental to the area; confirmed by Christopher Joyce on 2026-10-12
- Meaning: **Voor** = to adopt the motion 36663 (enforcement of compulsory schooling, watched for its reach into exemptions and home education. 22 matched…); **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_

### [x] `38a608e0-64b5-4ee4-b8b7-4a7e788917e6` Motie: Motie van de leden Ceder en Ceulemans over maatregelen tegen landen waar de doodstraf op godslastering of afvalligheid staat in kaart brengen

- Voor +2 / Tegen -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Voor** = to adopt the motion “Motie: Motie van de leden Ceder en Ceulemans over maatregelen tegen landen waar de…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_

### [x] `1741f199-43c8-4e70-bae1-ebe4d80d6231` Motie: Gewijzigde motie van de leden Stoffer en Ceder over inzet in EU-verband voor verankering van het recht op geloofsvrijheid in de Syrische grondwet (t.v.v.

- Voor +2 / Tegen -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Voor** = to adopt the motion “Motie: Gewijzigde motie van de leden Stoffer en Ceder over inzet in EU-verband voor…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_

### [x] `13c68a78-c990-482c-b375-f2aa815520b3` Motie: Motie van de leden Stöteler en Wilders over erkennen dat de islam de voornaamste oorzaak is achter de wereldwijde christenvervolging

- Voor +2 / Tegen -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Voor** = to adopt the motion “Motie: Motie van de leden Stöteler en Wilders over erkennen dat de islam de voornaamste…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_

### [x] `95432988-c1b4-4bca-b10c-394a05c78b5a` Motie: Motie van het lid Kostić c.s. over oplossingen voor het op korte termijn verkorten van de wachtlijsten in de transgenderzorg

- Voor -2 / Tegen +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Voor** = to adopt the motion “Motie: Motie van het lid Kostić c.s. over oplossingen voor het op korte termijn verkorten…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_

### [x] `69c4c53b-5a7b-4857-9427-391d419a81c9` Motie: Motie van het lid Claassen over de academische vrijheid versterken

- Voor +2 / Tegen -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Voor** = to adopt the motion “Motie: Motie van het lid Claassen over de academische vrijheid versterken”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_

### [x] `a8ecc608-dc13-4114-8baf-aeb048d794b2` Motie: Motie van het lid Diederik van Dijk c.s. over de DUUP-middelen exclusief inzetten voor mensen die de prostitutie willen verlaten

- Voor +2 / Tegen -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Voor** = to adopt the motion “Motie: Motie van het lid Diederik van Dijk c.s. over de DUUP-middelen exclusief inzetten…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_

### [x] `7897707c-7445-48fa-9fbc-8ff013295af4` Motie: Motie van de leden Diederik van Dijk en Coenradie over in de aanpak van seksueel grensoverschrijdend gedrag en seksueel geweld expliciet aandacht bestede

- Voor +2 / Tegen -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Voor** = to adopt the motion “Motie: Motie van de leden Diederik van Dijk en Coenradie over in de aanpak van seksueel…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_

### [x] `636f9946-cd09-483f-a216-ccf02e9fca94` Motie: Gewijzigde motie van het lid Stoffer c.s. over onverminderd prioriteit geven aan godsdienstvrijheid en het tegengaan van geweld tegen christenen (t.v.v. 

- Voor +2 / Tegen -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Voor** = to adopt the motion “Motie: Gewijzigde motie van het lid Stoffer c.s. over onverminderd prioriteit geven aan…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_

### [x] `554deeee-73fc-4ade-8444-bc1f8e94d870` Motie: Motie van het lid Ceder c.s. over voldoende structurele middelen voor de functie van speciaal gezant voor vrijheid van religie en levensovertuiging

- Voor +2 / Tegen -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Voor** = to adopt the motion “Motie: Motie van het lid Ceder c.s. over voldoende structurele middelen voor de functie…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_

### [x] `0a233239-c68b-4f50-a94f-440ffc86a67e` Motie: Motie van het lid Stoffer over uitspreken dat de behandeling van het wetsvoorstel inzake draagmoederschap pas voortgezet dient te worden nadat de Nationa

- Voor +2 / Tegen -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Voor** = to adopt the motion “Motie: Motie van het lid Stoffer over uitspreken dat de behandeling van het wetsvoorstel…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_

### [x] `6e41ea31-2a9d-43d6-bf62-95abf4300314` Initiatiefwetgeving: Voorstel van wet van de leden Paternotte en Bevers tot wijziging van de Embryowet in verband met de afschaffing van het tijdelijk verbod op

- Voor -2 / Tegen +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Voor** = to pass 36416 (Initiative bill (Paternotte, Bevers) lifting the temporary ban on creating embryos for research) as a whole; **Tegen** = against passing it. _(by rule, from the vote's wording and the bill)_

### [x] `f021ab1c-04f9-4756-857a-81dea3193cdb` Amendement: Amendement van het lid Hertzberger over geslachtsceldonatie ten behoeve van het in kweek brengen van embryonale cellen niet invoeren

- Voor +2 / Tegen -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Voor** = to adopt the amendment or part put to the vote (“Amendement: Amendement van het lid Hertzberger over…”) on 36416 (Initiative bill (Paternotte, Bevers) lifting the temporary ban on creating embryos for research); **Tegen** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `ee2bfbb5-52f5-4f28-96f6-955d65c0edbe` Motie: Motie van de leden Bikker en Diederik van Dijk over in evaluaties van de Embryowet expliciet aandacht besteden aan de maatschappelijke opinie

- Voor +1 / Tegen -1; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Voor** = to adopt the motion 36416 (Initiative bill (Paternotte, Bevers) lifting the temporary ban on creating embryos for research); **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_

### [x] `da0e0fbd-9963-4501-ba2b-4ad52c4afe76` Amendement: Gewijzigd amendement van het lid Hertzberger ter vervanging van nr. 11 over aanvullende CCMO toetsingscriteria

- Voor +2 / Tegen -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Voor** = to adopt amendment 11 to 36416 (Initiative bill (Paternotte, Bevers) lifting the temporary ban on creating embryos for research); **Tegen** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `79f4c326-8088-4dac-a309-8da7704c2b75` Amendement: Amendement van het lid Krul over het verhogen van de maximumstraf voor overtreding van de artikelen 24, 25 en 26 van de Embryowet

- Voor +2 / Tegen -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Voor** = to adopt amendment 24 to 36416 (Initiative bill (Paternotte, Bevers) lifting the temporary ban on creating embryos for research); **Tegen** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `450c9b10-7f4f-45a0-80b2-23889bdffe3a` Motie: Motie van het lid Krul c.s. over onderzoek naar alternatieven van onderzoek met speciaal daarvoor gekweekte embryo's langjarig door laten gaan

- Voor +1 / Tegen -1; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Voor** = to adopt the motion 36416 (Initiative bill (Paternotte, Bevers) lifting the temporary ban on creating embryos for research); **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_

### [x] `3bb6432b-6612-45b2-9958-8b967faa1e59` Amendement: Gewijzigd amendement van het lid Ergin ter vervanging van nr. 19 over expliciteren dat de kerndoelen in overeenstemming met artikel 23 Grondwet word

- Voor +2 / Tegen -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Voor** = to adopt amendment 19 to the text “["Wijziging van de Wet op het primair onderwijs, de Wet op het primair onderwijs BES, de…”; **Tegen** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `396dc9cd-a32a-4910-b636-71ce268ada79` Amendement: Amendement van het lid Hertzberger over een verbod op met IVG tot stand gebracht embryo's voor zwangerschap

- Voor +2 / Tegen -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Voor** = to adopt the amendment or part put to the vote (“Amendement: Amendement van het lid Hertzberger over een verbod op met…”) on 36416 (Initiative bill (Paternotte, Bevers) lifting the temporary ban on creating embryos for research); **Tegen** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `308c6fcb-4a64-424f-9e9f-eb6f13eae1d5` Motie: Motie van het lid Diederik van Dijk over de maatschappelijke dialoog over (on)vruchtbaarheid bevorderen

- Voor +1 / Tegen -1; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Voor** = to adopt the motion 36416 (Initiative bill (Paternotte, Bevers) lifting the temporary ban on creating embryos for research); **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_

### [x] `20eb0979-56ef-4e39-a448-fa60a64939b8` Amendement: Amendement van het lid Krul over een grondslag om bij algemene maatregel van bestuur regels te stellen over de CCMO-rapportages

- Voor +2 / Tegen -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Voor** = to adopt the amendment or part put to the vote (“Amendement: Amendement van het lid Krul over een grondslag om bij…”) on 36416 (Initiative bill (Paternotte, Bevers) lifting the temporary ban on creating embryos for research); **Tegen** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `1f870bad-d142-455d-8fb2-7e99a5db09e3` Motie: Motie van de leden Bikker en Diederik van Dijk over voorkomen dat Nederlandse kennis en technologie over kiembaanmodificatie worden ingezet in het buiten

- Voor +2 / Tegen -2; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Voor** = to adopt the motion 36416 (Initiative bill (Paternotte, Bevers) lifting the temporary ban on creating embryos for research); **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_

### [x] `26fd772c-d75c-43dd-ae98-4259a4d09396` Initiatiefwetgeving: Voorstel van wet van de leden Paulusma, Becker, Westerveld, Dobbe en Kostić tot wijziging van het Wetboek van Strafrecht en enige andere we

- Voor -2 / Tegen +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Voor** = to pass 36178 (criminalises conversion practices, explicitly including gender identity and expression) as a whole; **Tegen** = against passing it. _(by rule, from the vote's wording and the bill)_

### [x] `6f18bb69-aee5-4fc0-adc1-513a0d31702b` Initiatiefwetgeving: Voorstel van wet van de leden Paternotte, Kuiken, Ellemeet en Tellegen tot wijziging van Wet afbreking zwangerschap in verband met het afsc

- Voor -2 / Tegen +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Voor** = to pass 35737 (Initiative bill abolishing the compulsory minimum reflection period (beraadtermijn) for abortion) as a whole; **Tegen** = against passing it. _(by rule, from the vote's wording and the bill)_

## Collated only (an area excluded from the 5CA; places nobody, needs no one)

- `fd4b1601-f708-4992-ac0d-a5452a9fab34` 2026-10-13 Motie: Motie van het lid Diederik van Dijk c.s. over een herziening van de eigen bijdrage voor werkende asielz
- `b817c721-493f-4455-b487-581ce754d98a` 2026-10-13 Motie: Motie van het lid Straatman over criminele vreemdelingen en statushouders die zware strafbare feiten he
- `b7264b68-03c1-4d64-9a6e-f7d95e845724` 2026-10-13 Motie: Motie van het lid Russcher over gedwongen terugkeer naar Syrië van Syrische asielzoekers die de openbar
- `aaa4fd3b-693c-4a43-b4cb-e1e780405e95` 2026-10-13 Motie: Motie van de leden Ceulemans en Boomsma over Oekraïense ontheemden die onder de RTB vallen niet in aanm
- `9dcac34f-a690-4249-b7a5-7e181956b2aa` 2026-10-13 Motie: Motie van het lid Russcher over direct starten met de herbeoordeling van Syrische statushouders met het
- `80c5c7b8-cc19-4003-8ca6-7dd3b933a8bc` 2026-10-13 Motie: Gewijzigde motie van de leden Westerveld en Bushoff over voorkomen dat kinderen en kwetsbare mensen bui
- `6a101df3-e543-49e0-8881-c808f6a1eeae` 2026-10-13 Motie: Motie van de leden Vermeer en Van der Plas over rekening houden met schaal, draagkracht en voorzieninge
- `67c56888-c115-4d1f-97bc-5b9f2af26d12` 2026-10-13 Motie: Motie van het lid Ellian over meer mogelijkheden voor boa's van Arriva om de identiteit van verdachten 
- `555d7892-67d4-4b32-b5ec-8870a14c83fc` 2026-10-13 Motie: Motie van de leden Vondeling en Wilders over totale steun aan alle gemeenten die de opvang van asielzoe
- `47a653f9-c1aa-4396-afed-eabe7e284c27` 2026-10-13 Motie: Motie van de leden Vermeer en Van der Plas over de bestaande opvang van Oekraïense ontheemden nadrukkel
- `375b763d-7263-4768-89ca-a6c3adf67ee9` 2026-10-13 Motie: Motie van het lid Russcher over inzicht in hoeveel asielzoekers en statushouders er zijn verdacht van o
- `37383afe-6c49-49f5-99ec-55c39dc575d1` 2026-10-13 Motie: Motie van het lid Struijs over onderzoeken hoe snelrecht tegen asielzoekers vaker kan worden toegepast
- `31856868-8d01-4754-8646-e067682165ac` 2026-10-13 Motie: Motie van het lid Van Asten over de groep personen met een lopende asielaanvraag van voor het Migratiep
- `1b5a19d9-c372-4d19-b5b1-c8ee24cfcaee` 2026-10-13 Motie: Motie van de leden Ceulemans en Boomsma over maximale versnelde invoering van het nieuwe landenbeleid v
- `0a0a8dad-4f27-4c02-81b0-98ad113a3f39` 2026-10-13 Motie: Motie van het lid Ceulemans c.s. over opties onderzoeken om door amv's hier aangevraagde gezinsherenigi
- `d2ee68c7-40c0-4089-b8e4-2570899e6e4b` 2026-09-29 Motie: Motie van de leden Boon en Vondeling over de eigen bijdrage voor asielzoekers fors verhogen
- `d276300e-c3c1-4ff6-b58a-ceb4b35e2d10` 2026-09-29 Motie: Motie van de leden Bolhuis en Patijn over de verkenning van het alternatief voor de tewerkstellingsverg
- `a4722e57-d6c2-4f8d-bd3c-8b8db9928da0` 2026-09-29 Motie: Motie van de leden Boon en Vondeling over de wachttermijn voor toegang van asielzoekers tot de arbeidsm
- `94a36d4f-4b6d-4633-99f8-6c2bb1c51c96` 2026-09-29 Motie: Motie van de leden Bolhuis en Patijn over de wettelijke verantwoordelijkheid voor arbeidstoeleiding voo
- `7e8606fd-38a0-457f-b587-2fdd88205620` 2026-09-29 Motie: Gewijzigde motie van het lid Ceulemans over per kwartaal vaststellen welke nationaliteiten onder de gre
- `6aaa5f05-9bde-409e-9b58-e219e9d5b144` 2026-09-29 Motie: Motie van het lid Edgar Mulder over geen asielzoekers naar werk begeleiden
- `afa2a8b8-05a1-4d33-b71f-03d5aa17d18b` 2026-09-17 Motie: Motie van het lid Keijzer over een pas op de plaats maken met de uitvoering van de spreidingswet tot he
- `39eac408-e98f-4091-a110-3c50705519f0` 2026-09-17 Motie: Motie van het lid Dekker over het VN-vluchtelingenverdrag opzeggen en stoppen met het opnemen van asiel
- `562099a3-e5e3-4c52-806b-d4cb0c3531aa` 2026-07-02 Motie: Gewijzigde motie van het lid Westerveld over extra aanmeldcentra zodat de druk op Ter Apel afneemt (t.v
- `7f81ed35-6d06-438a-9c2f-8903f6c1ca3f` 2026-06-30 Motie: Motie van de leden Prickaertz en Vondeling over openstaande boetes van niet-betalende asielzoekers alsn
- `fece7210-a620-43ce-888e-595efa2b320b` 2026-06-23 Motie: Motie van de leden Ceulemans en Diederik van Dijk over de Spreidingswet intrekken
- `f9790a85-3b31-4235-9579-4de73159c293` 2026-06-23 Motie: Motie van de leden Ceder en Diederik van Dijk over incidenten van religieus gemotiveerd geweld tegen as
- `d49d9406-df43-4451-a064-5ed3f5b5c937` 2026-06-23 Motie: Motie van het lid Westerveld over het COA en gemeenten bijstaan bij het waarborgen van de veiligheid en
- `cf6680d8-36a4-4fe6-bc24-b7eec0764a3a` 2026-06-23 Motie: Motie van de leden Ceulemans en Diederik van Dijk over concrete voorwaarden formuleren voor het intrekk
- `9c50ef22-205d-4697-82da-bbd6e05e477a` 2026-06-23 Motie: Motie van het lid Vondeling over het altijd uitlezen van gegevensdragers van asielzoekers
- `8a5fac47-ad1e-43e0-9078-590f93a150e9` 2026-06-23 Motie: Motie van het lid Russcher over bij welke gemiddelde wekelijkse asielinstroom de regering voornemens is
- `730aae63-0837-4b7e-adb7-0f22344d8ff2` 2026-06-23 Motie: Motie van het lid Vondeling over de Spreidingswet intrekken
- `552ce482-fc64-4d5d-a458-52fcaffd1230` 2026-06-23 Motie: Motie van de leden Ergin en Van Baarle over intimidatie van asielzoekers tegengaan
- `3f62faf9-7dea-4a8a-8d91-6f35728a0728` 2026-06-23 Motie: Motie van het lid Vondeling over het sluiten van de grenzen en geen asielzoekers meer toelaten
- `2ad1d584-a50b-4f27-a865-a7ace45623d3` 2026-06-23 Motie: Motie van de leden Ceulemans en Diederik van Dijk over communiceren dat gemeenten het recht hebben om g
- `1ce29777-8cf4-4f82-940d-60b05bc0bf8b` 2026-06-23 Motie: Motie van het lid Vondeling over geen enkele gemeente dwingen tot het opvangen van asielzoekers
- `0607db6e-2f25-4dd8-bc02-79f4e7a75d7e` 2026-06-23 Motie: Motie van het lid Vondeling over informeren over het aantal naar de verantwoordelijke lidstaat terugges
- `f039c61e-acf4-418c-ba23-3b27a6bb90db` 2026-06-03 Motie: Motie van het lid Schenk over in kaart brengen hoe vaak asielzoekers die aan een andere lidstaat zijn o
- `9f1b93ce-09a5-4f21-a0fe-e9cb892ea54b` 2026-06-03 Motie: Motie van het lid Boomsma over geen opvang bieden aan asielzoekers die een procedure hebben lopen in ee
- `751ec737-2944-4e05-b3d4-633497367bf1` 2026-06-03 Motie: Motie van het lid Schenk over aanvullende maatregelen om te voorkomen dat aan een andere lidstaat overg
- `f27740dd-9556-4342-82ec-35986d45a938` 2026-06-02 Motie: Motie van het lid De Vos over procedures beëindigen van asielzoekers die misdrijven hebben gepleegd
- `d135d95f-6c23-4d14-af05-f06b3bfce9ec` 2026-06-02 Motie: Motie van het lid Russcher over onderzoek naar de invloed van ngo's, belangenorganisaties en advocaten 
- `9509fdce-2d75-4b97-b0f3-450f9ad52125` 2026-06-02 Motie: Gewijzigde motie van het lid Diederik van Dijk c.s. over maatregelen om de screening van asielzoekers b
- `732509dc-3fab-41de-af5a-bb65ad9f4789` 2026-06-02 Amendement: Gewijzigd amendement van het lid Diederik van Dijk c.s. ter vervanging van nr. 12 over het afschaf
- `4bd3d389-3319-445c-b318-4436d1c40145` 2026-06-02 Amendement: Amendement van de leden Ceulemans en Boomsma over het standaard onderbrengen van bepaalde categori
- `3f87fb58-82b4-4689-8655-6632a815989f` 2026-06-02 Amendement: Amendement van het lid Markuszower c.s. ter vervanging van nr. 15 over strafbaarstelling van illeg
- `0dd6f6c6-4dde-456b-a11f-3d63ec10b6c4` 2026-06-02 Motie: Motie van het lid Markuszower over asielzoekers en statushouders alleen in gemeenten huisvesten waar ee
- `2390d8e1-7dc3-43a7-aca0-5a1317c16941` 2026-05-13 Motie: Motie van het lid Ellian over na de inwerkingtreding van het pact asielaanvragen van Palestijnse asielz
- `da6274ad-4c5f-454f-98ef-e8cc4890e158` 2026-04-21 Motie: Motie van het lid Ceulemans over zorgen voor beveiliging op de reguliere buslijnen en de pendelbus tuss
- `d212c87a-38d7-4c66-92b6-a00f7c81645b` 2026-04-21 Motie: Motie van het lid Van der Plas over de asielprocedure van asielzoekers die zich schuldig maken aan stra
- `919191c7-5f0f-4d36-9c9f-4a41b6792398` 2026-04-21 Motie: Motie van de leden Lammers en Russcher over binnen één maand aantoonbaar herstel van gezag en veilighei
- `875862a1-3648-474b-9280-afbf8444d844` 2026-04-21 Motie: Motie van de leden Russcher en Lammers over het maximaal toepassen van vrijheidsbeperkende maatregelen 
- `6c46b50d-5259-4afc-9aa0-ccc70d435a63` 2026-04-21 Motie: Motie van de leden Ellian en Ceulemans over erop toezien dat de pendelbus in Ter Apel niet gunstiger is
- `5ade2a68-c335-403e-9221-d39fca542006` 2026-04-21 Motie: Motie van het lid Vondeling over overlastgevende asielzoekers het land uitzetten
- `4c589001-95c3-4e4e-9530-87d06127d442` 2026-04-21 Motie: Motie van het lid Russcher over de mate van overlast door asielzoekers in het ov landelijk in kaart bre
- `49d160b7-eeb1-43ad-b98a-6a236e4a06eb` 2026-04-21 Motie: Motie van de leden Ceulemans en Ellian over garanderen dat de pendelbus tussen Emmen en het aanmeldcent
- `357807fe-2d24-487e-adbe-aa04c73f9cbe` 2026-04-21 Motie: Motie van het lid Ceulemans over alle mogelijkheden benutten om overlastgevende en criminele asielzoeke
- `2ca1a0c1-d559-4155-b04e-262c670d35f7` 2026-04-21 Motie: Motie van het lid Vondeling over de inzet van de Koninklijke Marechaussee en/of de ME in het ov rond Te
- `27da8a51-fce5-4145-be56-4fec3cacf178` 2026-04-21 Motie: Motie van het lid Vondeling over het per direct opheffen van de pendelbus
- `01fba470-5687-40a7-9c49-285bf66fdef5` 2026-04-21 Motie: Motie van het lid Ellian over overlastgevende asielzoekers zo veel mogelijk in hun vrijheid beperken
- `4d595847-cf25-42d4-b402-6b88341214a8` 2026-04-15 Motie: Motie van het lid Faber over afspraken maken met andere EU-lidstaten om informatie uit te wisselen in h
- `aa7ce288-9369-4e14-8828-e4db52e1710b` 2026-04-02 Wetgeving: Wijziging van de Vreemdelingenwet 2000 en enkele andere wetten in verband met de uitvoering en impl
- `fc49a721-a63a-4c78-816f-1e11cadb77f4` 2026-03-31 Amendement: Gewijzigd amendement van het lid Ceder ter vervanging van nr. 21 over een evaluatiebepaling voor t
- `f9bb9ff2-5fd4-4c5b-8d7d-fb125cbbbed8` 2026-03-31 Amendement: Amendement van de leden Ceder en Westerveld over een voorhang bij artikel 55.0a, vierde lid
- `f74f2ab2-aa50-4897-9dd6-8ca8c5146da3` 2026-03-31 Motie: Motie van de leden Boomsma en Diederik van Dijk over het vrijmaken van voldoende aparte capaciteit bij 
- `f1ad206a-9333-4584-975d-af8e7334788e` 2026-03-31 Amendement: Amendement van het lid Ceder over een hardheidsclausule voor nareis van andere gezinsleden
- `f0b795bf-5993-4182-a466-d0eaa8c0cc9e` 2026-03-31 Amendement: Amendement van de leden Ceder en Westerveld over een voorhang bij artikel 2ff
- `e8a806dd-f04c-4e99-aee8-d22538109da0` 2026-03-31 Motie: Motie van het lid Vondeling over het intrekken van alle tijdelijke verblijfsvergunningen van Syriërs en
- `e82636b4-13ac-4be7-8c14-09f2f763489b` 2026-03-31 Motie: Motie van het lid Dassen over een gedetailleerd plan met tijdpad presenteren voor de afbouw van (crisis
- `e66215f7-1add-4752-9f4f-a5ebb3b37684` 2026-03-31 Amendement: Nader gewijzigd amendement van de leden Boomsma en Ceulemans ter vervanging van nr. 34 over de mog
- `dd586c70-99ad-4720-84e9-34917f4e3c32` 2026-03-31 Amendement: Amendement van de leden Vondeling en Wilders over het intrekken van de Wet gemeentelijke taak moge
- `da71e89f-d68b-4247-af6d-4a192a20950a` 2026-03-31 Motie: Gewijzigde motie van de leden Ceder en Diederik van Dijk over onderzoeken op welke wijze vrijwillige te
- `ca97da20-d59a-4f59-8532-f58a5a73da24` 2026-03-31 Motie: Motie van de leden Van der Plas en Ceder over naast het bbp en het inwonersaantal ook het landoppervlak
- `c489e186-34b9-47d5-a45d-e26254c5bb4e` 2026-03-31 Motie: Motie van het lid Van der Plas over een plan van aanpak voor het geval dat andere lidstaten het pact ni
- `c0512af6-62dc-4fd3-a3d0-8324e2ba4998` 2026-03-31 Amendement: Amendement van het lid Ceder over het laten vervallen van de aanvullende voorwaarden voor nareis v
- `bdc63132-c9a3-483f-b881-57b28042a8d8` 2026-03-31 Amendement: Amendement van de leden Westerveld en Dassen over het handhaven van de asielvergunning voor onbepa
- `b6daffad-328a-4022-b5b5-a6b645ef004c` 2026-03-31 Amendement: Amendement van de leden Ceder en Westerveld over overgangsrecht voor aanvragen van gezinsherenigin
- `b163c58e-dd19-423f-88c8-76d1b1ceb021` 2026-03-31 Motie: Motie van de leden Boomsma en Diederik van Dijk over aanvullende maatregelen om de instroom van asielzo
- `ae3e4868-4b9b-4ba3-a935-5a040a268166` 2026-03-31 Motie: Motie van het lid Ceder over onderzoeken hoe gezinsleden die wachten op gezinshereniging al in het land
- `aca10920-d52b-49c0-8197-161b92595f53` 2026-03-31 Amendement: Amendement van de leden Ceder en Westerveld over een voorhang bij artikel 29b, tweede lid
- `a78a16ab-8051-4827-9d60-3423edf51063` 2026-03-31 Amendement: Amendement van de leden Ceder en Westerveld over het bij nareis schrappen van de aanvullende voorw
- `a56f6c26-ad67-44f9-a4f0-c03e81eeb454` 2026-03-31 Motie: Motie van het lid Lammers over een uitzetprogramma starten en wekelijks 800 illegalen uitzetten
- `a5034ffe-89f8-4aef-933f-11f5bd96588c` 2026-03-31 Motie: Gewijzigde motie van het lid Westerveld c.s. over voorafgaand aan de inwerkingtreding van de wet een ki
- `a40c98ca-9138-44ec-8b67-4f9610efc8d2` 2026-03-31 Amendement: Amendement van de leden Ceder en Westerveld over een voorhang bij artikel 9, achtste lid
- `9b49214b-3463-4eac-81c9-d53bc4729a6f` 2026-03-31 Motie: Motie van de leden Vondeling en Wilders over onze grenzen sluiten, een volledige asielstop afkondigen e
- `7f7d962e-7daa-433e-9b00-e1999fb7999c` 2026-03-31 Amendement: Amendement van het lid Vondeling over een stop op het verlenen van verblijfsvergunningen asiel voo
- `78627a8e-efc2-46d1-8f54-202556e1f5bc` 2026-03-31 Amendement: Gewijzigd amendement van de leden Vondeling en Wilders ter vervanging van nr. 30 over strafbaarste
- `75b457ea-16c4-469c-8169-574d155ecad2` 2026-03-31 Amendement: Gewijzigd amendement van het lid Dassen ter vervanging van nr. 31 over het uitsluitend toepassen v
- `6f511866-4398-48c4-b7ed-1e281ae45d20` 2026-03-31 Amendement: Amendement van de leden Lammers en Markuszower over het niet langer verplichten van gemeenten opva
- `69e80db0-7f27-4422-9c5b-54367fc339dd` 2026-03-31 Amendement: Amendement van de leden Dassen en Westerveld over het waarborgen van de onafhankelijkheid van de j
- `62292257-47e1-4f95-b6d4-a3bfe0f9d6e0` 2026-03-31 Amendement: Amendement van het lid Dassen over het waarborgen van de mogelijkheid van de toegang tot onderwijs
- `534c98a0-9a43-4899-b2df-73e4734d231e` 2026-03-31 Amendement: Gewijzigd amendement van de leden Westerveld en Dassen ter vervanging van nr. 26 over gezinshereni
- `4fd68ca4-8642-41a2-8b2c-155e3d52378d` 2026-03-31 Amendement: Amendement van het lid Ceder over het alleen gemotiveerd afwijken van een advies van een expert bi
- `4fcd70b7-d666-4888-a472-d45689314cb3` 2026-03-31 Amendement: Amendement van de leden Vondeling en Wilders over het vanwege de buitengewone omstandigheden direc
- `464bf043-ff57-4b9b-9160-d5eb24d34d87` 2026-03-31 Motie: Motie van het lid Dassen over in de uitvoeringsregelgeving vastleggen dat biometrie bij minderjarigen u
- `45c7795b-2ffa-4d8e-8597-3f7f6956e358` 2026-03-31 Amendement: Amendement van de leden Ceder en Westerveld over een voorhang bij artikel 27a, derde lid
- `40d29cd0-874d-46d3-bdb1-d9a384bc6a8f` 2026-03-31 Motie: Motie van de leden Boomsma en Diederik van Dijk over in overleg treden met de Europese Commissie en lan
- `371e9cd8-2bdd-40d2-8f29-0f51cd51c824` 2026-03-31 Motie: Motie van het lid Lammers over het maximaal intensiveren van grenscontroles en net als Duitsland asielz
- `3709c396-e38e-4185-b858-b90092e1cf8e` 2026-03-31 Motie: Motie van het lid Lammers over met gelijkgezinde landen binnen een jaar komen tot een voorstel voor de 
- `33e48697-3ea3-4d87-abcd-5935161a545c` 2026-03-31 Amendement: Amendement van het lid Ceder over een voorhang bij artikel 29a, tweede lid
- `2855ac2c-74a4-4f57-93ac-7dfed960be73` 2026-03-31 Motie: Motie van de leden Diederik van Dijk en Boomsma over monitoren in hoeverre het Asiel- en Migratiepact d
- `23093d9b-b873-45ba-a01e-52d06819e9f4` 2026-03-31 Motie: Motie van de leden Ceder en Westerveld over alles op alles zetten om te voorkomen dat de rechtspraak va
- `1f4d5d2a-e9cb-43b0-915c-50a0d4ac5b3f` 2026-03-31 Amendement: Amendement van de leden Boomsma en Ceulemans over beperken tot kansrijke asielaanvragen van het ve
- `1e86554d-9cc4-4954-ad69-acf6e4b062a9` 2026-03-31 Amendement: Amendement van het lid Westerveld c.s. over het schrappen van de mogelijkheid om kinderen in vreem
- `1ace16db-da79-4823-a9c5-6e149a45db47` 2026-03-31 Motie: Motie van het lid Vondeling over het uitlezen van gegevensdragers bij asielzoekers wettelijk verplicht 
- `10df43d8-1d0c-40d3-9f7d-7dcf40c0a5b3` 2026-03-31 Amendement: Amendement van het lid Ceder over het handhaven van de datum van aanvraag van de verblijfsvergunni
- `fc399677-09d4-4dff-9669-a899c45e7f4f` 2026-03-24 Motie: Motie van het lid Michon-Derkzen over het opschalen van bewezen arbeidsmarktprogramma's voor statushoud
- `d7f55607-623c-4a24-9125-9bd059f84d4e` 2026-03-24 Amendement: Amendement van het lid Diederik van Dijk ter vervanging van nr. 12 over middelen voor een pilot vo
- `ba432ca7-7a6a-4cec-a6ac-f47d54bea3ed` 2026-03-24 Motie: Motie van het lid Clemminck over het wetsvoorstel dat de mogelijkheid tot voorrang van statushouders bi
- `83062518-3eda-45e0-9455-adc2a0e22828` 2026-03-24 Amendement: Amendement van de leden Moorman en Patijn over het ophogen van de aanvullende onderwijsbekostiging
- `7a85cdb9-547c-4d42-a927-50130ace699a` 2026-03-24 Motie: Motie van de leden Nobel en Flach over gemeenten stimuleren en belonen om alternatieve huisvesting te r
- `fb4ab7a3-635f-46b0-9a64-69e2f485d007` 2026-03-17 Motie: Gewijzigde motie van de leden Lahlah en Tijs van den Brink over landelijke opschaling van vakroutes en 
- `e2cc062c-ffbc-4ac5-b8dc-561fe5fc5727` 2026-03-17 Motie: Motie van het lid Lahlah over onderzoek naar randvoorwaarden voor vrouwelijke statushouders om beter te
- `51a9e076-3188-42a8-978d-02a5d5724858` 2026-03-17 Motie: Motie van het lid Bamenga over een plan van aanpak om ondernemerschap van statushouders te stimuleren e
- `46179f53-bc51-4a49-a169-57c1288bacd7` 2026-03-17 Motie: Nader gewijzigde motie van het lid Michon-Derkzen c.s. over een landelijke aanpak om statushouders naar
- `a48e3d57-b233-406c-9637-26cf571b40b1` 2026-03-10 Motie: Motie van de leden Boon en Wilders over militairen en reservisten inzetten voor het sluiten van de land
- `a1f607f0-dff5-4c9e-8450-aa2850f49cfd` 2026-03-10 Motie: Motie van de leden Boon en Wilders over investeren in hightechgrensbewakingsmaterieel voor het sluiten 
- `37cc0797-5383-4e08-9827-e4318534c274` 2026-03-03 Motie: Gewijzigde motie van de leden Ceder en Diederik van Dijk over signalen en inzet ten aanzien van onveili
- `34e639a4-8c08-41ce-b841-28dc709b2df8` 2026-02-26 Motie: Motie van de leden De Vos en Wilders over de intrekkings- en uitzettingsprocedures voor ordeverstorende
- `156ed17e-3597-4cd8-87c2-e906844f07e6` 2026-02-12 Wetgeving: Wijziging van de Vreemdelingenwet 2000 ter bestendiging van de bevoegdheid om biometrische gegevens
- `ec9a2c53-f9c1-48dd-b425-91a99952f6ea` 2026-02-10 Motie: Motie van het lid Boomsma c.s. over mogelijkheden om een amv gezinshereniging te laten aanvragen in het
- `aabe19e7-f9c5-4b67-ac63-584f1a7972ba` 2026-02-10 Motie: Motie van het lid Vondeling over asielzoekers die zich niet gedragen straffen en bij overlast en crimin
- `a3715d22-09f3-4c38-9a2b-0bee2d70fd66` 2026-02-10 Motie: Motie van het lid Vondeling over overlastgevende asielzoekers niet belonen maar het land uitzetten
- `9bf4ceeb-009b-485c-b2f3-ca09324ecc51` 2026-02-10 Motie: Motie van de leden Heutink en Lammers over onmiddellijk stoppen met gezinshereniging
- `85729cfa-a46d-48e4-a8ef-eaa6e526b743` 2026-02-10 Motie: Motie van het lid Vondeling over jonge mannelijke statushouders niet langer samen met Nederlandse jonge
- `7d6a1ad0-56dc-40e4-a92a-b9d14750d900` 2026-02-10 Motie: Motie van het lid Vondeling over een actief terugkeerbeleid voor alle Oekraïners in Nederland
- `65fc03bb-85c6-47fe-9b5b-e334d6df83b5` 2026-02-10 Motie: Motie van het lid Vondeling over de intrekking van de Spreidingswet nog voor de beëdiging van het kabin
- `63e5765f-5bb4-417a-bcfc-d2e083a7f0bf` 2026-02-10 Motie: Gewijzigde motie van het lid Vondeling over een onderzoek naar fraudepraktijken met woningen rond gecla
- `57886269-64e7-4197-a7ba-91c5fd172994` 2026-02-10 Motie: Motie van de leden Westerveld en Ceder over een plan van aanpak om de achterstanden bij de IND weg te w
- `2e14550f-fa45-4902-868f-de5041d620e7` 2026-02-10 Motie: Motie van de leden Boomsma en Diederik van Dijk over afspraken met derde landen over terugname en opvan
- `0375bd78-8276-4c29-b8f2-66375d29d1c1` 2026-02-10 Motie: Motie van het lid Vondeling over een totale asielstop
- `1580f15b-7568-47cf-b3c2-ae497b95696f` 2026-01-20 Motie: Motie van het lid Mooiman over maatregelen om de gemeentelijke taakstelling voor de opvang van statusho
- `eb7e9638-ca63-4809-926a-bed7c5aaaedb` 2025-12-18 Motie: Motie van het lid Vondeling over geen enkele gemeente nog opvang laten bieden aan illegalen
- `dff13888-f3c9-4d06-b2e3-bf59267a076e` 2025-12-18 Amendement: Amendement van het lid Van Meijeren over alleen medeplichtigheid uitzonderen van de strafbaarheid
- `c4590a6c-763e-4191-8eeb-b956fac5c475` 2025-12-18 Motie: Motie van het lid Ceder over niet aan de uitvoering van de motie-Ceder op stuk nr. 3488 en de daaruit v
- `b7109612-ed21-4243-b5fa-1ddb75a279d5` 2025-12-18 Wetgeving: Wijziging van het voorstel van wet tot wijziging van de Vreemdelingenwet 2000 en de Algemene wet be
- `b667c6c2-d9ba-4dc1-843a-c6b87884609e` 2025-12-18 Motie: Motie van het lid Ceder over gegevensdeling over overlastgevende asielzoekers realiseren
- `9b1cb822-6acb-402b-9a81-5ceae09c2651` 2025-12-18 Amendement: Amendement van het lid Ceder over Het laten vervallen van de strafbaarstelling van illegaal verbli
- `91c7944f-7829-42ee-89bd-9895c108f3e4` 2025-12-18 Motie: Motie van het lid Vondeling over een meldplicht bij signalen van illegaal verblijf
- `88767b2a-f144-4e63-b116-0891b887e94b` 2025-12-18 Motie: Motie van het lid Paternotte c.s. over artikel 108a niet in werking laten treden totdat de Kinderrechte
- `7ce4d71b-28bb-4283-a5ea-7d896e09f70e` 2025-12-18 Motie: Motie van de leden Boomsma en Diederik van Dijk over een communicatiecampagne over de strafbaarstelling
- `52e9b616-b2ad-4424-b852-c386b044accd` 2025-12-18 Motie: Motie van het lid Ceder over prioriteit geven aan het opsporen en uitzetten van terrorismeverdachten
- `26ee038d-1df2-453b-b9b2-cc1587942d58` 2025-12-18 Motie: Motie van het lid Diederik van Dijk c.s. over een invoeringstoets uitvoeren naar de werking van de wet 
- `2566df49-7b46-4cb5-95f9-5539571ab504` 2025-12-18 Motie: Motie van het lid Ceder over een landelijk dekkend netwerk van vtl's op opvanglocaties
- `f70977fb-c443-42b0-9383-dcced90a2586` 2025-12-10 Motie: Motie van het lid Wilders over uitspreken dat de Spreidingswet moet worden ingetrokken
- `fc5e2b75-18cb-472c-9df6-79b20c0741f0` 2025-10-02 Motie: Motie van de leden Ceder en Van Nispen over samen met werkgevers werken aan ethisch wervingsbeleid
- `c91b7f7e-987f-4f29-96db-a66ed4dd39ad` 2025-09-18 Motie: Motie van het lid Wilders over de invoer van een totale asielstop alsmede een stop op gezinshereniging
- `81fed58a-07be-42ac-a658-636c88da4001` 2025-09-18 Motie: Motie van het lid Eerdmans over een intrekkingswet in gang zetten opdat de spreidingswet voor 1 februar
- `71f55ce9-88d8-4471-88e2-021bc1eda592` 2025-09-18 Motie: Motie van het lid Van der Plas over conform het coalitieakkoord en de beleidsbrief de spreidingswet int
- `60694b04-7883-4b22-ae80-9469abf223ba` 2025-09-18 Motie: Motie van het lid Wilders over het uitzetten van criminele asielzoekers en statushouders
- `507a58fe-f088-4165-b71d-5bc13587a8b4` 2025-09-18 Motie: Motie van het lid Wilders over de spreidingswet onmiddellijk intrekken
- `4603d097-eee7-4908-a7b3-be7664bf3a7b` 2025-09-09 Motie: Motie van het lid Eerdmans over een returnhub voor kansloze asielzoekers
- `1c972d3b-9a4a-4f31-b26f-889a750a9447` 2025-09-09 Motie: Motie van het lid Eerdmans over elektronische detentie voor uitgeprocedeerde asielzoekers
- `f4b09503-476a-47e6-af67-fa35cdf79559` 2025-08-27 Motie: Motie van het lid Wilders over de onmiddellijke invoering van een aantal maatregelen
- `8c84a94e-213c-42a4-b1fd-3d145be2e089` 2025-08-27 Motie: Motie van het lid Baudet over het direct terugsturen van Syrische asielzoekers die de openbare orde ver
- `2c475a00-94d8-4e75-b619-75bdc05031ca` 2025-08-27 Motie: Motie van het lid Baudet over het intrekken van de Spreidingswet
- `f990b2f4-6576-4fcb-b058-3696e8a9b7ab` 2025-07-03 Motie: Motie van het lid Van Zanten c.s. over een wettelijke basis waardoor de IND en DT&V telefoongegevens in
- `f988a0a2-a1a5-4fb9-ae10-7e9aa0005772` 2025-07-03 Amendement: Amendement van het lid Eerdmans over aanvullende middelen voor de rechtspraak
- `f4912b6e-bd7f-4157-ae54-d5b48841fc98` 2025-07-03 Motie: Gewijzigde motie van het lid Podt over onderzoek naar verplichte Nederlandse taallessen voor kansrijke 
- `f40e2f5f-2e58-46ff-8e2f-19842c01c9b3` 2025-07-03 Motie: Motie van het lid Van Nispen over kinderen nog voor de zomervakantie opvangen op locaties die geschikt 
- `f380271e-7709-4094-b7da-f752cc7466ac` 2025-07-03 Motie: Motie van het lid Eerdmans over een terugkeerplan met maatregelen tegen onwelwillende herkomstlanden
- `f3798171-6745-4386-89fb-a7759e155c85` 2025-07-03 Motie: Motie van het lid Boomsma c.s. over zorgen dat de IND het asielbeleid effectief kan uitvoeren
- `f1a76cec-ce6e-4279-bf15-08cdc20e387d` 2025-07-03 Amendement: Amendement van het lid Eerdmans over dekking voor aanvullende middelen voor de rechtspraak
- `bb69500f-0747-45f2-88b1-0fd7dfb9bbd4` 2025-07-03 Motie: Motie van het lid Rajkowski c.s. over in de participatieverklaring opnemen dat vreemdelingen zich diene
- `b7cb82df-b8e5-4090-8044-1447a0a21f2b` 2025-07-03 Motie: Motie van de leden Eerdmans en Diederik van Dijk over een apart wetstraject om illegaal verblijf strafb
- `b1d2bff1-b6f9-4138-bee8-c56af55bf654` 2025-07-03 Motie: Motie van het lid Eerdmans over een campagne in veilige herkomstlanden om het aantal asielaanvragen te 
- `aa49cbd4-bc0e-4c11-9c79-b9c56d685c43` 2025-07-03 Amendement: Amendement van het lid Eerdmans over extra budget voor de IND
- `a28d13f0-6c33-4bf7-b6ea-8e49511f712d` 2025-07-03 Wetgeving: Wijziging van de Vreemdelingenwet 2000 en de Algemene wet bestuursrecht in verband met maatregelen 
- `8cd4fe19-42d0-4593-a46a-13fdbea32cbf` 2025-07-03 Motie: Motie van het lid Eerdmans over het inwilligingspercentage van Nederland onder het Europese gemiddelde 
- `89103b0a-e7c4-45cd-a090-373d749713f4` 2025-07-03 Wetgeving: Wijziging van de Vreemdelingenwet 2000 in verband met de introductie van een tweestatusstelsel en h
- `8553a016-124b-46ca-8728-1e99b280fbc3` 2025-07-03 Motie: Motie van het lid Ceder c.s. over een risicoprofiel voor christenen in het terugkeerbeleid voor Syrisch
- `73f075a1-9391-4471-95b0-c1f66992fab0` 2025-07-03 Motie: Motie van de leden Boomsma en Diederik van Dijk over schrijnende omstandigheden meewegen bij aanvragen 
- `5cadf2ae-cd16-4553-a562-5c2053c11d8d` 2025-07-03 Motie: Motie van het lid Van Zanten over een herhaalde asielaanvraag slechts in behandeling nemen indien volda
- `51e042ef-3df0-4375-9103-0502594080b8` 2025-07-03 Motie: Motie van het lid Van Nispen over meer meedoenbalies openen
- `4e5b68c3-ac85-47a5-952e-c72ab95dd874` 2025-07-03 Motie: Motie van het lid Diederik van Dijk c.s. over het verruimen van de mogelijkheden tot afwijzing van aanv
- `39f159e2-12eb-4caa-9bf6-1f748af0eda4` 2025-07-03 Motie: Motie van het lid Van Nispen over een eerlijk proces en fundamentele rechten waarborgen bij de nadere i
- `2136f814-cfb9-4263-9b5c-b091344c0ec4` 2025-07-03 Motie: Motie van het lid Van Zanten c.s. over een opnamelimiet en een verbod op geldtransfers naar het buitenl
- `1b4de0ca-3b6f-42d1-9d03-e73b3be0ee48` 2025-07-03 Motie: Motie van het lid Van Houwelingen over een dagelijkse meldplicht voor asielzoekers
- `129810d4-8ece-4e16-b2ff-eb80306d5e2b` 2025-07-03 Motie: Motie van de leden Boomsma en Rajkowski over de termijn voor naturalisatie verlengen naar tien jaar
- `0409b24c-8026-429a-9159-696e3de64aa1` 2025-07-03 Motie: Motie van de leden Boomsma en Van Zanten over een fundamentele herziening van het asielstelsel waarbij 
- `0198a987-6e74-4739-a036-958f96caa5aa` 2025-07-03 Motie: Motie van het lid Ceder over aanbevelingen voor effectievere terugkeerprocedures
- `f9c1f7d5-a97c-49b4-b259-337b9f2f040d` 2025-07-01 Amendement: Amendement van het lid Diederik van Dijk c.s. ter vervanging van nr. 19 over het afschaffen van re
- `f515520a-c936-4a97-8472-04709cb197f7` 2025-07-01 Amendement: Amendement van het lid Piri over het schrappen van de wachttermijn voor gezinshereniging bij subsi
- `f4a03085-5cdc-40cd-b98c-1a629c924257` 2025-07-01 Amendement: Amendement van het lid Piri over de mogelijkheid voor nareis van meerderjarige kinderen die tot he
- `ea36f8ff-b81a-4dae-a403-0f795fdd6430` 2025-07-01 Amendement: Amendement van het lid Piri over de mogelijkheid van gezinshereniging voor pleegkinderen
- `e64c217e-0982-4d7a-94f5-934d755b8735` 2025-07-01 Amendement: Amendement van het lid Van Zanten over niet-ontvankelijkheid bij opvolgende aanvragen die zich nog
- `e37c9d6c-899d-4c16-9cd8-1d585d3950d0` 2025-07-01 Motie: Motie van het lid Mooiman over illegale onderverhuur van sociale huurwoningen door statushouders opspor
- `dcea5d4c-0eba-4dd4-a0d9-c5128c6f2db4` 2025-07-01 Amendement: Gewijzigd amendement van het lid Piri ter vervanging van nr. 28 over nareis mogelijk maken voor pa
- `d5166cbc-7bbc-48bd-abe9-9544e7de07f8` 2025-07-01 Amendement: Amendement van het lid Ceder over wijziging van de citeertitel
- `d23e457a-c0cb-4d2d-ad63-63be06b251d0` 2025-07-01 Amendement: Gewijzigd amendement van het lid Piri ter vervanging van nr. 7 over overgangsrecht voor lopende ve
- `cd040e1a-2165-40e8-9df2-c3f26f9eaf04` 2025-07-01 Amendement: Gewijzigd amendement van het lid Piri ter vervanging van nr. 8 over over het vervallen van de eis 
- `cac4a19e-d076-4236-8333-b0ddd77b0da8` 2025-07-01 Amendement: Amendement van het lid Piri over inwerkingtreding gelijktijdig met het Asiel- en Migratiepact
- `c9ee24f5-1885-47a2-a9ce-1330ae65de6f` 2025-07-01 Amendement: Gewijzigd amendement van het lid Vondeling ter vervanging van nr. 33 over het strafbaar stellen va
- `bd87f0bd-2c5a-4f7c-a3b8-427c3304ba6c` 2025-07-01 Amendement: Nader gewijzigd amendement van het lid Van Zanten ter vervanging van nr. 53 over het strafbaar ste
- `b647a7c6-8509-4c9a-bd36-0e2d97112e42` 2025-07-01 Amendement: Gewijzigd amendement van het lid Piri ter vervanging van nr. 15 over overgangsrecht voor lopende a
- `b01f8bbf-8697-4a07-8353-c96cd090433a` 2025-07-01 Amendement: Amendement van het lid Ceder over een toelatingsgrond introduceren voor in Nederland geworteld ger
- `adb6f69d-8df3-4e6c-85c1-54e84919fccc` 2025-07-01 Amendement: Gewijzigd amendement van het lid Ceder ter vervanging van nr. 27 over het behouden van de voorneme
- `a6b0ab7c-b84a-44cc-b533-43842ff19e1c` 2025-07-01 Amendement: Amendement van het lid Podt over een evaluatie na drie jaar
- `a53fe8d6-8b72-4a56-8cb2-4d8edceafa2b` 2025-07-01 Amendement: Amendement van het lid Ceder ter vervanging van nr. 39 over een hardheidsclausule voor nareizende 
- `9ef573b6-9526-4774-b00b-ec7a3eea9547` 2025-07-01 Amendement: Amendement van het lid Piri over overgangsrecht voor lopende aanvragen voor gezinshereniging
- `9eeb0cb0-654b-432b-bbae-5222eb24b087` 2025-07-01 Amendement: Amendement van het lid Podt over een evaluatie na drie jaar
- `95fee378-b19b-4473-88c8-707d08d1a6d7` 2025-07-01 Amendement: Amendement van het lid Piri over het verblijf in een doorstroomlocatie meerekenen voor de huisvest
- `903ee229-88f7-482e-868c-1cc71a8714f6` 2025-07-01 Amendement: Gewijzigd amendement van het lid Ceder ter vervanging van nr. 9 over een evaluatie na drie jaar va
- `87f27ed8-12af-438a-91f5-9df924433a80` 2025-07-01 Amendement: Amendement van de leden Piri en Westerveld ter vervanging van nr. 12 over nareis mogelijk maken vo
- `87ba3f66-d538-4235-9334-f4544586ecd1` 2025-07-01 Amendement: Amendement van de leden Wilders en Vondeling over niet afstand nemen van de islamitische shariawet
- `86c06667-8816-4062-8b33-f125d0580152` 2025-07-01 Amendement: Amendement van het lid Piri over de mogelijkheid van gezinshereniging voor pleegkinderen
- `82771fb2-3783-45a4-8b07-fb0b7459af0e` 2025-07-01 Amendement: Amendement van het lid Piri over het schrappen van de wachttermijn voor gezinshereniging bij subsi
- `7a6a6172-a672-460b-8237-74b33488124c` 2025-07-01 Amendement: Amendement van de leden Rajkowski en Van Zanten ter vervanging van nr. 48 over een ongewenstverkla
- `77f41820-f30b-40cc-b9ec-32c658b800ec` 2025-07-01 Amendement: Amendement van het lid Podt over aanvang van de wachttermijn op het moment van rechtmatig verblijf
- `7532ea05-0eca-4d02-ade7-d1329ee64e5c` 2025-07-01 Amendement: Gewijzigd amendement van het lid Ceder ter vervanging van nr. 13 over het schrappen van de verwijt
- `727c2a86-3080-48f2-8dab-efeccc604f7a` 2025-07-01 Amendement: Amendement van het lid Bontenbal over geen inwerkingtreding vóór 12 juni 2026
- `69e4afdf-9f14-4eaf-8b03-ab237f232292` 2025-07-01 Amendement: Amendement van het lid Podt over het na drie jaar laten vervallen van de huisvestingseis
- `604eaeb7-c4f5-4072-b885-a8d73e709d68` 2025-07-01 Amendement: Gewijzigd amendement van het lid Piri ter vervanging van nr. 42 over het handhaven van de asielver
- `5d3c33f1-93ac-4699-9deb-119535796eb8` 2025-07-01 Amendement: Amendement van het lid Piri over de mogelijkheid voor nareis van meerderjarige kinderen die tot he
- `5d0c69aa-468f-41af-8419-37245ef5646a` 2025-07-01 Amendement: Amendement van het lid Ceder over het behouden van de voornemenprocedure voor kwetsbare personen
- `53907fd2-b76b-4aeb-b4a3-e24c42a21f56` 2025-07-01 Amendement: Amendement van het lid Mooiman over het uitsluiten van urgentie voor statushouders
- `48959c33-26a0-4c13-ab20-1b9856016c60` 2025-07-01 Amendement: Gewijzigd amendement van het lid Piri ter vervanging van nr. 6 over het terugdraaien van het schra
- `410d6f68-0bec-4419-a6a3-0488150c8b77` 2025-07-01 Amendement: Amendement van het lid Vondeling over het intrekken van de Wet gemeentelijke taak mogelijk maken a
- `398e5268-c38a-44e1-9a9c-4f7b59ea337a` 2025-07-01 Amendement: Gewijzigd amendement van het lid Ceder ter vervanging van nr. 19 over een evaluatie na drie jaar v
- `369c0332-2388-4442-9813-5ea9559a7653` 2025-07-01 Amendement: Amendement van het lid Podt over over nareis mogelijk maken voor ongehuwde partners
- `2c78110e-2c5f-4ef3-9dd2-8d0a9ee7b3a6` 2025-07-01 Amendement: Amendement van het lid Podt over een verblijfsvergunning voor een meereizende meerderjarige volwas
- `2b28089a-46e2-4c4d-8f84-42549aa7e8e3` 2025-07-01 Amendement: Amendement van het lid Ceder over inwerkingtreding gelijktijdig met het Asiel- en Migratiepact
- `291a852f-8528-4cf1-913d-1f9db8fede33` 2025-07-01 Amendement: Gewijzigd amendement van het lid Ceder ter vervanging van nr. 35 over gelijke voorwaarden voor nar
- `2522243d-d327-4265-bd41-f96327dca9e3` 2025-07-01 Amendement: Amendement van het lid Piri over een geldigheidsduur van 5 jaar voor de asielvergunning voor bepaa
- `146c7619-a3fa-4b7e-a84c-4ee76dd81b12` 2025-07-01 Amendement: Amendement van het lid Piri ter vervanging van nr. 6 over het aanvangen van de wachttermijn op het
- `09477bce-d992-4088-a681-4e6c7fdacf81` 2025-07-01 Amendement: Amendement van de leden Van Zanten en Rajkowski ter vervanging van nr. 22 over een maximale gevang
- `89fa7f94-0d13-4cde-8121-6e9db7481098` 2025-06-17 Motie: Motie van het lid Van Houwelingen over het terugsturen van asielzoekers naar de verantwoordelijke lidst
- `c3b594ec-2082-4b15-a06f-2fb453cc8733` 2025-06-12 Motie: Motie van de leden Vondeling en Wilders over syrische asielzoekers en Syriërs met een tijdelijke verbli
- `7cb36740-3a4f-40e5-9475-5b03b8fa0b67` 2025-06-12 Motie: Motie van de leden Boomsma en Van Zanten over met gelijkgestemde EU-landen optrekken voor een fundament
- `1e79054a-3f18-40c4-a2dc-d08ba70e0f2e` 2025-06-12 Motie: Motie van de leden Van Baarle en El Abassi over de acties van eigenrichting in Ter Apel krachtig en pub
- `d5be8547-5ba0-444e-8810-90f7f6111bb0` 2025-06-10 Motie: Motie van het lid Podt over ook kansrijke asielzoekers met potentie de mogelijkheid bieden om opgeleid 
- `8a2f8df1-2398-435e-a234-ffc222464539` 2025-06-10 Motie: Motie van het lid Eerdmans over de Spreidingswet uiterlijk op 1 februari 2026 intrekken
- `f6feb4e9-6c07-47c8-bddf-a807c415e762` 2025-05-27 Motie: Motie van het lid Ceder c.s. over arbeidsactiviteiten die verband houden met de uitoefening van openbaa
- `eb5aea82-b5dd-471f-a407-fa492c0ec486` 2025-05-27 Amendement: Nader gewijzigd amendement van het lid Saris c.s. ter vervanging van nr. 37 over het voor de Europ
- `e1a3600a-66fe-48b9-b58e-00b236656b43` 2025-05-27 Motie: Motie van de leden Ceder en Van Nispen over blauwekaarthouders verplichten hogere beroepskwalificaties 
- `d9dd578f-2ca2-4c4f-8cb8-964364708fc5` 2025-05-27 Motie: Motie van de leden Vondeling en Heutink over stoppen met gratis taxivervoer voor asielzoekers
- `d562254d-b929-4ec6-98f7-4bf6f50d9132` 2025-05-27 Amendement: Gewijzigd amendement van het lid Saris c.s. ter vervanging van nr. 28 over een verplichte arbeidsm
- `be8ec509-38a0-4977-a503-1facfefa23ad` 2025-05-27 Motie: Motie van het lid Van Zanten over de mogelijkheden onderzoeken voor een algehele tijdelijke stop op gez
- `acbf80b8-922e-436c-a9c5-5e968eac6e74` 2025-05-27 Motie: Motie van het lid Ceder over aanpassingen van lagere regelgeving ten aanzien van de kennismigrantenrege
- `abc0dc53-0e9f-4549-a4b2-acbbf79eec7e` 2025-05-27 Motie: Motie van het lid Patijn over met een onderbouwde definitie van het begrip "hoogwaardige kennis" komen
- `a2b47ae8-4ac5-4f8e-9548-7e547b39cd4e` 2025-05-27 Motie: Motie van de leden Ceder en Van Nispen over gesanctioneerde bedrijven uitzonderen van de mogelijkheid o
- `9066522d-b3ba-4cca-b5b5-8b11abf1671d` 2025-05-27 Motie: Gewijzigde motie van het lid Rajkowski over strafbaar gedrag maximaal meenemen in asielaanvragen (t.v.v
- `8f41e4a2-0ff1-4a1d-b727-c2574735aaca` 2025-05-27 Motie: Motie van het lid Piri over de Spreidingswet behouden
- `7f315dcc-bfe4-420c-a8f0-97d9abcce262` 2025-05-27 Motie: Gewijzigde motie van de leden Podt en Bontenbal over het beleid rondom de realisatie van doorstroomloca
- `7463dbc1-0a84-4ffd-b1dd-f22419337d56` 2025-05-27 Motie: Motie van het lid Podt c.s. over het inrichten van één loket voor ondernemers in Ter Apel
- `7057deeb-5ed2-484c-901c-56f9135e6b7a` 2025-05-27 Motie: Motie van het lid Vondeling over het aantal kennismigranten dat via de Europese blauwe kaart naar Neder
- `5002fb79-206d-4b01-a5f4-8e77e7bab559` 2025-05-27 Motie: Motie van het lid Boomsma over een landelijk actieplan voor jonge, alleenstaande Syrische asielzoekers 
- `37ae45c7-d68c-40cf-86b1-af775e5a4f3c` 2025-05-27 Amendement: Gewijzigd amendement van het lid Omtzigt c.s. ter vervanging van nr. 13 over evaluatie van de werk
- `2c54bf00-c328-40d0-a768-3afcf6827dbf` 2025-05-27 Motie: Gewijzigde motie van het lid Saris c.s. over de Europese blauwe kaart uitsluitend verlenen voor functie
- `1e12b51b-9981-4bc8-8385-3f1ec8d482b6` 2025-05-27 Motie: Gewijzigde motie van het lid Saris c.s. over in geval van hoge werkloosheid of andere bijzondere omstan
- `19e4ff37-950e-430c-84cb-26a499d80c62` 2025-05-27 Motie: Motie van het lid Van Zanten over asielbeslissingen in grensdetentie eerder nemen
- `163041e3-442f-4f6c-949c-1824edf9b4d2` 2025-05-27 Motie: Motie van de leden Ceder en Van Nispen over een (tijdelijk) adres als toelatingsvoorwaarde voor kaartho
- `148f65d4-38fd-4f82-8333-62809f398263` 2025-05-27 Wetgeving: Wijziging van de Vreemdelingenwet 2000 in verband met de implementatie van richtlijn (EU) 2021/1883
- `b339d196-8426-4a7d-9c32-be7b1d2f4961` 2025-04-15 Motie: Gewijzigde motie van het lid Diederik van Dijk c.s. over illegale vreemdelingen en asielzoekers onder h
- `213f4d8f-39f0-4961-a6be-b563b0e00115` 2025-04-15 Motie: Motie van de leden Heutink en Vondeling over diensthonden inzetten op routes waar asielzoekers zich str
- `0e9f1c89-ae63-48d0-91f5-78e79a43f559` 2025-04-08 Motie: Motie van het lid Mooiman over eisen dat gemeenten het verbod op de voorrang voor statushouders bij soc
- `0a2466ad-d40b-460f-93f0-0e2abc0d88f7` 2025-04-01 Motie: Motie van het lid De Vos over geen financiële vergoeding voor gemeenten voor het huisvesten van statush
- `e808714b-d36e-49e2-8928-7e45e179586a` 2025-03-25 Motie: Motie van het lid Daniëlle Jansen over een optimale beveiliging van persoonsgegevens
- `badac5f6-cfcc-40a3-b318-df50365c929d` 2025-03-25 Amendement: Gewijzigd amendement van de leden Krul en Dobbe ter vervanging van nr. 9 over een evaluatie van de
- `b07f5467-a1a2-4819-8892-560fb23cef22` 2025-03-25 Amendement: Amendement van de leden Slagt-Tichelman en White over een meldpunt voor de openbare lichamen BES
- `a8c4aa88-d2b5-45a8-bc33-82f03a9da0e3` 2025-03-25 Motie: Motie van het lid Slagt-Tichelman over de informatiepositie van zorgverleners in het buitenland verster
- `5e7f5850-d788-482a-b495-c7bbc24e40ee` 2025-03-25 Amendement: Amendement van de leden Emiel van Dijk en Vondeling over het schrappen van de bevoegdheid om straf
- `4f9c8502-ae35-4a16-a917-7989cc2eb663` 2025-03-25 Amendement: Gewijzigd amendement van het lid Kops ter vervanging van nr. 7 over het slechts na toestemming ver
- `31cba033-bd67-4601-a986-da7f57f7f41c` 2025-03-25 Wetgeving: Wijziging van de Wet veiligheid en kwaliteit lichaamsmateriaal, de Wet op de orgaandonatie en enkel
- `274d2129-2591-4b12-9161-878d223d7218` 2025-03-25 Motie: Motie van het lid Eerdmans over asielzoekers die misdrijven plegen uitzonderen van de nieuwe werkwijze 
- `00c56ff1-e190-4b4e-9fff-2de241ddbd06` 2025-03-25 Motie: Motie van de leden Slagt-Tichelman en Krul over uitspreken dat er duidelijkheid moet komen over de rati
- `00a44a6c-de0c-4fef-a111-2a33fc7a83d8` 2025-03-19 Motie: Motie van de leden Diederik van Dijk en Yeşilgöz-Zegerius over het Europese terugkeerbeleid verder aans
- `f66b1480-7f49-4ac4-89bd-3660c10bb507` 2025-02-18 Motie: Motie van de leden Ceder en Diederik van Dijk over de kwaliteit van zorg voor zwangere asielzoekers in 
- `e60c0596-0787-43bc-83c2-0ed2f143fc76` 2025-02-18 Motie: Motie van het lid Piri c.s. over de opvang van asielzoekers uit veilige landen verdelen onder meerdere 
- `a4cfd27a-c78e-4211-bee7-217b8eee3015` 2025-02-18 Motie: Motie van het lid Van Nispen over het aanmeldcentrum in Ter Apel afbouwen tot een schaal die beter past
- `5769c032-ce97-4bc7-9ba3-531d7df58516` 2025-02-18 Motie: Gewijzigde motie van het lid Podt c.s. over een betere schaderegeling voor schade veroorzaakt door over
- `440c3412-c50a-4389-a23c-66c6fab31f0b` 2025-02-18 Motie: Motie van het lid Rajkowski c.s. over overlastgevende asielzoekers van straat halen en vrijheidsbeperke
- `2df78fa2-934b-4153-97e6-610d5130d6cf` 2025-02-18 Motie: Gewijzigde motie van de leden Eerdmans en Veltman over een reisverbod voor zwartrijders van en naar Ter
- `1cf95a9e-f9f6-4a15-a876-668c97e96d85` 2025-02-18 Motie: Motie van het lid Boomsma c.s. over de asielprocedure voor asielzoekers uit veilige landen binnen twee 
- `16dd77c9-6dc4-4c87-83c1-8806a2282b3c` 2025-02-18 Motie: Motie van de leden Diederik van Dijk en Van der Plas over opties uitwerken voor het vergoeden van de in
- `033e3949-66b0-4021-bc43-db9db7f201a9` 2025-01-28 Motie: Motie van de leden Heutink en Vondeling over actief vervoersverboden voor overlastgevende asielzoekers 
- `e3a09818-5480-4dcf-8728-74de751b2d4d` 2024-12-19 Motie: Motie van de leden Vondeling en Rajkowski over inzetten op het terugvorderen van dwangsommen om asielzo
- `c3f0eb0d-78cb-47db-915f-f9f9f225dc98` 2024-12-19 Motie: Motie van het lid Lahlah over een overgangsperiode van een jaar om een plan te kunnen opstellen om de k
- `8049c7ff-f26e-4fec-8bcb-416c3fe39ebe` 2024-12-19 Motie: Motie van het lid Vondeling over stoppen met het weggeven van huizen aan statushouders ten koste van Ne
- `710b8c21-007b-43d3-82dc-39caeb5f7d83` 2024-12-19 Motie: Motie van de leden Podt en Bontenbal over het beleid rondom de realisatie van doorstroomlocaties na ove
- `ebd2d406-d4f6-4394-bae1-d2c8b1acf6b9` 2024-12-11 Motie: Motie van het lid Eerdmans over de Kamer een maandelijks overzicht sturen van onder andere het aantal a
- `31df865d-f3c8-40b9-b55e-20004647c6f3` 2024-12-10 Motie: Motie van het lid Kröger over samenwerken met de isolatie- en technieksector om actief asielzoekers te 
- `5db746b7-f294-4fb2-89fa-cc89601af6b6` 2024-12-03 Motie: Motie van de leden Van Nispen en Rajkowski over in overleg met gemeenten en werkgevers met voorstellen 
- `03385e45-13d6-4b75-8b5c-e2fb65610c5d` 2024-11-19 Motie: Motie van het lid Eerdmans over de Spreidingswet zo snel mogelijk intrekken
- `fe5f93e8-d5a2-4b41-83ff-24b25574d394` 2024-11-12 Motie: Motie van de leden Bontenbal en Rajkowski over in alle internationale overeenkomsten afspraken opnemen 
- `f7347a3a-fec2-4a80-98c6-a864f72b044b` 2024-11-12 Motie: Motie van het lid Teunissen c.s. over afzien van de voorgenomen uitsluiting van ongehuwde partners voor
- `f0c72e8f-6b38-4072-bd3e-53e664745898` 2024-11-12 Motie: Motie van de leden Van Zanten en Boomsma over asielprocedures stopzetten en verblijfsvergunningen voor 
- `afd28f35-966e-436f-809b-96379c28de8e` 2024-11-12 Motie: Motie van het lid Van Nispen over de Spreidingswet niet intrekken en zorgen voor meer opvang in de rijk
- `5df22612-cc1d-4eb2-9ca3-5bd0b8bfaac9` 2024-11-12 Motie: Motie van het lid Van Nispen over praktische en juridische belemmeringen wegnemen om ervoor te zorgen d
- `3365d7ed-ddcb-44fb-b27f-5480dab294d5` 2024-11-12 Motie: Motie van de leden Van Baarle en Podt over zo snel mogelijk tot duidelijkheid komen over hoe de versnel
- `17d7b8c1-0b9b-41be-8f74-6d3dd7392986` 2024-11-12 Motie: Gewijzigde motie van de leden Boomsma en Van Zanten over het stimuleren van woningdelen bij alleenstaan
- `2d2ed535-0d13-465b-960b-2a295c97f3c9` 2024-10-15 Motie: Motie van het lid Eerdmans over 1 november 2032 als einddatum van de opvang van asielzoekers in het voo
- `c54c6bed-3b18-4112-8fe9-e203dbc47264` 2024-10-09 Motie: Motie van de leden Boomsma en Rajkowski over samen met gelijkgestemde lidstaten inzetten op het realise
- `349489c9-7f39-4e04-9efc-bb3fa62ae022` 2024-10-09 Motie: Motie van de leden Diederik van Dijk en Eerdmans over bij overleggen over de uitwerking van de verdeels
- `ef9105bb-deab-4566-a718-c74d330154bf` 2024-10-01 Motie: Motie van het lid Van Nispen over de opvang voor uitgeprocedeerde asielzoekers pas beëindigen zodra de 
- `e6d33632-9d8a-453b-a49c-8207c7cb4f56` 2024-10-01 Motie: Motie van het lid Eerdmans over garanderen dat geen van de asielzoekers op de Top X-lijst in aanmerking
- `9dbf5934-27b9-481f-afef-a5514cf7c649` 2024-10-01 Motie: Motie van het lid Eerdmans over de wettelijke taakstellingen voor gemeenten voor de huisvesting van sta
- `68a6c686-ef6f-4463-a161-29299ef9a7c2` 2024-10-01 Motie: Motie van het lid Rajkowski over nog voor het kerstreces (wets)voorstellen naar de Kamer sturen aangaan
- `519e6cb7-4cc4-4f6b-a0fa-10db20202ebf` 2024-10-01 Motie: Motie van het lid Podt over de uitzonderingsbepaling van de Vreemdelingenwet niet in werking stellen vo
- `317ce333-95fc-4195-8b95-90b9b3931862` 2024-10-01 Motie: Motie van het lid Van Nispen over de mogelijkheden voor asielzoekers om betaald werk te verrichten verr
- `198c52be-c4af-412c-ae26-1ad6800498b3` 2024-10-01 Motie: Motie van het lid Piri over extra opvangplekken om Ter Apel te ontlasten
- `9581f79c-40ff-4b59-80e3-fed717f4b1eb` 2024-09-24 Wetgeving: Wijziging van de Vreemdelingenwet 2000 teneinde te voorzien in een grondslag voor het gebruik van b
- `3e385bd0-e58e-4c7c-aebe-95c1a5d5f7de` 2024-09-24 Amendement: Amendement van het lid Van Zanten over een bewaartermijn van 48 uur
- `71851fe9-53a6-4685-85ce-fff91aed285f` 2024-09-19 Motie: Motie van het lid Dijk over met voorstellen komen zodat ook rijkere buurten in ons land meer bijdragen 
- `5938b670-b1d9-4f86-aa2e-b8cc05b574f3` 2024-09-19 Motie: Motie van het lid Timmermans c.s. over afzien van het voornemen om artikel 111 van de Vreemdelingwet in
- `ef1e3c34-918d-49d9-8dfe-ec4a185cf86d` 2024-07-04 Motie: Motie van het lid Bontenbal c.s. over het intrekken van de spreidingswet pas in gang zetten wanneer de 
- `eaf147cc-6cf0-4299-b988-60cfdeff8535` 2024-06-25 Wetgeving: Wijziging van de Vreemdelingenwet 2000 teneinde te voorzien in herziening van de regels voor niet t
- `eab052a0-5680-43db-9370-1ac547e2ebd9` 2024-06-25 Amendement: Amendement van het lid Ceder over een evaluatie na drie jaar
- `e34d8253-5c88-4868-a7d2-b76c6b48d5e2` 2024-06-25 Amendement: Amendement van de leden Hirsch en Dobbe over het voor 10% toerekenen aan het ODA-budget van de kos
- `e20c806c-bdbe-4e8d-85cd-af132e0b6c79` 2024-06-25 Amendement: Gewijzigd amendement van het lid Koekkoek ter vervanging van nr. 8 over het na drie jaar herinvoer
- `c9612fda-0e1e-4fe7-992c-5274251feb03` 2024-06-25 Motie: Motie van het lid Van Nispen over de bedragen in kaart brengen die momenteel worden betaald aan crisisn
- `a6ffcd32-9129-4a97-9bd7-9ac39fd001cf` 2024-06-25 Motie: Motie van de leden Hirsch en Dobbe over de toerekening van eerstejaarsopvang van asielzoekers aan ODA-m
- `84d5264b-4858-484a-a288-090092f68b20` 2024-06-25 Motie: Motie van de leden Van Nispen en Mutluer over met spoed werk maken van de aanbevelingen van de Inspecti
- `45a14777-c9be-447e-a91b-015badc8cd20` 2024-06-25 Motie: Gewijzigde motie van het lid Bontenbal c.s. over de verblijfsregeling voor ongedocumenteerde Surinamers
- `1f75f9bb-7e51-40be-9686-3d7c9a6f963d` 2024-06-25 Motie: Motie van het lid Diederik van Dijk c.s. over verkennen hoe andere lidstaten invulling geven aan het be
- `6387cdc3-2179-44ad-9574-45c21c5f79b0` 2024-06-11 Motie: Motie van het lid Ceder over de wachttijd voor asielzoekers voor toetreding tot de arbeidsmarkt verkort
- `5ea5d13f-670f-4f66-8915-cfb663d084ab` 2024-06-11 Motie: Gewijzigde motie van de leden Becker en Flach over asielzoekers waarbij het niet waarschijnlijk is dat 
- `173a5134-b50c-4594-855b-311e67014df3` 2024-05-22 Motie: Motie van het lid Eerdmans over uitspreken dat de Spreidingswet vóór 1 november van dit jaar ingetrokke
- `dafd0800-f2ac-4590-9db0-b908a4dcba79` 2024-04-23 Motie: Motie van het lid Koekkoek c.s. over zich bij de uitvoering van de wet conformeren aan de Gezinsherenig
- `d3d762c1-ecf4-4561-be38-384bfa32c60a` 2024-04-23 Motie: Motie van het lid Podt over vanaf 2025 financieringsafspraken vastleggen voor een minimumbezetting bij 
- `c8ffc65b-57b5-4013-bea6-6e332f712cd5` 2024-04-23 Amendement: Amendement van het lid Keijzer over het niet opnemen van de bepaling over de verschoonbare termijn
- `b8f95160-ef35-4106-8d1e-18455cf6614f` 2024-04-23 Wetgeving: Wijziging van de Vreemdelingenwet 2000 in verband met verlenging van de beslistermijnen in asiel- e
- `af3bc909-699e-483e-abe1-830ae14489d8` 2024-04-23 Amendement: Amendement van het lid Van Nispen c.s. ter vervanging van nr. 11 over een horizonbepaling voor de 
- `a7c1fa0c-afa4-4bc5-9d8a-985f56d780d2` 2024-04-23 Amendement: Amendement van het lid Koekkoek c.s. ter vervanging van nr. 10 over een begrenzing van de verlengi
- `38d946e2-97f4-49c0-b36f-0db4df4f9210` 2024-04-23 Motie: Motie van de leden Diederik van Dijk en Brekelmans over maatregelen treffen om het no-showpercentage bi
- `2c369961-34ed-4b9b-9119-4e4693831b26` 2024-04-23 Motie: Motie van het lid Van Nispen over een plan van aanpak voor het verkorten van beslistermijnen in asiel- 
- `20ebc961-f44c-493d-9dc4-2f3c63b5e6f6` 2024-04-23 Motie: Motie van het lid Koekkoek c.s. over het wetsvoorstel Wijziging van de Vreemdelingenwet 2000 onderwerpe
- `164d717d-2113-4105-ab43-dc8786347c27` 2024-04-23 Amendement: Amendement van de leden Ceder en Koekkoek over concretisering van de verlengingsgrond
- `27bf52c4-1511-4d44-bfd0-161380b73324` 2024-04-09 Motie: Motie van het lid Eerdmans over afkopen in plaats van opvangen in geval van herverdeling van asielzoeke
- `638ca558-15e3-4c9d-aadc-8e61efcb51c7` 2024-04-02 Motie: Motie van de leden Brekelmans en Keijzer over zo snel mogelijk een juridische of praktische oplossing v
- `e0355025-73a7-4cc3-b0e2-3a565a90c2e2` 2024-02-15 Motie: Motie van het lid Eerdmans over uitspreken dat dwang richting gemeenten om asielzoekers op te vangen on
- `d82132d5-a0e7-43f7-b7f0-ab5c0e2b6aab` 2024-02-15 Motie: Motie van het lid Eerdmans over de spreidingswet zo snel mogelijk intrekken
- `c3ace92b-d847-46cc-b67c-fd7f953aaf8f` 2024-02-15 Motie: Motie van het lid Diederik van Dijk over zich op Europees niveau inzetten om bevolkingsdichtheid mee te
- `9cf97218-77f2-474e-ab1e-871050804953` 2024-02-15 Motie: Motie van het lid Piri over bij het realiseren van doorstroomlocaties zo veel mogelijk rekening houden 
- `82c450c8-c98c-4d96-9805-733c6ac0b651` 2024-02-15 Motie: Motie van het lid Podt over voorlichting aan werkgevers in gemeenten met asielopvang over de mogelijkhe
- `4dc904c7-a8db-427d-b11e-277fe955a984` 2024-02-15 Motie: Motie van het lid Piri over vóór uitbreiding van de pbl-locaties garanderen dat discriminatoire en onre
- `fc6f1b9d-b8a9-405c-a2e8-5ded2e6531a1` 2024-01-23 Motie: Motie van het lid Podt c.s. over nooit een verblijfsvergunning weigeren als de aanvrager nooit in het l
- `e4a3646b-8a02-4a9d-ad62-35b4870490d8` 2024-01-23 Motie: Motie van de leden Koekkoek en Podt over alleen zeer ernstige misdrijven laten meewegen bij de toekenni
- `b63c6e43-ed41-4369-9560-6550e59df523` 2024-01-23 Amendement: Amendement van het lid Diederik van Dijk over het invoegen van een evaluatiebepaling
- `4dd8057b-cf65-448f-9c45-1236e24dd4cd` 2024-01-23 Motie: Motie van het lid Diederik van Dijk c.s. over mogelijkheden verkennen om antisemitisme als weigerings- 
- `4821e82a-bb86-43e9-8f41-34d1d7a62d07` 2024-01-23 Wetgeving: Wijziging van de Vreemdelingenwet 2000 in verband met aanscherping van het openbare ordebeleid voor
- `300765d3-2095-4e58-b608-8baec69a95b4` 2024-01-23 Amendement: Amendement van het lid Podt over het handhaven van de eis van een gevangenisstraf van ten minste z
- `05f3a931-4b3a-4b78-aa6f-a371616d10b3` 2024-01-23 Motie: Motie van de leden Podt en Koekkoek over het gat tussen beleid en praktijk dichten ten aanzien van vree
- `03ffcfe1-b20f-4acc-9371-b5c9fa297ded` 2024-01-23 Motie: Motie van het lid Brekelmans over onderzoeken in hoeverre binnen de relevante juridische kaders de glij
- `50c510fc-2b79-449e-ad49-72aba8785224` 2023-12-21 Motie: Gewijzigde motie van het lid Keijzer over bezien of marechausseecapaciteit prioritair ter beschikking k
- `394dddd3-b98a-4f3b-b51b-eec36922d66c` 2023-12-21 Motie: Motie van de leden Koekkoek en Ceder over de belangen van het kind meenemen als criterium in het plaats
- `a3cbfa73-efa7-46f4-bdd2-1d6268bf282b` 2023-12-14 Motie: Gewijzigde motie van het lid Yeşilgöz-Zegerius c.s. over de wens uitspreken dat voor de duur van de for
- `0eea3a87-b3e7-4016-a2a3-bcdb327c2646` 2023-12-13 Motie: Motie van het lid Eerdmans over uitspreken dat het kabinet de Spreidingswet moet intrekken
- `80f9c8ab-4063-4564-8f58-1992ffdeae2a` 2023-10-24 Amendement: Gewijzigd amendement van het lid Kathmann ter vervanging van nr. 53 over middelen voor extra meedo
- `7e461243-7e7a-47a8-990a-c01c6be16615` 2023-10-24 Motie: Motie van het lid Kops over geen voorrang meer geven aan statushouders bij de toewijzing van woonruimte
- `f6a88682-4263-4a6b-817d-9deb2a82353b` 2023-10-10 Motie: Motie van het lid Eerdmans over het asielbeleid stringenter maken op terreinen waar de EU-richtlijnen d
- `f3bfa2fd-821d-426c-be0d-31c03a1be02b` 2023-10-10 Motie: Motie van het lid Eerdmans over uitspreken dat een volgend kabinet werk moet maken van een zeer aanzien
- `e5b02b66-b4dc-4129-9206-38f1ca0bdd93` 2023-10-10 Motie: Motie van het lid Van der Plas over investeringen in de gemeente Westerwolde en financiële compensatie 
- `e4d52399-2781-48a7-903a-5f4a62fb9c41` 2023-10-10 Motie: Motie van het lid Jasper van Dijk over onderzoeken hoe het onderscheid tussen kansarme en kansrijke asi
- `d4fdd59c-3171-45f9-91ec-d09c2b8a3e20` 2023-10-10 Motie: Motie van het lid Piri c.s. over het zo snel mogelijk inzetten van geschikt leegstaand maatschappelijk 
- `cf98ec39-b76e-4634-a27a-7bd030f79cdb` 2023-10-10 Motie: Gewijzigde motie van de leden Van Haga en Smolders over eventuele statushouders niet automatisch meer e
- `c464acff-179e-495c-b5f8-89c16bd7ed0f` 2023-10-10 Motie: Motie van de leden Van Haga en Smolders over de Dublinafspraken in ere herstellen
- `c44af798-cc13-4cbd-ab4b-4ea1cd2b8ce0` 2023-10-10 Motie: Motie van de leden Van den Brink en Brekelmans over zorgen dat de IND minder vaak en snel het voordeel 
- `b9c204aa-8601-4871-bd5d-a741207d7217` 2023-10-10 Motie: Motie van de leden Van Haga en Smolders over illegaliteit strafbaar maken en illegale vreemdelingen ter
- `a901fef0-85ce-4dce-8dc1-62479597d345` 2023-10-10 Wetgeving: Regels inzake een wettelijke taak van gemeenten om opvangvoorzieningen voor asielzoekers mogelijk t
- `a855d496-0fc2-4a7e-93f1-c6637121855a` 2023-10-10 Motie: Motie van het lid Bisschop over het uitwerken van verschillende beleidsvarianten voor een bovengrens aa
- `a6fdae4b-c5ef-4442-9afa-578a5c439c23` 2023-10-10 Motie: Motie van het lid Ceder over een escalatieladder opstellen waarbij registratie van asielzoekers in cris
- `a6733587-0819-41ce-9b59-3410c3108b0b` 2023-10-10 Motie: Motie van het lid Piri c.s. over in de AMvB uitwerken dat volwaardige aanmeldcentra eerlijk worden vers
- `a129755b-74d5-4342-bb83-960a50f8bf6b` 2023-10-10 Motie: Motie van de leden Van Haga en Smolders over voorstellen voor hoe mensensmokkelaars en ngo's die illega
- `99035bae-a567-4318-96a4-8e1bb6b4bb2f` 2023-10-10 Motie: Motie van de leden Brekelmans en Van den Brink over het versoberen van de opvang en voorzieningen voor 
- `927e525e-e895-45cf-a528-dcccdde09576` 2023-10-10 Motie: Gewijzigde motie van de leden Van den Brink en Brekelmans over strenger toetsen of alleenstaande minder
- `8c9a76a2-880b-4119-9ded-86d4a0937862` 2023-10-10 Motie: Motie van de leden Van Haga en Smolders over veiligelanders per direct uitzetten
- `701a3a9f-2f4b-47d6-8e52-ed29fe8a151b` 2023-10-10 Motie: Motie van de leden Koekkoek en Podt over gemeenten stimuleren om voor minimaal tien jaar te voorzien in
- `6b4f6652-5b0c-45bf-a3d6-5dfec390b3d2` 2023-10-10 Motie: Motie van de leden Van Haga en Smolders over het grenstoezicht intensiveren en samenwerken met omliggen
- `629af164-495f-459a-90f2-2c6796226c76` 2023-10-10 Motie: Motie van de leden Brekelmans en Van den Brink over werkinstructies en interne informatieberichten niet
- `5c885565-8d6a-444a-9876-5aa743626148` 2023-10-10 Motie: Motie van het lid Piri c.s. over asielzoekers zo veel mogelijk opvangen in de gemeente en/of regio waar
- `5bf53c02-6d68-4a2f-8bab-750a932737a0` 2023-10-10 Motie: Motie van de leden Brekelmans en Van den Brink over het uitlezen van mobiele telefoons ook gebruiken vo
- `4fcf1b95-7b26-41b3-a0bd-c3f8b1730570` 2023-10-10 Motie: Motie van de leden Ceder en Bisschop over het COA maatschappelijke organisaties, kerken en vrijwilliger
- `48603a76-f566-433f-9a47-93a425f7c744` 2023-10-10 Motie: Motie van het lid Van der Plas over de oproep van de Britse minister Braverman ondersteunen om verdrage
- `3f3fb979-401a-4547-95f7-e99d5a007661` 2023-10-10 Motie: Motie van de leden Podt en Piri over voorkomen dat doelgroepeisen worden gesteld
- `39e741a4-1517-41c9-9707-2cbba00eb001` 2023-10-10 Motie: Motie van het lid Markuszower over gemeenten nooit dwingen tot het opvangen van asielzoekers
- `39246bb7-f0c4-4296-bc68-f7c6c638664d` 2023-10-10 Motie: Motie van het lid Eerdmans over geen enkele dwang richting gemeenten die geen asielopvang op hun grondg
- `36233c6a-37b2-45d1-a436-37954431af4c` 2023-10-10 Motie: Motie van de leden Van Haga en Smolders over het Vluchtelingenverdrag uit 1951 opzeggen
- `33d3a28e-51b5-44cf-be94-36911fe8d99d` 2023-10-10 Motie: Motie van het lid Eerdmans over uitspreken dat asielopvang door gemeenten altijd op basis van vrijwilli
- `2d5827d7-aaed-43c8-94ea-3268f7a160ef` 2023-10-10 Motie: Motie van de leden Brekelmans en Van den Brink over het afschaffen van schriftelijk horen voor kansrijk
- `250001b9-8af8-4e49-9fbb-4b112919db86` 2023-10-10 Motie: Motie van het lid Kathmann over uniforme afspraken over de aanvraag en toekenning van toeslagen aan sta
- `200b6f57-2a83-4ef9-b81e-b18a207058e7` 2023-10-10 Motie: Motie van de leden Markuszower en Wilders over het invoeren van een asielstop
- `03506674-67ab-49aa-852e-cfa98bb88cb5` 2023-10-10 Motie: Motie van de leden Koekkoek en Ceder over rekening houden met de belangen van kwetsbare groepen bij het
- `fefe746e-2ce0-4161-b137-c96a4e511660` 2023-10-03 Amendement: Amendement van het lid Brekelmans over het vaststellen bij amvb van een maximum aantal beschikbaar
- `f8cba5e4-5eed-4095-8078-b593001ae17d` 2023-10-03 Amendement: Amendement van het lid Van der Plas over het uitzonderen van voorrang voor vergunninghouders in de
- `eeb8f14c-2e8e-4faf-a6e9-142cd157a558` 2023-10-03 Amendement: Amendement van het lid Jasper van Dijk over het schrappen van de financiële prikkels voor asielopv
- `d82caa1d-25d6-4a78-9a34-82594a0caa82` 2023-10-03 Amendement: Nader gewijzigd amendement van het lid Jasper van Dijk ter vervanging van nr. 74 over een verdelin
- `d0299d8b-294c-4e15-bece-ecbb086e38c5` 2023-10-03 Amendement: Amendement van de leden Ceder en Koekkoek over het interbestuurlijk toezicht bij de Minister van J
- `d0258be3-5b37-4f0d-83ce-0dc519731d52` 2023-10-03 Amendement: Gewijzigd amendement van het lid Van den Brink c.s. ter vervanging van nr. 17 over het verlengen v
- `b929521d-244a-4fb3-bcf4-6fa5fbc99b5d` 2023-10-03 Amendement: Amendement van het lid Brekelmans over het laten vervallen van de wet na twee jaar
- `98470b8a-8c12-4dab-ae97-f5e6b9940467` 2023-10-03 Amendement: Amendement van de leden Bisschop en Ceder ter vervanging van nr. 26 over de mogelijkheid van een f
- `83a2249b-4332-452f-b0e8-0e1bf8808d25` 2023-10-03 Amendement: Amendement van het lid Bisschop over het op verzoek van het college van B&W zelf exploiteren van e
- `7ae5cf27-09a6-4cb1-8dd7-89d9bd1110c1` 2023-10-03 Amendement: Amendement van het lid Van der Plas over een maximum beschikbaar te stellen opvangplaatsen
- `738a8320-6de2-4cc3-9508-980bcb14c599` 2023-10-03 Amendement: Amendement van het lid Jasper van Dijk over een maximumgrootte van 300 opvangplaatsen voor nieuwe 
- `493acc6a-178b-4b95-9bc2-eb84eced7ef8` 2023-10-03 Amendement: Amendement van het lid Brekelmans over het laten vervallen van de wet na één jaar
- `11019ae2-4f3a-4d8b-9836-8e725891aa0b` 2023-10-03 Amendement: Amendement van het lid Van der Plas over het schrappen van de wettelijke taak voor gemeenten bij a
- `109c8c7e-4d4a-41e8-abdb-cbc55648308e` 2023-10-03 Amendement: Amendement van het lid Bisschop over het dekken van alle kosten voor ter beschikking gestelde opva
- `0efc18f9-4f8f-4933-a803-ee72c264f48f` 2023-10-03 Amendement: Amendement van het lid Koekkoek c.s. ter vervanging van nr. 30 over het sterker verankeren van de 
- `024a0bd7-63ca-480a-b3b5-407c3a1d0a67` 2023-09-21 Motie: Motie van het lid Van Haga c.s. over asielaanvragen niet in behandeling nemen als asielzoekers via een 
- `e13c9a23-5782-4e15-a100-23e68b16d924` 2023-07-10 Motie: Motie van het lid Van Haga over uitspreken dat de spreidingswet niet in behandeling wordt genomen
- `f860862e-3531-4cd9-b84c-afcf1de9bd87` 2023-07-06 Motie: Motie van het lid Van der Plas over in en rondom asielzoekerscentra meer veiligheidspersoneel inzetten 
- `de193477-569e-43e1-9dc6-1f4937b51467` 2023-07-06 Motie: Motie van de leden Mutluer en Piri over onderzoeken of een status aparte in de Politiewet voor de gemee
- `c31dd33c-f35c-4f1e-9437-c9835dded183` 2023-07-06 Amendement: Amendement van het lid Van der Lee c.s. over het maximeren van de bijdrage aan eerstejaarsopvang u
- `b1229813-fa6e-4f2a-826c-7b8c50434cc6` 2023-07-06 Motie: Motie van het lid Koekkoek over geen aanpassingen maken in de gezinshereniging van oorlogsvluchtelingen
- `9ee8c7f1-d1d3-49d2-82a7-0ba20379db44` 2023-07-06 Motie: Motie van het lid Eerdmans over de rechtsbijstand voor asielzoekers voorafgaand aan en tijdens de proce
- `723720bf-65fa-47e4-8bea-1f20b598a047` 2023-07-06 Motie: Gewijzigde motie van het lid Van der Plas over in overleg treden met de minister van J&V om alle overla
- `2897e0bd-5c8d-4a3f-b25c-dcf8cdadbe3c` 2023-07-06 Motie: Motie van het lid Podt c.s. over de Kamer voor de behandeling van de spreidingswet informeren over afsp
- `c18131e2-5dcb-4e6f-8837-59bf0a6452af` 2023-07-04 Motie: Motie van het lid Paternotte c.s. over in samenwerking met het COA onderzoeken hoe medezeggenschap van 
- `7d657c7b-790b-4527-9d4e-fc9feea91d02` 2023-07-04 Motie: Motie van de leden Futselaar en Ceder over spoedinschrijving in de BRP structureel mogelijk maken voor 
- `60137db7-98bd-456b-bba2-9acf77f49b01` 2023-07-04 Motie: Motie van de leden Paternotte en Kröger over investeren in asielzoekerscentra met open deuren en contac
- `3ba91428-ab9f-4f7b-81ed-22f26c51ef05` 2023-07-04 Motie: Motie van het lid Kröger over geen onderscheid maken tussen groepen asielzoekers bij toegang tot de arb
- `2a14bff6-e408-4a1b-b593-9eac5a307d5b` 2023-07-04 Motie: Motie van het lid Kröger over meer vrijheid voor het COA bij de inzet van beschikbare middelen om zo ve
- `ad1a66a3-7acc-4e7f-924c-da877786d512` 2023-06-27 Motie: Motie van het lid De Graaf over de te verwachten sociaal-economische gotspe en het bestuurlijk potsierl
- `2bb850c9-fe27-4818-9057-bccf615c05db` 2023-06-13 Motie: Motie van het lid Stoffer over onderzoek naar een vooraf bepaalde ondergrens om ontwikkelingshulp langj
- `64a672de-58c1-411d-844c-92967eb6272e` 2023-06-07 Motie: Motie van de leden Brekelmans en Van den Brink over een eventueel bandencriterium zodanig formuleren in
- `1dda26ca-3ed3-4f60-8e9e-32e1e47f8d13` 2023-06-06 Motie: Motie van de leden Westerveld en Van Meenen over een regeling om voor vluchtelingstudenten en jongeren 
- `c3241522-a315-4832-ad11-b2f0ee7fdd03` 2023-02-14 Motie: Motie van het lid Markuszower over stoppen met het binnenlaten van asielzoekers die parasiteren op onze
- `4f8fc306-575e-4148-b333-7d76efa8b7ac` 2023-02-14 Motie: Motie van de leden Stoffer en Bisschop over in EU-verband voorstellen doen voor een concrete "wortel en
- `12284f61-159d-401f-a326-e905152b3083` 2023-02-14 Motie: Motie van de leden Kröger en Piri over de Kamer informeren over de kosten van de nareismaatregel die do
- `11bcc0a3-e03c-42ad-b751-d6aed4447d3e` 2023-02-09 Motie: Nader gewijzigde motie van het lid Van der Plas c.s. over de mogelijkheid onderzoeken om voorwaarden te
- `deb89fe3-44e7-4075-b368-b4104d484b52` 2022-12-22 Motie: Motie van het lid Kröger c.s. over met onmiddellijke ingang de toepassing van de nareismaatregel opscho
- `8cef18d6-7891-4b45-a996-62044bd80a3a` 2022-12-22 Motie: Motie van het lid Van Haga over een asielquotum invoeren waarbij er een maximum wordt gesteld aan het a
- `79436a92-e7bb-4c64-9f36-b323bad49641` 2022-12-22 Motie: Motie van het lid Markuszower over alle asielzoekers die over land naar Nederland komen tegenhouden en 
- `503df0a9-9d88-4377-9813-0773ddbeb322` 2022-12-22 Motie: Motie van het lid Jasper van Dijk c.s. over instellen van een vertrekmoratorium voor zes maanden voor I
- `0332a7c8-0307-41c5-9624-cee814f3359b` 2022-12-22 Motie: Gewijzigde motie van de leden Kuzu en Jasper van Dijk over de Kamer voor 27 december 18.00 uur informer
- `b17353c0-ca68-4f76-bd43-7f34b2abb16d` 2022-12-20 Motie: Motie van het lid Agema over geen voorrang voor statushouders boven daklozen bij het toewijzen van een 
- `efd47079-bb55-4154-b596-d6fabbb93d3a` 2022-12-08 Amendement: Amendement Brekelmans over middelen voor informatiecampagnes in relatie tot irreguliere migratie
- `4d715697-74fe-4557-b70a-b7bed24d99f4` 2022-12-08 Amendement: Amendement van het lid Ceder c.s. over de programmaonderdelen ‘NT2 aan kansrijke asielzoekers’ en 
- `1ecf9554-e74f-444e-a5a7-4c19c53e14ee` 2022-12-07 Motie: Motie van de leden Dassen en Koekkoek over steun betuigen voor een 'Substitute Impact Assesment' waarbi
- `7be45d00-af43-4582-9baa-139132bfdf24` 2022-11-29 Motie: Motie van het lid Ceder over het optimaal benutten van de kansen die de toekomstige spreidingswet biedt
- `785f6813-7c61-4f16-8829-cd865645c73b` 2022-11-29 Motie: Motie van het lid Aartsen over het bevorderen van de arbeidsparticipatie van statushouders door het bre
- `a8e29eb5-413d-4caf-ab1d-6f6641a343bb` 2022-11-22 Motie: Motie van het lid Kops over onmiddellijk afschaffen van de voorrang voor statushouders bij de toewijzin
- `714ac9eb-3f1f-46f0-9652-49f03ad1fd8e` 2022-11-22 Motie: Motie van de leden Podt en Ceder over zorg dragen voor een "warme overdracht" van asielzoekers zodat zi
- `47ef8239-49a2-40fa-81d2-233090e98646` 2022-11-22 Motie: Motie van de leden Jasper van Dijk en Peters over een plan van aanpak om statushouders van werk te voor
- `2539e4cd-450b-438d-baba-274e688b63fe` 2022-11-22 Motie: Motie van de leden Jasper van Dijk en Piri over een vertrekmoratorium voor Iraanse asielzoekers voor ze
- `22e9e18c-9b96-4bca-96a5-2d91a2cdb1f4` 2022-11-22 Motie: Motie van het lid Kuzu over geen instroombeperkende maatregelen nemen die in strijd zijn met het intern
- `c4185dab-174a-43f8-8e0f-4c66b43e9886` 2022-11-10 Motie: Motie van de leden Alkaya en Maatoug over huishoudens die statushouders of ontheemden opvangen, ongeach
- `b1ca4a65-a4d3-47de-932a-13cdd6a6b881` 2022-11-08 Motie: Motie van het lid Wilders over het bevoordelen van asielzoekers stoppen en Nederlanders op één zetten
- `9ef1079c-2521-4a9f-8058-d6bdc6250d47` 2022-10-18 Motie: Motie van het lid Kops over geen voorrang meer geven aan statushouders, maar Nederlanders met voorrang 
- `35f73749-e0e4-43df-a617-bec02fab5336` 2022-10-18 Motie: Motie van de leden Kops en Wilders over maatregelen tegen statushouders die na het verkrijgen van een w
- `11b371d9-02e5-4782-a66c-87549dff1e02` 2022-10-18 Motie: Motie van het lid Kops over het afschaffen van de vergoeding die statushouders ontvangen om hun woning 
- `bce8f839-a518-45eb-9ad8-e9a57d32aa23` 2022-10-12 Motie: Motie van het lid Podt c.s. over alles op alles zetten om te zorgen dat voor het herfstreces alle kinde
- `9baadd09-7af6-4a45-b7e2-22cd9747a8fa` 2022-10-12 Motie: Gewijzigde motie van het lid Kuzu over bij de Europese Commissie verbetervoorstellen doen voor het unif
- `83a34bea-e79a-411b-b651-35f5723a0682` 2022-10-12 Motie: Motie van de leden Kröger en Piri over het wetsvoorstel over een afdwingbare wettelijke taak voor gemee
- `fcd48156-0303-411d-b1aa-79fbab844427` 2022-09-13 Motie: Motie van het lid Jasper van Dijk over niet langer één specifieke plaats verplichten tot vestiging van 
- `c9201e7c-e590-4695-a62a-a085be9a103b` 2022-09-13 Motie: Motie van het lid Bisschop over verkennen hoe het aantal asielaanvragen per asielzoeker kan worden bepe
- `afc75173-d61a-4db9-9569-d738f350f19c` 2022-09-13 Motie: Motie van de leden Markuszower en Wilders over maatregelen om de asielinstroom te beperken en de uitstr
- `806f8e53-48ab-4031-8204-f2783a99d575` 2022-09-13 Motie: Motie van de leden Van Haga en Eerdmans over statushouders geen voorrang meer geven op sociale woningen
- `758aa46c-2324-4b01-ba47-2cd8582873ed` 2022-09-13 Motie: Motie van het lid Van der Plas over onderzoeken of Lelystad Airport kan worden ingezet voor een geslote
- `115c9326-1422-48c2-b406-c518a61f8689` 2022-09-13 Motie: Motie van de leden Kröger en Piri over de Raad van State om spoedadvies vragen inzake de tijdelijke bep
- `016e3018-8b8d-4c4c-ba99-08467cdd3293` 2022-09-13 Motie: Motie van het lid Teunissen over bij de heroriëntatie op het asielbeleid niet tornen aan de rechten van
- `eeaa1a80-8412-4bc1-8d13-c26efe3b13ab` 2022-07-07 Motie: Motie van het lid Kuzu over in gesprek gaan met gemeenten om de niet-benutte opvangplaatsen voor Oekraï
- `c06cc84a-1e59-4b99-aed5-65f7166c7242` 2022-07-07 Motie: Motie van het lid Van Haga over gemeenten niet dwingen om asielzoekers op te vangen
- `9d4f87bd-074a-489e-8c61-0018be5d05c8` 2022-07-07 Motie: Motie van het lid Stoffer over afzien van dwang bij de opvang van Oekraïense vluchtelingen en reguliere
- `68094e36-ba2b-4219-92c4-0060ef5bcb98` 2022-07-07 Motie: Motie van het lid Van Haga over topprioriteit maken van het uitzetten van uitgeprocedeerde asielzoekers
- `446bfcae-5329-4c2d-b90c-d9818e12fdbc` 2022-07-07 Motie: Motie van het lid Kröger over de opvang van ontheemde Oekraïners en asielzoekers in samenhang bezien
- `25f04657-8024-4bf0-a9f4-1c93fb54f1b8` 2022-07-07 Motie: Motie van het lid Van der Plas over een onderzoek starten naar de mogelijkheid om Lelystad Airport in t
- `9071d264-4ad4-4924-a5ec-97736a76e80f` 2022-06-28 Motie: Motie van het lid Peter de Groot over onderzoeken welke voorraad nodig is voor het huisvesten van statu
- `77eb3d37-1bed-4d92-935e-94faf8c14880` 2022-06-28 Motie: Motie van het lid Eerdmans over de verplichting voor gemeenten om statushouders te huisvesten en de bij
- `1d7d4cda-f58b-4f87-8e14-d5b573cc76a3` 2022-06-28 Motie: Motie van het lid Eerdmans over gemeenten niet dwingen om asielzoekers op te vangen
- `91e91559-ebc4-4490-af81-e3d69dc3d1f0` 2022-05-10 Motie: Motie van de leden Markuszower en Wilders over nooit dwang bij de opvang van asielzoekers
- `75e98dca-63d8-40ed-b409-27a19f8f9d34` 2022-05-10 Motie: Motie van het lid Jansen over het schrappen van de verplichting voor gemeenten om asielszoekers te huis
- `21cff794-621a-40a9-860e-e4e1833ee5b7` 2022-05-10 Motie: Motie van het lid Jasper van Dijk over het verhogen van de politie-inzet rondom Ter Apel
- `0cab5ad8-4201-4ba4-b341-71fb540e95a3` 2022-05-10 Motie: Motie van het lid Brekelmans c.s. over de uitspraak van de Raad van State over gezinshereniging alleen 
- `ec97fd47-5dd7-47b2-8934-8ce8a387e6ec` 2022-04-12 Motie: Motie van het lid Eerdmans over afzien van een dwingend instrumentarium voor de opvang van asielzoekers
- `da2ece82-ea95-46f9-9178-a256877ced3e` 2022-02-02 Motie: Motie van de leden Markuszower en Wilders over de Nederlandse grenzen sluiten voor asielzoekers en immi
- `e9a6b93e-cae0-4c1d-b16a-7b0b92b6b913` 2022-01-19 Motie: Motie van het lid Eerdmans over gemeenten niet dwingen asielzoekers op te vangen
- `6db774ab-8ba4-405c-85d9-2d1460b39b5f` 2022-01-19 Motie: Motie van het lid Simons c.s. over de plannen voor strafrechtelijk detineren van uitgeprocedeerde asiel
- `29a84953-9a20-4318-88a2-2a17ec799d4d` 2021-12-16 Motie: Motie van de leden Eerdmans en Van Haga over geen dwang voor gemeenten en regio’s om asielzoekers op te
- `cda8aada-26d6-473a-bd62-cb6e455a62e7` 2021-12-14 Motie: Motie van het lid Markuszower over het sluiten van de grenzen voor asielzoekers en immigranten uit isla
- `8d7101e1-891f-45cf-92fa-3c16534bfcb5` 2021-12-14 Motie: Motie van het lid Eerdmans over de huisvestingsopgave voor statushouders en de bijbehorende taakstellin
- `833d30fc-2065-40a7-8046-135697dba323` 2021-12-14 Motie: Motie van het lid Bisschop over een kenniscentrum over de huisvesting van statushouders
- `2463b1a8-7ea5-431d-bc6a-8e24d6bdc75d` 2021-12-14 Motie: Motie van het lid Eerdmans over een landelijk dashboard waarin per gemeente inzichtelijk wordt gemaakt 
- `0989ad38-8a60-4672-8a4d-073a8a2ca569` 2021-12-14 Motie: Gewijzigde motie van het lid Jasper van Dijk c.s. over oplossingen om de veiligheid in het openbaar ver
- `b52d7af5-44da-4443-9933-74fb309ae6d6` 2021-12-07 Amendement: Amendement van het lid Jasper van Dijk over het terugdraaien van de bezuiniging op het COA
- `b09447dd-dbca-40b7-9d40-7c7b0f4ea940` 2021-12-07 Motie: Motie van de leden Léon de Jong en De Graaf over alle uitkeringen aan statushouders intrekken en geen n
- `a5fde64a-3a80-4426-91a6-aa3b44200a10` 2021-12-07 Amendement: Amendement van het lid-Koerhuis over het naar voren halen van budget voor flexwoningen voor status
- `a5880941-e59e-4098-87eb-2faa60ed7992` 2021-12-07 Amendement: Amendement van het lid Belhaj c.s. over doorgang van het programma Participatie en Taal
- `8d8de931-ee26-4d71-a0b1-48c64eeeb205` 2021-12-07 Motie: Motie van de leden Léon de Jong en De Graaf over de grenzen sluiten voor alle asielzoekers en voor alle
- `099ce86f-4422-4ffd-8c21-0abe536e26c7` 2021-12-07 Amendement: Amendement van het lid Jasper van Dijk over het terugdraaien van de bezuiniging op het COA
- `051f9f76-eab0-4adb-99bc-2b17cfe6e3fa` 2021-12-07 Amendement: Amendement van het lid Jasper van Dijk over het terugdraaien van de bezuiniging op het COA
- `f9fa8062-1a6b-454d-858c-4edb5cd831ad` 2021-11-30 Motie: Motie van de leden Markuszower en Wilders over de Nederlandse grenzen sluiten en een push-backsysteem i
- `c4c64bc0-b6c4-4570-a10e-fb8e2988a021` 2021-11-30 Motie: Motie van de leden Markuszower en Helder over opening van een volwaardig politiebureau met 24/7-bezetti
- `be9facb9-f6d4-4799-affb-ed1b8ccd6f4e` 2021-11-30 Motie: Motie van de leden Stoffer en Teunissen over het spreiden van de kosten voor eerstejaarsopvang van asie
- `be3de4e1-525b-4ee4-8f3d-86de3e115cfa` 2021-11-30 Motie: Motie van het lid Piri over gedwongen orgaantransplantatie agenderen voor de komende EU-Chinatop
- `bb80169c-e338-4d7e-b5bb-88b9be6bdc00` 2021-11-30 Motie: Motie van het lid Jasper van Dijk over verbeteren en waarborgen van de veiligheid op de bussen bij Ter 
- `9aa85960-2fb2-4211-b1ce-d9b86a2cf37e` 2021-11-30 Motie: Motie van het lid Koekkoek c.s. over een plafond van 350 miljoen voor de eerstejaarsopvang van asielzoe
- `40ac5858-6759-422b-9dd5-8e06e5b487b9` 2021-11-30 Motie: Motie van het lid Markuszower over gesloten instellingen maken van asielzoekerscentra
- `280a4aad-b4ae-4e3a-a50d-00daf47eabfc` 2021-11-30 Motie: Motie van het lid Becker over het monitoren van de invulling van de module Arbeidsmarkt en Participatie
- `13f08068-bc99-4935-a32a-0475d4a3a111` 2021-11-30 Motie: Motie van het lid Markuszower over alle asielzoekerscentra in Nederland direct sluiten en asielzoekers,
- `beada184-f0cd-4038-82b7-664e40820ec2` 2021-11-23 Motie: Motie van het lid Eerdmans over geen sancties voor gemeenten die de taakstellingen voor de huisvesting 
- `bb7d5882-b6c3-4701-a5bb-cda2da8ff3d9` 2021-11-23 Motie: Motie van het lid Kops over het sluiten van de grenzen voor asielzoekers en immigranten uit islamitisch
- `7b3c1b55-0aa0-486d-86f5-9b99abddf91e` 2021-10-14 Motie: Motie van de leden Fritsma en Markuszower over de verblijfsvergunning danwel Nederlandse nationaliteit 
- `5f60fe8f-5721-47bb-94b0-0fb3c98727ff` 2021-10-12 Motie: Motie van het lid Tony van Dijck over per direct de grenzen sluiten voor alle asielzoekers en immigrant
- `ebb1a383-c1d9-4337-880e-f35ee8cb5a1e` 2021-09-23 Motie: Motie van het lid Eerdmans over onderzoek naar het Deense asiel- en terugkeerbeleid
- `4a3cb117-8dfa-4300-aeb7-4ce5832d4358` 2021-09-23 Motie: Motie van het lid Wilders over de grenzen sluiten voor asielzoekers en immigranten uit islamitische lan
- `e8ba34ca-cb40-47df-9b47-fa6f1caf1cef` 2021-09-16 Motie: Motie van het lid Van Wijngaarden c.s. over onderzoeken hoe Nederlanders en statushouders gewaarschuwd 
- `3cf29f8e-8f1d-489c-bce1-3f3806277b3f` 2021-09-16 Motie: Motie van het lid Bromet c.s. over afghanistan aanwijzen als onveilig land en aanvangen met de asielpro
- `37f030c5-9c74-4195-b344-31cb8a8ad010` 2021-09-16 Motie: Motie van het lid Simons c.s. over herzien van alle afgewezen asielaanvragen van uit Afghanistan afkoms
- `f4e244e7-4984-4830-a0b3-8ab97cc42ad4` 2021-08-18 Motie: Motie van het lid Kuzu c.s. over vrouwelijke asielzoekers vanwege hun arbeidsverleden en/of betrokkenhe
- `df0704a7-587b-4e7f-a318-6a1b7c5b9a56` 2021-08-18 Motie: Motie van de leden Simons en Kuzu over alle afgewezen asielaanvragen van uit Afghanistan afkomstige asi
- `7c334cc4-be00-46e2-b0dd-5b3ef4b89933` 2021-08-18 Motie: Motie van het lid Belhaj c.s. over aanpassing van het beschermingsbeleid voor personeel dat voor de Ned
- `6b31029e-7c28-4e37-af66-245a56490b3c` 2021-08-18 Motie: Motie van de leden Ephraim en Eerdmans over bij de screening van alle Afghaanse asielzoekers de veiligh
- `34fd40b9-561a-49a5-8b05-3143e88b7fae` 2021-07-08 Motie: Gewijzigde motie van het lid Jansen over het schrappen van de huisvestingsopgave van statushouders voor
- `b4132eb1-986f-4542-a799-64cc979787bd` 2021-06-03 Motie: Motie van de leden Markuszower en Wilders over niet meewerken aan het EU-migratiepact
- `ca491e2f-6edb-4d79-8710-1c4682ba37ff` 2021-05-25 Motie: Motie van het lid Baudet over een delegatie naar Damascus sturen om in overleg met de Syrische regering
- `c47fa4df-efa5-4f49-a803-52d725053635` 2021-05-25 Motie: Motie van het lid Markuszower over Syriërs terugsturen en grenzen sluiten voor asielzoekers en migrante
- `35d15a34-33f6-48fa-8b9a-3639026ac278` 2021-05-25 Motie: Motie van het lid Baudet over na vijf jaar weer een tijdelijke verblijfsvergunning in plaats van een pe
- `3373ad22-aef2-4cf5-8e52-45292b061dab` 2021-05-25 Motie: Motie van het lid Kuik over knelpunten bij de integratie van statushouders in kaart brengen
- `29f636fb-5248-4f37-a2c3-7bcd7ceba246` 2021-05-18 Motie: Motie van de leden Van den Berg en Bikker over wegnemen van wettelijke en administratieve hindernissen 
- `9b53c34d-c1fa-466d-a4c0-90ae2530c04e` 2021-04-20 Motie: Motie van het lid Jasper van Dijk c.s. over Armenië niet langer tegenwerpen als veilig land van herkoms
- `d9381a4e-a214-4181-84f5-dd54a575d5b6` 2021-02-25 Motie: Motie van het lid Kuzu over het vaccineren van daklozen, ongedocumenteerden en bewoners van asielzoeker
- `6b9e8699-231f-406f-b446-1c6eb0f4ff64` 2021-02-25 Motie: Motie van het lid Voordewind c.s. over Nederland zo spoedig mogelijk zijn eerlijke aandeel van de 4000 
- `515bd560-08a5-43ec-88ab-2a3577fe1155` 2021-02-11 Motie: Motie van de leden Van den Berg en Pia Dijkstra over een beleidsreactie op het onderzoek naar het datal

## Bill directions on file (inputs to the drafts; they place nobody)

- `37027` against: Wet Abortus is zorg (Vliegenthart, initiative bill, 28 September 2026): removes abortion from the Criminal Code, amending the Wet afbreking zwangerschap. (draft)
- `35737` against: Initiative bill abolishing the compulsory minimum reflection period (beraadtermijn) for abortion. Afgedaan; kept for its record of votes. (draft)
- `36390` against: Wet kind, draagmoederschap en afstamming: a legal regime for surrogacy and the child's right to know its origins. Pending. (draft)
- `36416` against: Initiative bill (Paternotte, Bevers) lifting the temporary ban on creating embryos for research. (confirmed)
- `36417` against: Initiative bill (Paternotte, Bevers) allowing pre-implantation genetic testing for carrier status. (draft)
- `35534` against: Wet toetsing levenseindebegeleiding van ouderen op verzoek: the 'voltooid leven' initiative bill (Podt). Pending. (draft)
- `36178` against: Wet strafbaarstelling conversiehandelingen: criminalises conversion practices, explicitly including gender identity and expression. Passed; royal assent letter 2026Z19828. (draft)
- `35825` against: Change of the conditions for changing the registered sex on a birth certificate (the 'Transgenderwet', self-ID without expert statement). Pending. (draft)
- `35715` against: Wet regulering sekswerk: licensing of sex work. Pending since 2021. (confirmed)
- `2026Z21728` against: Motion (Piri c.s.) to fly the rainbow flag over the Kamer building; roll-call vote of 8 October 2026, adopted 90-36. (draft)
- `2026Z02265` with: Asks that the surrogacy bill be paused until the national coordinators on violence against women and on trafficking assess its risks; delaying a surrogacy regime is with CitizenGO. (confirmed)
- `2026Z01723` with: Secures structural funding for the special envoy for freedom of religion and belief; strengthening religious freedom work is with CitizenGO. (confirmed)
- `2026Z01751` with: Asks the government to keep prioritising freedom of religion and countering violence against Christians in foreign policy, which is with CitizenGO. (confirmed)
- `2026Z01849` with: Asks that policy on sexual violence explicitly address violence against women in prostitution, recognising prostitution's harms in line with CitizenGO's anti-prostitution stance. (confirmed)
- `2026Z01848` with: Asks that DUUP funds go exclusively to people who want to leave prostitution rather than to professionalising it, which is with CitizenGO. (confirmed)
- `2026Z03207` with: Asks the government to agree with universities on safeguarding academic freedom, open debate and dissent; protecting lawful speech in academia is with CitizenGO. (confirmed)
- `2026Z04431` against: Asks for solutions to shorten waiting lists for transgender care, expanding access to gender medicine, which is against CitizenGO. (confirmed)
- `2026Z06865` with: Asks the House to recognise Islam as the main cause of global persecution of Christians; it highlights the persecution of Christians, and Chris ruled it with us on 12 October 2026. (confirmed)
- `2026Z07107` with: Asks the government to press in the EU for freedom of belief to be anchored in Syria's constitution, which is with CitizenGO. (confirmed)
- `2026Z06856` with: Asks the government to map measures against countries imposing the death penalty for blasphemy or apostasy, defending religious freedom and free speech in line with CitizenGO. (confirmed)
- `2026Z06868` with: Asks the government to exchange best practice with the United States on tackling global persecution of Christians, which is with CitizenGO. (confirmed)
- `2026Z06863` with: Asks the House to recognise Islam as a prominent factor in global persecution of Christians; it highlights the persecution of Christians, and Chris ruled it with us on 12 October 2026. (confirmed)
- `2026Z06858` with: Asks for an ambitious role for the special envoy for freedom of religion, which is with CitizenGO. (confirmed)
- `2026Z06890` with: Asks that transgender women not be placed in women's prisons, protecting single-sex spaces in line with CitizenGO's position on sex-based rights. (confirmed)
- `2026Z11087` against: Asks the government to prepare state systems for children having three or four legal parents ahead of a multi-parenthood law, undermining the two-parent family and against CitizenGO. (confirmed)
- `2026Z10359` with: Asks the government to monitor international developments in embryo research in the EU, a cautionary oversight step in line with CitizenGO's opposition to expanding embryo research. (confirmed)
- `2026Z10364` with: Asks for independent research into abuses in donor conception, supporting children's interests and scrutiny of reproductive practices, which is with CitizenGO. (confirmed)
- `2026Z10356` with: Asks the Health Council for an ethical reflection on new techniques for creating embryos, a cautionary step in line with CitizenGO's opposition to expanding embryo research. (confirmed)
- `2026Z10358` with: Asks the CCMO to report the number and nature of studies using intact embryo-like structures, adding oversight of embryo research in line with CitizenGO. (confirmed)
- `2026Z10363` against: D66 motion asking for the Embryo Act to be evaluated within two years with explicit attention to future-proofing, likely a step towards further liberalising embryo research. (confirmed)
- `2026Z11094` with: Asks for a review of where law must better weigh the fundamental rights of mothers and their unborn children, giving legal recognition to the unborn in line with CitizenGO. (confirmed)
- `2026Z12889` with: Asks the government to work actively to improve the position of religious minorities in Egypt, which is with CitizenGO. (confirmed)
- `2026Z12643` with: Asks the government not to back binding EU obligations on education, family policy and family law beyond the treaties, protecting national family law and parental rights in line with CitizenGO. (confirmed)
- `2026Z18341` with: Asks that fines and confiscated earnings from traffickers be paid to the victims concerned, strengthening anti-trafficking measures in line with CitizenGO. (confirmed)
- `2026Z18344` with: Asks for a legal minimum age of at least 18 for clients of prostitution, restricting demand in line with CitizenGO's stance against prostitution. (confirmed)
- `2026Z18349` with: Asks for the minimum age for sex work to be raised to 21, restricting prostitution and protecting young women, which is with CitizenGO. (confirmed)
- `2026Z19472` with: Asks the government to do everything possible to give minor trafficking victims adequate help and shelter, which is with CitizenGO. (confirmed)
- `2026Z18351` against: Asks for the opting-in tax scheme for sex workers to be revised with the sex-work sector to secure labour protection, treating prostitution as regular work and against CitizenGO. (confirmed)
- `2026Z18345` with: Asks for a new action day this year using decoy profiles on online platforms to detect trafficking, which is with CitizenGO. (confirmed)
- `2026Z18340` against: Asks that sex workers be required to work as employees or self-employed, formalising prostitution as regular employment, which is against CitizenGO despite its anti-coercion aim. (confirmed)
- `2026Z19475` with: Asks for an inventory of measures to strengthen detection, victim protection and prosecution of human trafficking on the Caribbean islands, which is with CitizenGO. (confirmed)
- `2026Z18342` with: Asks for a separate route for minor victims in the national referral mechanism for trafficking, which is with CitizenGO. (confirmed)
- `2026Z18347` with: Asks the national coordinator on trafficking to back up the role with figures, strengthening anti-trafficking work in line with CitizenGO. (confirmed)
- `2026Z18348` against: Asks for independent research into the effects of raising the sex-work minimum age to 21, likely delaying the higher age that CitizenGO supports. (confirmed)
- `2026Z18350` with: Asks what further effort is needed against illegality and exploitation within sex work, an anti-exploitation step in line with CitizenGO. (confirmed)
- `2026Z20240` with: Asks for a pilot with Belgium and Germany on joint detection and referral of young trafficking victims, which is with CitizenGO. (confirmed)
- `2025Z18907` with: Implements EU Directive 2024/1712 strengthening prevention of trafficking and protection of victims, including demand reduction, which is with CitizenGO. (confirmed)
- `2026Z20395` with: Asks for the national referral mechanism for trafficking victims to be anchored in law, which is with CitizenGO. (confirmed)
- `2026Z20238` with: Asks that reducing demand for services of trafficking victims be a theme in the Together against Trafficking programme, which is with CitizenGO. (confirmed)
- `2026Z20242` with: Asks for guarantees that surrogacy contracts a surrogate withdraws from never lead to coercion or separation of mother and child, protecting mothers against surrogacy in line with CitizenGO. (confirmed)
- `2026Z20841` against: Asks the government to guarantee availability of abortion and emergency contraception in conflict zones through foreign policy, which is against CitizenGO. (confirmed)
- `2026Z20638` with: Asks the House to state that home education is sometimes the most suitable form of education for children, supporting parents' rights in education in line with CitizenGO. (confirmed)
- `2026Z20241` with: Asks for an integral action plan against sexualisation in society, including measures against the normalisation of pornography, which is with CitizenGO. (confirmed)
- `2025Z00250` against: First exception to the ban on creating embryos for research (stem-cell-based embryos, Art. 24(2)) and looser foetal research (Art. 20); the chimera closure (Art. 25) does not outweigh it. (confirmed)
- `2026Z12645` against: Asks the government to press the European Commission to enforce the Digital Services Act against platforms restricting LGBTIQ content: more Brussels platform enforcement for one viewpoint. (confirmed)

