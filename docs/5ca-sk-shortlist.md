# Slovakia 5CA: sign these first

Written by `tools/country_5ca.py --shortlist` (src/shortlist5ca.py) on 2026-10-25, by rules, no AI call. **This list confirms nothing.** It ranks the 24 readings waiting in `config/sk_stance.yaml` (1 proposed, 20 procedural, 3 need reading) so a signer starts with the votes that matter most: the decisive votes on watched bills, close margins, split groups, votes with a meaning line, votes feeding a campaign or a brief, recent first; procedural, near-unanimous and amendment-level votes sink. Read each item (the full reading is in `docs/5ca-sk-readings.md`), then run its command. The full rules are at the end.

The commands sign as **Christopher Joyce**. `--confirm` refuses anyone not named in `config/stance_signers.yaml` (Chris signs for every country) and any reading that still needs reading.

**All the proposed ones below in one go**, once each is read and agreed (leave out any you do not accept):

    python3 tools/country_5ca.py --cc sk --confirm 56534 58250 58024 56691 56692 58023 58025 58270 58251 56686 56688 58269 58271 56685 56255 57920 57918 --by 'Christopher Joyce'

## Top 20

### 1. `56534` Návrh poslancov Národnej rady Slovenskej republiky Ondreja PROSTREDNÍKA a Lucie PLAVÁKOVEJ na vydanie zákona, ktorým sa mení zákon č. 36/200

- **Why first (50 points):** a vote on the whole text; tier 1; values proposed: one tick to sign; near-unanimous (42-0, lower); meaning line ready.
- **When / result:** 2025-06-03; Národná rada; Návrh neprešiel; Za 42, Proti 0, Abstain 97
- **On:** Návrh poslancov Národnej rady Slovenskej republiky Ondreja PROSTREDNÍKA a Lucie PLAVÁKOVEJ na vydanie zákona, ktorým sa mení zákon č. 36/2005 Z. z. o rodine a o zmene a doplnení niektorých zákonov v z
- **Area:** marriage and family
- **Lobbies:** Za: PS 29, SaS 11, ? 1, SLOVENSKO 1. Abstain: SMER - SD 39, HLAS - SD 26, KDH 11, SLOVENSKO 9, SNS 8, ? 4
- Meaning: **Za** = voted to let the members' bill amending the Family Act move on from first reading to a second reading; **Proti** = voted against letting that bill amending the Family Act move on to a second reading. _(read by the free session judge)_
- **Proposed:** Za -2, Proti +2
  - Voted Za on 9/673 (PS bill replacing parents' right to use reasonable means of upbringing with a duty to rais): for passing it, against CitizenGO's position.
- **Auto-check:** left for a person: not placeable (unanimous (Za 42, Proti 0): it tells nobody apart)
- **Sign:** `python3 tools/country_5ca.py --cc sk --confirm 56534 --by 'Christopher Joyce'`

### 2. `58250` Návrh poslancov Národnej rady Slovenskej republiky Pauly PUŠKÁROVEJ, Ľubice LAŠŠÁKOVEJ, Aleny NOVÁKOVEJ, Jozefa CECHA a Zdenky MAČICOVEJ na 

- **Why first (40 points):** amendment-level (lower); tier 1; close: 52-50; meaning line ready; recent.
- **When / result:** 2026-09-15; Národná rada; Návrh neprešiel; Za 52, Proti 50, Abstain 39
- **On:** Návrh poslancov Národnej rady Slovenskej republiky Pauly PUŠKÁROVEJ, Ľubice LAŠŠÁKOVEJ, Aleny NOVÁKOVEJ, Jozefa CECHA a Zdenky MAČICOVEJ na vydanie zákona, ktorým sa mení a dopĺňa zákon č. 36/2005 Z.
- **Area:** marriage and family
- **Lobbies:** Za: PS 29, SaS 11, KDH 10, ? 2. Proti: SMER - SD 40, SNS 7, ? 3. Abstain: HLAS - SD 25, SLOVENSKO 11, SNS 2, ? 1
- Meaning: **Za** = to adopt the amendments put forward in the debate by deputy Plaváková to the separate Family Act amendment bill (print 1252); **Proti** = against adopting those amendments, leaving the bill's text as it stood. _(read by the free session judge)_
- **Proposed:** procedural: evidence only, places nobody (Not scored (amendment reading, 2026-10-12): Amendment to the minimum maintenance bill (court may set lower child support for hardship, floor 50% of subsistence )
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)
- **Sign:** `python3 tools/country_5ca.py --cc sk --confirm 58250 --by 'Christopher Joyce'`

### 3. `55573` Návrh poslancov Národnej rady Slovenskej republiky Jany HANULlAKOVEJ, Veroniky VESLÁROVEJ a Richarda DUBOVICKÉHO na vydanie zákona, ktorým s

- **Why first (40 points):** tier 1; close: 47-45; meaning line ready.
- **When / result:** 2024-11-05; Národná rada; Návrh neprešiel; Za 47, Proti 45, Abstain 47
- **On:** Návrh poslancov Národnej rady Slovenskej republiky Jany HANULlAKOVEJ, Veroniky VESLÁROVEJ a Richarda DUBOVICKÉHO na vydanie zákona, ktorým sa dopĺňa zákon č. 36/2005 Z. z. o rodine a o zmene a doplnen
- **Area:** sex-based rights, marriage and family
- **Lobbies:** Za: PS 28, SaS 11, KDH 8. Proti: SMER - SD 40, SNS 5. Abstain: HLAS - SD 27, SLOVENSKO 12, ? 4, SNS 3, SMER - SD 1
- Meaning: **Za** = to let a bill amending the Family Act and the civil registers act move on to its second reading after the first reading; **Proti** = to stop that bill amending the Family Act and the civil registers act from moving on to a second reading. _(read by the free session judge)_
- **Proposed:** nothing: The kind of vote could not be read from its wording ('Návrh poslancov Národnej rady Slovenskej republiky Jany HANULlAKOVEJ, Veroniky VESLÁROVEJ a Richarda DUBOVICKÉHO na vyda'): read the question put, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (The kind of vote could not be read from its wording ('Návrh poslancov Národnej rady Slovenskej republiky Jany HANULlAKOVEJ, Veroniky VESLÁRO))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `55573` in config/sk_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc sk --confirm 55573 --by 'Christopher Joyce'`

### 4. `58024` Návrh poslancov Národnej rady Slovenskej republiky Milana GARAJA, Dagmar KRAMPLOVEJ, Andreja DANKA a Adama LUČANSKÉHO na vydanie zákona, kto

- **Why first (23 points):** amendment-level (lower); tier 1; contested: 57-79; meaning line ready; this year.
- **When / result:** 2026-06-02; Národná rada; Návrh neprešiel; Za 57, Proti 79, Abstain 11
- **On:** Návrh poslancov Národnej rady Slovenskej republiky Milana GARAJA, Dagmar KRAMPLOVEJ, Andreja DANKA a Adama LUČANSKÉHO na vydanie zákona, ktorým sa mení a dopĺňa zákon č. 36/2005 Z. z. o rodine a o zme
- **Area:** marriage and family
- **Lobbies:** Za: PS 32, KDH 12, SLOVENSKO 11, ? 2. Proti: SMER - SD 41, HLAS - SD 25, SNS 8, ? 5. Abstain: SaS 10, ? 1
- Meaning: **Za** = to adopt the amendments proposed in debate by MP Jakab to the bill amending the Slovak Family Act; **Proti** = to reject MP Jakab's amendments, leaving the bill amending the Slovak Family Act as it stood. _(read by the free session judge)_
- **Proposed:** procedural: evidence only, places nobody (Not scored (amendment reading, 2026-10-12): Satirical amendment having MPs and ministers give newlyweds 500 euro at weddings; no CitizenGO stake.)
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)
- **Sign:** `python3 tools/country_5ca.py --cc sk --confirm 58024 --by 'Christopher Joyce'`

### 5. `56671` Návrh skupiny poslancov Národnej rady Slovenskej republiky na prijatie uznesenia Národnej rady Slovenskej republiky k Európskej iniciatíve o

- **Why first (20 points):** tier 1; split PS, SMER - SD, SaS (3 against their group).
- **When / result:** 2025-06-17; Národná rada; Návrh neprešiel; Za 24, Proti 43, Abstain 73
- **On:** Návrh skupiny poslancov Národnej rady Slovenskej republiky na prijatie uznesenia Národnej rady Slovenskej republiky k Európskej iniciatíve občanov s názvom "My Voice, My Choice: For Safe And Accessibl
- **Area:** abortion
- **Lobbies:** Za: SLOVENSKO 12, KDH 8, SaS 1, PS 1, SMER - SD 1, ? 1. Proti: PS 31, SaS 8, SMER - SD 3, ? 1. Abstain: SMER - SD 36, HLAS - SD 26, SNS 8, ? 3
- Meaning: none yet (no line from a person, the judge or the rules).
- **Proposed:** nothing: The kind of vote could not be read from its wording ('Návrh skupiny poslancov Národnej rady Slovenskej republiky na prijatie uznesenia Národnej rady Slovenskej republiky k Eu'): read the question put, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (The kind of vote could not be read from its wording ('Návrh skupiny poslancov Národnej rady Slovenskej republiky na prijatie uznesenia Národ))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `56671` in config/sk_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc sk --confirm 56671 --by 'Christopher Joyce'`

### 6. `56689` Vládny návrh ústavného zákona, ktorým sa mení a dopĺňa Ústava Slovenskej republiky č. 460/1992 Zb. v znení neskorších predpisov (tlač 733) -

- **Why first (20 points):** amendment-level (lower); watched bill 9/733; meaning line ready.
- **When / result:** 2025-06-17; Národná rada; Návrh prešiel; Za 90, Proti 44
- **On:** Vládny návrh ústavného zákona, ktorým sa mení a dopĺňa Ústava Slovenskej republiky č. 460/1992 Zb. v znení neskorších predpisov
- **Area:** sex-based rights, parental rights and education, marriage and family, surrogacy and embryology
- **Lobbies:** Za: SMER - SD 41, HLAS - SD 25, KDH 10, SNS 8, ? 4, SLOVENSKO 2. Proti: PS 33, SaS 10, ? 1
- Meaning: **Za** = adopted J. Horecký's second amendment to the government's constitutional amendment at second reading; the record does not give its text; **Proti** = rejected that amendment, leaving the constitutional amendment as drafted. _(read by the free session judge)_
- **Proposed:** nothing: An amendment, an article or one point ('Vládny návrh ústavného zákona, ktorým sa mení a dopĺňa Ústava Slovenskej republiky č. 460/1992 Zb. v znení neskorších pr'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/n
- **Auto-check:** left for a person: needs reading (amendment read, side unclear: Adds that health, bodily integrity and abuse-prevention education is part of general age-appropriate schooling without parental consent; nar)
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `56689` in config/sk_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc sk --confirm 56689 --by 'Christopher Joyce'`

### 7. `56691` Vládny návrh ústavného zákona, ktorým sa mení a dopĺňa Ústava Slovenskej republiky č. 460/1992 Zb. v znení neskorších predpisov (tlač 733) -

- **Why first (20 points):** amendment-level (lower); watched bill 9/733; meaning line ready.
- **When / result:** 2025-06-17; Národná rada; Návrh neprešiel; Za 25, Proti 59, Abstain 62
- **On:** Vládny návrh ústavného zákona, ktorým sa mení a dopĺňa Ústava Slovenskej republiky č. 460/1992 Zb. v znení neskorších predpisov
- **Area:** sex-based rights, parental rights and education, marriage and family, surrogacy and embryology
- **Lobbies:** Za: HLAS - SD 25. Proti: PS 33, SLOVENSKO 14, SaS 10, ? 1, SNS 1. Abstain: SMER - SD 41, KDH 10, SNS 7, ? 4
- Meaning: **Za** = adopted the amendment tabled by M. Čellár to the government's constitutional amendment at second reading; the record does not give its text; **Proti** = rejected that amendment, leaving the constitutional amendment as drafted. _(read by the free session judge)_
- **Proposed:** procedural: evidence only, places nobody (Not scored (amendment reading, 2026-10-12): Amendment deletes the single-electoral-district rule for parliamentary elections; unrelated to CitizenGO areas.)
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)
- **Sign:** `python3 tools/country_5ca.py --cc sk --confirm 56691 --by 'Christopher Joyce'`

### 8. `56692` Vládny návrh ústavného zákona, ktorým sa mení a dopĺňa Ústava Slovenskej republiky č. 460/1992 Zb. v znení neskorších predpisov (tlač 733) -

- **Why first (20 points):** amendment-level (lower); watched bill 9/733; meaning line ready.
- **When / result:** 2025-06-17; Národná rada; Návrh prešiel; Za 90, Proti 44
- **On:** Vládny návrh ústavného zákona, ktorým sa mení a dopĺňa Ústava Slovenskej republiky č. 460/1992 Zb. v znení neskorších predpisov
- **Area:** sex-based rights, parental rights and education, marriage and family, surrogacy and embryology
- **Lobbies:** Za: SMER - SD 41, HLAS - SD 25, KDH 10, SNS 8, ? 4, SLOVENSKO 2. Proti: PS 33, SaS 10, ? 1
- Meaning: **Za** = adopted the amendment tabled by Z. Plevíková to the government's constitutional amendment at second reading; the record does not give its text; **Proti** = rejected that amendment, leaving the constitutional amendment as drafted. _(read by the free session judge)_
- **Proposed:** procedural: evidence only, places nobody (Not scored (amendment reading, 2026-10-12): Amendment only moves the effective date to 1 November 2025; technical.)
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)
- **Sign:** `python3 tools/country_5ca.py --cc sk --confirm 56692 --by 'Christopher Joyce'`

### 9. `58023` Návrh poslancov Národnej rady Slovenskej republiky Milana GARAJA, Dagmar KRAMPLOVEJ, Andreja DANKA a Adama LUČANSKÉHO na vydanie zákona, kto

- **Why first (18 points):** amendment-level (lower); tier 1; split SLOVENSKO (1 against their group); meaning line ready; this year.
- **When / result:** 2026-06-02; Národná rada; Návrh prešiel; Za 85, Proti 33, Abstain 28
- **On:** Návrh poslancov Národnej rady Slovenskej republiky Milana GARAJA, Dagmar KRAMPLOVEJ, Andreja DANKA a Adama LUČANSKÉHO na vydanie zákona, ktorým sa mení a dopĺňa zákon č. 36/2005 Z. z. o rodine a o zme
- **Area:** marriage and family
- **Lobbies:** Za: SMER - SD 41, HLAS - SD 25, SNS 8, SLOVENSKO 6, ? 4, KDH 1. Proti: PS 32, SLOVENSKO 1. Abstain: KDH 11, SaS 10, SLOVENSKO 4, ? 3
- Meaning: **Za** = to adopt the amendment from the joint committee report to the bill amending the Slovak Family Act, at second reading; **Proti** = to reject the joint committee report's amendment to the bill amending the Slovak Family Act. _(read by the free session judge)_
- **Proposed:** procedural: evidence only, places nobody (Not scored (amendment reading, 2026-10-12): Committee amendment is a technical renumbering of a cross-reference in the Family Act bill.)
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)
- **Sign:** `python3 tools/country_5ca.py --cc sk --confirm 58023 --by 'Christopher Joyce'`

### 10. `58025` Návrh poslancov Národnej rady Slovenskej republiky Milana GARAJA, Dagmar KRAMPLOVEJ, Andreja DANKA a Adama LUČANSKÉHO na vydanie zákona, kto

- **Why first (12 points):** procedural (lower); tier 1; close-ish: 79-69; split SaS (1 against their group); meaning line ready; this year.
- **When / result:** 2026-06-02; Národná rada; Návrh prešiel; Za 79, Proti 69, Abstain 1
- **On:** Návrh poslancov Národnej rady Slovenskej republiky Milana GARAJA, Dagmar KRAMPLOVEJ, Andreja DANKA a Adama LUČANSKÉHO na vydanie zákona, ktorým sa mení a dopĺňa zákon č. 36/2005 Z. z. o rodine a o zme
- **Area:** marriage and family
- **Lobbies:** Za: SMER - SD 41, HLAS - SD 25, SNS 8, ? 4, SaS 1. Proti: PS 33, KDH 12, SLOVENSKO 11, SaS 10, ? 3. Abstain: ? 1
- Meaning: **Za** = to move the bill amending the Slovak Family Act straight on to its third reading immediately; **Proti** = to refuse to go straight to third reading, so the bill amending the Slovak Family Act is not voted on at once. _(read by the free session judge)_
- **Proposed:** procedural: evidence only, places nobody (Procedural (Návrh poslancov Národnej rady Slovenskej republiky Milana GARAJA, Dagmar KRAMPLOVEJ, Andreja DANKA a Adama LUČANSKÉHO na): it decides the timetable )
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)
- **Sign:** `python3 tools/country_5ca.py --cc sk --confirm 58025 --by 'Christopher Joyce'`

### 11. `58270` Návrh poslankyne Národnej rady Slovenskej republiky Pauly PUŠKÁROVEJ na vydanie zákona, ktorým sa mení a dopĺňa zákon č. 36/2005 Z. z. o rod

- **Why first (5 points):** amendment-level (lower); tier 1; near-unanimous (118-1, lower); meaning line ready; recent.
- **When / result:** 2026-09-16; Národná rada; Návrh prešiel; Za 118, Proti 1, Abstain 20
- **On:** Návrh poslankyne Národnej rady Slovenskej republiky Pauly PUŠKÁROVEJ na vydanie zákona, ktorým sa mení a dopĺňa zákon č. 36/2005 Z. z. o rodine a o zmene a doplnení niektorých zákonov v znení neskorší
- **Area:** marriage and family
- **Lobbies:** Za: SMER - SD 40, PS 26, HLAS - SD 25, SaS 11, SNS 9, ? 6, KDH 1. Proti: SLOVENSKO 1. Abstain: KDH 11, SLOVENSKO 8, ? 1
- Meaning: **Za** = to adopt the amendments put forward in the debate by deputy Puškárová to the bill amending Slovakia's Family Act; **Proti** = against adopting those amendments, leaving the bill's text as it stood. _(read by the free session judge)_
- **Proposed:** procedural: evidence only, places nobody (Not scored (amendment reading, 2026-10-12): Amendments to the Family Act on paternity challenges, foundling anonymity and best interests of the child, plus effe)
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)
- **Sign:** `python3 tools/country_5ca.py --cc sk --confirm 58270 --by 'Christopher Joyce'`

### 12. `58251` Návrh poslancov Národnej rady Slovenskej republiky Pauly PUŠKÁROVEJ, Ľubice LAŠŠÁKOVEJ, Aleny NOVÁKOVEJ, Jozefa CECHA a Zdenky MAČICOVEJ na 

- **Why first (5 points):** amendment-level (lower); tier 1; near-unanimous (78-0, lower); meaning line ready; recent.
- **When / result:** 2026-09-15; Národná rada; Návrh prešiel; Za 78, Proti 0, Abstain 62
- **On:** Návrh poslancov Národnej rady Slovenskej republiky Pauly PUŠKÁROVEJ, Ľubice LAŠŠÁKOVEJ, Aleny NOVÁKOVEJ, Jozefa CECHA a Zdenky MAČICOVEJ na vydanie zákona, ktorým sa mení a dopĺňa zákon č. 36/2005 Z.
- **Area:** marriage and family
- **Lobbies:** Za: SMER - SD 40, HLAS - SD 25, SNS 9, ? 4. Abstain: PS 29, SLOVENSKO 11, KDH 10, SaS 10, ? 2
- Meaning: **Za** = to adopt the amendments put forward in the debate by deputy Puškárová to the Family Act amendment bill (print 1252); **Proti** = against adopting those amendments, leaving the bill's text as it stood. _(read by the free session judge)_
- **Proposed:** procedural: evidence only, places nobody (Not scored (amendment reading, 2026-10-12): Amendment only moves the effective date of the maintenance bill to 1 January 2027; technical.)
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)
- **Sign:** `python3 tools/country_5ca.py --cc sk --confirm 58251 --by 'Christopher Joyce'`

### 13. `56686` Vládny návrh ústavného zákona, ktorým sa mení a dopĺňa Ústava Slovenskej republiky č. 460/1992 Zb. v znení neskorších predpisov (tlač 733) -

- **Why first (5 points):** amendment-level (lower); watched bill 9/733; near-unanimous (0-134, lower); meaning line ready.
- **When / result:** 2025-06-17; Národná rada; Návrh neprešiel; Za 0, Proti 134
- **On:** Vládny návrh ústavného zákona, ktorým sa mení a dopĺňa Ústava Slovenskej republiky č. 460/1992 Zb. v znení neskorších predpisov
- **Area:** sex-based rights, parental rights and education, marriage and family, surrogacy and embryology
- **Lobbies:** Proti: SMER - SD 41, PS 33, HLAS - SD 25, SaS 10, KDH 10, SNS 8, ? 5, SLOVENSKO 2
- Meaning: **Za** = adopted the amendment tabled by Podmanický to the government's constitutional amendment at second reading; the record does not give its text; **Proti** = rejected that amendment, leaving the constitutional amendment as drafted. _(read by the free session judge)_
- **Proposed:** procedural: evidence only, places nobody (Not scored (amendment reading, 2026-10-12): Amendment only sets the constitutional amendment's effective date to 5 July 2025; technical.)
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)
- **Sign:** `python3 tools/country_5ca.py --cc sk --confirm 56686 --by 'Christopher Joyce'`

### 14. `56688` Vládny návrh ústavného zákona, ktorým sa mení a dopĺňa Ústava Slovenskej republiky č. 460/1992 Zb. v znení neskorších predpisov (tlač 733) -

- **Why first (5 points):** amendment-level (lower); watched bill 9/733; near-unanimous (0-134, lower); meaning line ready.
- **When / result:** 2025-06-17; Národná rada; Návrh neprešiel; Za 0, Proti 134
- **On:** Vládny návrh ústavného zákona, ktorým sa mení a dopĺňa Ústava Slovenskej republiky č. 460/1992 Zb. v znení neskorších predpisov
- **Area:** sex-based rights, parental rights and education, marriage and family, surrogacy and embryology
- **Lobbies:** Proti: SMER - SD 41, PS 33, HLAS - SD 25, SaS 10, KDH 10, SNS 8, ? 5, SLOVENSKO 2
- Meaning: **Za** = adopted point 6 of J. Horecký's first amendment to the government's constitutional amendment at second reading; the record does not give its text; **Proti** = rejected that point, leaving the constitutional amendment as drafted. _(read by the free session judge)_
- **Proposed:** procedural: evidence only, places nobody (Not scored (amendment reading, 2026-10-12): Amendment only changes the effective date to 1 September 2025; technical.)
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)
- **Sign:** `python3 tools/country_5ca.py --cc sk --confirm 56688 --by 'Christopher Joyce'`

### 15. `58269` Návrh poslankyne Národnej rady Slovenskej republiky Pauly PUŠKÁROVEJ na vydanie zákona, ktorým sa mení a dopĺňa zákon č. 36/2005 Z. z. o rod

- **Why first (0 points):** procedural (lower); tier 1; meaning line ready; recent.
- **When / result:** 2026-09-16; Národná rada; Návrh prešiel; Za 77, Proti 23, Abstain 41
- **On:** Návrh poslankyne Národnej rady Slovenskej republiky Pauly PUŠKÁROVEJ na vydanie zákona, ktorým sa mení a dopĺňa zákon č. 36/2005 Z. z. o rodine a o zmene a doplnení niektorých zákonov v znení neskorší
- **Area:** marriage and family
- **Lobbies:** Za: SMER - SD 40, HLAS - SD 25, SNS 9, ? 3. Proti: SaS 11, SLOVENSKO 10, ? 2. Abstain: PS 27, KDH 12, ? 2
- Meaning: **Za** = to shorten the deadline for proposals submitted in the debate on the bill amending Slovakia's Family Act, speeding up its handling; **Proti** = against shortening the deadline. _(read by the free session judge)_
- **Proposed:** procedural: evidence only, places nobody (Procedural (Návrh poslankyne Národnej rady Slovenskej republiky Pauly PUŠKÁROVEJ na vydanie zákona, ktorým sa mení a dopĺňa zákon č.): it decides the timetable )
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)
- **Sign:** `python3 tools/country_5ca.py --cc sk --confirm 58269 --by 'Christopher Joyce'`

### 16. `58271` Návrh poslankyne Národnej rady Slovenskej republiky Pauly PUŠKÁROVEJ na vydanie zákona, ktorým sa mení a dopĺňa zákon č. 36/2005 Z. z. o rod

- **Why first (0 points):** procedural (lower); tier 1; meaning line ready; recent.
- **When / result:** 2026-09-16; Národná rada; Návrh prešiel; Za 77, Proti 12, Abstain 51
- **On:** Návrh poslankyne Národnej rady Slovenskej republiky Pauly PUŠKÁROVEJ na vydanie zákona, ktorým sa mení a dopĺňa zákon č. 36/2005 Z. z. o rodine a o zmene a doplnení niektorých zákonov v znení neskorší
- **Area:** marriage and family
- **Lobbies:** Za: SMER - SD 41, HLAS - SD 24, SNS 9, ? 3. Proti: SaS 11, SLOVENSKO 1. Abstain: PS 27, KDH 12, SLOVENSKO 8, ? 4
- Meaning: **Za** = to move the bill amending Slovakia's Family Act straight to its third reading without delay; **Proti** = against moving straight to third reading. _(read by the free session judge)_
- **Proposed:** procedural: evidence only, places nobody (Procedural (Návrh poslankyne Národnej rady Slovenskej republiky Pauly PUŠKÁROVEJ na vydanie zákona, ktorým sa mení a dopĺňa zákon č.): it decides the timetable )
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)
- **Sign:** `python3 tools/country_5ca.py --cc sk --confirm 58271 --by 'Christopher Joyce'`

### 17. `56685` Vládny návrh ústavného zákona, ktorým sa mení a dopĺňa Ústava Slovenskej republiky č. 460/1992 Zb. v znení neskorších predpisov (tlač 733) -

- **Why first (0 points):** procedural (lower); watched bill 9/733; meaning line ready.
- **When / result:** 2025-06-17; Národná rada; Návrh prešiel; Za 90, Proti 44
- **On:** Vládny návrh ústavného zákona, ktorým sa mení a dopĺňa Ústava Slovenskej republiky č. 460/1992 Zb. v znení neskorších predpisov
- **Area:** sex-based rights, parental rights and education, marriage and family, surrogacy and embryology
- **Lobbies:** Za: SMER - SD 41, HLAS - SD 25, KDH 10, SNS 8, ? 4, SLOVENSKO 2. Proti: PS 33, SaS 10, ? 1
- Meaning: **Za** = to speed up the handling of 9/733 (Government constitutional amendment, adopted 26 September 2025 (vote 56965: 90 for, 7 against)) (urgency or a shorter deadline); **Proti** = against speeding it up. _(by rule, from the vote's wording and the bill)_
- **Proposed:** procedural: evidence only, places nobody (Procedural (Vládny návrh ústavného zákona, ktorým sa mení a dopĺňa Ústava Slovenskej republiky č. 460/1992 Zb. v znení neskorších pr): it decides the timetable )
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)
- **Sign:** `python3 tools/country_5ca.py --cc sk --confirm 56685 --by 'Christopher Joyce'`

### 18. `56255` Vládny návrh ústavného zákona, ktorým sa mení a dopĺňa Ústava Slovenskej republiky č. 460/1992 Zb. v znení neskorších predpisov (tlač 733) -

- **Why first (0 points):** procedural (lower); watched bill 9/733; meaning line ready.
- **When / result:** 2025-04-09; Národná rada; Návrh prešiel; Za 81, Proti 36, Abstain 26
- **On:** Vládny návrh ústavného zákona, ktorým sa mení a dopĺňa Ústava Slovenskej republiky č. 460/1992 Zb. v znení neskorších predpisov
- **Area:** sex-based rights, parental rights and education, marriage and family, surrogacy and embryology
- **Lobbies:** Za: SMER - SD 41, HLAS - SD 26, SNS 8, ? 4, SLOVENSKO 2. Proti: PS 29, SaS 6, ? 1. Abstain: KDH 11, SLOVENSKO 11, SaS 4
- Meaning: **Za** = to agree the procedural motion (“Vládny návrh ústavného zákona, ktorým sa mení a dopĺňa…”) on 9/733 (Government constitutional amendment, adopted 26 September 2025 (vote 56965: 90 for, 7 against)): the handling, not the substance; **Proti** = against that procedural motion. _(by rule, from the vote's wording and the bill)_
- **Proposed:** procedural: evidence only, places nobody (Procedural (Vládny návrh ústavného zákona, ktorým sa mení a dopĺňa Ústava Slovenskej republiky č. 460/1992 Zb. v znení neskorších pr): it decides the timetable )
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)
- **Sign:** `python3 tools/country_5ca.py --cc sk --confirm 56255 --by 'Christopher Joyce'`

### 19. `57920` Návrh poslankyne Národnej rady Slovenskej republiky Pauly PUŠKÁROVEJ na vydanie zákona, ktorým sa mení a dopĺňa zákon č. 36/2005 Z. z. o rod

- **Why first (-5 points):** procedural (lower); tier 1; meaning line ready; this year.
- **When / result:** 2026-05-06; Národná rada; Návrh prešiel; Za 76, Proti 37, Abstain 23
- **On:** Návrh poslankyne Národnej rady Slovenskej republiky Pauly PUŠKÁROVEJ na vydanie zákona, ktorým sa mení a dopĺňa zákon č. 36/2005 Z. z. o rodine a o zmene a doplnení niektorých zákonov v znení neskorší
- **Area:** marriage and family
- **Lobbies:** Za: SMER - SD 40, HLAS - SD 24, SNS 8, ? 4. Proti: PS 30, SLOVENSKO 6, ? 1. Abstain: SaS 9, KDH 8, SLOVENSKO 4, ? 2
- Meaning: **Za** = to send Paula Puškárová's bill amending the Slovak Family Act to the named committees and set the deadline for them to discuss it; **Proti** = to refuse the committee referral and deadline for Paula Puškárová's bill amending the Slovak Family Act. _(read by the free session judge)_
- **Proposed:** procedural: evidence only, places nobody (Procedural (Návrh poslankyne Národnej rady Slovenskej republiky Pauly PUŠKÁROVEJ na vydanie zákona, ktorým sa mení a dopĺňa zákon č.): it decides the timetable )
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)
- **Sign:** `python3 tools/country_5ca.py --cc sk --confirm 57920 --by 'Christopher Joyce'`

### 20. `57918` Návrh poslancov Národnej rady Slovenskej republiky Milana GARAJA, Dagmar KRAMPLOVEJ, Andreja DANKA a Adama LUČANSKÉHO na vydanie zákona, kto

- **Why first (-5 points):** procedural (lower); tier 1; meaning line ready; this year.
- **When / result:** 2026-05-05; Národná rada; Návrh prešiel; Za 77, Proti 45, Abstain 12
- **On:** Návrh poslancov Národnej rady Slovenskej republiky Milana GARAJA, Dagmar KRAMPLOVEJ, Andreja DANKA a Adama LUČANSKÉHO na vydanie zákona, ktorým sa mení a dopĺňa zákon č. 36/2005 Z. z. o rodine a o zme
- **Area:** marriage and family
- **Lobbies:** Za: SMER - SD 40, HLAS - SD 24, SNS 8, ? 5. Proti: PS 28, KDH 10, SLOVENSKO 6, ? 1. Abstain: SaS 9, ? 2, SLOVENSKO 1
- Meaning: **Za** = agrees which committees will examine the second proposed Family Act amendment (print 1272) and the deadline they have to discuss it; **Proti** = rejects the proposed committee assignment and deadline for the Family Act amendment (print 1272). _(read by the free session judge)_
- **Proposed:** procedural: evidence only, places nobody (Procedural (Návrh poslancov Národnej rady Slovenskej republiky Milana GARAJA, Dagmar KRAMPLOVEJ, Andreja DANKA a Adama LUČANSKÉHO na): it decides the timetable )
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)
- **Sign:** `python3 tools/country_5ca.py --cc sk --confirm 57918 --by 'Christopher Joyce'`

## By area (rank in the whole list)

- **abortion** (1 waiting): #5 `56671` 2025-06-17, 20 pts
- **sex-based rights** (8 waiting): #3 `55573` 2024-11-05, 40 pts; #6 `56689` 2025-06-17, 20 pts; #7 `56691` 2025-06-17, 20 pts
- **parental rights and education** (7 waiting): #6 `56689` 2025-06-17, 20 pts; #7 `56691` 2025-06-17, 20 pts; #8 `56692` 2025-06-17, 20 pts
- **religious freedom** (3 waiting): #21 `55669` 2024-11-27, -5 pts; #22 `55670` 2024-11-27, -10 pts; #24 `55400` 2024-10-23, -30 pts
- **marriage and family** (20 waiting): #1 `56534` 2025-06-03, 50 pts; #2 `58250` 2026-09-15, 40 pts; #3 `55573` 2024-11-05, 40 pts
- **surrogacy and embryology** (7 waiting): #6 `56689` 2025-06-17, 20 pts; #7 `56691` 2025-06-17, 20 pts; #8 `56692` 2025-06-17, 20 pts

## How the points work

Kind of vote: whole text +30, motion to reject or inverted +25, amendment or article -10, procedure -30; the last such vote on its bill +10. Watched bill +15 (else tier 1 +5). Values already proposed +15. Margin within 5% +20, 10% +14, 20% +8; near-unanimous (smaller side under 5%) -15. Split groups +3 each (at most +15) and +1 per two members against their group (at most +10). Meaning line ready +10 (quoting the source +3). A campaign outcome +25, on a campaign's ground +10, feeding a brief +10. Within 90 days +15, a year +10, two years +5. Left for a person by Chris +40. No longer on our ground in the store -100. Collated-only readings (an area excluded from the 5CA) are not listed: they place nobody. Ties: newer first.

