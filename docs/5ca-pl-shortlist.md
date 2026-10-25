# Poland 5CA: sign these first

Written by `tools/country_5ca.py --shortlist` (src/shortlist5ca.py) on 2026-10-25, by rules, no AI call. **This list confirms nothing.** It ranks the 81 readings waiting in `config/pl_stance.yaml` (3 proposed, 62 procedural, 16 need reading) so a signer starts with the votes that matter most: the decisive votes on watched bills, close margins, split groups, votes with a meaning line, votes feeding a campaign or a brief, recent first; procedural, near-unanimous and amendment-level votes sink. Read each item (the full reading is in `docs/5ca-pl-readings.md`), then run its command. The full rules are at the end.

The commands sign as **Christopher Joyce**. `--confirm` refuses anyone not named in `config/stance_signers.yaml` (Chris signs for every country) and any reading that still needs reading.

**All the proposed ones below in one go**, once each is read and agreed (leave out any you do not accept):

    python3 tools/country_5ca.py --cc pl --confirm pl-10-58-77 pl-10-58-81 pl-10-58-1 pl-10-58-2 pl-10-58-60 pl-10-58-61 pl-10-63-31 pl-10-63-32 pl-10-45-61 pl-10-45-68 pl-10-45-49 pl-10-45-50 pl-10-45-55 --by 'Christopher Joyce'

## Top 20

### 1. `pl-10-58-59` poprawka 12

- **Why first (62 points):** amendment-level (lower); watched bill 10/2110; close-ish: 227-199; split KO, PSL-TD, niez. (9 against their group); meaning line ready; feeds brief pl-rzadowy-projekt-ustawy-o-statusie-osoby-najblizs-10-2110 (NOT READY until signed); this year.
- **When / result:** 2026-05-29; Sejm; Za 227, Przeciw 199, Abstain 1
- **On:** Pkt. 5 Sprawozdanie Komisji o rządowym projekcie ustawy o statusie osoby najbliższej w związku i umowie o wspólnym pożyciu (druki nr 2110, 2593 i 2593-A)
- **Area:** marriage and family
- Meaning: **Za** = to adopt amendment 12 to 10/2110 (registered cohabitation contracts); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: An amendment, an article or one point ('poprawka 12'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
- **Auto-check:** left for a person: needs reading (amendment read, side unclear: Check.)
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `pl-10-58-59` in config/pl_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc pl --confirm pl-10-58-59 --by 'Christopher Joyce'`

### 2. `pl-10-58-77` poprawka 31

- **Why first (58 points):** amendment-level (lower); watched bill 10/2111; close-ish: 231-196; split PSL-TD, niez. (6 against their group); meaning line ready; feeds brief pl-rzadowy-projekt-ustawy-przepisy-wprowadzajace-us-10-2111 (NOT READY until signed); this year.
- **When / result:** 2026-05-29; Sejm; Za 231, Przeciw 196
- **On:** Pkt. 6 Sprawozdanie Komisji o rządowym projekcie ustawy - Przepisy wprowadzające ustawę o statusie osoby najbliższej w związku i umowie o wspólnym pożyciu (druki nr 2111, 2594 i 2594-A)
- **Area:** marriage and family
- Meaning: **Za** = to adopt amendment 31 to 10/2111 (Implementing act for 10/2110); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Proposed:** procedural: evidence only, places nobody (Not scored (amendment reading, 2026-10-12): Lewica amendment deleting a point in the intelligence services law (art 95 pkt 6), apparently a consolidation change)
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)
- **Sign:** `python3 tools/country_5ca.py --cc pl --confirm pl-10-58-77 --by 'Christopher Joyce'`

### 3. `pl-10-58-81` poprawka 36

- **Why first (58 points):** amendment-level (lower); watched bill 10/2111; close-ish: 230-195; split PSL-TD, niez. (6 against their group); meaning line ready; feeds brief pl-rzadowy-projekt-ustawy-przepisy-wprowadzajace-us-10-2111 (NOT READY until signed); this year.
- **When / result:** 2026-05-29; Sejm; Za 230, Przeciw 195
- **On:** Pkt. 6 Sprawozdanie Komisji o rządowym projekcie ustawy - Przepisy wprowadzające ustawę o statusie osoby najbliższej w związku i umowie o wspólnym pożyciu (druki nr 2111, 2594 i 2594-A)
- **Area:** marriage and family
- Meaning: **Za** = to adopt amendment 36 to 10/2111 (Implementing act for 10/2110); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Proposed:** procedural: evidence only, places nobody (Not scored (amendment reading, 2026-10-12): Lewica amendment deleting art 152, which would add a partner section to the security vetting questionnaire; a minor )
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)
- **Sign:** `python3 tools/country_5ca.py --cc pl --confirm pl-10-58-81 --by 'Christopher Joyce'`

### 4. `pl-10-58-1` wniosek o uzupełnienie porządku dziennego oraz wniosek o skrócenie terminu, o którym mowa w art. 44 ust. 3 regulaminu Sejmu w sprawie sprawo

- **Why first (58 points):** amendment-level (lower); watched bill 10/2110; close-ish: 219-193; split PSL-TD, niez. (6 against their group); meaning line ready; feeds brief pl-rzadowy-projekt-ustawy-o-statusie-osoby-najblizs-10-2110 (NOT READY until signed); this year.
- **When / result:** 2026-05-27; Sejm; Za 219, Przeciw 193, Abstain 2
- **On:** Głosowanie proceduralne dotyczące druku nr 2593
- **Area:** marriage and family
- Meaning: **Za** = added the committee report on print 2593, the registered cohabitation contracts bill, to the Sejm agenda and shortened the usual waiting period; **Przeciw** = refused to add the report to the agenda or shorten the waiting period. _(read by the free session judge)_
- **Proposed:** procedural: evidence only, places nobody (Not scored (amendment reading, 2026-10-12): Procedural motion to add the committee report to the agenda and shorten the deadline; not an amendment to the text.)
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)
- **Sign:** `python3 tools/country_5ca.py --cc pl --confirm pl-10-58-1 --by 'Christopher Joyce'`

### 5. `pl-10-58-2` wniosek o uzupełnienie porządku dziennego oraz wniosek o skrócenie terminu, o którym mowa w art. 44 ust. 3 regulaminu Sejmu w sprawie sprawo

- **Why first (58 points):** amendment-level (lower); watched bill 10/2111; close-ish: 218-193; split PSL-TD, niez. (6 against their group); meaning line ready; feeds brief pl-rzadowy-projekt-ustawy-przepisy-wprowadzajace-us-10-2111 (NOT READY until signed); this year.
- **When / result:** 2026-05-27; Sejm; Za 218, Przeciw 193, Abstain 3
- **On:** Głosowanie proceduralne dotyczące druku nr 2594
- **Area:** marriage and family
- Meaning: **Za** = added the committee report on print 2594, the act implementing the cohabitation contracts law, to the Sejm agenda and shortened the usual waiting period; **Przeciw** = refused to add the report to the agenda or shorten the waiting period. _(read by the free session judge)_
- **Proposed:** procedural: evidence only, places nobody (Not scored (amendment reading, 2026-10-12): Procedural motion to add the committee report to the agenda and shorten the deadline; not an amendment to the text.)
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)
- **Sign:** `python3 tools/country_5ca.py --cc pl --confirm pl-10-58-2 --by 'Christopher Joyce'`

### 6. `pl-10-58-60` poprawka 15

- **Why first (57 points):** amendment-level (lower); watched bill 10/2110; close-ish: 227-195; split PSL-TD, niez. (5 against their group); meaning line ready; feeds brief pl-rzadowy-projekt-ustawy-o-statusie-osoby-najblizs-10-2110 (NOT READY until signed); this year.
- **When / result:** 2026-05-29; Sejm; Za 227, Przeciw 195, Abstain 1
- **On:** Pkt. 5 Sprawozdanie Komisji o rządowym projekcie ustawy o statusie osoby najbliższej w związku i umowie o wspólnym pożyciu (druki nr 2110, 2593 i 2593-A)
- **Area:** marriage and family
- Meaning: **Za** = to adopt amendment 15 to 10/2110 (registered cohabitation contracts); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Proposed:** procedural: evidence only, places nobody (Not scored (amendment reading, 2026-10-12): Clarifies how a one-sided notarial declaration ends the agreement; technical.)
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)
- **Sign:** `python3 tools/country_5ca.py --cc pl --confirm pl-10-58-60 --by 'Christopher Joyce'`

### 7. `pl-10-58-61` poprawka 39

- **Why first (57 points):** amendment-level (lower); watched bill 10/2110; close-ish: 229-195; split PSL-TD, niez. (5 against their group); meaning line ready; feeds brief pl-rzadowy-projekt-ustawy-o-statusie-osoby-najblizs-10-2110 (NOT READY until signed); this year.
- **When / result:** 2026-05-29; Sejm; Za 229, Przeciw 195, Abstain 1
- **On:** Pkt. 5 Sprawozdanie Komisji o rządowym projekcie ustawy o statusie osoby najbliższej w związku i umowie o wspólnym pożyciu (druki nr 2110, 2593 i 2593-A)
- **Area:** marriage and family
- Meaning: **Za** = to adopt amendment 39 to 10/2110 (registered cohabitation contracts); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Proposed:** procedural: evidence only, places nobody (Not scored (amendment reading, 2026-10-12): Consequential wording on documents proving the agreement ended; technical.)
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)
- **Sign:** `python3 tools/country_5ca.py --cc pl --confirm pl-10-58-61 --by 'Christopher Joyce'`

### 8. `pl-10-63-31` poprawki nr 3 i 5

- **Why first (55 points):** amendment-level (lower); watched bill 10/2694; contested: 264-183; split Konfederacja, PiS, RozwojPlus, niez. (11 against their group); meaning line ready; recent.
- **When / result:** 2026-07-31; Sejm; Za 264, Przeciw 183, Abstain 1
- **On:** Pkt. 9 Sprawozdanie Komisji o rządowym projekcie ustawy o zmianie ustawy o świadczeniu usług drogą elektroniczną oraz niektórych innych ustaw (druki nr 2694, 2815 i 2815-A)
- **Area:** free speech and civil liberties
- Meaning: **Za** = to adopt amendments 3 and 5 to 10/2694 (Second DSA implementation bill: UKE as the digital services coordinator, disinformation and illegal-content…); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Proposed:** procedural: evidence only, places nobody (Not scored (amendment reading, 2026-10-12): Requires the data protection authority and other bodies to be consulted before trusted flagger and vetted researcher)
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)
- **Sign:** `python3 tools/country_5ca.py --cc pl --confirm pl-10-63-31 --by 'Christopher Joyce'`

### 9. `pl-10-63-32` poprawka 7

- **Why first (51 points):** amendment-level (lower); watched bill 10/2694; close-ish: 197-240; split Lewica, niez. (3 against their group); meaning line ready; recent.
- **When / result:** 2026-07-31; Sejm; Za 197, Przeciw 240, Abstain 7
- **On:** Pkt. 9 Sprawozdanie Komisji o rządowym projekcie ustawy o zmianie ustawy o świadczeniu usług drogą elektroniczną oraz niektórych innych ustaw (druki nr 2694, 2815 i 2815-A)
- **Area:** free speech and civil liberties
- Meaning: **Za** = to adopt amendment 7 to 10/2694 (Second DSA implementation bill: UKE as the digital services coordinator, disinformation and illegal-content…); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Proposed:** procedural: evidence only, places nobody (Not scored (amendment reading, 2026-10-12): Limits vetted researchers' use of platform data to the stated project and revokes status on misuse; a data protectio)
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)
- **Sign:** `python3 tools/country_5ca.py --cc pl --confirm pl-10-63-32 --by 'Christopher Joyce'`

### 10. `pl-10-45-61` poprawka 26

- **Why first (46 points):** amendment-level (lower); watched bill 10/1757; close-ish: 204-237; split PiS, niez. (3 against their group); meaning line ready; this year.
- **When / result:** 2025-11-21; Sejm; Za 204, Przeciw 237
- **On:** Pkt. 14 Sprawozdanie Komisji o rządowym projekcie ustawy o zmianie ustawy o świadczeniu usług drogą elektroniczną oraz niektórych innych ustaw (druki nr 1757, 1922 i 1922-A)
- **Area:** free speech and civil liberties
- Meaning: **Za** = to adopt amendment 26 to 10/1757 (takedown orders for illegal content, the free-speech fight of 2025-26); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Proposed:** procedural: evidence only, places nobody (Not scored (amendment reading, 2026-10-12): Moves resolution of jurisdiction disputes between authorities to an administrative court; procedural.)
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)
- **Sign:** `python3 tools/country_5ca.py --cc pl --confirm pl-10-45-61 --by 'Christopher Joyce'`

### 11. `pl-10-45-68` poprawka 34

- **Why first (46 points):** amendment-level (lower); watched bill 10/1757; close-ish: 240-199; split Konfederacja, niez. (2 against their group); meaning line ready; this year.
- **When / result:** 2025-11-21; Sejm; Za 240, Przeciw 199
- **On:** Pkt. 14 Sprawozdanie Komisji o rządowym projekcie ustawy o zmianie ustawy o świadczeniu usług drogą elektroniczną oraz niektórych innych ustaw (druki nr 1757, 1922 i 1922-A)
- **Area:** free speech and civil liberties
- Meaning: **Za** = to adopt amendment 34 to 10/1757 (takedown orders for illegal content, the free-speech fight of 2025-26); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Proposed:** procedural: evidence only, places nobody (Not scored (amendment reading, 2026-10-12): Proportionality test for researcher data access; technical.)
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)
- **Sign:** `python3 tools/country_5ca.py --cc pl --confirm pl-10-45-68 --by 'Christopher Joyce'`

### 12. `pl-10-67-6` poprawka 1

- **Why first (45 points):** amendment-level (lower); watched bill 10/223; contested: 255-171; split PSL-TD, RozwojPlus (3 against their group); meaning line ready; recent.
- **When / result:** 2026-10-20; Sejm; Za 255, Przeciw 171, Abstain 8
- **On:** Pkt. 3 Sprawozdanie Komisji o poselskim projekcie ustawy o zmianie ustawy o planowaniu rodziny, ochronie płodu ludzkiego i warunkach dopuszczalności przerywania ciąży (druki nr 223, 3203 i 3203-A)
- **Area:** abortion
- **Lobbies:** Za: KO 152, Lewica 21, PSL-TD 21, Konfederacja 15, Polska2050 14, Centrum 14, niez. 6, Razem 4, Demokracja 4, Konfederacja_KP 3, RozwojPlus 1. Przeciw: PiS 135, RozwojPlus 34, PSL-TD 2. Abstain: PSL-TD 7, RozwojPlus 1
- Meaning: **Za** = to adopt amendment 1 to 10/223 (Amends the 1993 family planning act to reverse the Constitutional Tribunal's October 2020 ruling (eugenic…); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: An amendment, an article or one point ('poprawka 1'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (An amendment, an article or one point ('poprawka 1'): which side is ours depends on its text, which the store does not hold. Read it, then w))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `pl-10-67-6` in config/pl_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc pl --confirm pl-10-67-6 --by 'Christopher Joyce'`

### 13. `pl-10-67-7` wniosek mniejszości 1

- **Why first (45 points):** amendment-level (lower); watched bill 10/223; split Demokracja, KO, Polska2050, niez. (7 against their group); meaning line ready; recent.
- **When / result:** 2026-10-20; Sejm; Za 31, Przeciw 399, Abstain 3
- **On:** Pkt. 3 Sprawozdanie Komisji o poselskim projekcie ustawy o zmianie ustawy o planowaniu rodziny, ochronie płodu ludzkiego i warunkach dopuszczalności przerywania ciąży (druki nr 223, 3203 i 3203-A)
- **Area:** abortion
- **Lobbies:** Za: Konfederacja 15, Razem 4, niez. 3, Demokracja 3, Konfederacja_KP 3, Polska2050 2, KO 1. Przeciw: KO 148, PiS 137, RozwojPlus 36, PSL-TD 27, Lewica 21, Centrum 14, Polska2050 12, niez. 3, Demokracja 1. Abstain: RozwojPlus 2, PSL-TD 1
- Meaning: **Za** = to adopt the committee minority's motion to 10/223 (Amends the 1993 family planning act to reverse the Constitutional Tribunal's October 2020 ruling (eugenic…); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: An amendment, an article or one point ('wniosek mniejszości 1'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (An amendment, an article or one point ('wniosek mniejszości 1'): which side is ours depends on its text, which the store does not hold. Read))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `pl-10-67-7` in config/pl_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc pl --confirm pl-10-67-7 --by 'Christopher Joyce'`

### 14. `pl-10-45-49` poprawka 2

- **Why first (44 points):** amendment-level (lower); watched bill 10/1757; contested: 261-179; split PiS, Republikanie, niez. (4 against their group); meaning line ready; this year.
- **When / result:** 2025-11-21; Sejm; Za 261, Przeciw 179
- **On:** Pkt. 14 Sprawozdanie Komisji o rządowym projekcie ustawy o zmianie ustawy o świadczeniu usług drogą elektroniczną oraz niektórych innych ustaw (druki nr 1757, 1922 i 1922-A)
- **Area:** free speech and civil liberties
- Meaning: **Za** = to adopt amendment 2 to 10/1757 (takedown orders for illegal content, the free-speech fight of 2025-26); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Proposed:** procedural: evidence only, places nobody (Not scored (amendment reading, 2026-10-12): Grammatical correction (plural) in the DSA bill content-blocking article; no policy effect.)
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)
- **Sign:** `python3 tools/country_5ca.py --cc pl --confirm pl-10-45-49 --by 'Christopher Joyce'`

### 15. `pl-10-45-48` poprawki nr 1, 7, 11, 15, 17-18, 20, 24-25, 39, 49, 52 i 55

- **Why first (43 points):** amendment-level (lower); watched bill 10/1757; close-ish: 204-237; split niez. (2 against their group); meaning line ready; this year.
- **When / result:** 2025-11-21; Sejm; Za 204, Przeciw 237
- **On:** Pkt. 14 Sprawozdanie Komisji o rządowym projekcie ustawy o zmianie ustawy o świadczeniu usług drogą elektroniczną oraz niektórych innych ustaw (druki nr 1757, 1922 i 1922-A)
- **Area:** free speech and civil liberties
- Meaning: **Za** = to adopt amendments 1, 7, 11, 15 and 17 to 10/1757 (takedown orders for illegal content, the free-speech fight of 2025-26); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: An amendment, an article or one point ('poprawki nr 1, 7, 11, 15, 17-18, 20, 24-25, 39, 49, 52 i 55'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
- **Auto-check:** left for a person: needs reading (amendment read, side unclear: Amendment text not readable.)
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `pl-10-45-48` in config/pl_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc pl --confirm pl-10-45-48 --by 'Christopher Joyce'`

### 16. `pl-10-67-9` poprawka 2

- **Why first (42 points):** amendment-level (lower); watched bill 10/223; contested: 252-172; split PSL-TD (2 against their group); meaning line ready; recent.
- **When / result:** 2026-10-20; Sejm; Za 252, Przeciw 172, Abstain 12
- **On:** Pkt. 3 Sprawozdanie Komisji o poselskim projekcie ustawy o zmianie ustawy o planowaniu rodziny, ochronie płodu ludzkiego i warunkach dopuszczalności przerywania ciąży (druki nr 223, 3203 i 3203-A)
- **Area:** abortion
- **Lobbies:** Za: KO 152, PSL-TD 22, Lewica 21, Konfederacja 15, Polska2050 14, Centrum 12, niez. 5, Razem 4, Demokracja 4, Konfederacja_KP 3. Przeciw: PiS 137, RozwojPlus 33, PSL-TD 2. Abstain: PSL-TD 6, RozwojPlus 5, niez. 1
- Meaning: **Za** = to adopt amendment 2 to 10/223 (Amends the 1993 family planning act to reverse the Constitutional Tribunal's October 2020 ruling (eugenic…); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: An amendment, an article or one point ('poprawka 2'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (An amendment, an article or one point ('poprawka 2'): which side is ours depends on its text, which the store does not hold. Read it, then w))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `pl-10-67-9` in config/pl_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc pl --confirm pl-10-67-9 --by 'Christopher Joyce'`

### 17. `pl-10-67-8` wniosek mniejszości 2

- **Why first (41 points):** amendment-level (lower); watched bill 10/223; split PiS, Polska2050, niez. (5 against their group); meaning line ready; recent.
- **When / result:** 2026-10-20; Sejm; Za 26, Przeciw 398, Abstain 10
- **On:** Pkt. 3 Sprawozdanie Komisji o poselskim projekcie ustawy o zmianie ustawy o planowaniu rodziny, ochronie płodu ludzkiego i warunkach dopuszczalności przerywania ciąży (druki nr 223, 3203 i 3203-A)
- **Area:** abortion
- **Lobbies:** Za: Konfederacja 15, Demokracja 3, Konfederacja_KP 3, niez. 2, Polska2050 2, PiS 1. Przeciw: KO 152, PiS 135, RozwojPlus 34, PSL-TD 28, Lewica 21, Centrum 13, Polska2050 12, niez. 3. Abstain: Razem 4, RozwojPlus 3, PSL-TD 2, niez. 1
- Meaning: **Za** = to adopt the committee minority's motion to 10/223 (Amends the 1993 family planning act to reverse the Constitutional Tribunal's October 2020 ruling (eugenic…); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: An amendment, an article or one point ('wniosek mniejszości 2'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (An amendment, an article or one point ('wniosek mniejszości 2'): which side is ours depends on its text, which the store does not hold. Read))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `pl-10-67-8` in config/pl_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc pl --confirm pl-10-67-8 --by 'Christopher Joyce'`

### 18. `pl-10-45-50` poprawka 3

- **Why first (41 points):** amendment-level (lower); watched bill 10/1757; contested: 255-185; split KO, niez. (4 against their group); meaning line ready; this year.
- **When / result:** 2025-11-21; Sejm; Za 255, Przeciw 185
- **On:** Pkt. 14 Sprawozdanie Komisji o rządowym projekcie ustawy o zmianie ustawy o świadczeniu usług drogą elektroniczną oraz niektórych innych ustaw (druki nr 1757, 1922 i 1922-A)
- **Area:** free speech and civil liberties
- Meaning: **Za** = to adopt amendment 3 to 10/1757 (takedown orders for illegal content, the free-speech fight of 2025-26); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Proposed:** procedural: evidence only, places nobody (Not scored (amendment reading, 2026-10-12): Narrows the listed fiscal-penal-code offences in the blocking-order article; tax and customs matters, no CitizenGO s)
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)
- **Sign:** `python3 tools/country_5ca.py --cc pl --confirm pl-10-45-50 --by 'Christopher Joyce'`

### 19. `pl-10-52-78` głosowanie nad przyjęciem wniosku z druków.

- **Why first (40 points):** tier 1; contested: 255-173; split Konfederacja, niez. (2 against their group); meaning line ready; this year.
- **When / result:** 2026-02-27; Sejm; Za 255, Przeciw 173, Abstain 1
- **On:** Pkt. 23 Wybór składu osobowego Komisji Nadzwyczajnej do rozpatrzenia projektów ustaw dotyczących statusu osoby najbliższej w związku i umowy o wspólnym pożyciu (druki nr 2282 i 2282-A)
- **Area:** marriage and family
- Meaning: **Za** = to approve the membership of the special committee that will examine bills on the status of a closest person in a relationship and on cohabitation agreements; **Przeciw** = to reject the proposed membership of that special committee on closest-person status and cohabitation agreements. _(read by the free session judge)_
- **Proposed:** nothing: The kind of vote could not be read from its wording ('głosowanie nad przyjęciem wniosku z druków.'): read the question put, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (The kind of vote could not be read from its wording ('głosowanie nad przyjęciem wniosku z druków.'): read the question put, then write yea/n))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `pl-10-52-78` in config/pl_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc pl --confirm pl-10-52-78 --by 'Christopher Joyce'`

### 20. `pl-10-45-55` poprawka 13

- **Why first (40 points):** amendment-level (lower); watched bill 10/1757; contested: 241-180; split PiS, niez. (2 against their group); meaning line ready; this year.
- **When / result:** 2025-11-21; Sejm; Za 241, Przeciw 180, Abstain 17
- **On:** Pkt. 14 Sprawozdanie Komisji o rządowym projekcie ustawy o zmianie ustawy o świadczeniu usług drogą elektroniczną oraz niektórych innych ustaw (druki nr 1757, 1922 i 1922-A)
- **Area:** free speech and civil liberties
- Meaning: **Za** = to adopt amendment 13 to 10/1757 (takedown orders for illegal content, the free-speech fight of 2025-26); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Proposed:** procedural: evidence only, places nobody (Not scored (amendment reading, 2026-10-12): Technical cross-reference correction consequential on other amendments.)
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)
- **Sign:** `python3 tools/country_5ca.py --cc pl --confirm pl-10-45-55 --by 'Christopher Joyce'`

## By area (rank in the whole list)

- **abortion** (9 waiting): #12 `pl-10-67-6` 2026-10-20, 45 pts; #13 `pl-10-67-7` 2026-10-20, 45 pts; #16 `pl-10-67-9` 2026-10-20, 42 pts
- **parental rights and education** (2 waiting): #53 `pl-10-10-14` 2024-04-26, 19 pts; #81 `pl-10-65-89` 2026-09-18, 5 pts
- **free speech and civil liberties** (58 waiting): #8 `pl-10-63-31` 2026-07-31, 55 pts; #9 `pl-10-63-32` 2026-07-31, 51 pts; #10 `pl-10-45-61` 2025-11-21, 46 pts
- **religious freedom** (2 waiting): #53 `pl-10-10-14` 2024-04-26, 19 pts; #81 `pl-10-65-89` 2026-09-18, 5 pts
- **marriage and family** (12 waiting): #1 `pl-10-58-59` 2026-05-29, 62 pts; #2 `pl-10-58-77` 2026-05-29, 58 pts; #3 `pl-10-58-81` 2026-05-29, 58 pts
- **surrogacy and embryology** (2 waiting): #49 `pl-10-1-36` 2023-11-29, 23 pts; #50 `pl-10-1-39` 2023-11-29, 23 pts

## How the points work

Kind of vote: whole text +30, motion to reject or inverted +25, amendment or article -10, procedure -30; the last such vote on its bill +10. Watched bill +15 (else tier 1 +5). Values already proposed +15. Margin within 5% +20, 10% +14, 20% +8; near-unanimous (smaller side under 5%) -15. Split groups +3 each (at most +15) and +1 per two members against their group (at most +10). Meaning line ready +10 (quoting the source +3). A campaign outcome +25, on a campaign's ground +10, feeding a brief +10. Within 90 days +15, a year +10, two years +5. Left for a person by Chris +40. No longer on our ground in the store -100. Collated-only readings (an area excluded from the 5CA) are not listed: they place nobody. Ties: newer first.

