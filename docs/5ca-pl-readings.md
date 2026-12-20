# Poland 5CA: readings to sign

Drafted by `tools/country_5ca.py` (src/country5ca.py) from the store's watched and tier-1 votes, by rules, never by a model. **Nothing here places anyone until it is confirmed**: automatically on Chris's delegation when every check passes (11 October 2026, `--auto-confirm`), otherwise by a named person.

**To amend any reading** (a signer for pl in `config/stance_signers.yaml`): `python3 tools/country_5ca.py --cc pl --amend KEY --yea N --nay N --by NAME --why "..."`, or `--take-out` instead of the values to put it out of play. An amended reading is never touched by the automation again.

**How to sign.** Tick `[x]` on each reading you accept as drafted, then run `python3 tools/country_5ca.py --cc pl --sign-from-doc --by NAME` (it sets `status: confirmed` with `confirmed_by` and `confirmed_on` in `config/pl_stance.yaml`). To change a value, edit the stance file first. A reading that needs reading has no box: write `yea:`/`nay:` in the stance file, set `status: draft`, then confirm it.

Counts: 1 proposed, 23 procedural (evidence only), 145 need reading, 206 confirmed (105 automatically). 46 more are collated only (an area excluded from the 5CA, e.g. migration): they place nobody and need no one.

## Proposed readings

### [ ] `pl-10-72-95` głosowanie nad całością projektu.

- **When / result:** 2026-12-18; Sejm; Za 419, Przeciw 0, Abstain 8
- **On:** Pkt. 8 Sprawozdanie Komisji o rządowym projekcie ustawy o ochronie małoletnich przed dostępem do treści pornograficznych w internecie (druki nr 2697, 3440 i )
- **Lobbies:** Za: KO 148, PiS 129, RozwojPlus 40, PSL-TD 31, Lewica 21, Centrum 14, Polska2050 13, niez. 7, Konfederacja 7, Razem 4, Konfederacja_KP 3, Demokracja 2. Abstain: Konfederacja 8
- Meaning: **Za** = to pass 10/2697 (age verification by digital service providers) as a whole; **Przeciw** = against passing it. _(by rule, from the vote's wording and the bill)_
- **Proposed direction:** Za +2 (Voted Za on 10/2697 (Government bill on protecting minors from online pornography: age verification by digital ): for passing it, with CitizenGO's position.); Przeciw -2 (Voted Przeciw on 10/2697 (Government bill on protecting minors from online pornography: age verification by digital ): against passing it, against CitizenGO's position.)
- **Reasoning:** Area 6 (parental rights and education), 7 (free speech and civil liberties). Bill direction on file for 10/2697 (a draft): passing it is WITH us -- Government bill on protecting minors from online pornography: age verification by digital service providers. This vote is a vote on the whole text or the motion itself, so Za is with us.
- **Auto-check:** left for a person: not placeable (unanimous (Za 419, Przeciw 0): it tells nobody apart)

## Procedural (evidence only once confirmed)

### [ ] `pl-9-39-102` wniosek o uzupełnienie porządku dziennego

- 2021-10-14; Procedural (wniosek o uzupełnienie porządku dziennego): it decides the timetable or the handling, not the substance, so neither lobby tells members apart on our ground.
- Meaning: **Za** = voting Yes supported adding to the order of business the first reading of an MPs' bill on safe abortion and health and sexuality education; **Przeciw** = voting No opposed adding that first reading to the order of business, so the Sejm kept its existing agenda. _(read by the free session judge)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `pl-9-27-90` głosowanie nad przyjęciem wniosku o niezwłoczne przystąpienie do drugiego czytania projektu ustawy zawartego w druku nr 915 bez odsyłania do komisji

- 2021-03-30; Procedural (głosowanie nad przyjęciem wniosku o niezwłoczne przystąpienie do drugiego czytania projektu ustawy zawartego w druku nr ): it decides the timetable or the handling, not the substance, so neither lobby tells members apart on our ground.
- Meaning: **Za** = voting yes sent the citizens' bill "Yes to family, no to gender" straight to second reading, without referral to committee; **Przeciw** = voting no meant the citizens' bill "Yes to family, no to gender" would not go straight to second reading without committee referral. _(read by the free session judge)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `pl-9-21-62` głosowanie nad rozstrzygnięciem przez Sejm wniosku o uzupełnienie porządku dziennego o punkt: Informacja Ministra Rodziny, Pracy i Polityki Społecznej na temat 

- 2020-11-19; Procedural (głosowanie nad rozstrzygnięciem przez Sejm wniosku o uzupełnienie porządku dziennego o punkt: Informacja Ministra Rodzin): it decides the timetable or the handling, not the substance, so neither lobby tells members apart on our ground.
- Meaning: **Za** = voting Za meant adding to the Sejm's agenda an information report from the Family Minister on the government's planned withdrawal from the Istanbul Convention on violence against women; **Przeciw** = voting Przeciw meant opposing that addition, so the Istanbul Convention report would not be added to the Sejm's agenda. _(read by the free session judge)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `pl-9-15-4` głosowanie nad rozstrzygnięciem przez Sejm wniosku o uzupełnienie porządku dziennego o punkt: Pierwsze czytanie poselskiego projektu ustawy o bezpiecznym przery

- 2020-07-24; Procedural (głosowanie nad rozstrzygnięciem przez Sejm wniosku o uzupełnienie porządku dziennego o punkt: Pierwsze czytanie poselski): it decides the timetable or the handling, not the substance, so neither lobby tells members apart on our ground.
- Meaning: **Za** = a Yes vote was to add a first reading of an MPs' bill on safe termination of pregnancy and health and sexuality education to the Sejm's agenda; **Przeciw** = a No vote was to keep the Sejm's agenda unchanged, without adding that first reading of the MPs' bill on safe termination of pregnancy and health and sexuality education. _(read by the free session judge)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `pl-9-10-10` głosowanie nad przyjęciem wniosku o niezwłoczne przystąpienie do drugiego czytania projektu ustawy zawartego w druku nr 36, bez odsyłania do komisji

- 2020-04-16; Procedural (głosowanie nad przyjęciem wniosku o niezwłoczne przystąpienie do drugiego czytania projektu ustawy zawartego w druku nr ): it decides the timetable or the handling, not the substance, so neither lobby tells members apart on our ground.
- Meaning: **Za** = voting Yes backed moving the citizens' bill amending Poland's family planning and abortion conditions law straight to second reading, without committee; **Przeciw** = voting No rejected moving that citizens' bill straight to second reading without sending it to committee. _(read by the free session judge)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `pl-8-39-5` głosowanie nad przyjęciem wniosku o uzupełnienie porządku dziennego o punkt obejmujący informację prezesa Rady Ministrów na temat zapowiedzianego zamiaru wypowi

- 2017-04-07; Procedural (głosowanie nad przyjęciem wniosku o uzupełnienie porządku dziennego o punkt obejmujący informację prezesa Rady Ministrów): it decides the timetable or the handling, not the substance, so neither lobby tells members apart on our ground.
- Meaning: **Za** = yes meant adding to the Sejm agenda an item on the Prime Minister's announced plan to withdraw from the Council of Europe convention on violence against women; **Przeciw** = no meant opposing that addition, so the Prime Minister's briefing on the planned withdrawal would not be added to the agenda. _(read by the free session judge)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `pl-7-98-1` głosowanie nad przyjęciem wniosku o uzupełnienie porządku dziennego o punkty obejmujące pierwsze czytanie poselskiego projektu ustawy o związkach partnerskich (

- 2015-08-04; Procedural (głosowanie nad przyjęciem wniosku o uzupełnienie porządku dziennego o punkty obejmujące pierwsze czytanie poselskiego pr): it decides the timetable or the handling, not the substance, so neither lobby tells members apart on our ground.
- Meaning: **Za** = voted to add first readings of the civil partnership bill and its implementing provisions bill to the sitting's agenda; **Przeciw** = voted against adding first readings of the civil partnership bill and its implementing provisions bill to the sitting's agenda. _(read by the free session judge)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `pl-7-93-1` głosowanie nad przyjęciem wniosku o uzupełnienie porządku dziennego o punkty obejmujące pierwsze czytania poselskich projektów ustaw: o związkach partnerskich, 

- 2015-05-26; Procedural (głosowanie nad przyjęciem wniosku o uzupełnienie porządku dziennego o punkty obejmujące pierwsze czytania poselskich pro): it decides the timetable or the handling, not the substance, so neither lobby tells members apart on our ground.
- Meaning: **Za** = voting yes supported adding the first readings of the MPs' civil partnerships bill and its introductory provisions to the Sejm's agenda for the 93rd sitting; **Przeciw** = voting no opposed that change, so the first readings of the civil partnership bills were not added to the Sejm's agenda. _(read by the free session judge)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `pl-7-87-1` głosowanie nad przyjęciem wniosku o uzupełnienie porządku dziennego o punkt obejmujący pierwsze czytanie poselskiego projektu ustawy o zmianie ustawy o przejęci

- 2015-02-18; Procedural (głosowanie nad przyjęciem wniosku o uzupełnienie porządku dziennego o punkt obejmujący pierwsze czytanie poselskiego pro): it decides the timetable or the handling, not the substance, so neither lobby tells members apart on our ground.
- Meaning: **Za** = a Yes vote added to the agenda the first reading of an MPs' bill on the State taking over 'dead hand' property and creating a Church Fund; **Przeciw** = a No vote kept the agenda unchanged, so the first reading of that MPs' bill was not added. _(read by the free session judge)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `pl-7-86-37` głosowanie nad uzupełnieniem porządku dziennego o punkt w brzmieniu: Sprawozdanie Komisji Sprawiedliwości i Praw Człowieka oraz Komisji Spraw Zagranicznych o rz

- 2015-02-06; Procedural (głosowanie nad uzupełnieniem porządku dziennego o punkt w brzmieniu: Sprawozdanie Komisji Sprawiedliwości i Praw Człowie): it decides the timetable or the handling, not the substance, so neither lobby tells members apart on our ground.
- Meaning: **Za** = a Yes vote added to the agenda the third reading of the bill ratifying the Istanbul Convention on violence against women; **Przeciw** = a No vote kept the agenda unchanged, so that third reading was not added. _(read by the free session judge)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `pl-7-83-6` głosowanie nad przyjęciem wniosku o uzupełnienie porządku dziennego o punkty obejmujące pierwsze czytanie poselskiego projektu ustawy o związkach partnerskich, 

- 2014-12-17; Procedural (głosowanie nad przyjęciem wniosku o uzupełnienie porządku dziennego o punkty obejmujące pierwsze czytanie poselskiego pr): it decides the timetable or the handling, not the substance, so neither lobby tells members apart on our ground.
- Meaning: **Za** = a Yes vote added to the agenda the first readings of MPs' bills on civil partnerships and their introductory provisions; **Przeciw** = a No vote kept the agenda unchanged, so those first readings were not added. _(read by the free session judge)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `pl-7-69-3` głosowanie nad przyjęciem wniosku o uzupełnienie porządku dziennego o punkt obejmujący informację prezesa Rady Ministrów na temat postępu procesu ratyfikacji Ko

- 2014-06-05; Procedural (głosowanie nad przyjęciem wniosku o uzupełnienie porządku dziennego o punkt obejmujący informację prezesa Rady Ministrów): it decides the timetable or the handling, not the substance, so neither lobby tells members apart on our ground.
- Meaning: **Za** = yes meant adding to the agenda a Prime Minister's report on ratifying the Council of Europe convention on violence against women and domestic violence; **Przeciw** = no meant opposing adding that Prime Minister's report on the Council of Europe violence convention to the agenda. _(read by the free session judge)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `pl-7-65-3` głosowanie nad przyjęciem wniosku o uzupełnienie porządku dziennego o punkt: Pierwsze czytanie poselskiego projektu ustawy o świadomym rodzicielstwie (druk nr 1

- 2014-04-02; Procedural (głosowanie nad przyjęciem wniosku o uzupełnienie porządku dziennego o punkt: Pierwsze czytanie poselskiego projektu usta): it decides the timetable or the handling, not the substance, so neither lobby tells members apart on our ground.
- Meaning: **Za** = yes voted to add the first reading of the bill on conscious parenthood (print 1122) to the Sejm's agenda; **Przeciw** = no voted against adding the first reading of the bill on conscious parenthood (print 1122) to the Sejm's agenda. _(read by the free session judge)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `pl-7-60-2` głosowanie nad przyjęciem wniosku o uzupełnienie porządku dziennego o punkt obejmujący informację ministra edukacji narodowej w sprawie nadzoru nad nauczaniem p

- 2014-02-05; Procedural (głosowanie nad przyjęciem wniosku o uzupełnienie porządku dziennego o punkt obejmujący informację ministra edukacji naro): it decides the timetable or the handling, not the substance, so neither lobby tells members apart on our ground.
- Meaning: **Za** = a Yes vote approved adding to the Sejm's agenda a report by the education minister on supervision of religion teaching and reported abuse cases in schools; **Przeciw** = a No vote rejected adding that education minister's report on religion teaching supervision and reported abuse cases to the Sejm's agenda. _(read by the free session judge)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `pl-7-46-2` głosowanie nad przyjęciem wniosku o uzupełnienie porządku dziennego o punkt obejmujący informację Rady Ministrów na temat przypadków sądowej i urzędniczej inger

- 2013-07-23; Procedural (głosowanie nad przyjęciem wniosku o uzupełnienie porządku dziennego o punkt obejmujący informację Rady Ministrów na tema): it decides the timetable or the handling, not the substance, so neither lobby tells members apart on our ground.
- Meaning: **Za** = za voted to add to the sitting's agenda a Council of Ministers report on courts and officials removing children from parents and placing them in care or foster families; **Przeciw** = przeciw voted against adding to the sitting's agenda a Council of Ministers report on courts and officials removing children from parents and placing them in care or foster families. _(read by the free session judge)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `pl-7-25-1` głosowanie nad przyjęciem wniosku o uzupełnienie porządku dziennego o punkt obejmujący informację prezesa Rady Ministrów na temat przedłużających się negocjacji

- 2012-11-07; Procedural (głosowanie nad przyjęciem wniosku o uzupełnienie porządku dziennego o punkt obejmujący informację prezesa Rady Ministrów): it decides the timetable or the handling, not the substance, so neither lobby tells members apart on our ground.
- Meaning: **Za** = a vote to add to the sitting's agenda a Prime Minister's briefing on the prolonged talks with the Polish Bishops' Conference about abolishing the Church Fund; **Przeciw** = a vote against that change, so the sitting's agenda would stay as it was. _(read by the free session judge)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `pl-7-24-7` głosowanie nad uzupełnieniem porządku dziennego o punkt: Sprawozdanie Komisji Polityki Społecznej i Rodziny oraz Komisji Zdrowia o poselskim projekcie ustawy o 

- 2012-10-24; Procedural (głosowanie nad uzupełnieniem porządku dziennego o punkt: Sprawozdanie Komisji Polityki Społecznej i Rodziny oraz Komisji): it decides the timetable or the handling, not the substance, so neither lobby tells members apart on our ground.
- Meaning: **Za** = yes meant adding to the agenda the committee report on an MPs' bill amending the abortion law, so it could be debated; **Przeciw** = no meant refusing to add that committee report on the abortion-law bill to the agenda. _(read by the free session judge)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `pl-7-24-1` głosowanie nad przyjęciem wniosku o uzupełnienie porządku dziennego o punkt obejmujący informację rządu na temat planów likwidacji Funduszu Kościelnego i prowad

- 2012-10-23; Procedural (głosowanie nad przyjęciem wniosku o uzupełnienie porządku dziennego o punkt obejmujący informację rządu na temat planów ): it decides the timetable or the handling, not the substance, so neither lobby tells members apart on our ground.
- Meaning: **Za** = yes meant adding to the agenda a government briefing on plans to wind up the Church Fund and talks with the Church; **Przeciw** = no meant refusing to add that government briefing on the Church Fund to the agenda. _(read by the free session judge)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `pl-7-19-5` głosowanie nad utrzymaniem w porządku dziennym punktu: Pierwsze czytanie poselskiego projektu ustawy Przepisy wprowadzające ustawę o związkach partnerskich (dru

- 2012-07-24; Procedural (głosowanie nad utrzymaniem w porządku dziennym punktu: Pierwsze czytanie poselskiego projektu ustawy Przepisy wprowadzaj): it decides the timetable or the handling, not the substance, so neither lobby tells members apart on our ground.
- Meaning: **Za** = yes meant keeping on the agenda the first reading of the MPs' bill with implementing provisions for the civil partnerships act (print 555); **Przeciw** = no meant removing the first reading of that implementing-provisions bill (print 555) from the agenda. _(read by the free session judge)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `pl-7-19-4` głosowanie nad utrzymaniem w porządku dziennym punktu: Pierwsze czytanie poselskiego projektu ustawy o związkach partnerskich (druk nr 554)

- 2012-07-24; Procedural (głosowanie nad utrzymaniem w porządku dziennym punktu: Pierwsze czytanie poselskiego projektu ustawy o związkach partner): it decides the timetable or the handling, not the substance, so neither lobby tells members apart on our ground.
- Meaning: **Za** = yes meant keeping on the agenda the first reading of the MPs' civil partnerships bill (print 554); **Przeciw** = no meant removing the first reading of that civil partnerships bill (print 554) from the agenda. _(read by the free session judge)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `pl-7-19-3` głosowanie nad utrzymaniem w porządku dziennym punktu: Pierwsze czytanie poselskiego projektu ustawy Przepisy wprowadzające ustawę o związkach partnerskich, dru

- 2012-07-24; Procedural (głosowanie nad utrzymaniem w porządku dziennym punktu: Pierwsze czytanie poselskiego projektu ustawy Przepisy wprowadzaj): it decides the timetable or the handling, not the substance, so neither lobby tells members apart on our ground.
- Meaning: **Za** = yes meant keeping on the agenda the first reading of the MPs' bill with implementing provisions for the civil partnerships act (print 553); **Przeciw** = no meant removing the first reading of that implementing-provisions bill (print 553) from the agenda. _(read by the free session judge)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `pl-7-19-2` głosowanie nad utrzymaniem w porządku dziennym punktu: Pierwsze czytanie poselskiego projektu ustawy o związkach partnerskich, druk nr 552

- 2012-07-24; Procedural (głosowanie nad utrzymaniem w porządku dziennym punktu: Pierwsze czytanie poselskiego projektu ustawy o związkach partner): it decides the timetable or the handling, not the substance, so neither lobby tells members apart on our ground.
- Meaning: **Za** = yes meant keeping on the agenda the first reading of the MPs' civil partnerships bill (print 552); **Przeciw** = no meant removing the first reading of that civil partnerships bill (print 552) from the agenda. _(read by the free session judge)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `pl-6-55-1` głosowanie nad uzupełnieniem porządku dziennego o punkt w brzmieniu: Sprawozdanie Komisji Sprawiedliwości i Praw Człowieka o poselskim projekcie uchwały w spraw

- 2009-12-02; Procedural (głosowanie nad uzupełnieniem porządku dziennego o punkt w brzmieniu: Sprawozdanie Komisji Sprawiedliwości i Praw Człowie): it decides the timetable or the handling, not the substance, so neither lobby tells members apart on our ground.
- Meaning: **Za** = voting Yes meant adding to the agenda a committee report on a draft resolution protecting freedom of religion and values shared by Europe's peoples; **Przeciw** = voting No meant rejecting that change to the agenda, so the report on protecting freedom of religion would not be added. _(read by the free session judge)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

## Needs reading (no box: write the values first)

- `pl-10-72-94` 2026-12-18 poprawka 23 [amendment]: An amendment, an article or one point ('poprawka 23'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Za** = to adopt amendment 23 to 10/2697 (age verification by digital service providers); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `pl-10-72-93` 2026-12-18 poprawka 22 [amendment]: An amendment, an article or one point ('poprawka 22'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Za** = to adopt amendment 22 to 10/2697 (age verification by digital service providers); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `pl-10-72-92` 2026-12-18 poprawka 21 [amendment]: An amendment, an article or one point ('poprawka 21'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Za** = to adopt amendment 21 to 10/2697 (age verification by digital service providers); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `pl-10-72-91` 2026-12-18 poprawka 19 [amendment]: An amendment, an article or one point ('poprawka 19'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Za** = to adopt amendment 19 to 10/2697 (age verification by digital service providers); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `pl-10-72-90` 2026-12-18 poprawka 18 [amendment]: An amendment, an article or one point ('poprawka 18'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Za** = to adopt amendment 18 to 10/2697 (age verification by digital service providers); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `pl-10-72-89` 2026-12-18 poprawka 17 [amendment]: An amendment, an article or one point ('poprawka 17'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Za** = to adopt amendment 17 to 10/2697 (age verification by digital service providers); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `pl-10-72-88` 2026-12-18 poprawka 15 [amendment]: An amendment, an article or one point ('poprawka 15'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Za** = to adopt amendment 15 to 10/2697 (age verification by digital service providers); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `pl-10-72-87` 2026-12-18 poprawka 14 [amendment]: An amendment, an article or one point ('poprawka 14'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Za** = to adopt amendment 14 to 10/2697 (age verification by digital service providers); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `pl-10-72-86` 2026-12-18 poprawki nr 11-13 i 16 [amendment]: An amendment, an article or one point ('poprawki nr 11-13 i 16'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Za** = to adopt amendment 11 to 10/2697 (age verification by digital service providers); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `pl-10-72-85` 2026-12-18 poprawka 10 [amendment]: An amendment, an article or one point ('poprawka 10'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Za** = to adopt amendment 10 to 10/2697 (age verification by digital service providers); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `pl-10-72-84` 2026-12-18 poprawka 9 [amendment]: An amendment, an article or one point ('poprawka 9'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Za** = to adopt amendment 9 to 10/2697 (age verification by digital service providers); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `pl-10-72-83` 2026-12-18 poprawka 8 [amendment]: An amendment, an article or one point ('poprawka 8'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Za** = to adopt amendment 8 to 10/2697 (age verification by digital service providers); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `pl-10-72-82` 2026-12-18 poprawka 7 [amendment]: An amendment, an article or one point ('poprawka 7'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Za** = to adopt amendment 7 to 10/2697 (age verification by digital service providers); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `pl-10-72-81` 2026-12-18 poprawka 6 [amendment]: An amendment, an article or one point ('poprawka 6'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Za** = to adopt amendment 6 to 10/2697 (age verification by digital service providers); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `pl-10-72-80` 2026-12-18 poprawka 5 [amendment]: An amendment, an article or one point ('poprawka 5'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Za** = to adopt amendment 5 to 10/2697 (age verification by digital service providers); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `pl-10-72-79` 2026-12-18 poprawki nr 4 i 20 [amendment]: An amendment, an article or one point ('poprawki nr 4 i 20'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Za** = to adopt amendments 4 and 20 to 10/2697 (age verification by digital service providers); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `pl-10-72-78` 2026-12-18 wniosek mniejszości 1 [amendment]: An amendment, an article or one point ('wniosek mniejszości 1'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Za** = to adopt the committee minority's motion to 10/2697 (age verification by digital service providers); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `pl-10-72-77` 2026-12-18 poprawka 3 [amendment]: An amendment, an article or one point ('poprawka 3'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Za** = to adopt amendment 3 to 10/2697 (age verification by digital service providers); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `pl-10-72-76` 2026-12-18 poprawka 2 [amendment]: An amendment, an article or one point ('poprawka 2'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Za** = to adopt amendment 2 to 10/2697 (age verification by digital service providers); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `pl-10-72-75` 2026-12-18 poprawka 1 [amendment]: An amendment, an article or one point ('poprawka 1'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Za** = to adopt amendment 1 to 10/2697 (age verification by digital service providers); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `pl-10-71-22` 2026-12-04 wniosek mniejszości 2 [amendment]: An amendment, an article or one point ('wniosek mniejszości 2'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Za** = to adopt the committee minority's motion to the text “Pkt. 2 Sprawozdanie Komisji o rządowym projekcie ustawy budżetowej na rok 2027 (druki nr…”; **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `pl-10-69-91` 2026-11-19 poprawki nr 2-3, 12-14, 19, 23-24 i 29 [amendment]: An amendment, an article or one point ('poprawki nr 2-3, 12-14, 19, 23-24 i 29'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Za** = a Yes voted to accept Senate amendments 2-3, 12-14, 19, 23-24 and 29 to the bill amending the public health care funding act; **Przeciw** = a No voted to reject those Senate amendments 2-3, 12-14, 19, 23-24 and 29 to the bill amending the public health care funding act. _(read by the free session judge)_
- `pl-10-40-40` 2025-09-12 wnioski mniejszości nr 5-6 [other]: The kind of vote could not be read from its wording ('wnioski mniejszości nr 5-6'): read the question put, then write yea/nay.
- `pl-10-39-132` 2025-08-05 poprawka 1 [amendment]: An amendment, an article or one point ('poprawka 1'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Za** = to adopt amendment 1 to the text “Pkt. 59 Sprawozdanie Komisji o rządowym projekcie ustawy o zmianie ustawy o…”; **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `pl-10-22-89` 2024-11-21 poprawka 9 [amendment]: An amendment, an article or one point ('poprawka 9'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Za** = to adopt amendment 9 to the text “Pkt. 13 Sprawozdanie Komisji o rządowym projekcie ustawy o zmianie ustawy o sporcie oraz…”; **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `pl-9-81-154` 2023-08-17 poprawka 1 [amendment]: An amendment, an article or one point ('poprawka 1'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Za** = to adopt amendment 1 to the text “Pkt. 9 Sprawozdanie Komisji o obywatelskim projekcie ustawy o zmianie ustawy - Prawo…”; **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `pl-9-77-87` 2023-06-16 poprawki nr 2, 12 i 25 [amendment]: An amendment, an article or one point ('poprawki nr 2, 12 i 25'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Za** = to adopt amendments 2, 12 and 25 to the text “Pkt. 18 Sprawozdanie Komisji o rządowym projekcie ustawy o niektórych zawodach medycznych…”; **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `pl-9-73-165` 2023-03-09 poprawki nr 11, 19-20 i 25 [amendment]: An amendment, an article or one point ('poprawki nr 11, 19-20 i 25'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Za** = to adopt amendments 11 and 19 to the text “Pkt. 31 Sprawozdanie Komisji o uchwale Senatu w sprawie ustawy o zmianie ustawy o…”; **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `pl-9-73-6` 2023-03-07 wniosek o odrzucenie projektu w pierwszym czytaniu. [reject]: A motion to reject the text (the sides are swapped), but no bill direction is on file for 9/3008: CitizenGO's position on 'Pkt. 9 Pierwsze czytanie obywatelskiego projektu ustawy o zmianie ustawy z dnia 7 stycznia 1993 r
  - Meaning: **Za** = to reject, outright at first reading, the citizens' bill amending Poland's 1993 family planning and abortion conditions law; **Przeciw** = to refuse to reject the citizens' bill at first reading, so it proceeds to further consideration. _(read by the free session judge)_
- `pl-9-70-38` 2023-01-13 poprawka 1 [amendment]: An amendment, an article or one point ('poprawka 1'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Za** = to adopt amendment 1 to the text “Pkt. 31 Sprawozdanie Komisji o uchwale Senatu w sprawie ustawy o zmianie ustawy o…”; **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `pl-9-69-36` 2022-12-15 poprawka 33 [amendment]: An amendment, an article or one point ('poprawka 33'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Za** = to adopt amendment 33 to the text “Pkt. 14 Sprawozdanie Komisji o uchwale Senatu w sprawie ustawy o szczególnej ochronie…”; **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `pl-9-69-1` 2022-12-15 wniosek o odrzucenie projektu w pierwszym czytaniu. [reject]: A motion to reject the text (the sides are swapped), but no bill direction is on file for 9/2756: CitizenGO's position on 'Pkt. 1 Pierwsze czytanie obywatelskiego projektu ustawy o zmianie ustawy - Kodeks karny (druk nr 
  - Meaning: **Za** = a yes vote backed the motion to reject the citizens' bill amending the Criminal Code at first reading, stopping it there; **Przeciw** = a no vote opposed that rejection, so the citizens' Criminal Code bill would carry on to further readings. _(read by the free session judge)_
- `pl-9-57-39` 2022-06-23 wniosek o odrzucenie projektu w pierwszym czytaniu. [reject]: A motion to reject the text (the sides are swapped), but no bill direction is on file for 9/2298: CitizenGO's position on 'Pkt. 11 Pierwsze czytanie obywatelskiego projektu ustawy o bezpiecznym przerywaniu ciąży i innych
  - Meaning: **Za** = a Yes (Za) vote backed a motion to reject the citizens' bill on safe termination of pregnancy and other reproductive rights outright at first reading; **Przeciw** = a No (Przeciw) vote opposed that motion, so the citizens' bill on safe termination of pregnancy would go on to the next stage. _(read by the free session judge)_
- `pl-9-56-13` 2022-06-08 poprawka 12 [amendment]: An amendment, an article or one point ('poprawka 12'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Za** = to adopt amendment 12 to the text “Pkt. 1 Sprawozdanie Komisji o rządowym projekcie ustawy o zmianie ustawy o pomocy…”; **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `pl-9-52-111` 2022-04-08 poprawka 32 [amendment]: An amendment, an article or one point ('poprawka 32'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Za** = to adopt amendment 32 to the text “Pkt. 26 Sprawozdanie Komisji o rządowym projekcie ustawy o zmianie ustawy o pomocy…”; **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `pl-9-52-62` 2022-04-07 poprawki nr 7-9 [amendment]: An amendment, an article or one point ('poprawki nr 7-9'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Za** = voting yes meant adopting amendments 7 to 9 to the medical devices bill returned by the Senate; **Przeciw** = voting no meant rejecting amendments 7 to 9, so the text stayed as it stood. _(read by the free session judge)_
- `pl-9-52-61` 2022-04-07 poprawki nr 4-5 [amendment]: An amendment, an article or one point ('poprawki nr 4-5'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Za** = voting yes meant adopting amendments 4 and 5 to the medical devices bill returned by the Senate; **Przeciw** = voting no meant rejecting amendments 4 and 5, so the text stayed as it stood. _(read by the free session judge)_
- `pl-9-52-60` 2022-04-07 poprawka 3 [amendment]: An amendment, an article or one point ('poprawka 3'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Za** = voting yes meant adopting amendment 3 to the medical devices bill returned by the Senate; **Przeciw** = voting no meant rejecting amendment 3, so the text stayed as it stood. _(read by the free session judge)_
- `pl-9-52-59` 2022-04-07 poprawki nr 2 i 6 [amendment]: An amendment, an article or one point ('poprawki nr 2 i 6'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Za** = voting yes meant adopting amendments 2 and 6 to the medical devices bill returned by the Senate; **Przeciw** = voting no meant rejecting amendments 2 and 6, so the text stayed as it stood. _(read by the free session judge)_
- `pl-9-52-58` 2022-04-07 poprawka 1 [amendment]: An amendment, an article or one point ('poprawka 1'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Za** = voting yes meant adopting amendment 1 to the medical devices bill returned by the Senate; **Przeciw** = voting no meant rejecting amendment 1, so the text stayed as it stood. _(read by the free session judge)_
- `pl-9-51-30` 2022-03-24 poprawka 5 [amendment]: An amendment, an article or one point ('poprawka 5'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Za** = to adopt amendment 5 to the text “Pkt. 10 Sprawozdanie Komisji o rządowym projekcie ustawy o zasadach realizacji zadań…”; **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `pl-9-50-5` 2022-03-09 głosowanie nad całością projektu. [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 9/1764: CitizenGO's position on 'Pkt. 1 Sprawozdanie Komisji o rządowym projekcie ustawy o wyrobach medycznych (druki nr 1764 i 2047)' n
  - Meaning: **Za** = voting yes passed the government's bill on medical devices as a whole, setting the rules for medical devices in Poland; **Przeciw** = voting no opposed passing the government's bill on medical devices as a whole. _(read by the free session judge)_
- `pl-9-50-30` 2022-03-09 poprawka 6 [amendment]: An amendment, an article or one point ('poprawka 6'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Za** = to adopt amendment 6 to the text “Pkt. 11 Sprawozdanie Komisji o rządowym projekcie ustawy o pomocy obywatelom Ukrainy w…”; **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `pl-9-47-65` 2022-01-27 poprawka 7 [amendment]: An amendment, an article or one point ('poprawka 7'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Za** = to adopt amendment 7 to the text “Pkt. 20 Sprawozdanie Komisji o uchwale Senatu w sprawie ustawy budżetowej na rok 2022…”; **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `pl-9-47-54` 2022-01-27 poprawki nr 4, 6-11 i 13 [amendment]: An amendment, an article or one point ('poprawki nr 4, 6-11 i 13'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Za** = to adopt amendments 4 and 6 to the text “Pkt. 16 Sprawozdanie Komisji o uchwale Senatu w sprawie ustawy o dokumentach…”; **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `pl-9-47-21` 2022-01-26 poprawka 2 [amendment]: An amendment, an article or one point ('poprawka 2'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Za** = to adopt amendment 2 to the text “Pkt. 5 Sprawozdanie Komisji o uchwale Senatu w sprawie ustawy o szczególnych…”; **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `pl-9-43-20` 2021-12-02 wniosek o odrzucenie projektu w pierwszym czytaniu. [reject]: A motion to reject the text (the sides are swapped), but no bill direction is on file for 9/1693: CitizenGO's position on 'Pkt. 16 Pierwsze czytanie obywatelskiego projektu ustawy o zmianie ustawy Kodeks karny oraz o zmi
  - Meaning: **Za** = voting yes backed a motion to reject the citizens' bill amending the Criminal Code at first reading, stopping it from going further; **Przeciw** = voting no opposed rejecting the citizens' bill amending the Criminal Code at first reading, so it goes on. _(read by the free session judge)_
- `pl-9-43-118` 2021-12-02 poprawka 15 [amendment]: An amendment, an article or one point ('poprawka 15'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Za** = voting yes accepted Senate amendment 15 to the road traffic law bill; **Przeciw** = voting no opposed accepting Senate amendment 15 to the road traffic law bill. _(read by the free session judge)_
- `pl-9-43-117` 2021-12-02 poprawka 14 [amendment]: An amendment, an article or one point ('poprawka 14'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Za** = voting yes accepted Senate amendment 14 to the road traffic law bill; **Przeciw** = voting no opposed accepting Senate amendment 14 to the road traffic law bill. _(read by the free session judge)_
- `pl-9-43-116` 2021-12-02 poprawka 13 [amendment]: An amendment, an article or one point ('poprawka 13'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Za** = voting yes accepted Senate amendment 13 to the road traffic law bill; **Przeciw** = voting no opposed accepting Senate amendment 13 to the road traffic law bill. _(read by the free session judge)_
- `pl-9-43-115` 2021-12-02 poprawka 11 [amendment]: An amendment, an article or one point ('poprawka 11'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Za** = voting yes accepted Senate amendment 11 to the road traffic law bill; **Przeciw** = voting no opposed accepting Senate amendment 11 to the road traffic law bill. _(read by the free session judge)_
- `pl-9-43-114` 2021-12-02 poprawka 7 [amendment]: An amendment, an article or one point ('poprawka 7'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Za** = voting yes accepted Senate amendment 7 to the road traffic law bill; **Przeciw** = voting no opposed accepting Senate amendment 7 to the road traffic law bill. _(read by the free session judge)_
- `pl-9-43-113` 2021-12-02 poprawki nr 4-6, 8-10 i 12 [amendment]: An amendment, an article or one point ('poprawki nr 4-6, 8-10 i 12'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Za** = voting yes accepted Senate amendments 4 to 6, 8 to 10 and 12 to the road traffic law bill; **Przeciw** = voting no opposed accepting Senate amendments 4 to 6, 8 to 10 and 12 to the road traffic law bill. _(read by the free session judge)_
- `pl-9-43-112` 2021-12-02 poprawki nr 3 oraz 16-17 [amendment]: An amendment, an article or one point ('poprawki nr 3 oraz 16-17'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Za** = voting yes accepted Senate amendments 3, 16 and 17 to the road traffic law bill; **Przeciw** = voting no opposed accepting Senate amendments 3, 16 and 17 to the road traffic law bill. _(read by the free session judge)_
- `pl-9-43-111` 2021-12-02 poprawka 2 [amendment]: An amendment, an article or one point ('poprawka 2'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Za** = voting yes accepted Senate amendment 2 to the road traffic law bill; **Przeciw** = voting no opposed accepting Senate amendment 2 to the road traffic law bill. _(read by the free session judge)_
- `pl-9-43-110` 2021-12-02 poprawka 1 [amendment]: An amendment, an article or one point ('poprawka 1'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Za** = voting yes accepted Senate amendment 1 to the road traffic law bill; **Przeciw** = voting no opposed accepting Senate amendment 1 to the road traffic law bill. _(read by the free session judge)_
- `pl-9-40-84` 2021-10-29 głosowanie nad całością projektu. [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 9/1504: CitizenGO's position on 'Pkt. 4 Sprawozdanie Komisji o rządowym projekcie ustawy o zmianie ustawy - Prawo o ruchu drogowym oraz 
  - Meaning: **Za** = voting Yes passed the government's bill amending the Road Traffic Law and other laws as a whole; **Przeciw** = voting No opposed passing that bill as a whole. _(read by the free session judge)_
- `pl-9-40-83` 2021-10-29 poprawka 9 [amendment]: An amendment, an article or one point ('poprawka 9'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Za** = voting Yes adopted amendment 9 to the government's bill amending the Road Traffic Law and other laws; **Przeciw** = voting No rejected amendment 9, so that change was not made to the bill. _(read by the free session judge)_
- `pl-9-40-82` 2021-10-29 poprawka 8 [amendment]: An amendment, an article or one point ('poprawka 8'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Za** = voting Yes adopted amendment 8 to the government's bill amending the Road Traffic Law and other laws; **Przeciw** = voting No rejected amendment 8, so that change was not made to the bill. _(read by the free session judge)_
- `pl-9-40-81` 2021-10-29 poprawka 7 [amendment]: An amendment, an article or one point ('poprawka 7'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Za** = voting Yes adopted amendment 7 to the government's bill amending the Road Traffic Law and other laws; **Przeciw** = voting No rejected amendment 7, so that change was not made to the bill. _(read by the free session judge)_
- `pl-9-40-80` 2021-10-29 poprawka 6 [amendment]: An amendment, an article or one point ('poprawka 6'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Za** = voting Yes adopted amendment 6 to the government's bill amending the Road Traffic Law and other laws; **Przeciw** = voting No rejected amendment 6, so that change was not made to the bill. _(read by the free session judge)_
- `pl-9-40-79` 2021-10-29 poprawka 5 [amendment]: An amendment, an article or one point ('poprawka 5'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Za** = voting Yes adopted amendment 5 to the government's bill amending the Road Traffic Law and other laws; **Przeciw** = voting No rejected amendment 5, so that change was not made to the bill. _(read by the free session judge)_
- `pl-9-40-78` 2021-10-29 poprawka 4 [amendment]: An amendment, an article or one point ('poprawka 4'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Za** = voting Yes adopted amendment 4 to the government's bill amending the Road Traffic Law and other laws; **Przeciw** = voting No rejected amendment 4, so that change was not made to the bill. _(read by the free session judge)_
- `pl-9-40-77` 2021-10-29 poprawka 3 [amendment]: An amendment, an article or one point ('poprawka 3'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Za** = voting Yes adopted amendment 3 to the government's bill amending the Road Traffic Law and other laws; **Przeciw** = voting No rejected amendment 3, so that change was not made to the bill. _(read by the free session judge)_
- `pl-9-40-76` 2021-10-29 poprawki nr 1-2 [amendment]: An amendment, an article or one point ('poprawki nr 1-2'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Za** = voting Yes adopted amendments 1 and 2 to the government's bill amending the Road Traffic Law and other laws; **Przeciw** = voting No rejected amendments 1 and 2, so those changes were not made to the bill. _(read by the free session judge)_
- `pl-9-40-16` 2021-10-29 wniosek o odrzucenie projektu w pierwszym czytaniu. [reject]: A motion to reject the text (the sides are swapped), but no bill direction is on file for 9/1607: CitizenGO's position on 'Pkt. 11 Pierwsze czytanie obywatelskiego projektu ustawy o zmianie ustawy z dnia 24 lipca 2015 r.
  - Meaning: **Za** = voting yes supported a motion to reject outright, at first reading, the citizens' bill amending the Law on Assemblies, so it would not proceed; **Przeciw** = voting no opposed rejecting the citizens' bill amending the Law on Assemblies at first reading, so the bill would go on to further stages. _(read by the free session judge)_
- `pl-9-38-172` 2021-10-01 wniosek o odrzucenie projektu w pierwszym czytaniu. [reject]: A motion to reject the text (the sides are swapped), but no bill direction is on file for 9/1504: CitizenGO's position on 'Pkt. 34 Pierwsze czytanie rządowego projektu ustawy o zmianie ustawy - Prawo o ruchu drogowym ora
  - Meaning: **Za** = voting Yes backed a motion to reject the road traffic bill at its first reading, stopping it at this stage; **Przeciw** = voting No opposed rejecting the road traffic bill at its first reading, so the bill carried on to its next stage. _(read by the free session judge)_
- `pl-9-34-3` 2021-07-07 głosowanie nad przyjęciem wniosku [other]: The kind of vote could not be read from its wording ('głosowanie nad przyjęciem wniosku'): read the question put, then write yea/nay.
  - Meaning: **Za** = voting Yes agreed to add to the Sejm agenda a first reading of a draft resolution declaring Poland a zone of freedom and equality for the LGBT+ community; **Przeciw** = voting No refused to add to the Sejm agenda a first reading of a draft resolution declaring Poland a zone of freedom and equality for the LGBT+ community. _(read by the free session judge)_
- `pl-9-30-8` 2021-05-19 głosowanie nad przyjęciem wniosku [other]: The kind of vote could not be read from its wording ('głosowanie nad przyjęciem wniosku'): read the question put, then write yea/nay.
  - Meaning: **Za** = voting Yes agreed to add to the agenda a first reading of an MPs' bill amending the law on family planning, foetal protection and abortion conditions; **Przeciw** = voting No refused to add to the agenda a first reading of an MPs' bill amending the law on family planning, foetal protection and abortion conditions. _(read by the free session judge)_
- `pl-9-30-7` 2021-05-19 głosowanie nad przyjęciem wniosku [other]: The kind of vote could not be read from its wording ('głosowanie nad przyjęciem wniosku'): read the question put, then write yea/nay.
  - Meaning: **Za** = voting Yes agreed to add to the agenda a first reading of an MPs' bill on safe abortion and health and sexuality education; **Przeciw** = voting No refused to add to the agenda a first reading of an MPs' bill on safe abortion and health and sexuality education. _(read by the free session judge)_
- `pl-9-30-6` 2021-05-19 głosowanie nad przyjęciem wniosku [other]: The kind of vote could not be read from its wording ('głosowanie nad przyjęciem wniosku'): read the question put, then write yea/nay.
  - Meaning: **Za** = voting Yes agreed to add to the agenda a report by the Justice Minister and Prosecutor General on applying the 1993 abortion law after the Constitutional Tribunal ruling; **Przeciw** = voting No refused to add to the agenda a report by the Justice Minister and Prosecutor General on applying the 1993 abortion law after the Constitutional Tribunal ruling. _(read by the free session judge)_
- `pl-9-27-89` 2021-03-30 głosowanie nad przyjęciem wniosku o odrzucenie w pierwszym czytaniu projektu ustawy zawartego w druku nr 915 [other]: The kind of vote could not be read from its wording ('głosowanie nad przyjęciem wniosku o odrzucenie w pierwszym czytaniu projektu ustawy zawartego w druku nr 915'): read the question put, then write yea/nay.
  - Meaning: **Za** = voting Yes backed rejecting, at first reading, the citizens' bill titled "Yes to the family, no to gender"; **Przeciw** = voting No kept the citizens' bill titled "Yes to the family, no to gender" from being rejected at first reading. _(read by the free session judge)_
- `pl-9-27-14` 2021-03-17 głosowanie nad przyjęciem w całości projektu ustawy w brzmieniu z druku nr 962 [other]: The kind of vote could not be read from its wording ('głosowanie nad przyjęciem w całości projektu ustawy w brzmieniu z druku nr 962'): read the question put, then write yea/nay.
  - Meaning: **Za** = yes: the Sejm passed, as a whole, the MPs' bill amending the Education Law (Prawo oświatowe), in the text of print 962; **Przeciw** = no: the vote went against passing that MPs' bill amending the Education Law as a whole. _(read by the free session judge)_
- `pl-9-25-8` 2021-01-20 głosowanie nad odrzuceniem poprawki [amendment]: An amendment, an article or one point ('głosowanie nad odrzuceniem poprawki'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Za** = voting yes meant rejecting an amendment to the bill changing the scope of the Istanbul Convention on violence against women; **Przeciw** = voting no meant keeping that amendment to the bill changing the scope of the Istanbul Convention on violence against women. _(read by the free session judge)_
- `pl-9-23-22` 2020-12-16 głosowanie nad przyjęciem w całości projektu ustawy w brzmieniu z druku nr 822 [other]: The kind of vote could not be read from its wording ('głosowanie nad przyjęciem w całości projektu ustawy w brzmieniu z druku nr 822'): read the question put, then write yea/nay.
  - Meaning: **Za** = yes: the Sejm passed, as a whole, the government bill changing the scope of the Istanbul Convention on violence against women in Poland; **Przeciw** = no: the vote went against passing that government bill on the Istanbul Convention's scope as a whole. _(read by the free session judge)_
- `pl-9-23-21` 2020-12-16 głosowanie nad przyjęciem wniosku mniejszości [other]: The kind of vote could not be read from its wording ('głosowanie nad przyjęciem wniosku mniejszości'): read the question put, then write yea/nay.
- `pl-9-10-9` 2020-04-16 głosowanie nad przyjęciem wniosku o odrzucenie w pierwszym czytaniu projektu ustawy zawartego w druku nr 36 [other]: The kind of vote could not be read from its wording ('głosowanie nad przyjęciem wniosku o odrzucenie w pierwszym czytaniu projektu ustawy zawartego w druku nr 36'): read the question put, then write yea/nay.
  - Meaning: **Za** = yes: the Sejm voted to reject, at first reading, the citizens' bill amending the 1993 family planning and abortion conditions law, so it goes no further; **Przeciw** = no: the vote went against rejecting that citizens' bill at first reading, so it is not thrown out at this stage. _(read by the free session judge)_
- `pl-8-57-12` 2018-01-26 głosowanie nad przyjęciem wniosku o odrzucenie informacji ministra spraw wewnętrznych i administracji [other]: The kind of vote could not be read from its wording ('głosowanie nad przyjęciem wniosku o odrzucenie informacji ministra spraw wewnętrznych i administracji'): read the question put, then write yea/nay.
  - Meaning: **Za** = a Yes vote backed a motion to reject the Interior Minister's report on people and groups suspected of promoting totalitarian ideas or inciting hatred; **Przeciw** = a No vote opposed the motion to reject the Interior Minister's report on people and groups suspected of promoting totalitarian ideas or inciting hatred. _(read by the free session judge)_
- `pl-8-55-10` 2018-01-10 głosowanie nad przyjęciem wniosku o odrzucenie w pierwszym czytaniu projektu ustawy zawartego w druku nr 2146 [other]: The kind of vote could not be read from its wording ('głosowanie nad przyjęciem wniosku o odrzucenie w pierwszym czytaniu projektu ustawy zawartego w druku nr 2146'): read the question put, then write yea/nay.
  - Meaning: **Za** = a Yes vote backed rejecting, at first reading, the citizens' bill to change the 1993 family planning and abortion law; **Przeciw** = a No vote opposed rejecting, at first reading, the citizens' bill to change the 1993 family planning and abortion law. _(read by the free session judge)_
- `pl-8-34-1` 2017-01-26 głosowanie nad przyjęciem wniosku o uzupełnienie porządku dziennego o punkt obejmujący informację ministra spr [amendment]: An amendment, an article or one point ('głosowanie nad przyjęciem wniosku o uzupełnienie porządku dziennego o punkt obejmujący informację ministra sprawiedliwoś'): which side is ours depends on its text, which the store 
  - Meaning: **Za** = yes backed adding to the Sejm agenda a statement by Justice Minister Ziobro on why proceedings over alleged offences at a 2016 nationalist anniversary event were dropped; **Przeciw** = no opposed adding to the Sejm agenda that statement by Justice Minister Ziobro on why proceedings over alleged offences at a 2016 nationalist anniversary event were dropped. _(read by the free session judge)_
- `pl-8-29-80` 2016-11-04 głosowanie nad przyjęciem wniosku o odrzucenie w pierwszym czytaniu projektu ustawy zawartego w druku nr 878 [other]: The kind of vote could not be read from its wording ('głosowanie nad przyjęciem wniosku o odrzucenie w pierwszym czytaniu projektu ustawy zawartego w druku nr 878'): read the question put, then write yea/nay.
  - Meaning: **Za** = a Yes vote rejected, at first reading, the members' bill amending the Penal Code; **Przeciw** = a No vote refused to reject that members' Penal Code bill at first reading, so it was not thrown out at this stage. _(read by the free session judge)_
- `pl-8-27-12` 2016-10-06 głosowanie nad przyjęciem wniosku komisji o odrzucenie projektu ustawy zawartego w druku nr 784 [other]: The kind of vote could not be read from its wording ('głosowanie nad przyjęciem wniosku komisji o odrzucenie projektu ustawy zawartego w druku nr 784'): read the question put, then write yea/nay.
  - Meaning: **Za** = a Yes vote backed the committee's motion to reject the citizens' bill amending the family planning, foetal protection and abortion conditions law and the Penal Code; **Przeciw** = a No vote opposed rejecting that citizens' bill on family planning, foetal protection and abortion conditions. _(read by the free session judge)_
- `pl-8-26-18` 2016-09-23 głosowanie nad przyjęciem wniosku o odrzucenie w pierwszym czytaniu projektu ustawy zawartego w druku nr 525 [other]: The kind of vote could not be read from its wording ('głosowanie nad przyjęciem wniosku o odrzucenie w pierwszym czytaniu projektu ustawy zawartego w druku nr 525'): read the question put, then write yea/nay.
  - Meaning: **Za** = a Yes vote rejected, at first reading, the members' bill protecting the life and health of unborn children conceived through IVF, which would amend infertility, penal and family laws; **Przeciw** = a No vote refused to reject that members' bill at first reading, so it was not dismissed at this stage. _(read by the free session judge)_
- `pl-8-26-17` 2016-09-23 głosowanie nad przyjęciem wniosku o odrzucenie w pierwszym czytaniu projektu ustawy zawartego w druku nr 830 [other]: The kind of vote could not be read from its wording ('głosowanie nad przyjęciem wniosku o odrzucenie w pierwszym czytaniu projektu ustawy zawartego w druku nr 830'): read the question put, then write yea/nay.
  - Meaning: **Za** = a Yes vote rejected, at first reading, the citizens' bill on women's rights and conscious parenthood; **Przeciw** = a No vote refused to reject that citizens' bill at first reading, so it was not dismissed at this stage. _(read by the free session judge)_
- `pl-8-26-16` 2016-09-23 głosowanie nad przyjęciem wniosku o skierowanie projektu ustawy zawartego w druku nr 784 do Komisji Polityki S [other]: The kind of vote could not be read from its wording ('głosowanie nad przyjęciem wniosku o skierowanie projektu ustawy zawartego w druku nr 784 do Komisji Polityki Społecznej '): read the question put, then write yea/nay.
  - Meaning: **Za** = a Yes vote sent the citizens' bill on family planning and abortion conditions to three committees: social policy and family, justice and human rights, and health; **Przeciw** = a No vote opposed sending that citizens' bill to those three committees. _(read by the free session judge)_
- `pl-8-26-15` 2016-09-23 głosowanie nad przyjęciem wniosku o odrzucenie w pierwszym czytaniu projektu ustawy zawartego w druku nr 784 [other]: The kind of vote could not be read from its wording ('głosowanie nad przyjęciem wniosku o odrzucenie w pierwszym czytaniu projektu ustawy zawartego w druku nr 784'): read the question put, then write yea/nay.
  - Meaning: **Za** = a Yes vote rejected, at first reading, the citizens' bill on family planning, foetal protection and abortion conditions, and the Penal Code; **Przeciw** = a No vote refused to reject that citizens' bill at first reading, so it was not dismissed at this stage. _(read by the free session judge)_
- `pl-8-25-1` 2016-09-13 głosowanie nad przyjęciem wniosku o uzupełnienie porządku dziennego o punkt obejmujący informację ministra zdr [amendment]: An amendment, an article or one point ('głosowanie nad przyjęciem wniosku o uzupełnienie porządku dziennego o punkt obejmujący informację ministra zdrowia w spr'): which side is ours depends on its text, which the store 
  - Meaning: **Za** = za meant agreeing to add to the Sejm's agenda a health minister's briefing on ensuring pregnancy terminations under article 4a of the 1993 family planning act; **Przeciw** = przeciw meant refusing to add that briefing to the Sejm's agenda, so the agenda stayed unchanged. _(read by the free session judge)_
- `pl-7-101-50` 2015-09-25 głosowanie nad przyjęciem w całości projektu ustawy w brzmieniu z druku nr 3767, wraz z przyjętą poprawką [amendment]: An amendment, an article or one point ('głosowanie nad przyjęciem w całości projektu ustawy w brzmieniu z druku nr 3767, wraz z przyjętą poprawką'): which side is ours depends on its text, which the store does not hold. 
  - Meaning: **Za** = a Yes vote passed the bill amending the law on national and ethnic minorities and regional language as a whole, with its adopted amendment; **Przeciw** = a No vote opposed passing that bill amending the law on national and ethnic minorities and regional language as a whole. _(read by the free session judge)_
- `pl-7-99-98` 2015-09-11 głosowanie nad przyjęciem wniosku o odrzucenie w pierwszym czytaniu projektu ustawy zawartego w druku nr 3806 [other]: The kind of vote could not be read from its wording ('głosowanie nad przyjęciem wniosku o odrzucenie w pierwszym czytaniu projektu ustawy zawartego w druku nr 3806'): read the question put, then write yea/nay.
  - Meaning: **Za** = a Yes vote backed rejecting, at first reading, the citizens' bill amending the abortion law; **Przeciw** = a No vote opposed rejecting, at first reading, the citizens' bill amending the abortion law. _(read by the free session judge)_
- `pl-7-99-56` 2015-09-10 głosowanie nad odrzuceniem 13. poprawki [amendment]: An amendment, an article or one point ('głosowanie nad odrzuceniem 13. poprawki'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Za** = voted to reject Senate amendment 13 to the gender reassignment bill, so that change would not be made; **Przeciw** = voted against rejecting Senate amendment 13 to the gender reassignment bill, so that change stayed in the text. _(read by the free session judge)_
- `pl-7-99-55` 2015-09-10 głosowanie nad odrzuceniem 10. poprawki [amendment]: An amendment, an article or one point ('głosowanie nad odrzuceniem 10. poprawki'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Za** = voted to reject Senate amendment 10 to the gender reassignment bill, so that change would not be made; **Przeciw** = voted against rejecting Senate amendment 10 to the gender reassignment bill, so that change stayed in the text. _(read by the free session judge)_
- `pl-7-99-54` 2015-09-10 głosowanie nad odrzuceniem 9. poprawki [amendment]: An amendment, an article or one point ('głosowanie nad odrzuceniem 9. poprawki'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Za** = voted to reject Senate amendment 9 to the gender reassignment bill, so that change would not be made; **Przeciw** = voted against rejecting Senate amendment 9 to the gender reassignment bill, so that change stayed in the text. _(read by the free session judge)_
- `pl-7-99-53` 2015-09-10 głosowanie nad odrzuceniem 8. poprawki [amendment]: An amendment, an article or one point ('głosowanie nad odrzuceniem 8. poprawki'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Za** = a Yes voted to reject the eighth Senate amendment to the law on legal gender reassignment; **Przeciw** = a No voted against rejecting the eighth Senate amendment to the law on legal gender reassignment. _(read by the free session judge)_
- `pl-7-99-52` 2015-09-10 głosowanie nad odrzuceniem poprawek od 1. do 7., 11., 12. i od 14. do 17. [other]: The kind of vote could not be read from its wording ('głosowanie nad odrzuceniem poprawek od 1. do 7., 11., 12. i od 14. do 17.'): read the question put, then write yea/nay.
  - Meaning: **Za** = a Yes vote rejected amendments 1 to 7, 11, 12 and 14 to 17 to the gender recognition bill; **Przeciw** = a No vote opposed rejecting amendments 1 to 7, 11, 12 and 14 to 17 to the gender recognition bill. _(read by the free session judge)_
- `pl-7-97-17` 2015-07-23 głosowanie nad przyjęciem w całości projektu ustawy w brzmieniu z druku nr 3648 [other]: The kind of vote could not be read from its wording ('głosowanie nad przyjęciem w całości projektu ustawy w brzmieniu z druku nr 3648'): read the question put, then write yea/nay.
  - Meaning: **Za** = a Yes vote adopted the gender recognition bill as a whole, in the text of print 3648; **Przeciw** = a No vote opposed adopting the gender recognition bill as a whole, in the text of print 3648. _(read by the free session judge)_
- `pl-7-95-9` 2015-06-25 głosowanie nad przyjęciem 4. poprawki [amendment]: An amendment, an article or one point ('głosowanie nad przyjęciem 4. poprawki'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Za** = a Yes voted to adopt amendment 4 to the bill on infertility treatment and the law on cell, tissue and organ donation; **Przeciw** = a No voted against adopting amendment 4, leaving the bill's text as it stood. _(read by the free session judge)_
- `pl-7-95-8` 2015-06-25 głosowanie nad przyjęciem 3. poprawki [amendment]: An amendment, an article or one point ('głosowanie nad przyjęciem 3. poprawki'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Za** = a Yes voted to adopt amendment 3 to the bill on infertility treatment and the law on cell, tissue and organ donation; **Przeciw** = a No voted against adopting amendment 3, leaving the bill's text as it stood. _(read by the free session judge)_
- `pl-7-95-7` 2015-06-25 głosowanie nad przyjęciem poprawek 2., 5., 8., od 10. do 12. oraz od 15. do 25. [other]: The kind of vote could not be read from its wording ('głosowanie nad przyjęciem poprawek 2., 5., 8., od 10. do 12. oraz od 15. do 25.'): read the question put, then write yea/nay.
  - Meaning: **Za** = a Yes vote adopted amendments 2, 5, 8, 10 to 12 and 15 to 25 to the infertility treatment bill; **Przeciw** = a No vote opposed adopting those amendments to the infertility treatment bill. _(read by the free session judge)_
- `pl-7-95-6` 2015-06-25 głosowanie nad przyjęciem 1. poprawki [amendment]: An amendment, an article or one point ('głosowanie nad przyjęciem 1. poprawki'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Za** = a Yes voted to adopt amendment 1 to the bill on infertility treatment and the law on cell, tissue and organ donation; **Przeciw** = a No voted against adopting amendment 1, leaving the bill's text as it stood. _(read by the free session judge)_
- `pl-7-95-5` 2015-06-25 głosowanie nad przyjęciem wniosku mniejszości [other]: The kind of vote could not be read from its wording ('głosowanie nad przyjęciem wniosku mniejszości'): read the question put, then write yea/nay.
  - Meaning: **Za** = a Yes vote adopted the minority motion to the infertility treatment bill; **Przeciw** = a No vote opposed adopting that minority motion to the infertility treatment bill. _(read by the free session judge)_
- `pl-7-95-17` 2015-06-25 głosowanie nad przyjęciem w całości projektu ustawy w brzmieniu z druku nr 3470 [other]: The kind of vote could not be read from its wording ('głosowanie nad przyjęciem w całości projektu ustawy w brzmieniu z druku nr 3470'): read the question put, then write yea/nay.
  - Meaning: **Za** = a Yes vote adopted the infertility treatment bill as a whole at third reading, in the text of print 3470; **Przeciw** = a No vote opposed adopting the infertility treatment bill as a whole at third reading, in the text of print 3470. _(read by the free session judge)_
- `pl-7-95-16` 2015-06-25 głosowanie nad przyjęciem 3. wniosku mniejszości [other]: The kind of vote could not be read from its wording ('głosowanie nad przyjęciem 3. wniosku mniejszości'): read the question put, then write yea/nay.
  - Meaning: **Za** = a Yes vote adopted the third minority motion to the bill on infertility treatment; **Przeciw** = a No vote opposed adopting the third minority motion to the bill on infertility treatment. _(read by the free session judge)_
- `pl-7-95-15` 2015-06-25 głosowanie nad przyjęciem 26. poprawki [amendment]: An amendment, an article or one point ('głosowanie nad przyjęciem 26. poprawki'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Za** = a Yes voted to adopt amendment 26 to the bill on infertility treatment and the law on cell, tissue and organ donation; **Przeciw** = a No voted against adopting amendment 26, leaving the bill's text as it stood. _(read by the free session judge)_
- `pl-7-95-14` 2015-06-25 głosowanie nad przyjęciem 14. poprawki [amendment]: An amendment, an article or one point ('głosowanie nad przyjęciem 14. poprawki'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Za** = a Yes voted to adopt amendment 14 to the bill on infertility treatment and the law on cell, tissue and organ donation; **Przeciw** = a No voted against adopting amendment 14, leaving the bill's text as it stood. _(read by the free session judge)_
- `pl-7-95-136` 2015-06-25 głosowanie nad odrzuceniem 1. poprawki Senatu [amendment]: An amendment, an article or one point ('głosowanie nad odrzuceniem 1. poprawki Senatu'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Za** = to adopt the amendment or part put to the vote (“głosowanie nad odrzuceniem 1. poprawki Senatu”) on the text “Pkt 30. porz. dzien. Sprawozdanie Komisji o uchwale Senatu w sprawie ustawy o zmianie…”; **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `pl-7-95-13` 2015-06-25 głosowanie nad przyjęciem 13. poprawki [amendment]: An amendment, an article or one point ('głosowanie nad przyjęciem 13. poprawki'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Za** = a Yes voted to adopt amendment 13 to the bill on infertility treatment and the law on cell, tissue and organ donation; **Przeciw** = a No voted against adopting amendment 13, leaving the bill's text as it stood. _(read by the free session judge)_
- `pl-7-95-12` 2015-06-25 głosowanie nad przyjęciem 9. poprawki [amendment]: An amendment, an article or one point ('głosowanie nad przyjęciem 9. poprawki'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Za** = a Yes voted to adopt amendment 9 to the bill on infertility treatment and the law on cell, tissue and organ donation; **Przeciw** = a No voted against adopting amendment 9, leaving the bill's text as it stood. _(read by the free session judge)_
- `pl-7-95-11` 2015-06-25 głosowanie nad przyjęciem 7. poprawki [amendment]: An amendment, an article or one point ('głosowanie nad przyjęciem 7. poprawki'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Za** = a Yes voted to adopt amendment 7 to the bill on infertility treatment and the law on cell, tissue and organ donation; **Przeciw** = a No voted against adopting amendment 7, leaving the bill's text as it stood. _(read by the free session judge)_
- `pl-7-95-10` 2015-06-25 głosowanie nad przyjęciem 6. poprawki [amendment]: An amendment, an article or one point ('głosowanie nad przyjęciem 6. poprawki'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Za** = a Yes voted to adopt amendment 6 to the bill on infertility treatment and the law on cell, tissue and organ donation; **Przeciw** = a No voted against adopting amendment 6, leaving the bill's text as it stood. _(read by the free session judge)_
- `pl-7-93-54` 2015-05-27 głosowanie nad przyjęciem w całości projektu ustawy w brzmieniu z druku nr 3356 [other]: The kind of vote could not be read from its wording ('głosowanie nad przyjęciem w całości projektu ustawy w brzmieniu z druku nr 3356'): read the question put, then write yea/nay.
  - Meaning: **Za** = a Yes vote adopted, as a whole and in print 3356, the Senate's bill amending the Family and Guardianship Code and the Civil Procedure Code; **Przeciw** = a No vote opposed adopting, as a whole, the bill amending the Family and Guardianship Code and the Civil Procedure Code. _(read by the free session judge)_
- `pl-7-90-38` 2015-04-09 głosowanie nad przyjęciem wniosku o odrzucenie w pierwszym czytaniu poselskiego projektu ustawy o ochronie gen [other]: The kind of vote could not be read from its wording ('głosowanie nad przyjęciem wniosku o odrzucenie w pierwszym czytaniu poselskiego projektu ustawy o ochronie genomu ludzki'): read the question put, then write yea/nay.
  - Meaning: **Za** = a Yes vote backed rejecting, at first reading, the MPs' bill on protecting the human genome and embryo; **Przeciw** = a No vote opposed rejecting, at first reading, the MPs' bill on protecting the human genome and embryo. _(read by the free session judge)_
- `pl-7-90-36` 2015-04-09 głosowanie nad przyjęciem wniosku o odrzucenie w pierwszym czytaniu rządowego projektu ustawy o leczeniu niepł [other]: The kind of vote could not be read from its wording ('głosowanie nad przyjęciem wniosku o odrzucenie w pierwszym czytaniu rządowego projektu ustawy o leczeniu niepłodności'): read the question put, then write yea/nay.
  - Meaning: **Za** = a Yes vote backed rejecting, at first reading, the government's bill on infertility treatment; **Przeciw** = a No vote opposed rejecting, at first reading, the government's bill on infertility treatment. _(read by the free session judge)_
- `pl-7-86-40` 2015-02-06 głosowanie nad przyjęciem w całości projektu ustawy o ratyfikacji Konwencji Rady Europy o zapobieganiu i zwalc [other]: The kind of vote could not be read from its wording ('głosowanie nad przyjęciem w całości projektu ustawy o ratyfikacji Konwencji Rady Europy o zapobieganiu i zwalczaniu prze'): read the question put, then write yea/nay.
  - Meaning: **Za** = a Yes vote adopted, at third reading, the bill ratifying the Istanbul Convention on violence against women; **Przeciw** = a No vote opposed adopting, at third reading, the bill ratifying the Istanbul Convention on violence against women. _(read by the free session judge)_
- `pl-7-86-39` 2015-02-06 głosowanie nad przyjęciem 2. poprawki [amendment]: An amendment, an article or one point ('głosowanie nad przyjęciem 2. poprawki'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Za** = a Yes vote adopted the second amendment to the committee report on ratifying the Istanbul Convention on violence against women; **Przeciw** = a No vote rejected the second amendment, so the report's text stayed as it was. _(read by the free session judge)_
- `pl-7-86-38` 2015-02-06 głosowanie nad przyjęciem 1. poprawki [amendment]: An amendment, an article or one point ('głosowanie nad przyjęciem 1. poprawki'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Za** = a Yes vote adopted the first amendment to the committee report on ratifying the Istanbul Convention on violence against women; **Przeciw** = a No vote rejected the first amendment, so the report's text stayed as it was. _(read by the free session judge)_
- `pl-7-84-122` 2015-01-15 głosowanie nad przyjęciem 14. poprawki wraz z konsekwencją [amendment]: An amendment, an article or one point ('głosowanie nad przyjęciem 14. poprawki wraz z konsekwencją'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Za** = to adopt the amendment or part put to the vote (“głosowanie nad przyjęciem 14. poprawki wraz z konsekwencją”) on the text “Pkt 14. porz. dzien. Sprawozdanie Komisji o rządowym projekcie ustawy o zmianie ustawy o…”; **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- `pl-7-75-39` 2014-09-26 głosowanie nad przyjęciem wniosku o odrzucenie w pierwszym czytaniu poselskiego projektu ustawy o zmianie usta [other]: The kind of vote could not be read from its wording ('głosowanie nad przyjęciem wniosku o odrzucenie w pierwszym czytaniu poselskiego projektu ustawy o zmianie ustawy Kodeks '): read the question put, then write yea/nay.
  - Meaning: **Za** = a Yes vote backed rejecting, at first reading, the MPs' bill amending the Penal Code, which would stop it going further; **Przeciw** = a No vote opposed rejecting the MPs' Penal Code amendment bill at first reading, so it could move on to further stages. _(read by the free session judge)_
- `pl-7-69-52` 2014-06-10 głosowanie nad przyjęciem wniosku o odrzucenie w pierwszym czytaniu poselskiego projektu ustawy o zmianie usta [other]: The kind of vote could not be read from its wording ('głosowanie nad przyjęciem wniosku o odrzucenie w pierwszym czytaniu poselskiego projektu ustawy o zmianie ustawy Kodeks '): read the question put, then write yea/nay.
  - Meaning: **Za** = a Yes vote backed rejecting, at first reading, the MPs' bill amending the Penal Code, which would stop it going further; **Przeciw** = a No vote opposed rejecting the MPs' Penal Code amendment bill at first reading, so it could move on to further stages. _(read by the free session judge)_
- `pl-7-66-44` 2014-04-24 głosowanie nad przyjęciem wniosku komisji o odrzucenie poselskiego projektu ustawy o edukacji seksualnej, zawa [other]: The kind of vote could not be read from its wording ('głosowanie nad przyjęciem wniosku komisji o odrzucenie poselskiego projektu ustawy o edukacji seksualnej, zawartego w dr'): read the question put, then write yea/nay.
  - Meaning: **Za** = a Yes vote backed the committee's motion to reject the MPs' sex education bill, so that it would not proceed; **Przeciw** = a No vote opposed the committee's motion to reject the MPs' sex education bill, keeping the bill open for further consideration. _(read by the free session judge)_
- `pl-7-55-23` 2013-12-06 głosowanie nad przyjęciem wniosku o odrzucenie w pierwszym czytaniu poselskiego projektu ustawy o uzgodnieniu  [other]: The kind of vote could not be read from its wording ('głosowanie nad przyjęciem wniosku o odrzucenie w pierwszym czytaniu poselskiego projektu ustawy o uzgodnieniu płci, zawa'): read the question put, then write yea/nay.
  - Meaning: **Za** = a Yes vote backed rejecting, at first reading, the MPs' bill on legal gender recognition, which would stop it going further; **Przeciw** = a No vote opposed rejecting the MPs' legal gender recognition bill at first reading, so it could move on to further stages. _(read by the free session judge)_
- `pl-7-50-21` 2013-09-27 głosowanie nad przyjęciem wniosku o odrzucenie w pierwszym czytaniu obywatelskiego projektu ustawy o zmianie u [other]: The kind of vote could not be read from its wording ('głosowanie nad przyjęciem wniosku o odrzucenie w pierwszym czytaniu obywatelskiego projektu ustawy o zmianie ustawy o pl'): read the question put, then write yea/nay.
  - Meaning: **Za** = a Yes vote backed rejecting, at first reading, the citizens' bill amending the Family Planning, Foetal Protection and Abortion Conditions Act, which would stop it going further; **Przeciw** = a No vote opposed rejecting that citizens' bill at first reading, so it could move on to further stages. _(read by the free session judge)_
- `pl-7-36-8` 2013-03-22 głosowanie nad przyjęciem wniosku o odrzucenie w pierwszym czytaniu poselskiego projektu ustawy o zmianie usta [other]: The kind of vote could not be read from its wording ('głosowanie nad przyjęciem wniosku o odrzucenie w pierwszym czytaniu poselskiego projektu ustawy o zmianie ustawy Kodeks '): read the question put, then write yea/nay.
  - Meaning: **Za** = yes meant backing the motion to reject, at first reading, the MPs' bill amending the Criminal Code and other laws; **Przeciw** = no meant opposing that rejection, so the bill would continue through the legislative process. _(read by the free session judge)_
- `pl-7-32-49` 2013-01-25 głosowanie nad przyjęciem wniosku o odrzucenie w pierwszym czytaniu poselskiego projektu ustawy o umowie związ [other]: The kind of vote could not be read from its wording ('głosowanie nad przyjęciem wniosku o odrzucenie w pierwszym czytaniu poselskiego projektu ustawy o umowie związku partner'): read the question put, then write yea/nay.
  - Meaning: **Za** = yes meant backing the motion to reject, at first reading, the bill on civil partnership agreements (druk 825); **Przeciw** = no meant opposing that rejection, so the civil partnership agreements bill would continue through the legislative process. _(read by the free session judge)_
- `pl-7-32-48` 2013-01-25 głosowanie nad przyjęciem wniosku o odrzucenie w pierwszym czytaniu poselskiego projektu ustawy Przepisy wprow [other]: The kind of vote could not be read from its wording ('głosowanie nad przyjęciem wniosku o odrzucenie w pierwszym czytaniu poselskiego projektu ustawy Przepisy wprowadzające u'): read the question put, then write yea/nay.
  - Meaning: **Za** = yes meant backing the motion to reject, at first reading, the introductory provisions bill for the civil partnerships act (druk 555); **Przeciw** = no meant opposing that rejection, so the introductory provisions bill would continue through the legislative process. _(read by the free session judge)_
- `pl-7-32-47` 2013-01-25 głosowanie nad przyjęciem wniosku o odrzucenie w pierwszym czytaniu poselskiego projektu ustawy o związkach pa [other]: The kind of vote could not be read from its wording ('głosowanie nad przyjęciem wniosku o odrzucenie w pierwszym czytaniu poselskiego projektu ustawy o związkach partnerskich'): read the question put, then write yea/nay.
  - Meaning: **Za** = yes meant backing the motion to reject the civil partnerships bill (druk 554) at first reading; **Przeciw** = no meant opposing that rejection, so the civil partnerships bill would continue through the legislative process. _(read by the free session judge)_
- `pl-7-32-46` 2013-01-25 głosowanie nad przyjęciem wniosku o odrzucenie w pierwszym czytaniu poselskiego projektu ustawy Przepisy wprow [other]: The kind of vote could not be read from its wording ('głosowanie nad przyjęciem wniosku o odrzucenie w pierwszym czytaniu poselskiego projektu ustawy Przepisy wprowadzające u'): read the question put, then write yea/nay.
  - Meaning: **Za** = yes meant backing the motion to reject, at first reading, the introductory provisions bill for the civil partnerships act (druk 553); **Przeciw** = no meant opposing that rejection, so the introductory provisions bill would continue through the legislative process. _(read by the free session judge)_
- `pl-7-32-45` 2013-01-25 głosowanie nad przyjęciem wniosku o odrzucenie w pierwszym czytaniu poselskiego projektu ustawy o związkach pa [other]: The kind of vote could not be read from its wording ('głosowanie nad przyjęciem wniosku o odrzucenie w pierwszym czytaniu poselskiego projektu ustawy o związkach partnerskich'): read the question put, then write yea/nay.
  - Meaning: **Za** = yes meant backing the motion to reject the civil partnerships bill (druk 552) at first reading; **Przeciw** = no meant opposing that rejection, so the civil partnerships bill would continue through the legislative process. _(read by the free session judge)_
- `pl-7-24-13` 2012-10-24 głosowanie nad przyjęciem wniosku o odrzucenie w całości poselskiego projektu ustawy o zmianie ustawy o planow [other]: The kind of vote could not be read from its wording ('głosowanie nad przyjęciem wniosku o odrzucenie w całości poselskiego projektu ustawy o zmianie ustawy o planowaniu rodzi'): read the question put, then write yea/nay.
  - Meaning: **Za** = yes meant backing the motion to reject the whole bill amending Poland's family planning and abortion law (druk 670); **Przeciw** = no meant opposing that rejection, so the bill amending Poland's family planning and abortion law would continue. _(read by the free session judge)_
- `pl-7-23-19` 2012-10-10 głosowanie nad przyjęciem wniosku o odrzucenie w pierwszym czytaniu poselskiego projektu ustawy o zmianie usta [other]: The kind of vote could not be read from its wording ('głosowanie nad przyjęciem wniosku o odrzucenie w pierwszym czytaniu poselskiego projektu ustawy o zmianie ustawy o plano'): read the question put, then write yea/nay.
  - Meaning: **Za** = yes meant backing the motion to reject, at first reading, the bill amending Poland's family planning and abortion law (druk 670); **Przeciw** = no meant opposing that rejection, so the bill amending Poland's family planning and abortion law would continue through the legislative process. _(read by the free session judge)_
- `pl-7-16-25` 2012-06-15 głosowanie nad przyjęciem wniosku o odrzucenie w całości poselskiego projektu ustawy o zmianie ustawy o przeję [other]: The kind of vote could not be read from its wording ('głosowanie nad przyjęciem wniosku o odrzucenie w całości poselskiego projektu ustawy o zmianie ustawy o przejęciu przez '): read the question put, then write yea/nay.
  - Meaning: **Za** = yes meant backing the motion to reject the whole bill amending the law on State takeover of "dead hand" property (druk 256); **Przeciw** = no meant opposing that rejection, so the bill amending the law on State takeover of "dead hand" property would continue. _(read by the free session judge)_
- `pl-7-16-24` 2012-06-15 głosowanie nad przyjęciem wniosku o odrzucenie w całości poselskiego projektu ustawy o zmianie ustawy o przeję [other]: The kind of vote could not be read from its wording ('głosowanie nad przyjęciem wniosku o odrzucenie w całości poselskiego projektu ustawy o zmianie ustawy o przejęciu przez '): read the question put, then write yea/nay.
  - Meaning: **Za** = yes meant backing the motion to reject the whole bill amending the law on State takeover of "dead hand" property (druk 255); **Przeciw** = no meant opposing that rejection, so the bill amending the law on State takeover of "dead hand" property would continue. _(read by the free session judge)_
- `pl-7-15-20` 2012-05-25 głosowanie nad przyjęciem wniosku o odrzucenie w pierwszym czytaniu poselskiego projektu ustawy o zmianie usta [other]: The kind of vote could not be read from its wording ('głosowanie nad przyjęciem wniosku o odrzucenie w pierwszym czytaniu poselskiego projektu ustawy o zmianie ustawy Kodeks '): read the question put, then write yea/nay.
  - Meaning: **Za** = voting yes would have rejected, at first reading, a members' bill amending the Penal Code (print 383); **Przeciw** = voting no kept that members' bill amending the Penal Code (print 383) under consideration. _(read by the free session judge)_
- `pl-7-15-19` 2012-05-25 głosowanie nad przyjęciem wniosku o odrzucenie w pierwszym czytaniu poselskiego projektu ustawy o zmianie usta [other]: The kind of vote could not be read from its wording ('głosowanie nad przyjęciem wniosku o odrzucenie w pierwszym czytaniu poselskiego projektu ustawy o zmianie ustawy Kodeks '): read the question put, then write yea/nay.
  - Meaning: **Za** = voting yes would have rejected, at first reading, a members' bill amending the Penal Code (print 340); **Przeciw** = voting no kept that members' bill amending the Penal Code (print 340) under consideration. _(read by the free session judge)_
- `pl-7-11-6` 2012-03-30 głosowanie nad przyjęciem wniosku o odrzucenie w pierwszym czytaniu poselskiego projektu ustawy o zmianie usta [other]: The kind of vote could not be read from its wording ('głosowanie nad przyjęciem wniosku o odrzucenie w pierwszym czytaniu poselskiego projektu ustawy o zmianie ustawy Kodeks '): read the question put, then write yea/nay.
  - Meaning: **Za** = voting yes would have rejected, at first reading, a members' bill amending the Penal Code (print 240); **Przeciw** = voting no kept that members' bill amending the Penal Code (print 240) under consideration. _(read by the free session judge)_
- `pl-6-99-170` 2011-08-31 głosowanie nad przyjęciem wniosku o odrzucenie w całości projektu ustawy o zmianie ustawy o planowaniu rodziny [other]: The kind of vote could not be read from its wording ('głosowanie nad przyjęciem wniosku o odrzucenie w całości projektu ustawy o zmianie ustawy o planowaniu rodziny, ochronie'): read the question put, then write yea/nay.
  - Meaning: **Za** = voting yes would have rejected, as a whole, the bill amending the abortion and family planning law (print 4222); **Przeciw** = voting no kept that bill amending the abortion and family planning law (print 4222) under consideration. _(read by the free session judge)_
- `pl-6-95-128` 2011-07-01 głosowanie nad przyjęciem wniosku o skierowanie obywatelskiego projektu ustawy o zmianie ustawy o planowaniu r [other]: The kind of vote could not be read from its wording ('głosowanie nad przyjęciem wniosku o skierowanie obywatelskiego projektu ustawy o zmianie ustawy o planowaniu rodziny, oc'): read the question put, then write yea/nay.
  - Meaning: **Za** = voting yes would have sent the citizens' bill amending the abortion and family planning law (print 4222) to the Social Policy and Family and Health committees; **Przeciw** = voting no would have kept that citizens' bill (print 4222) from being referred to the Social Policy and Family and Health committees. _(read by the free session judge)_
- `pl-6-95-126` 2011-07-01 głosowanie nad przyjęciem wniosku o odrzucenie w pierwszym czytaniu obywatelskiego projektu ustawy o zmianie u [other]: The kind of vote could not be read from its wording ('głosowanie nad przyjęciem wniosku o odrzucenie w pierwszym czytaniu obywatelskiego projektu ustawy o zmianie ustawy o pl'): read the question put, then write yea/nay.
  - Meaning: **Za** = voting yes would have rejected, at first reading, the citizens' bill amending the abortion and family planning law (print 4222); **Przeciw** = voting no kept that citizens' bill amending the abortion and family planning law (print 4222) under consideration. _(read by the free session judge)_
- `pl-6-93-49` 2011-05-27 głosowanie nad przyjęciem w całości projektu uchwały w sprawie uznania projektu rozporządzenia Rady w sprawie  [other]: The kind of vote could not be read from its wording ('głosowanie nad przyjęciem w całości projektu uchwały w sprawie uznania projektu rozporządzenia Rady w sprawie jurysdykcj'): read the question put, then write yea/nay.
  - Meaning: **Za** = voting to adopt the resolution that the EU draft regulation on property rights of registered partnerships breaches the principle of subsidiarity; **Przeciw** = voting against the resolution that the EU draft regulation on property rights of registered partnerships breaches the principle of subsidiarity. _(read by the free session judge)_
- `pl-6-87-6` 2011-03-18 głosowanie nad przyjęciem w całości projektu rezolucji w sprawie wezwania Prezydenta Rzeczypospolitej Polskiej [other]: The kind of vote could not be read from its wording ('głosowanie nad przyjęciem w całości projektu rezolucji w sprawie wezwania Prezydenta Rzeczypospolitej Polskiej, Prezesa '): read the question put, then write yea/nay.
  - Meaning: **Za** = voting to adopt the resolution calling on the President, Prime Minister and Foreign Minister to act to protect persecuted Christians worldwide; **Przeciw** = voting against adopting that resolution on protecting persecuted Christians worldwide. _(read by the free session judge)_
- `pl-6-77-99` 2010-10-29 głosowanie nad przyjęciem wniosku o odrzucenie w pierwszym czytaniu poselskiego projektu ustawy o zakazie zapł [other]: The kind of vote could not be read from its wording ('głosowanie nad przyjęciem wniosku o odrzucenie w pierwszym czytaniu poselskiego projektu ustawy o zakazie zapłodnienia p'): read the question put, then write yea/nay.
  - Meaning: **Za** = voting to reject at first reading the MPs' bill banning in vitro fertilisation and the manipulation of human genetic information; **Przeciw** = voting against rejecting that bill at first reading. _(read by the free session judge)_
- `pl-6-77-98` 2010-10-29 głosowanie nad przyjęciem wniosku o skierowanie poselskiego projektu ustawy o ochronie genomu ludzkiego i embr [other]: The kind of vote could not be read from its wording ('głosowanie nad przyjęciem wniosku o skierowanie poselskiego projektu ustawy o ochronie genomu ludzkiego i embrionu ludzk'): read the question put, then write yea/nay.
  - Meaning: **Za** = voting to send the MPs' bill on protecting the human genome and embryo (print 3466) to a special committee; **Przeciw** = voting against sending that bill to a special committee. _(read by the free session judge)_
- `pl-6-77-97` 2010-10-29 głosowanie nad przyjęciem wniosku o odrzucenie w pierwszym czytaniu poselskiego projektu ustawy o ochronie gen [other]: The kind of vote could not be read from its wording ('głosowanie nad przyjęciem wniosku o odrzucenie w pierwszym czytaniu poselskiego projektu ustawy o ochronie genomu ludzki'): read the question put, then write yea/nay.
  - Meaning: **Za** = voting to reject at first reading the MPs' bill on protecting the human genome and embryo (print 3466); **Przeciw** = voting against rejecting that bill at first reading. _(read by the free session judge)_
- `pl-6-77-96` 2010-10-29 głosowanie nad przyjęciem wniosku o skierowanie poselskiego projektu ustawy o ochronie genomu ludzkiego i embr [other]: The kind of vote could not be read from its wording ('głosowanie nad przyjęciem wniosku o skierowanie poselskiego projektu ustawy o ochronie genomu ludzkiego i embrionu ludzk'): read the question put, then write yea/nay.
  - Meaning: **Za** = voting to send the MPs' bill on protecting the human genome and embryo and creating a Polish Bioethics Council to a special committee; **Przeciw** = voting against sending that bill to a special committee. _(read by the free session judge)_
- `pl-6-77-95` 2010-10-29 głosowanie nad przyjęciem wniosku o odrzucenie w pierwszym czytaniu poselskiego projektu ustawy o ochronie gen [other]: The kind of vote could not be read from its wording ('głosowanie nad przyjęciem wniosku o odrzucenie w pierwszym czytaniu poselskiego projektu ustawy o ochronie genomu ludzki'): read the question put, then write yea/nay.
  - Meaning: **Za** = voting to reject at first reading the MPs' bill on protecting the human genome and embryo and creating a Polish Bioethics Council; **Przeciw** = voting against rejecting that bill at first reading. _(read by the free session judge)_
- `pl-6-55-46` 2009-12-03 głosowanie nad przyjęciem w całości projektu uchwały w sprawie ochrony wolności wyznania i promocji wartości b [other]: The kind of vote could not be read from its wording ('głosowanie nad przyjęciem w całości projektu uchwały w sprawie ochrony wolności wyznania i promocji wartości będących ws'): read the question put, then write yea/nay.
  - Meaning: **Za** = voting Za adopted the whole resolution on protecting freedom of religion and promoting values shared by European nations, as proposed by the committee; **Przeciw** = voting Przeciw opposed adopting the whole resolution on protecting freedom of religion and promoting values shared by European nations, as proposed by the committee. _(read by the free session judge)_

## Confirmed

### [x] `pl-10-67-136` poprawka 15

- out of play: A drafting amendment narrowing a transplant-medicine clause to organ retrieval and transplantation: it says nothing about consent or donation.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Za** = yes voted to adopt amendment 15 to the government bill amending the law on publicly funded healthcare services; **Przeciw** = no voted against adopting amendment 15, so the bill stayed as it stood on this point. _(read by the free session judge)_

### [x] `pl-10-67-9` poprawka 2

- out of play: Polska 2050's amendment 2 to the abortion bill (10/223): priority psychological care for six months after an abortion. A support measure that neither widens nor narrows the grounds; the pro-life lobbi; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Za** = to adopt amendment 2 to 10/223 (Amends the 1993 family planning act to reverse the Constitutional Tribunal's October 2020 ruling (eugenic…); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-67-8` wniosek mniejszości 2

- out of play: Józefaciuk's minority motion 2 to the abortion bill (10/223): psychological help for the woman, the father and close persons. A support measure that neither widens nor narrows the grounds.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Za** = to adopt the committee minority's motion to 10/223 (Amends the 1993 family planning act to reverse the Constitutional Tribunal's October 2020 ruling (eugenic…); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-67-7` wniosek mniejszości 1

- out of play: Józefaciuk's minority motion 1 to the abortion bill (10/223): an optional psychologist-led consultation with a close person, including the father, 'not a condition' of the abortion. It pulls both ways; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Za** = to adopt the committee minority's motion to 10/223 (Amends the 1993 family planning act to reverse the Constitutional Tribunal's October 2020 ruling (eugenic…); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-67-6` poprawka 1

- out of play: Polska 2050's amendment 1 to the abortion bill (10/223): informing the woman about psychological help. A support measure inside a bill against us that neither widens nor narrows the grounds; the pro-l; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Za** = to adopt amendment 1 to 10/223 (Amends the 1993 family planning act to reverse the Constitutional Tribunal's October 2020 ruling (eugenic…); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-67-5` wniosek o odrzucenie w całości projektu.

- Za +2 / Przeciw -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-23 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to reject 10/223 (Amends the 1993 family planning act to reverse the Constitutional Tribunal's October 2020 ruling (eugenic…) outright at this stage (a motion to reject); **Przeciw** = against rejecting it, so it goes on. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-67-4` głosowanie nad całością projektu.

- Za -2 / Przeciw +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-23 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to pass 10/611 (partial decriminalisation of abortion and of helping a woman to one) as a whole; **Przeciw** = against passing it. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-67-3` wniosek o odrzucenie w całości projektu.

- Za +2 / Przeciw -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-23 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to reject 10/611 (partial decriminalisation of abortion and of helping a woman to one) outright at this stage (a motion to reject); **Przeciw** = against rejecting it, so it goes on. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-67-10` głosowanie nad całością projektu.

- Za -2 / Przeciw +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-23 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to pass 10/223 (Amends the 1993 family planning act to reverse the Constitutional Tribunal's October 2020 ruling (eugenic…) as a whole; **Przeciw** = against passing it. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-65-89` wniosek mniejszości 1

- out of play: A minority motion adding 'freedom of conscience and worldview pluralism' to the patriotic-education preamble, which keeps its reference to Christian values: it pulls both ways.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Za** = voting Yes backed the committee minority's motion on the bill on patriotic education, which amends several other laws; **Przeciw** = voting No opposed the committee minority's motion, leaving the patriotic education bill as the committee had drafted it. _(read by the free session judge)_

### [x] `pl-10-65-11` głosowanie nad ponownym uchwaleniem ustawy

- Za -2 / Przeciw +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to pass 10/2111 (Implementing act for 10/2110) again, overriding the President's veto; **Przeciw** = against passing it again, so the veto stands. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-65-10` głosowanie nad ponownym uchwaleniem ustawy

- Za -2 / Przeciw +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to pass 10/2110 (registered cohabitation contracts) again, overriding the President's veto; **Przeciw** = against passing it again, so the veto stands. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-64-63` poprawka 1

- out of play: Adds three appointed members to an advisory digital services council: no clear effect on speech.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Za** = to adopt amendment 1 to 10/2694 (Second DSA implementation bill: UKE as the digital services coordinator, disinformation and illegal-content…); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-63-44` wniosek o odrzucenie projektu w pierwszym czytaniu.

- out of play: Migration (area 11): never scored (settled positions, area 11 none).; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Za** = to reject 10/2602 (Citizens' bill on internal security and the EU migration pact (art. 72 TFEU)) outright at this stage (a motion to reject); **Przeciw** = against rejecting it, so it goes on. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-63-36` głosowanie nad całością projektu.

- Za -2 / Przeciw +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to pass 10/2694 (Second DSA implementation bill: UKE as the digital services coordinator, disinformation and illegal-content…) as a whole; **Przeciw** = against passing it. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-63-35` poprawka 10

- out of play: Not scored (amendment reading, 2026-10-12): Deletes article 3, which only amends a procedural rule on enforcement complaints in administrative execution; technical, no CitizenGO stake.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Za** = to adopt amendment 10 to 10/2694 (Second DSA implementation bill: UKE as the digital services coordinator, disinformation and illegal-content…); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-63-34` poprawka 9

- Za +2 / Przeciw -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to adopt amendment 9 to 10/2694 (Second DSA implementation bill: UKE as the digital services coordinator, disinformation and illegal-content…); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-63-33` poprawka 8

- out of play: Not scored (amendment reading, 2026-10-12): Sets a one-month decision deadline and puts the burden of proof on the inspected firm over returning seized documents; procedural, no CitizenGO stake.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Za** = to adopt amendment 8 to 10/2694 (Second DSA implementation bill: UKE as the digital services coordinator, disinformation and illegal-content…); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-63-32` poprawka 7

- out of play: Not scored (amendment reading, 2026-10-12): Limits vetted researchers' use of platform data to the stated project and revokes status on misuse; a data protection rule with no clear CitizenGO stake.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Za** = to adopt amendment 7 to 10/2694 (Second DSA implementation bill: UKE as the digital services coordinator, disinformation and illegal-content…); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-63-31` poprawki nr 3 i 5

- out of play: Not scored (amendment reading, 2026-10-12): Requires the data protection authority and other bodies to be consulted before trusted flagger and vetted researcher status is granted; procedural vetting, ; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Za** = to adopt amendments 3 and 5 to 10/2694 (Second DSA implementation bill: UKE as the digital services coordinator, disinformation and illegal-content…); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-63-30` poprawka 2

- out of play: The make-up of an advisory digital services council: no clear effect on speech.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Za** = to adopt amendment 2 to 10/2694 (Second DSA implementation bill: UKE as the digital services coordinator, disinformation and illegal-content…); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-63-29` poprawka 1

- out of play: Not scored (amendment reading, 2026-10-12): Lets the digital services coordinator ask UOKiK or KRRiT to supplement their annual report within set deadlines; a technical oversight rule with no CitizenG; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Za** = to adopt amendment 1 to 10/2694 (Second DSA implementation bill: UKE as the digital services coordinator, disinformation and illegal-content…); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-61-40` wniosek o odrzucenie projektu w pierwszym czytaniu.

- Za -2 / Przeciw +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to reject 10/2623 (repeals the duty to use gender-neutral job titles in job adverts) outright at this stage (a motion to reject); **Przeciw** = against rejecting it, so it goes on. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-61-35` poprawki nr 4 oraz 6-8

- Za +1 / Przeciw -1; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Za** = voting Yes meant adopting amendments 4 and 6 to 8 to the government bill amending the Patients' Rights and Patient Ombudsman Act; **Przeciw** = voting No meant not adopting amendments 4 and 6 to 8 to the government bill amending the Patients' Rights and Patient Ombudsman Act. _(read by the free session judge)_

### [x] `pl-10-58-99` poprawka 64

- Za -2 / Przeciw +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to adopt amendment 64 to 10/2111 (Implementing act for 10/2110); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-58-98` poprawka 63

- Za -2 / Przeciw +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to adopt amendment 63 to 10/2111 (Implementing act for 10/2110); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-58-97` poprawka 62

- Za -2 / Przeciw +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to adopt amendment 62 to 10/2111 (Implementing act for 10/2110); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-58-96` poprawka 61

- Za -2 / Przeciw +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to adopt amendment 61 to 10/2111 (Implementing act for 10/2110); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-58-95` poprawka 60

- Za -2 / Przeciw +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to adopt amendment 60 to 10/2111 (Implementing act for 10/2110); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-58-94` poprawka 59

- Za -2 / Przeciw +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to adopt amendment 59 to 10/2111 (Implementing act for 10/2110); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-58-93` poprawka 58

- Za -2 / Przeciw +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to adopt amendment 58 to 10/2111 (Implementing act for 10/2110); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-58-92` poprawki nr 55-56

- Za -2 / Przeciw +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to adopt amendment 55 to 10/2111 (Implementing act for 10/2110); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-58-91` poprawka 54

- Za -2 / Przeciw +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to adopt amendment 54 to 10/2111 (Implementing act for 10/2110); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-58-90` poprawka 53

- Za -2 / Przeciw +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to adopt amendment 53 to 10/2111 (Implementing act for 10/2110); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-58-89` poprawka 51

- Za -2 / Przeciw +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to adopt amendment 51 to 10/2111 (Implementing act for 10/2110); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-58-88` poprawka 50

- Za -2 / Przeciw +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to adopt amendment 50 to 10/2111 (Implementing act for 10/2110); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-58-87` poprawka 49

- Za -2 / Przeciw +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to adopt amendment 49 to 10/2111 (Implementing act for 10/2110); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-58-86` poprawka 48

- Za -2 / Przeciw +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to adopt amendment 48 to 10/2111 (Implementing act for 10/2110); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-58-85` poprawka 47

- Za -2 / Przeciw +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to adopt amendment 47 to 10/2111 (Implementing act for 10/2110); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-58-84` poprawka 43

- Za -2 / Przeciw +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to adopt amendment 43 to 10/2111 (Implementing act for 10/2110); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-58-83` poprawki nr 39-42

- Za -2 / Przeciw +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to adopt amendment 39 to 10/2111 (Implementing act for 10/2110); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-58-82` poprawka 37

- Za -2 / Przeciw +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to adopt amendment 37 to 10/2111 (Implementing act for 10/2110); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-58-81` poprawka 36

- out of play: Not scored (amendment reading, 2026-10-12): Lewica amendment deleting art 152, which would add a partner section to the security vetting questionnaire; a minor administrative trim of the bill with no ; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Za** = to adopt amendment 36 to 10/2111 (Implementing act for 10/2110); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-58-80` poprawki nr 35 i 52

- Za -2 / Przeciw +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to adopt amendments 35 and 52 to 10/2111 (Implementing act for 10/2110); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-58-79` poprawki nr 34 i 65

- Za -2 / Przeciw +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to adopt amendments 34 and 65 to 10/2111 (Implementing act for 10/2110); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-58-78` poprawka 32

- Za -2 / Przeciw +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to adopt amendment 32 to 10/2111 (Implementing act for 10/2110); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-58-77` poprawka 31

- out of play: Not scored (amendment reading, 2026-10-12): Lewica amendment deleting a point in the intelligence services law (art 95 pkt 6), apparently a consolidation change with no clear CitizenGO stake.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Za** = to adopt amendment 31 to 10/2111 (Implementing act for 10/2110); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-58-76` poprawka 25

- Za -2 / Przeciw +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to adopt amendment 25 to 10/2111 (Implementing act for 10/2110); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-58-75` poprawki nr 23-24 i 33

- Za -2 / Przeciw +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to adopt amendment 23 to 10/2111 (Implementing act for 10/2110); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-58-74` poprawka 19

- Za -2 / Przeciw +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to adopt amendment 19 to 10/2111 (Implementing act for 10/2110); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-58-73` poprawka 18

- Za -2 / Przeciw +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to adopt amendment 18 to 10/2111 (Implementing act for 10/2110); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-58-72` poprawka 13

- Za -2 / Przeciw +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to adopt amendment 13 to 10/2111 (Implementing act for 10/2110); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-58-71` poprawki nr 8-12, 14-17, 20-22, 26-30 i 57

- Za -2 / Przeciw +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to adopt amendment 8 to 10/2111 (Implementing act for 10/2110); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-58-70` poprawka 7

- Za -2 / Przeciw +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to adopt amendment 7 to 10/2111 (Implementing act for 10/2110); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-58-69` poprawka 6

- Za -2 / Przeciw +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to adopt amendment 6 to 10/2111 (Implementing act for 10/2110); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-58-68` poprawka nr 5, wniosek mniejszości nr 3

- Za -2 / Przeciw +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to adopt amendment 5 to 10/2111 (Implementing act for 10/2110); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-58-67` poprawka nr 4, wniosek mniejszości nr 2

- Za -2 / Przeciw +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to adopt amendment 4 to 10/2111 (Implementing act for 10/2110); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-58-66` poprawka nr 3, wniosek mniejszości nr 1

- Za -2 / Przeciw +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to adopt amendment 3 to 10/2111 (Implementing act for 10/2110); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-58-65` poprawka 2

- Za -2 / Przeciw +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to adopt amendment 2 to 10/2111 (Implementing act for 10/2110); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-58-64` poprawki nr 1, 38 oraz 44-46

- Za -2 / Przeciw +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to adopt amendments 1 and 38 to 10/2111 (Implementing act for 10/2110); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-58-63` wniosek o odrzucenie w całości projektu.

- Za +2 / Przeciw -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to reject 10/2111 (Implementing act for 10/2110) outright at this stage (a motion to reject); **Przeciw** = against rejecting it, so it goes on. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-58-62` głosowanie nad całością projektu.

- Za -2 / Przeciw +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to pass 10/2110 (registered cohabitation contracts) as a whole; **Przeciw** = against passing it. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-58-61` poprawka 39

- out of play: Not scored (amendment reading, 2026-10-12): Consequential wording on documents proving the agreement ended; technical.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Za** = to adopt amendment 39 to 10/2110 (registered cohabitation contracts); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-58-60` poprawka 15

- out of play: Not scored (amendment reading, 2026-10-12): Clarifies how a one-sided notarial declaration ends the agreement; technical.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Za** = to adopt amendment 15 to 10/2110 (registered cohabitation contracts); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-58-59` poprawka 12

- Za -1 / Przeciw +1; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Za** = to adopt amendment 12 to 10/2110 (registered cohabitation contracts); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-58-58` wniosek mniejszości 2

- Za -2 / Przeciw +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to adopt the committee minority's motion to 10/2110 (registered cohabitation contracts); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-58-57` wniosek mniejszości 1

- Za +2 / Przeciw -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to adopt the committee minority's motion to 10/2110 (registered cohabitation contracts); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-58-56` poprawki nr 4-5, 7, 11, 14, 36 i 38

- Za -2 / Przeciw +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to adopt amendment 4 to 10/2110 (registered cohabitation contracts); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-58-55` poprawki nr 1-3, 6, 8-10, 13, 16-35, 37 i 40

- Za -2 / Przeciw +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to adopt amendment 1 to 10/2110 (registered cohabitation contracts); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-58-54` wniosek o odrzucenie w całości projektu.

- Za +2 / Przeciw -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to reject 10/2110 (registered cohabitation contracts) outright at this stage (a motion to reject); **Przeciw** = against rejecting it, so it goes on. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-58-133` poprawka 4

- out of play: Not scored (amendment reading, 2026-10-12): Senate amendment clarifying the transitional rule so the new procedural article applies only to steps taken after entry into force; technical.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Za** = to adopt amendment 4 to 10/2488 (special protection for people in public debate (passed, Dz.U. 2026 poz. 830)); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-58-132` poprawka 3

- out of play: Not scored (amendment reading, 2026-10-12): Senate amendment adding "im" in article 10 so the duty to file a pleading covers both parties; drafting only.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Za** = to adopt amendment 3 to 10/2488 (special protection for people in public debate (passed, Dz.U. 2026 poz. 830)); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-58-131` poprawka 2

- Za +2 / Przeciw -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to adopt amendment 2 to 10/2488 (special protection for people in public debate (passed, Dz.U. 2026 poz. 830)); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-58-130` poprawka 1

- out of play: Not scored (amendment reading, 2026-10-12): Senate amendment trimming a cross-reference in article 6 to the Civil Procedure Code; drafting only.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Za** = to adopt amendment 1 to 10/2488 (special protection for people in public debate (passed, Dz.U. 2026 poz. 830)); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-58-103` głosowanie nad całością projektu.

- Za -2 / Przeciw +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to pass 10/2111 (Implementing act for 10/2110) as a whole; **Przeciw** = against passing it. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-58-102` poprawka 68

- Za -2 / Przeciw +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to adopt amendment 68 to 10/2111 (Implementing act for 10/2110); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-58-101` poprawka 67

- Za -2 / Przeciw +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to adopt amendment 67 to 10/2111 (Implementing act for 10/2110); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-58-100` poprawka 66

- Za -2 / Przeciw +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to adopt amendment 66 to 10/2111 (Implementing act for 10/2110); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-58-2` wniosek o uzupełnienie porządku dziennego oraz wniosek o skrócenie terminu, o którym mowa w art. 44 ust. 3 regulaminu Sejmu w sprawie sprawozdania z druku nr 25

- out of play: Not scored (amendment reading, 2026-10-12): Procedural motion to add the committee report to the agenda and shorten the deadline; not an amendment to the text.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Za** = added the committee report on print 2594, the act implementing the cohabitation contracts law, to the Sejm agenda and shortened the usual waiting period; **Przeciw** = refused to add the report to the agenda or shorten the waiting period. _(read by the free session judge)_

### [x] `pl-10-58-1` wniosek o uzupełnienie porządku dziennego oraz wniosek o skrócenie terminu, o którym mowa w art. 44 ust. 3 regulaminu Sejmu w sprawie sprawozdania z druku nr 25

- out of play: Not scored (amendment reading, 2026-10-12): Procedural motion to add the committee report to the agenda and shorten the deadline; not an amendment to the text.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Za** = added the committee report on print 2593, the registered cohabitation contracts bill, to the Sejm agenda and shortened the usual waiting period; **Przeciw** = refused to add the report to the agenda or shorten the waiting period. _(read by the free session judge)_

### [x] `pl-10-57-91` głosowanie nad całością projektu.

- Za +2 / Przeciw -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to pass 10/2488 (special protection for people in public debate (passed, Dz.U. 2026 poz. 830)) as a whole; **Przeciw** = against passing it. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-57-90` poprawka 20

- out of play: Not scored (amendment reading, 2026-10-12): KO transitional amendment applying the new article 4[1] to pending cases; procedural, no clear CitizenGO stake.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Za** = to adopt amendment 20 to 10/2488 (special protection for people in public debate (passed, Dz.U. 2026 poz. 830)); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-57-89` poprawka 19

- out of play: Not scored (amendment reading, 2026-10-12): KO amendment replacing "social" with "non-governmental" organisations in article 16; terminology only.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Za** = to adopt amendment 19 to 10/2488 (special protection for people in public debate (passed, Dz.U. 2026 poz. 830)); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-57-88` poprawka 18

- out of play: Not scored (amendment reading, 2026-10-12): KO amendment adding "or registered office" to the venue rule in article 15; technical.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Za** = to adopt amendment 18 to 10/2488 (special protection for people in public debate (passed, Dz.U. 2026 poz. 830)); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-57-87` poprawka 16

- Za +2 / Przeciw -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to adopt amendment 16 to 10/2488 (special protection for people in public debate (passed, Dz.U. 2026 poz. 830)); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-57-86` poprawka 15

- out of play: Not scored (amendment reading, 2026-10-12): KO amendment renaming chapter 3 as claims constituting abuse of procedure; a heading change only.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Za** = to adopt amendment 15 to 10/2488 (special protection for people in public debate (passed, Dz.U. 2026 poz. 830)); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-57-85` poprawka 14

- out of play: Not scored (amendment reading, 2026-10-12): KO amendment renaming chapter 2 as manifestly unfounded claims; a heading change only.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Za** = to adopt amendment 14 to 10/2488 (special protection for people in public debate (passed, Dz.U. 2026 poz. 830)); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-57-84` poprawka 13

- Za +2 / Przeciw -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to adopt amendment 13 to 10/2488 (special protection for people in public debate (passed, Dz.U. 2026 poz. 830)); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-57-83` poprawka 12

- Za +2 / Przeciw -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to adopt amendment 12 to 10/2488 (special protection for people in public debate (passed, Dz.U. 2026 poz. 830)); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-57-82` poprawki nr 11 i 17

- out of play: Not scored (amendment reading, 2026-10-12): KO amendments deleting article 6 and creating a new chapter 3a on other suits meant to suppress debate; structural reorganisation with unclear net effect.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Za** = to adopt amendments 11 and 17 to 10/2488 (special protection for people in public debate (passed, Dz.U. 2026 poz. 830)); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-57-81` poprawka 10

- Za +2 / Przeciw -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to adopt amendment 10 to 10/2488 (special protection for people in public debate (passed, Dz.U. 2026 poz. 830)); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-57-80` poprawka 9

- Za +2 / Przeciw -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to adopt amendment 9 to 10/2488 (special protection for people in public debate (passed, Dz.U. 2026 poz. 830)); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-57-79` poprawki nr 7-8

- out of play: Not scored (amendment reading, 2026-10-12): KO procedural amendments on the security deposit rules (consecutive provisions and deadline); no CitizenGO stake.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Za** = to adopt amendment 7 to 10/2488 (special protection for people in public debate (passed, Dz.U. 2026 poz. 830)); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-57-78` poprawka 6

- out of play: Not scored (amendment reading, 2026-10-12): KO procedural amendment on costs of counterclaims in the security deposit rules; no CitizenGO stake.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Za** = to adopt amendment 6 to 10/2488 (special protection for people in public debate (passed, Dz.U. 2026 poz. 830)); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-57-77` poprawka 5

- Za +2 / Przeciw -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to adopt amendment 5 to 10/2488 (special protection for people in public debate (passed, Dz.U. 2026 poz. 830)); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-57-76` poprawka 4

- out of play: Not scored (amendment reading, 2026-10-12): KO amendment redrafting a category in article 2 to cover suspected offences or administrative penalties; a scope and drafting detail with unclear effect on ; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Za** = to adopt amendment 4 to 10/2488 (special protection for people in public debate (passed, Dz.U. 2026 poz. 830)); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-57-75` poprawka 3

- Za +2 / Przeciw -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to adopt amendment 3 to 10/2488 (special protection for people in public debate (passed, Dz.U. 2026 poz. 830)); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-57-74` poprawka 2

- Za +2 / Przeciw -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to adopt amendment 2 to 10/2488 (special protection for people in public debate (passed, Dz.U. 2026 poz. 830)); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-57-73` poprawka 1

- out of play: Not scored (amendment reading, 2026-10-12): KO amendment retitling the anti-SLAPP law to say it covers civil proceedings; a labelling change with no CitizenGO stake.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Za** = to adopt amendment 1 to 10/2488 (special protection for people in public debate (passed, Dz.U. 2026 poz. 830)); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-53-66` głosowanie nad całością projektu.

- Za -2 / Przeciw +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = passing the government bill amending the Family and Guardianship Code and related laws as a whole; **Przeciw** = voting against passing the government bill amending the Family and Guardianship Code and related laws as a whole. _(read by the free session judge)_

### [x] `pl-10-53-65` poprawka 3

- Za +2 / Przeciw -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = adopting amendment 3 to the government bill amending the Family and Guardianship Code, changing the bill's text; **Przeciw** = rejecting amendment 3, leaving that part of the Family and Guardianship Code bill as it stood. _(read by the free session judge)_

### [x] `pl-10-53-64` poprawka 2

- out of play: Not scored (amendment reading, 2026-10-12): KO technical amendment aligning the registrar's notice about criminal liability for false statements in the non-court divorce procedure; drafting only.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Za** = adopting amendment 2 to the government bill amending the Family and Guardianship Code, changing the bill's text; **Przeciw** = rejecting amendment 2, leaving that part of the Family and Guardianship Code bill as it stood. _(read by the free session judge)_

### [x] `pl-10-53-63` poprawka 1

- out of play: Not scored (amendment reading, 2026-10-12): KO technical amendment changing "zapewnienie" to plural in the non-court divorce provision; no substantive effect on CitizenGO's stake.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Za** = adopting amendment 1 to the government bill amending the Family and Guardianship Code, changing the bill's text; **Przeciw** = rejecting amendment 1, leaving that part of the Family and Guardianship Code bill as it stood. _(read by the free session judge)_

### [x] `pl-10-53-62` wniosek o odrzucenie w całości projektu.

- Za +2 / Przeciw -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = rejecting the whole government bill amending the Family and Guardianship Code and related laws, so it would go no further; **Przeciw** = refusing to reject the government bill amending the Family and Guardianship Code, so it continues through the Sejm. _(read by the free session judge)_

### [x] `pl-10-52-78` głosowanie nad przyjęciem wniosku z druków.

- out of play: The membership of a special committee: procedure.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Za** = to approve the membership of the special committee that will examine bills on the status of a closest person in a relationship and on cohabitation agreements; **Przeciw** = to reject the proposed membership of that special committee on closest-person status and cohabitation agreements. _(read by the free session judge)_

### [x] `pl-10-51-79` głosowanie nad całością projektu.

- out of play: No CitizenGO stake (Chris, 12 Oct 2026): Procedural: creates the committee for 10/2110 and 10/2111 (both against us); confirmed by Christopher Joyce on 2026-10-12
- Meaning: **Za** = passing the resolution as a whole to set up an extraordinary committee for laws on the legal status of close persons; **Przeciw** = voting against the resolution to set up an extraordinary committee for laws on the legal status of close persons. _(read by the free session judge)_

### [x] `pl-10-51-78` wniosek o przystąpienie do drugiego czytania bez kierowania projektu do komisji

- out of play: Procedural (wniosek o przystąpienie do drugiego czytania bez kierowania projektu do komisji): it decides the timetable or the handling, not the substance, so neither lobby tells members apart on our g; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Za** = moving straight to the second reading of the resolution setting up the extraordinary committee on the status of close persons, without first sending it to a committee; **Przeciw** = opposing a straight move to second reading, so the resolution setting up the committee on the status of close persons would first go to a committee. _(read by the free session judge)_

### [x] `pl-10-51-77` wniosek o odrzucenie projektu uchwały w pierwszym czytaniu

- out of play: No CitizenGO stake (Chris, 12 Oct 2026): Procedural: creates the committee for 10/2110 and 10/2111 (both against us); confirmed by Christopher Joyce on 2026-10-12
- Meaning: **Za** = rejecting at first reading the draft resolution to set up an extraordinary committee for laws on the legal status of close persons, so it would go no further; **Przeciw** = refusing to reject the draft resolution setting up an extraordinary committee on the status of close persons, so it continues. _(read by the free session judge)_

### [x] `pl-10-51-73` wniosek o odrzucenie projektu w pierwszym czytaniu.

- Za +2 / Przeciw -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to reject 10/2111 (Implementing act for 10/2110) outright at this stage (a motion to reject); **Przeciw** = against rejecting it, so it goes on. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-51-72` wniosek o odrzucenie projektu w pierwszym czytaniu.

- Za +2 / Przeciw -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to reject 10/2110 (registered cohabitation contracts) outright at this stage (a motion to reject); **Przeciw** = against rejecting it, so it goes on. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-50-105` wniosek o odrzucenie projektu w pierwszym czytaniu.

- Za +2 / Przeciw -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = rejecting at first reading the government bill amending the Family and Guardianship Code and related laws, so it would go no further; **Przeciw** = refusing to reject the government bill amending the Family and Guardianship Code at first reading, so it continues through the Sejm. _(read by the free session judge)_

### [x] `pl-10-48-56` poprawki nr 38-39

- out of play: Not scored (amendment reading, 2026-10-12): Senate technical amendment on service of documents, inspections or fines procedure, or commencement; no CitizenGO stake.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Za** = to adopt amendment 38 to 10/1757 (takedown orders for illegal content, the free-speech fight of 2025-26); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-48-55` poprawka 31

- out of play: Not scored (amendment reading, 2026-10-12): Senate technical amendment on service of documents, inspections or fines procedure, or commencement; no CitizenGO stake.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Za** = to adopt amendment 31 to 10/1757 (takedown orders for illegal content, the free-speech fight of 2025-26); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-48-54` poprawka 28

- out of play: Not scored (amendment reading, 2026-10-12): Senate technical amendment on service of documents, inspections or fines procedure, or commencement; no CitizenGO stake.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Za** = to adopt amendment 28 to 10/1757 (takedown orders for illegal content, the free-speech fight of 2025-26); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-48-53` poprawka 27

- out of play: Not scored (amendment reading, 2026-10-12): Senate technical amendment on service of documents, inspections or fines procedure, or commencement; no CitizenGO stake.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Za** = to adopt amendment 27 to 10/1757 (takedown orders for illegal content, the free-speech fight of 2025-26); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-48-52` poprawka 25

- out of play: Not scored (amendment reading, 2026-10-12): Senate technical amendment on service of documents, inspections or fines procedure, or commencement; no CitizenGO stake.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Za** = to adopt amendment 25 to 10/1757 (takedown orders for illegal content, the free-speech fight of 2025-26); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-48-51` poprawka 21

- out of play: Not scored (amendment reading, 2026-10-12): Senate technical amendment on service of documents, inspections or fines procedure, or commencement; no CitizenGO stake.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Za** = to adopt amendment 21 to 10/1757 (takedown orders for illegal content, the free-speech fight of 2025-26); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-48-50` poprawka 16

- out of play: Not scored (amendment reading, 2026-10-12): Senate technical amendment on service of documents, inspections or fines procedure, or commencement; no CitizenGO stake.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Za** = to adopt amendment 16 to 10/1757 (takedown orders for illegal content, the free-speech fight of 2025-26); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-48-49` poprawki nr 15, 17-18 i 26

- out of play: Not scored (amendment reading, 2026-10-12): Bundle of Senate wording changes on court appeal, procedural code application and inspection; no clear CitizenGO stake.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Za** = to adopt amendments 15 and 17 to 10/1757 (takedown orders for illegal content, the free-speech fight of 2025-26); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-48-48` poprawka 12

- Za +2 / Przeciw -2; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Za** = to adopt amendment 12 to 10/1757 (takedown orders for illegal content, the free-speech fight of 2025-26); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-48-47` poprawka 11

- Za +2 / Przeciw -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to adopt amendment 11 to 10/1757 (takedown orders for illegal content, the free-speech fight of 2025-26); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-48-46` poprawka 9

- out of play: Not scored (amendment reading, 2026-10-12): Makes the list of evidence the provider must hand over illustrative; procedural.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Za** = to adopt amendment 9 to 10/1757 (takedown orders for illegal content, the free-speech fight of 2025-26); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-48-45` poprawka 5

- Za +2 / Przeciw -2; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Za** = to adopt amendment 5 to 10/1757 (takedown orders for illegal content, the free-speech fight of 2025-26); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-48-44` poprawka 4

- out of play: A Senate amendment reworking when platform restrictions are reversed: it pulls both ways for users.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Za** = to adopt amendment 4 to 10/1757 (takedown orders for illegal content, the free-speech fight of 2025-26); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-48-43` poprawka 3

- Za +2 / Przeciw -2; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Za** = to adopt amendment 3 to 10/1757 (takedown orders for illegal content, the free-speech fight of 2025-26); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-48-42` poprawki nr 2, 6-8, 10, 13-14, 19-20, 22-24, 29-30 oraz 32-37

- out of play: Not scored (amendment reading, 2026-10-12): Bundle of Senate drafting, conjunction, publication and register-wording corrections with no clear CitizenGO stake.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Za** = to adopt amendments 2 and 6 to 10/1757 (takedown orders for illegal content, the free-speech fight of 2025-26); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-48-41` poprawka 1

- Za -2 / Przeciw +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to adopt amendment 1 to 10/1757 (takedown orders for illegal content, the free-speech fight of 2025-26); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-45-80` głosowanie nad całością projektu.

- Za -2 / Przeciw +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to pass 10/1757 (takedown orders for illegal content, the free-speech fight of 2025-26) as a whole; **Przeciw** = against passing it. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-45-79` poprawka 53

- out of play: Not scored (amendment reading, 2026-10-12): Court-procedure wording for forwarding appeals; technical.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Za** = to adopt amendment 53 to 10/1757 (takedown orders for illegal content, the free-speech fight of 2025-26); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-45-78` poprawki nr 48 i 50

- out of play: Not scored (amendment reading, 2026-10-12): Appeals of regulator decisions to the competition court; procedural.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Za** = to adopt amendments 48 and 50 to 10/1757 (takedown orders for illegal content, the free-speech fight of 2025-26); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-45-77` poprawki nr 46-47

- out of play: Not scored (amendment reading, 2026-10-12): Appeals of fines to the competition court; procedural.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Za** = to adopt amendment 46 to 10/1757 (takedown orders for illegal content, the free-speech fight of 2025-26); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-45-76` poprawki nr 44-45

- Za +2 / Przeciw -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to adopt amendment 44 to 10/1757 (takedown orders for illegal content, the free-speech fight of 2025-26); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-45-75` poprawki nr 43 i 51

- out of play: Not scored (amendment reading, 2026-10-12): Appeal timing and removal of the word "immediately" in procedure; technical.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Za** = to adopt amendments 43 and 51 to 10/1757 (takedown orders for illegal content, the free-speech fight of 2025-26); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-45-74` poprawka 42

- out of play: Not scored (amendment reading, 2026-10-12): Appeal route for procedural decisions to the competition court; procedural.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Za** = to adopt amendment 42 to 10/1757 (takedown orders for illegal content, the free-speech fight of 2025-26); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-45-73` poprawki nr 40-41

- Za +2 / Przeciw -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to adopt amendment 40 to 10/1757 (takedown orders for illegal content, the free-speech fight of 2025-26); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-45-72` poprawka 38

- out of play: Not scored (amendment reading, 2026-10-12): Technical cross-reference correction.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Za** = to adopt amendment 38 to 10/1757 (takedown orders for illegal content, the free-speech fight of 2025-26); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-45-71` poprawka 37

- out of play: Not scored (amendment reading, 2026-10-12): Defines inspection powers of observers; technical.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Za** = to adopt amendment 37 to 10/1757 (takedown orders for illegal content, the free-speech fight of 2025-26); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-45-70` poprawka 36

- out of play: Not scored (amendment reading, 2026-10-12): Technical correction in the data-access provisions.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Za** = to adopt amendment 36 to 10/1757 (takedown orders for illegal content, the free-speech fight of 2025-26); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-45-69` poprawka 35

- out of play: Not scored (amendment reading, 2026-10-12): Clarifies a data-access cross-reference; technical.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Za** = to adopt amendment 35 to 10/1757 (takedown orders for illegal content, the free-speech fight of 2025-26); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-45-68` poprawka 34

- out of play: Not scored (amendment reading, 2026-10-12): Proportionality test for researcher data access; technical.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Za** = to adopt amendment 34 to 10/1757 (takedown orders for illegal content, the free-speech fight of 2025-26); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-45-67` poprawka 33

- out of play: Not scored (amendment reading, 2026-10-12): Inspection protocol signing arrangements; technical.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Za** = to adopt amendment 33 to 10/1757 (takedown orders for illegal content, the free-speech fight of 2025-26); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-45-66` poprawka 32

- out of play: Not scored (amendment reading, 2026-10-12): Inspection protocol and objection procedure for audited entities; technical.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Za** = to adopt amendment 32 to 10/1757 (takedown orders for illegal content, the free-speech fight of 2025-26); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-45-65` poprawka 31

- out of play: Not scored (amendment reading, 2026-10-12): Makes a certification decision final; technical.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Za** = to adopt amendment 31 to 10/1757 (takedown orders for illegal content, the free-speech fight of 2025-26); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-45-64` poprawka 30

- out of play: Not scored (amendment reading, 2026-10-12): Vetted researcher data-access application wording; no CitizenGO stake.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Za** = to adopt amendment 30 to 10/1757 (takedown orders for illegal content, the free-speech fight of 2025-26); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-45-63` poprawki nr 28-29

- Za +2 / Przeciw -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to adopt amendment 28 to 10/1757 (takedown orders for illegal content, the free-speech fight of 2025-26); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-45-62` poprawka 27

- out of play: Not scored (amendment reading, 2026-10-12): Deletes cross-references to the coordinator article; technical.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Za** = to adopt amendment 27 to 10/1757 (takedown orders for illegal content, the free-speech fight of 2025-26); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-45-61` poprawka 26

- out of play: Not scored (amendment reading, 2026-10-12): Moves resolution of jurisdiction disputes between authorities to an administrative court; procedural.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Za** = to adopt amendment 26 to 10/1757 (takedown orders for illegal content, the free-speech fight of 2025-26); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-45-60` poprawka 23

- out of play: Not scored (amendment reading, 2026-10-12): Gives customs and police authorities procedural standing in court proceedings; procedural, no clear stake.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Za** = to adopt amendment 23 to 10/1757 (takedown orders for illegal content, the free-speech fight of 2025-26); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-45-59` poprawka 22

- out of play: Not scored (amendment reading, 2026-10-12): Technical cross-reference correction in the court objection article.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Za** = to adopt amendment 22 to 10/1757 (takedown orders for illegal content, the free-speech fight of 2025-26); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-45-58` poprawka 21

- Za +2 / Przeciw -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to adopt amendment 21 to 10/1757 (takedown orders for illegal content, the free-speech fight of 2025-26); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-45-57` poprawka 19

- out of play: Not scored (amendment reading, 2026-10-12): Re-words deadlines for police and prosecutors in the decision procedure; procedural drafting.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Za** = to adopt amendment 19 to 10/1757 (takedown orders for illegal content, the free-speech fight of 2025-26); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-45-56` poprawki nr 16, 54 oraz 56-57

- Za -2 / Przeciw +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to adopt amendments 16 and 54 to 10/1757 (takedown orders for illegal content, the free-speech fight of 2025-26); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-45-55` poprawka 13

- out of play: Not scored (amendment reading, 2026-10-12): Technical cross-reference correction consequential on other amendments.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Za** = to adopt amendment 13 to 10/1757 (takedown orders for illegal content, the free-speech fight of 2025-26); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-45-54` poprawki nr 8-9

- Za +2 / Przeciw -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to adopt amendment 8 to 10/1757 (takedown orders for illegal content, the free-speech fight of 2025-26); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-45-53` poprawki nr 6, 10 i 14

- Za +2 / Przeciw -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to adopt amendments 6, 10 and 14 to 10/1757 (takedown orders for illegal content, the free-speech fight of 2025-26); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-45-52` poprawka 5

- Za +2 / Przeciw -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to adopt amendment 5 to 10/1757 (takedown orders for illegal content, the free-speech fight of 2025-26); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-45-51` poprawki nr 4 i 12

- Za +2 / Przeciw -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to adopt amendments 4 and 12 to 10/1757 (takedown orders for illegal content, the free-speech fight of 2025-26); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-45-50` poprawka 3

- out of play: Not scored (amendment reading, 2026-10-12): Narrows the listed fiscal-penal-code offences in the blocking-order article; tax and customs matters, no CitizenGO stake.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Za** = to adopt amendment 3 to 10/1757 (takedown orders for illegal content, the free-speech fight of 2025-26); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-45-49` poprawka 2

- out of play: Not scored (amendment reading, 2026-10-12): Grammatical correction (plural) in the DSA bill content-blocking article; no policy effect.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Za** = to adopt amendment 2 to 10/1757 (takedown orders for illegal content, the free-speech fight of 2025-26); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-45-48` poprawki nr 1, 7, 11, 15, 17-18, 20, 24-25, 39, 49, 52 i 55

- out of play: A bundle of 13 amendments to the DSA implementation bill whose text is a scanned PDF that could not be read: its effect is unknown.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Za** = to adopt amendments 1, 7, 11, 15 and 17 to 10/1757 (takedown orders for illegal content, the free-speech fight of 2025-26); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-45-47` wniosek o odrzucenie w całości projektu.

- Za +2 / Przeciw -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to reject 10/1757 (takedown orders for illegal content, the free-speech fight of 2025-26) outright at this stage (a motion to reject); **Przeciw** = against rejecting it, so it goes on. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-43-70` wniosek o odrzucenie projektu w pierwszym czytaniu.

- Za +2 / Przeciw -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to reject 10/1757 (takedown orders for illegal content, the free-speech fight of 2025-26) outright at this stage (a motion to reject); **Przeciw** = against rejecting it, so it goes on. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-41-30` wniosek o odrzucenie projektu w pierwszym czytaniu.

- Za -2 / Przeciw +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to reject 10/1603 (compulsory religion or ethics, two hours a week, in every school; reverses the 2024-25 cuts to religion…) outright at this stage (a motion to reject); **Przeciw** = against rejecting it, so it goes on. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-39-155` wniosek mniejszości 6

- out of play: Migration (area 11): never scored (settled positions, area 11 none).; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Za** = a vote to adopt minority motion 6, a proposed change to the government bill amending the law on aid to Ukrainian citizens, whose content the record does not give; **Przeciw** = a vote against minority motion 6, leaving the government bill amending the law on aid to Ukrainian citizens as it stood. _(read by the free session judge)_

### [x] `pl-10-38-40` głosowanie nad całością projektu.

- out of play: Migration (area 11): never scored (settled positions, area 11 none).; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Za** = to pass 10/1043 (Resolution against implementing the EU Pact on Migration and Asylum (passed, M.P. 2025 poz. 683)) as a whole; **Przeciw** = against passing it. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-38-39` wniosek mniejszości 4

- out of play: Migration (area 11): never scored (settled positions, area 11 none).; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Za** = to adopt the committee minority's motion to 10/1043 (Resolution against implementing the EU Pact on Migration and Asylum (passed, M.P. 2025 poz. 683)); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-38-38` wniosek mniejszości 3

- out of play: Migration (area 11): never scored (settled positions, area 11 none).; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Za** = to adopt the committee minority's motion to 10/1043 (Resolution against implementing the EU Pact on Migration and Asylum (passed, M.P. 2025 poz. 683)); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-38-37` wniosek mniejszości 2

- out of play: Migration (area 11): never scored (settled positions, area 11 none).; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Za** = to adopt the committee minority's motion to 10/1043 (Resolution against implementing the EU Pact on Migration and Asylum (passed, M.P. 2025 poz. 683)); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-38-36` wniosek mniejszości 1

- out of play: Migration (area 11): never scored (settled positions, area 11 none).; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Za** = to adopt the committee minority's motion to 10/1043 (Resolution against implementing the EU Pact on Migration and Asylum (passed, M.P. 2025 poz. 683)); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-38-35` poprawka

- out of play: Migration (area 11): never scored (settled positions, area 11 none).; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Za** = adopted an amendment (text not given) to the committee report on draft resolutions against implementing the EU Pact on Migration and Asylum; **Przeciw** = rejected that amendment, leaving the committee report as it stood. _(read by the free session judge)_

### [x] `pl-10-35-52` wniosek o uzupełnienie porządku dziennego.

- out of play: Procedural (wniosek o uzupełnienie porządku dziennego.): it decides the timetable or the handling, not the substance, so neither lobby tells members apart on our ground.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Za** = voted to add to the agenda an item on the Prime Minister's briefing about Poland's part in the solidarity mechanism of the EU migration pact; **Przeciw** = voted against adding that briefing on the migration pact solidarity mechanism to the agenda. _(read by the free session judge)_

### [x] `pl-10-30-16` głosowanie nad całością projektu.

- Za -2 / Przeciw +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to pass 10/876 (extends hate-speech and hate-crime protection to disability, age, sex and sexual orientation) as a whole; **Przeciw** = against passing it. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-30-15` poprawka 9

- Za -2 / Przeciw +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to adopt amendment 9 to 10/876 (extends hate-speech and hate-crime protection to disability, age, sex and sexual orientation); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-30-14` poprawki nr 2, 5 i 11

- Za -2 / Przeciw +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to adopt amendments 2, 5 and 11 to 10/876 (extends hate-speech and hate-crime protection to disability, age, sex and sexual orientation); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-30-13` poprawki nr 1, 4 i 10

- Za -2 / Przeciw +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to adopt amendments 1, 4 and 10 to 10/876 (extends hate-speech and hate-crime protection to disability, age, sex and sexual orientation); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-30-12` wniosek o odrzucenie w całości projektu.

- Za +2 / Przeciw -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to reject 10/876 (extends hate-speech and hate-crime protection to disability, age, sex and sexual orientation) outright at this stage (a motion to reject); **Przeciw** = against rejecting it, so it goes on. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-25-12` wniosek o odrzucenie projektu w pierwszym czytaniu.

- Za +2 / Przeciw -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to reject 10/876 (extends hate-speech and hate-crime protection to disability, age, sex and sexual orientation) outright at this stage (a motion to reject); **Przeciw** = against rejecting it, so it goes on. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-21-83` głosowanie nad całością projektu

- out of play: No CitizenGO stake (Chris, 12 Oct 2026): Procedural: committee membership only; confirmed by Christopher Joyce on 2026-10-12
- Meaning: **Za** = voted to pass, as a whole, the draft resolution changing the membership of the special committee examining the bills on the right to abortion; **Przeciw** = voted against passing that draft resolution on the special committee examining the abortion bills. _(read by the free session judge)_

### [x] `pl-10-21-82` wniosek o przejście do drugiego czytania bez kierowania do komisji

- out of play: Procedural (wniosek o przejście do drugiego czytania bez kierowania do komisji): it decides the timetable or the handling, not the substance, so neither lobby tells members apart on our ground.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Za** = voted to go straight to second reading, without sending to committee, the draft resolution changing the membership of the special committee on abortion bills; **Przeciw** = voted against skipping committee, so the draft resolution on that special committee would be referred to a committee first. _(read by the free session judge)_

### [x] `pl-10-21-81` wniosek o skrócenie terminu, o którym mowa w art. 37 ust. 4 regulaminu Sejmu w sprawie przedłożenia z druku nr 789

- out of play: Not scored (amendment reading, 2026-10-12): Procedural motion to shorten a deadline for a resolution changing the membership of the abortion law special committee; not a vote on substance.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Za** = voted to shorten the waiting period required by the Sejm's rules before the proposal in paper 789, on the committee for abortion bills, could be taken up; **Przeciw** = voted against shortening that waiting period, so the normal delay would apply to paper 789. _(read by the free session judge)_

### [x] `pl-10-21-38` wniosek o odrzucenie projektu w pierwszym czytaniu.

- Za +2 / Przeciw -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to reject 10/611 (partial decriminalisation of abortion and of helping a woman to one) outright at this stage (a motion to reject); **Przeciw** = against rejecting it, so it goes on. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-16-81` głosowanie nad całością projektu.

- out of play: No CitizenGO stake (Chris, 12 Oct 2026): NIK audit of KRRiT 2016-2024, a coalition-versus-PiS fight over regulators; confirmed by Christopher Joyce on 2026-10-12
- Meaning: **Za** = to pass the resolution as a whole, asking the Supreme Audit Office to inspect the work of the national broadcasting regulator; **Przeciw** = to reject the resolution as a whole that asks the Supreme Audit Office to inspect the national broadcasting regulator. _(read by the free session judge)_

### [x] `pl-10-16-80` poprawka 4

- out of play: No CitizenGO stake (Chris, 12 Oct 2026): NIK audit of KRRiT 2016-2024, a coalition-versus-PiS fight over regulators; confirmed by Christopher Joyce on 2026-10-12
- Meaning: **Za** = to adopt amendment 4 to the draft resolution asking the audit office to inspect the broadcasting regulator; **Przeciw** = to reject amendment 4, leaving the draft resolution on the audit office inspecting the broadcasting regulator as it stood. _(read by the free session judge)_

### [x] `pl-10-16-79` poprawka 3

- out of play: No CitizenGO stake (Chris, 12 Oct 2026): NIK audit of KRRiT 2016-2024, a coalition-versus-PiS fight over regulators; confirmed by Christopher Joyce on 2026-10-12
- Meaning: **Za** = to adopt amendment 3 to the draft resolution asking the audit office to inspect the broadcasting regulator; **Przeciw** = to reject amendment 3, leaving the draft resolution on the audit office inspecting the broadcasting regulator as it stood. _(read by the free session judge)_

### [x] `pl-10-16-78` poprawka 2

- out of play: No CitizenGO stake (Chris, 12 Oct 2026): NIK audit of KRRiT 2016-2024, a coalition-versus-PiS fight over regulators; confirmed by Christopher Joyce on 2026-10-12
- Meaning: **Za** = to adopt amendment 2 to the draft resolution asking the audit office to inspect the broadcasting regulator; **Przeciw** = to reject amendment 2, leaving the draft resolution on the audit office inspecting the broadcasting regulator as it stood. _(read by the free session judge)_

### [x] `pl-10-16-77` poprawka 1

- out of play: No CitizenGO stake (Chris, 12 Oct 2026): NIK audit of KRRiT 2016-2024, a coalition-versus-PiS fight over regulators; confirmed by Christopher Joyce on 2026-10-12
- Meaning: **Za** = to adopt amendment 1 to the draft resolution asking the audit office to inspect the broadcasting regulator; **Przeciw** = to reject amendment 1, leaving the draft resolution on the audit office inspecting the broadcasting regulator as it stood. _(read by the free session judge)_

### [x] `pl-10-16-76` wniosek o przystąpienie do głosowania nad projektem bez odsyłania go do komisji

- out of play: No CitizenGO stake (Chris, 12 Oct 2026): NIK audit of KRRiT 2016-2024, a coalition-versus-PiS fight over regulators; confirmed by Christopher Joyce on 2026-10-12
- Meaning: **Za** = to vote straight away on the draft resolution asking the audit office to inspect the broadcasting regulator, without sending it back to committee; **Przeciw** = to refuse to vote straight away on that draft resolution, so it could be sent back to committee first. _(read by the free session judge)_

### [x] `pl-10-15-9` głosowanie nad całością projektu.

- Za -2 / Przeciw +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to pass 10/176 (decriminalises abortion up to 12 weeks with the woman's consent) as a whole; **Przeciw** = against passing it. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-15-8` wniosek o odrzucenie w całości projektu.

- Za +2 / Przeciw -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to reject 10/176 (decriminalises abortion up to 12 weeks with the woman's consent) outright at this stage (a motion to reject); **Przeciw** = against rejecting it, so it goes on. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-12-17` poprawka 2

- out of play: Lewica's amendment to the whistleblower bill's definition of a person connected to the whistleblower (co-workers, close persons): no stake for us.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Za** = voting Yes adopted amendment 2, changing the text of the government's bill protecting whistleblowers; **Przeciw** = voting No rejected amendment 2, so the government's whistleblower protection bill kept its text without that change. _(read by the free session judge)_

### [x] `pl-10-10-19` wniosek o odrzucenie projektu w pierwszym czytaniu.

- Za -2 / Przeciw +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to reject 10/29 (protects expressing views grounded in one's religion in the Criminal Code) outright at this stage (a motion to reject); **Przeciw** = against rejecting it, so it goes on. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-10-14` poprawki nr 1-3

- Za +1 / Przeciw -1; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Za** = voting Yes adopted amendments 1 to 3, changing the text of the government's bill amending the social assistance law; **Przeciw** = voting No rejected amendments 1 to 3, so the social assistance bill kept its text without them. _(read by the free session judge)_

### [x] `pl-10-9-39` głosowanie nad całością projektu.

- out of play: No CitizenGO stake (Chris, 12 Oct 2026): Procedural: creates the committee that handles abortion bills; confirmed by Christopher Joyce on 2026-10-12
- Meaning: **Za** = to pass the resolution setting up and choosing the members of a special committee to examine the bills on abortion law; **Przeciw** = to reject the resolution setting up a special committee to examine the bills on abortion law. _(read by the free session judge)_

### [x] `pl-10-9-38` wniosek o niezwłoczne przystąpienie do drugiego czytania projektu ustawy

- out of play: Moving a committee-composition resolution straight to second reading: procedure.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Za** = to move straight to the second reading of the resolution setting up a special committee to examine bills on the right to abortion; **Przeciw** = to refuse an immediate second reading of the resolution setting up a special committee on abortion bills. _(read by the free session judge)_

### [x] `pl-10-9-31` wniosek o odrzucenie projektu z druku nr 224 w pierwszym czytaniu.

- Za +2 / Przeciw -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to reject 10/176 (decriminalises abortion up to 12 weeks with the woman's consent) outright at this stage (a motion to reject); **Przeciw** = against rejecting it, so it goes on. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-9-30` wniosek o odrzucenie projektu z druku nr 223 w pierwszym czytaniu.

- Za +2 / Przeciw -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to reject 10/176 (decriminalises abortion up to 12 weeks with the woman's consent) outright at this stage (a motion to reject); **Przeciw** = against rejecting it, so it goes on. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-9-29` wniosek o odrzucenie projektu z druku nr 177 w pierwszym czytaniu.

- Za +2 / Przeciw -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to reject 10/176 (decriminalises abortion up to 12 weeks with the woman's consent) outright at this stage (a motion to reject); **Przeciw** = against rejecting it, so it goes on. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-9-28` wniosek o odrzucenie projektu z druku nr 176 w pierwszym czytaniu.

- Za +2 / Przeciw -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to reject 10/176 (decriminalises abortion up to 12 weeks with the woman's consent) outright at this stage (a motion to reject); **Przeciw** = against rejecting it, so it goes on. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-6-16` wniosek o odrzucenie projektu w pierwszym czytaniu.

- Za -2 / Przeciw +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to reject 10/26 (bans assemblies promoting same-sex relations or gender change) outright at this stage (a motion to reject); **Przeciw** = against rejecting it, so it goes on. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-6-15` wniosek o odrzucenie projektu w pierwszym czytaniu.

- Za -2 / Przeciw +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to reject 10/25 (withdraw from the Istanbul Convention and draft a family-rights convention) outright at this stage (a motion to reject); **Przeciw** = against rejecting it, so it goes on. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-1-40` głosowanie nad całością projektu.

- Za -2 / Przeciw +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to pass 10/31 (state-funded IVF programme) as a whole; **Przeciw** = against passing it. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-1-39` wniosek mniejszości 4

- out of play: Not scored (amendment reading, 2026-10-12): Minority motion requiring yearly technology assessment and a report to the Sejm on IVF; oversight reporting with no clear CitizenGO stake.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Za** = to adopt the committee minority's motion to 10/31 (state-funded IVF programme); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-1-38` poprawka nr 3, wniosek mniejszości nr 3

- Za +2 / Przeciw -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to adopt amendment 3 to 10/31 (state-funded IVF programme); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-1-37` wniosek mniejszości 1

- Za +2 / Przeciw -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to adopt the committee minority's motion to 10/31 (state-funded IVF programme); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-1-36` poprawki nr 1 i 4

- Za -1 / Przeciw +1; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Za** = to adopt amendments 1 and 4 to 10/31 (state-funded IVF programme); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_

### [x] `pl-10-1-31` wniosek o odrzucenie projektu w pierwszym czytaniu.

- Za +2 / Przeciw -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Za** = to reject 10/31 (state-funded IVF programme) outright at this stage (a motion to reject); **Przeciw** = against rejecting it, so it goes on. _(by rule, from the vote's wording and the bill)_

## Collated only (an area excluded from the 5CA; places nobody, needs no one)

- `pl-10-72-53` 2026-12-18 głosowanie nad całością projektu.
- `pl-10-72-52` 2026-12-18 poprawka 1
- `pl-10-29-64` 2025-02-21 poprawka 12
- `pl-10-29-38` 2025-02-21 poprawka 1
- `pl-9-73-156` 2023-03-09 poprawki nr 1 i 23
- `pl-9-70-97` 2023-01-13 poprawki nr 4, 9, 15-17, 22, 24 i 30
- `pl-9-52-42` 2022-04-07 poprawka 11
- `pl-9-50-193` 2022-03-12 poprawka 34
- `pl-9-50-86` 2022-03-09 poprawka 63
- `pl-9-43-99` 2021-12-02 poprawka 23
- `pl-9-43-100` 2021-12-02 poprawka 24
- `pl-9-42-17` 2021-11-17 poprawka 1
- `pl-9-40-88` 2021-10-29 poprawka 4
- `pl-9-40-86` 2021-10-29 poprawka 2
- `pl-9-40-71` 2021-10-29 poprawka 12
- `pl-9-40-70` 2021-10-29 poprawka 11
- `pl-9-40-69` 2021-10-29 poprawka 10
- `pl-9-40-68` 2021-10-29 poprawka 9
- `pl-9-40-67` 2021-10-29 poprawka 8
- `pl-9-40-66` 2021-10-29 poprawka 7
- `pl-9-40-65` 2021-10-29 poprawka 6
- `pl-9-40-64` 2021-10-29 poprawka 4
- `pl-9-40-63` 2021-10-29 poprawka 3
- `pl-9-40-62` 2021-10-29 poprawki nr 2 i 13
- `pl-9-40-61` 2021-10-29 poprawki nr 1 i 5
- `pl-9-39-40` 2021-10-14 głosowanie nad całością projektu.
- `pl-9-39-39` 2021-10-14 poprawka 5
- `pl-9-39-38` 2021-10-14 wniosek mniejszości 4
- `pl-9-39-37` 2021-10-14 Poprawka nr 4, Wniosek mniejszości nr 3
- `pl-9-39-36` 2021-10-14 Poprawka nr 3, Wniosek mniejszości nr 2
- `pl-9-39-35` 2021-10-14 poprawka 2
- `pl-9-39-34` 2021-10-14 poprawka 1
- `pl-9-39-33` 2021-10-14 wniosek mniejszości 1
- `pl-9-39-32` 2021-10-14 wniosek o odrzucenie w całości projektu.
- `pl-8-38-13` 2017-03-23 głosowanie nad przyjęciem w całości projektu ustawy w brzmieniu z druku nr 1390
- `pl-8-36-37` 2017-02-24 głosowanie nad przyjęciem wniosku o odrzucenie w pierwszym czytaniu projektu ustawy zawartego w druku nr 1199
- `pl-8-36-23` 2017-02-24 głosowanie nad przyjęciem w całości projektu ustawy w brzmieniu z druku nr 1284
- `pl-7-90-37` 2015-04-09 głosowanie nad przyjęciem wniosku o odrzucenie w pierwszym czytaniu poselskiego projektu ustawy o zmianie usta
- `pl-7-63-36` 2014-03-14 głosowanie nad przyjęciem w całości projektu ustawy o ratyfikacji Umowy między Rzecząpospolitą Polską a Republ
- `pl-7-56-15` 2013-12-12 głosowanie nad odrzuceniem 9. poprawki Senatu
- `pl-7-10-7` 2012-03-16 głosowanie nad przyjęciem w całości projektu ustawy o ratyfikacji Umowy między Rządem Rzeczypospolitej Polskie
- `pl-6-77-94` 2010-10-29 głosowanie nad przyjęciem wniosku o odrzucenie w pierwszym czytaniu poselskiego projektu ustawy o zmianie usta
- `pl-6-46-135` 2009-07-17 głosowanie nad odrzuceniem 3. poprawki Senatu
- `pl-6-46-134` 2009-07-17 głosowanie nad odrzuceniem 2. poprawki Senatu
- `pl-6-46-133` 2009-07-17 głosowanie nad odrzuceniem poprawek Senatu: 1., 4. i 5.
- `pl-6-43-9` 2009-06-18 głosowanie nad przyjęciem w całości projektu ustawy o zmianie ustawy o pobieraniu, przechowywaniu i przeszczep

## Bill directions on file (inputs to the drafts; they place nobody)

- `10/176` against: Kodeks karny: decriminalises abortion up to 12 weeks with the woman's consent. Title says only 'Kodeks karny'. Rejected at final vote on 12 July 2024, 215 to 218 (sitting 15, vote 9). (draft)
- `10/177` against: O bezpiecznym przerywaniu ciąży: abortion as a health service to 12 weeks, narrows the conscience clause. Survived a motion to reject at first reading, 12 April 2024. (draft)
- `10/223` against: Amends the 1993 family planning act to reverse the Constitutional Tribunal's October 2020 ruling (eugenic ground restored). (draft)
- `10/224` against: O świadomym rodzicielstwie: a right to end a pregnancy, state role in family planning. (draft)
- `10/611` against: Kodeks karny: partial decriminalisation of abortion and of helping a woman to one. A motion to reject at first reading failed on 8 November 2024, 216 to 232. (draft)
- `10/25` with: Citizens' bill 'Tak dla rodziny, nie dla gender': withdraw from the Istanbul Convention and draft a family-rights convention. Carried over from the 9th term; rejected at first reading on 22 February 2 (draft)
- `10/26` with: Citizens' bill 'Stop LGBT': bans assemblies promoting same-sex relations or gender change. Rejected at first reading on 22 February 2024, 233 to 189. (draft)
- `10/876` against: Kodeks karny (government, passed): extends hate-speech and hate-crime protection to disability, age, sex and sexual orientation. (draft)
- `10/2623` with: Kodeks pracy: repeals the duty to use gender-neutral job titles in job adverts. (draft)
- `10/1457` against: O związkach partnerskich: registered partnerships, open to same-sex couples. (draft)
- `10/1458` against: Implementing act for the partnerships bill 10/1457. (draft)
- `10/2110` against: O statusie osoby najbliższej (government): registered cohabitation contracts. Passed 29 May 2026 (230 to 198); the President asked the Sejm to reconsider it. (draft)
- `10/2111` against: Implementing act for 10/2110. (draft)
- `10/1603` with: Citizens' bill: compulsory religion or ethics, two hours a week, in every school; reverses the 2024-25 cuts to religion lessons. (draft)
- `10/1006` with: Citizens' bill: age verification for pornographic sites, blocking for refusal. (draft)
- `10/2697` with: Government bill on protecting minors from online pornography: age verification by digital service providers. (draft)
- `10/1757` against: DSA implementation (usługi drogą elektroniczną): takedown orders for illegal content, the free-speech fight of 2025-26. (draft)
- `10/2694` against: Second DSA implementation bill: UKE as the digital services coordinator, disinformation and illegal-content procedures. (draft)
- `10/29` with: Citizens' bill: protects expressing views grounded in one's religion in the Criminal Code. Carried over from the 9th term. (draft)
- `10/2145` with: Resolution condemning the public desecration of a religious symbol in a school. (draft)
- `10/31` against: Citizens' bill (passed, Dz.U. 2023 poz. 2730): state-funded IVF programme. (confirmed)
- `10/2121` against: Government bill allowing out-of-court divorce before a registrar for couples without minor children; making divorce quicker and administrative weakens the legal protection of marriage. (confirmed)
- `10/2488` with: Government anti-SLAPP bill protecting journalists, activists, NGOs and scientists from abusive lawsuits meant to silence public debate; passing it protects free expression, including campaigners. (confirmed)

