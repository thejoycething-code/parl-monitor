# Poland 5CA: sign these first

Written by `tools/country_5ca.py --shortlist` (src/shortlist5ca.py) on 2026-12-20, by rules, no AI call. **This list confirms nothing.** It ranks the 169 readings waiting in `config/pl_stance.yaml` (1 proposed, 23 procedural, 145 need reading) so a signer starts with the votes that matter most: the decisive votes on watched bills, close margins, split groups, votes with a meaning line, votes feeding a campaign or a brief, recent first; procedural, near-unanimous and amendment-level votes sink. Read each item (the full reading is in `docs/5ca-pl-readings.md`), then run its command. The full rules are at the end.

The commands sign as **Christopher Joyce**. `--confirm` refuses anyone not named in `config/stance_signers.yaml` (Chris signs for every country) and any reading that still needs reading.

**All the proposed ones below in one go**, once each is read and agreed (leave out any you do not accept):

    python3 tools/country_5ca.py --cc pl --confirm pl-10-72-95 --by 'Christopher Joyce'

## Top 20

### 1. `pl-10-72-95` głosowanie nad całością projektu.

- **Why first (90 points):** a vote on the whole text; the last such vote on its bill; watched bill 10/2697; values proposed: one tick to sign; near-unanimous (419-0, lower); meaning line ready; feeds brief pl-rzadowy-projekt-ustawy-o-ochronie-maloletnich-pr-10-2697 (NOT READY until signed); recent.
- **When / result:** 2026-12-18; Sejm; Za 419, Przeciw 0, Abstain 8
- **On:** Pkt. 8 Sprawozdanie Komisji o rządowym projekcie ustawy o ochronie małoletnich przed dostępem do treści pornograficznych w internecie (druki nr 2697, 3440 i )
- **Area:** parental rights and education, free speech and civil liberties
- **Lobbies:** Za: KO 148, PiS 129, RozwojPlus 40, PSL-TD 31, Lewica 21, Centrum 14, Polska2050 13, niez. 7, Konfederacja 7, Razem 4, Konfederacja_KP 3, Demokracja 2. Abstain: Konfederacja 8
- Meaning: **Za** = to pass 10/2697 (age verification by digital service providers) as a whole; **Przeciw** = against passing it. _(by rule, from the vote's wording and the bill)_
- **Proposed:** Za +2, Przeciw -2
  - Voted Za on 10/2697 (Government bill on protecting minors from online pornography: age verification by digital ): for passing it, with CitizenGO's position.
- **Auto-check:** left for a person: not placeable (unanimous (Za 419, Przeciw 0): it tells nobody apart)
- **Sign:** `python3 tools/country_5ca.py --cc pl --confirm pl-10-72-95 --by 'Christopher Joyce'`

### 2. `pl-9-40-16` wniosek o odrzucenie projektu w pierwszym czytaniu.

- **Why first (72 points):** a motion to reject the text; the last such vote on its bill; tier 1; close-ish: 203-235; split KP, Konfederacja (4 against their group); meaning line ready.
- **When / result:** 2021-10-29; Sejm; Za 203, Przeciw 235, Abstain 1
- **On:** Pkt. 11 Pierwsze czytanie obywatelskiego projektu ustawy o zmianie ustawy z dnia 24 lipca 2015 r. - Prawo o zgromadzeniach oraz niektórych innych ustaw (druk nr 1607)
- **Area:** sex-based rights
- **Lobbies:** Za: KO 119, Lewica 44, KP 20, Polska2050 8, Porozumienie 5, PS 4, Konfederacja 3. Przeciw: PiS 222, Konfederacja 7, Kukiz15 3, niez. 2, KP 1. Abstain: KP 1
- Meaning: **Za** = voting yes supported a motion to reject outright, at first reading, the citizens' bill amending the Law on Assemblies, so it would not proceed; **Przeciw** = voting no opposed rejecting the citizens' bill amending the Law on Assemblies at first reading, so the bill would go on to further stages. _(read by the free session judge)_
- **Proposed:** nothing: A motion to reject the text (the sides are swapped), but no bill direction is on file for 9/1607: CitizenGO's position on 'Pkt. 11 Pierwsze czytanie obywatelskiego projektu ustawy o zmianie ustawy z dnia 24 lipca 2015 r. - Prawo o zgromadzeniach oraz niektóryc
- **Auto-check:** left for a person: needs reading (no values proposed (A motion to reject the text (the sides are swapped), but no bill direction is on file for 9/1607: CitizenGO's position on 'Pkt. 11 Pierwsze ))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `pl-9-40-16` in config/pl_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc pl --confirm pl-9-40-16 --by 'Christopher Joyce'`

### 3. `pl-9-69-1` wniosek o odrzucenie projektu w pierwszym czytaniu.

- **Why first (71 points):** a motion to reject the text; the last such vote on its bill; tier 1; close-ish: 192-233; split Konfederacja, niez. (3 against their group); meaning line ready.
- **When / result:** 2022-12-15; Sejm; Za 192, Przeciw 233, Abstain 23
- **On:** Pkt. 1 Pierwsze czytanie obywatelskiego projektu ustawy o zmianie ustawy - Kodeks karny (druk nr 2756) - kontynuacja
- **Area:** religious freedom
- **Lobbies:** Za: KO 124, Lewica 42, Polska2050 7, KP 7, Porozumienie 5, PPS 3, niez. 2, Konfederacja 2. Przeciw: PiS 227, PS 3, niez. 2, Konfederacja 1. Abstain: KP 15, Konfederacja 6, Kukiz15 2
- Meaning: **Za** = a yes vote backed the motion to reject the citizens' bill amending the Criminal Code at first reading, stopping it there; **Przeciw** = a no vote opposed that rejection, so the citizens' Criminal Code bill would carry on to further readings. _(read by the free session judge)_
- **Proposed:** nothing: A motion to reject the text (the sides are swapped), but no bill direction is on file for 9/2756: CitizenGO's position on 'Pkt. 1 Pierwsze czytanie obywatelskiego projektu ustawy o zmianie ustawy - Kodeks karny (druk nr 2756) - kontynuacja' needs a human readi
- **Auto-check:** left for a person: needs reading (no values proposed (A motion to reject the text (the sides are swapped), but no bill direction is on file for 9/2756: CitizenGO's position on 'Pkt. 1 Pierwsze c))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `pl-9-69-1` in config/pl_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc pl --confirm pl-9-69-1 --by 'Christopher Joyce'`

### 4. `pl-9-38-172` wniosek o odrzucenie projektu w pierwszym czytaniu.

- **Why first (70 points):** a motion to reject the text; the last such vote on its bill; tier 1; split KO, Kukiz15, Lewica, PiS and 1 more (10 against their group); meaning line ready.
- **When / result:** 2021-10-01; Sejm; Za 51, Przeciw 384, Abstain 10
- **On:** Pkt. 34 Pierwsze czytanie rządowego projektu ustawy o zmianie ustawy - Prawo o ruchu drogowym oraz niektórych innych ustaw (druk nr 1504)
- **Area:** marriage and family
- **Lobbies:** Za: KP 24, Konfederacja 10, Lewica 5, Porozumienie 5, PS 3, PiS 2, Kukiz15 1, KO 1. Przeciw: PiS 222, KO 118, Lewica 36, niez. 4, Kukiz15 3, Porozumienie 1. Abstain: Polska2050 7, Lewica 3
- Meaning: **Za** = voting Yes backed a motion to reject the road traffic bill at its first reading, stopping it at this stage; **Przeciw** = voting No opposed rejecting the road traffic bill at its first reading, so the bill carried on to its next stage. _(read by the free session judge)_
- **Proposed:** nothing: A motion to reject the text (the sides are swapped), but no bill direction is on file for 9/1504: CitizenGO's position on 'Pkt. 34 Pierwsze czytanie rządowego projektu ustawy o zmianie ustawy - Prawo o ruchu drogowym oraz niektórych innych ustaw (druk nr 1504)
- **Auto-check:** left for a person: needs reading (no values proposed (A motion to reject the text (the sides are swapped), but no bill direction is on file for 9/1504: CitizenGO's position on 'Pkt. 34 Pierwsze ))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `pl-9-38-172` in config/pl_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc pl --confirm pl-9-38-172 --by 'Christopher Joyce'`

### 5. `pl-9-73-6` wniosek o odrzucenie projektu w pierwszym czytaniu.

- **Why first (69 points):** a motion to reject the text; the last such vote on its bill; tier 1; split PS, PiS, Wolnościowcy (90 against their group); meaning line ready.
- **When / result:** 2023-03-07; Sejm; Za 300, Przeciw 99, Abstain 27
- **On:** Pkt. 9 Pierwsze czytanie obywatelskiego projektu ustawy o zmianie ustawy z dnia 7 stycznia 1993 r. o planowaniu rodziny, ochronie płodu ludzkiego i warunkach dopuszczalności przerywania ciąży oraz inn
- **Area:** abortion
- **Lobbies:** Za: KO 120, PiS 100, Lewica 40, KP 20, Polska2050 6, niez. 4, Porozumienie 3, LD 3, Wolnościowcy 2, PS 2. Przeciw: PiS 88, Konfederacja 8, PS 1, Kukiz15 1, Wolnościowcy 1. Abstain: PiS 21, niez. 3, Kukiz15 2, Konfederacja 1
- Meaning: **Za** = to reject, outright at first reading, the citizens' bill amending Poland's 1993 family planning and abortion conditions law; **Przeciw** = to refuse to reject the citizens' bill at first reading, so it proceeds to further consideration. _(read by the free session judge)_
- **Proposed:** nothing: A motion to reject the text (the sides are swapped), but no bill direction is on file for 9/3008: CitizenGO's position on 'Pkt. 9 Pierwsze czytanie obywatelskiego projektu ustawy o zmianie ustawy z dnia 7 stycznia 1993 r. o planowaniu rodziny, ochronie płodu l
- **Auto-check:** left for a person: needs reading (no values proposed (A motion to reject the text (the sides are swapped), but no bill direction is on file for 9/3008: CitizenGO's position on 'Pkt. 9 Pierwsze c))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `pl-9-73-6` in config/pl_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc pl --confirm pl-9-73-6 --by 'Christopher Joyce'`

### 6. `pl-9-43-20` wniosek o odrzucenie projektu w pierwszym czytaniu.

- **Why first (69 points):** a motion to reject the text; the last such vote on its bill; tier 1; split Konfederacja, PiS, niez. (45 against their group); meaning line ready.
- **When / result:** 2021-12-02; Sejm; Za 361, Przeciw 48, Abstain 12
- **On:** Pkt. 16 Pierwsze czytanie obywatelskiego projektu ustawy o zmianie ustawy Kodeks karny oraz o zmianie niektórych innych ustaw (druk nr 1693)
- **Area:** abortion
- **Lobbies:** Za: PiS 155, KO 118, Lewica 46, KP 20, Polska2050 8, Porozumienie 4, Konfederacja 3, PS 3, niez. 2, Kukiz15 2. Przeciw: PiS 41, Konfederacja 6, niez. 1. Abstain: PiS 12
- Meaning: **Za** = voting yes backed a motion to reject the citizens' bill amending the Criminal Code at first reading, stopping it from going further; **Przeciw** = voting no opposed rejecting the citizens' bill amending the Criminal Code at first reading, so it goes on. _(read by the free session judge)_
- **Proposed:** nothing: A motion to reject the text (the sides are swapped), but no bill direction is on file for 9/1693: CitizenGO's position on 'Pkt. 16 Pierwsze czytanie obywatelskiego projektu ustawy o zmianie ustawy Kodeks karny oraz o zmianie niektórych innych ustaw (druk nr 16
- **Auto-check:** left for a person: needs reading (no values proposed (A motion to reject the text (the sides are swapped), but no bill direction is on file for 9/1693: CitizenGO's position on 'Pkt. 16 Pierwsze ))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `pl-9-43-20` in config/pl_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc pl --confirm pl-9-43-20 --by 'Christopher Joyce'`

### 7. `pl-9-57-39` wniosek o odrzucenie projektu w pierwszym czytaniu.

- **Why first (64 points):** a motion to reject the text; the last such vote on its bill; tier 1; split KO, Kukiz15, PiS, Polska2050 (5 against their group); meaning line ready.
- **When / result:** 2022-06-23; Sejm; Za 265, Przeciw 175, Abstain 4
- **On:** Pkt. 11 Pierwsze czytanie obywatelskiego projektu ustawy o bezpiecznym przerywaniu ciąży i innych prawach reprodukcyjnych (druk nr 2298)
- **Area:** abortion
- **Lobbies:** Za: PiS 225, KP 19, Konfederacja 10, Porozumienie 4, Polska2050 2, Kukiz15 2, KO 1, PS 1, niez. 1. Przeciw: KO 120, Lewica 44, Polska2050 6, PPS 3, Kukiz15 1, PiS 1. Abstain: niez. 2, KP 1, Porozumienie 1
- Meaning: **Za** = a Yes (Za) vote backed a motion to reject the citizens' bill on safe termination of pregnancy and other reproductive rights outright at first reading; **Przeciw** = a No (Przeciw) vote opposed that motion, so the citizens' bill on safe termination of pregnancy would go on to the next stage. _(read by the free session judge)_
- **Proposed:** nothing: A motion to reject the text (the sides are swapped), but no bill direction is on file for 9/2298: CitizenGO's position on 'Pkt. 11 Pierwsze czytanie obywatelskiego projektu ustawy o bezpiecznym przerywaniu ciąży i innych prawach reprodukcyjnych (druk nr 2298)'
- **Auto-check:** left for a person: needs reading (no values proposed (A motion to reject the text (the sides are swapped), but no bill direction is on file for 9/2298: CitizenGO's position on 'Pkt. 11 Pierwsze ))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `pl-9-57-39` in config/pl_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc pl --confirm pl-9-57-39 --by 'Christopher Joyce'`

### 8. `pl-10-72-75` poprawka 1

- **Why first (62 points):** amendment-level (lower); watched bill 10/2697; close-ish: 190-230; split RozwojPlus, niez. (4 against their group); meaning line ready; feeds brief pl-rzadowy-projekt-ustawy-o-ochronie-maloletnich-pr-10-2697 (NOT READY until signed); recent.
- **When / result:** 2026-12-18; Sejm; Za 190, Przeciw 230, Abstain 5
- **On:** Pkt. 8 Sprawozdanie Komisji o rządowym projekcie ustawy o ochronie małoletnich przed dostępem do treści pornograficznych w internecie (druki nr 2697, 3440 i )
- **Area:** parental rights and education, free speech and civil liberties
- **Lobbies:** Za: PiS 128, RozwojPlus 39, Konfederacja 15, niez. 3, Konfederacja_KP 3, Demokracja 2. Przeciw: KO 147, PSL-TD 32, Lewica 21, Centrum 14, Polska2050 12, niez. 3, RozwojPlus 1. Abstain: Razem 4, niez. 1
- Meaning: **Za** = to adopt amendment 1 to 10/2697 (age verification by digital service providers); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: An amendment, an article or one point ('poprawka 1'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (An amendment, an article or one point ('poprawka 1'): which side is ours depends on its text, which the store does not hold. Read it, then w))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `pl-10-72-75` in config/pl_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc pl --confirm pl-10-72-75 --by 'Christopher Joyce'`

### 9. `pl-10-72-83` poprawka 8

- **Why first (58 points):** amendment-level (lower); watched bill 10/2697; close-ish: 190-230; split niez. (3 against their group); meaning line ready; feeds brief pl-rzadowy-projekt-ustawy-o-ochronie-maloletnich-pr-10-2697 (NOT READY until signed); recent.
- **When / result:** 2026-12-18; Sejm; Za 190, Przeciw 230
- **On:** Pkt. 8 Sprawozdanie Komisji o rządowym projekcie ustawy o ochronie małoletnich przed dostępem do treści pornograficznych w internecie (druki nr 2697, 3440 i )
- **Area:** parental rights and education, free speech and civil liberties
- **Lobbies:** Za: PiS 127, RozwojPlus 36, Konfederacja 15, Razem 4, niez. 3, Konfederacja_KP 3, Demokracja 2. Przeciw: KO 146, PSL-TD 32, Lewica 21, Centrum 14, Polska2050 13, niez. 4
- Meaning: **Za** = to adopt amendment 8 to 10/2697 (age verification by digital service providers); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: An amendment, an article or one point ('poprawka 8'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (An amendment, an article or one point ('poprawka 8'): which side is ours depends on its text, which the store does not hold. Read it, then w))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `pl-10-72-83` in config/pl_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc pl --confirm pl-10-72-83 --by 'Christopher Joyce'`

### 10. `pl-10-72-86` poprawki nr 11-13 i 16

- **Why first (58 points):** amendment-level (lower); watched bill 10/2697; close-ish: 193-233; split niez. (2 against their group); meaning line ready; feeds brief pl-rzadowy-projekt-ustawy-o-ochronie-maloletnich-pr-10-2697 (NOT READY until signed); recent.
- **When / result:** 2026-12-18; Sejm; Za 193, Przeciw 233
- **On:** Pkt. 8 Sprawozdanie Komisji o rządowym projekcie ustawy o ochronie małoletnich przed dostępem do treści pornograficznych w internecie (druki nr 2697, 3440 i )
- **Area:** parental rights and education, free speech and civil liberties
- **Lobbies:** Za: PiS 128, RozwojPlus 40, Konfederacja 15, Razem 3, Konfederacja_KP 3, niez. 2, Demokracja 2. Przeciw: KO 148, PSL-TD 32, Lewica 21, Centrum 14, Polska2050 13, niez. 5
- Meaning: **Za** = to adopt amendment 11 to 10/2697 (age verification by digital service providers); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: An amendment, an article or one point ('poprawki nr 11-13 i 16'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (An amendment, an article or one point ('poprawki nr 11-13 i 16'): which side is ours depends on its text, which the store does not hold. Rea))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `pl-10-72-86` in config/pl_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc pl --confirm pl-10-72-86 --by 'Christopher Joyce'`

### 11. `pl-10-72-78` wniosek mniejszości 1

- **Why first (55 points):** amendment-level (lower); watched bill 10/2697; contested: 187-235; split KO, niez. (3 against their group); meaning line ready; feeds brief pl-rzadowy-projekt-ustawy-o-ochronie-maloletnich-pr-10-2697 (NOT READY until signed); recent.
- **When / result:** 2026-12-18; Sejm; Za 187, Przeciw 235, Abstain 1
- **On:** Pkt. 8 Sprawozdanie Komisji o rządowym projekcie ustawy o ochronie małoletnich przed dostępem do treści pornograficznych w internecie (druki nr 2697, 3440 i )
- **Area:** parental rights and education, free speech and civil liberties
- **Lobbies:** Za: PiS 127, RozwojPlus 38, Konfederacja 14, Konfederacja_KP 3, niez. 2, Demokracja 2, KO 1. Przeciw: KO 147, PSL-TD 32, Lewica 21, Centrum 14, Polska2050 13, Razem 4, niez. 4. Abstain: niez. 1
- Meaning: **Za** = to adopt the committee minority's motion to 10/2697 (age verification by digital service providers); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: An amendment, an article or one point ('wniosek mniejszości 1'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (An amendment, an article or one point ('wniosek mniejszości 1'): which side is ours depends on its text, which the store does not hold. Read))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `pl-10-72-78` in config/pl_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc pl --confirm pl-10-72-78 --by 'Christopher Joyce'`

### 12. `pl-10-72-76` poprawka 2

- **Why first (52 points):** amendment-level (lower); watched bill 10/2697; contested: 172-236; split niez. (2 against their group); meaning line ready; feeds brief pl-rzadowy-projekt-ustawy-o-ochronie-maloletnich-pr-10-2697 (NOT READY until signed); recent.
- **When / result:** 2026-12-18; Sejm; Za 172, Przeciw 236, Abstain 19
- **On:** Pkt. 8 Sprawozdanie Komisji o rządowym projekcie ustawy o ochronie małoletnich przed dostępem do treści pornograficznych w internecie (druki nr 2697, 3440 i )
- **Area:** parental rights and education, free speech and civil liberties
- **Lobbies:** Za: PiS 129, RozwojPlus 39, niez. 2, Demokracja 2. Przeciw: KO 148, PSL-TD 32, Lewica 21, Centrum 14, Polska2050 13, Razem 4, niez. 4. Abstain: Konfederacja 15, Konfederacja_KP 3, niez. 1
- Meaning: **Za** = to adopt amendment 2 to 10/2697 (age verification by digital service providers); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: An amendment, an article or one point ('poprawka 2'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (An amendment, an article or one point ('poprawka 2'): which side is ours depends on its text, which the store does not hold. Read it, then w))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `pl-10-72-76` in config/pl_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc pl --confirm pl-10-72-76 --by 'Christopher Joyce'`

### 13. `pl-10-72-80` poprawka 5

- **Why first (52 points):** amendment-level (lower); watched bill 10/2697; contested: 189-232; split niez. (2 against their group); meaning line ready; feeds brief pl-rzadowy-projekt-ustawy-o-ochronie-maloletnich-pr-10-2697 (NOT READY until signed); recent.
- **When / result:** 2026-12-18; Sejm; Za 189, Przeciw 232, Abstain 5
- **On:** Pkt. 8 Sprawozdanie Komisji o rządowym projekcie ustawy o ochronie małoletnich przed dostępem do treści pornograficznych w internecie (druki nr 2697, 3440 i )
- **Area:** parental rights and education, free speech and civil liberties
- **Lobbies:** Za: PiS 127, RozwojPlus 40, Konfederacja 15, Konfederacja_KP 3, niez. 2, Demokracja 2. Przeciw: KO 148, PSL-TD 32, Lewica 21, Centrum 14, Polska2050 13, niez. 4. Abstain: Razem 4, niez. 1
- Meaning: **Za** = to adopt amendment 5 to 10/2697 (age verification by digital service providers); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: An amendment, an article or one point ('poprawka 5'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (An amendment, an article or one point ('poprawka 5'): which side is ours depends on its text, which the store does not hold. Read it, then w))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `pl-10-72-80` in config/pl_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc pl --confirm pl-10-72-80 --by 'Christopher Joyce'`

### 14. `pl-10-72-89` poprawka 17

- **Why first (52 points):** amendment-level (lower); watched bill 10/2697; contested: 189-232; split niez. (2 against their group); meaning line ready; feeds brief pl-rzadowy-projekt-ustawy-o-ochronie-maloletnich-pr-10-2697 (NOT READY until signed); recent.
- **When / result:** 2026-12-18; Sejm; Za 189, Przeciw 232, Abstain 5
- **On:** Pkt. 8 Sprawozdanie Komisji o rządowym projekcie ustawy o ochronie małoletnich przed dostępem do treści pornograficznych w internecie (druki nr 2697, 3440 i )
- **Area:** parental rights and education, free speech and civil liberties
- **Lobbies:** Za: PiS 129, RozwojPlus 39, Konfederacja 14, Konfederacja_KP 3, niez. 2, Demokracja 2. Przeciw: KO 148, PSL-TD 32, Lewica 21, Centrum 14, Polska2050 13, niez. 4. Abstain: Razem 4, niez. 1
- Meaning: **Za** = to adopt amendment 17 to 10/2697 (age verification by digital service providers); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: An amendment, an article or one point ('poprawka 17'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (An amendment, an article or one point ('poprawka 17'): which side is ours depends on its text, which the store does not hold. Read it, then ))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `pl-10-72-89` in config/pl_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc pl --confirm pl-10-72-89 --by 'Christopher Joyce'`

### 15. `pl-10-72-92` poprawka 21

- **Why first (52 points):** amendment-level (lower); watched bill 10/2697; contested: 234-169; split KO (2 against their group); meaning line ready; feeds brief pl-rzadowy-projekt-ustawy-o-ochronie-maloletnich-pr-10-2697 (NOT READY until signed); recent.
- **When / result:** 2026-12-18; Sejm; Za 234, Przeciw 169, Abstain 19
- **On:** Pkt. 8 Sprawozdanie Komisji o rządowym projekcie ustawy o ochronie małoletnich przed dostępem do treści pornograficznych w internecie (druki nr 2697, 3440 i )
- **Area:** parental rights and education, free speech and civil liberties
- **Lobbies:** Za: KO 144, PSL-TD 32, Lewica 21, Centrum 14, Polska2050 13, niez. 6, Razem 4. Przeciw: PiS 128, RozwojPlus 37, KO 2, Demokracja 2. Abstain: Konfederacja 14, Konfederacja_KP 3, RozwojPlus 1, niez. 1
- Meaning: **Za** = to adopt amendment 21 to 10/2697 (age verification by digital service providers); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: An amendment, an article or one point ('poprawka 21'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (An amendment, an article or one point ('poprawka 21'): which side is ours depends on its text, which the store does not hold. Read it, then ))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `pl-10-72-92` in config/pl_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc pl --confirm pl-10-72-92 --by 'Christopher Joyce'`

### 16. `pl-10-72-93` poprawka 22

- **Why first (52 points):** amendment-level (lower); watched bill 10/2697; contested: 168-231; split PiS (2 against their group); meaning line ready; feeds brief pl-rzadowy-projekt-ustawy-o-ochronie-maloletnich-pr-10-2697 (NOT READY until signed); recent.
- **When / result:** 2026-12-18; Sejm; Za 168, Przeciw 231, Abstain 25
- **On:** Pkt. 8 Sprawozdanie Komisji o rządowym projekcie ustawy o ochronie małoletnich przed dostępem do treści pornograficznych w internecie (druki nr 2697, 3440 i )
- **Area:** parental rights and education, free speech and civil liberties
- **Lobbies:** Za: PiS 127, RozwojPlus 39, Demokracja 2. Przeciw: KO 145, PSL-TD 31, Lewica 21, Centrum 14, Polska2050 13, niez. 5, PiS 2. Abstain: Konfederacja 15, Razem 4, Konfederacja_KP 3, niez. 2, RozwojPlus 1
- Meaning: **Za** = to adopt amendment 22 to 10/2697 (age verification by digital service providers); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: An amendment, an article or one point ('poprawka 22'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (An amendment, an article or one point ('poprawka 22'): which side is ours depends on its text, which the store does not hold. Read it, then ))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `pl-10-72-93` in config/pl_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc pl --confirm pl-10-72-93 --by 'Christopher Joyce'`

### 17. `pl-9-40-84` głosowanie nad całością projektu.

- **Why first (52 points):** a vote on the whole text; the last such vote on its bill; tier 1; near-unanimous (390-18, lower); split Lewica, PS, PiS (6 against their group); meaning line ready.
- **When / result:** 2021-10-29; Sejm; Za 390, Przeciw 18, Abstain 27
- **On:** Pkt. 4 Sprawozdanie Komisji o rządowym projekcie ustawy o zmianie ustawy - Prawo o ruchu drogowym oraz niektórych innych ustaw (druki nr 1504, 1680 i 1680-A)
- **Area:** marriage and family
- **Lobbies:** Za: PiS 219, KO 111, Lewica 35, KP 16, niez. 3, Kukiz15 3, Porozumienie 2, PS 1. Przeciw: Konfederacja 10, PiS 3, Lewica 2, PS 2, Polska2050 1. Abstain: KO 7, Polska2050 7, Lewica 6, Porozumienie 3, KP 3, PS 1
- Meaning: **Za** = voting Yes passed the government's bill amending the Road Traffic Law and other laws as a whole; **Przeciw** = voting No opposed passing that bill as a whole. _(read by the free session judge)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for 9/1504: CitizenGO's position on 'Pkt. 4 Sprawozdanie Komisji o rządowym projekcie ustawy o zmianie ustawy - Prawo o ruchu drogowym oraz niektórych innych ustaw (druki nr 150' n
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for 9/1504: CitizenGO's position on 'Pkt. 4 Sprawozdanie Kom))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `pl-9-40-84` in config/pl_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc pl --confirm pl-9-40-84 --by 'Christopher Joyce'`

### 18. `pl-10-72-77` poprawka 3

- **Why first (51 points):** amendment-level (lower); watched bill 10/2697; contested: 188-235; split niez. (1 against their group); meaning line ready; feeds brief pl-rzadowy-projekt-ustawy-o-ochronie-maloletnich-pr-10-2697 (NOT READY until signed); recent.
- **When / result:** 2026-12-18; Sejm; Za 188, Przeciw 235
- **On:** Pkt. 8 Sprawozdanie Komisji o rządowym projekcie ustawy o ochronie małoletnich przed dostępem do treści pornograficznych w internecie (druki nr 2697, 3440 i )
- **Area:** parental rights and education, free speech and civil liberties
- **Lobbies:** Za: PiS 128, RozwojPlus 40, Konfederacja 15, Demokracja 2, Konfederacja_KP 2, niez. 1. Przeciw: KO 146, PSL-TD 32, Lewica 21, Centrum 14, Polska2050 13, niez. 6, Razem 3
- Meaning: **Za** = to adopt amendment 3 to 10/2697 (age verification by digital service providers); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: An amendment, an article or one point ('poprawka 3'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (An amendment, an article or one point ('poprawka 3'): which side is ours depends on its text, which the store does not hold. Read it, then w))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `pl-10-72-77` in config/pl_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc pl --confirm pl-10-72-77 --by 'Christopher Joyce'`

### 19. `pl-10-72-79` poprawki nr 4 i 20

- **Why first (51 points):** amendment-level (lower); watched bill 10/2697; contested: 190-236; split niez. (1 against their group); meaning line ready; feeds brief pl-rzadowy-projekt-ustawy-o-ochronie-maloletnich-pr-10-2697 (NOT READY until signed); recent.
- **When / result:** 2026-12-18; Sejm; Za 190, Przeciw 236
- **On:** Pkt. 8 Sprawozdanie Komisji o rządowym projekcie ustawy o ochronie małoletnich przed dostępem do treści pornograficznych w internecie (druki nr 2697, 3440 i )
- **Area:** parental rights and education, free speech and civil liberties
- **Lobbies:** Za: PiS 129, RozwojPlus 40, Konfederacja 15, Konfederacja_KP 3, Demokracja 2, niez. 1. Przeciw: KO 146, PSL-TD 32, Lewica 21, Centrum 14, Polska2050 13, niez. 6, Razem 4
- Meaning: **Za** = to adopt amendments 4 and 20 to 10/2697 (age verification by digital service providers); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: An amendment, an article or one point ('poprawki nr 4 i 20'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (An amendment, an article or one point ('poprawki nr 4 i 20'): which side is ours depends on its text, which the store does not hold. Read it))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `pl-10-72-79` in config/pl_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc pl --confirm pl-10-72-79 --by 'Christopher Joyce'`

### 20. `pl-10-72-81` poprawka 6

- **Why first (51 points):** amendment-level (lower); watched bill 10/2697; contested: 184-232; split niez. (1 against their group); meaning line ready; feeds brief pl-rzadowy-projekt-ustawy-o-ochronie-maloletnich-pr-10-2697 (NOT READY until signed); recent.
- **When / result:** 2026-12-18; Sejm; Za 184, Przeciw 232, Abstain 5
- **On:** Pkt. 8 Sprawozdanie Komisji o rządowym projekcie ustawy o ochronie małoletnich przed dostępem do treści pornograficznych w internecie (druki nr 2697, 3440 i )
- **Area:** parental rights and education, free speech and civil liberties
- **Lobbies:** Za: PiS 123, RozwojPlus 40, Konfederacja 15, Konfederacja_KP 3, Demokracja 2, niez. 1. Przeciw: KO 148, PSL-TD 32, Lewica 21, Centrum 14, Polska2050 13, niez. 4. Abstain: Razem 3, niez. 2
- Meaning: **Za** = to adopt amendment 6 to 10/2697 (age verification by digital service providers); **Przeciw** = against adopting it, leaving the text as it stood. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: An amendment, an article or one point ('poprawka 6'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (An amendment, an article or one point ('poprawka 6'): which side is ours depends on its text, which the store does not hold. Read it, then w))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `pl-10-72-81` in config/pl_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc pl --confirm pl-10-72-81 --by 'Christopher Joyce'`

## By area (rank in the whole list)

- **abortion** (29 waiting): #5 `pl-9-73-6` 2023-03-07, 69 pts; #6 `pl-9-43-20` 2021-12-02, 69 pts; #7 `pl-9-57-39` 2022-06-23, 64 pts
- **gender medicine and children** (11 waiting): #27 `pl-7-55-23` 2013-12-06, 48 pts; #43 `pl-7-99-52` 2015-09-10, 38 pts; #61 `pl-7-97-17` 2015-07-23, 32 pts
- **conversion practices** (4 waiting): #65 `pl-7-69-52` 2014-06-10, 31 pts; #71 `pl-7-15-20` 2012-05-25, 30 pts; #82 `pl-7-15-19` 2012-05-25, 28 pts
- **sex-based rights** (21 waiting): #2 `pl-9-40-16` 2021-10-29, 72 pts; #27 `pl-7-55-23` 2013-12-06, 48 pts; #37 `pl-7-86-40` 2015-02-06, 42 pts
- **parental rights and education** (35 waiting): #1 `pl-10-72-95` 2026-12-18, 90 pts; #8 `pl-10-72-75` 2026-12-18, 62 pts; #9 `pl-10-72-83` 2026-12-18, 58 pts
- **free speech and civil liberties** (24 waiting): #1 `pl-10-72-95` 2026-12-18, 90 pts; #8 `pl-10-72-75` 2026-12-18, 62 pts; #9 `pl-10-72-83` 2026-12-18, 58 pts
- **religious freedom** (16 waiting): #3 `pl-9-69-1` 2022-12-15, 71 pts; #48 `pl-10-71-22` 2026-12-04, 36 pts; #71 `pl-7-15-20` 2012-05-25, 30 pts
- **marriage and family** (42 waiting): #4 `pl-9-38-172` 2021-10-01, 70 pts; #17 `pl-9-40-84` 2021-10-29, 52 pts; #28 `pl-7-32-49` 2013-01-25, 48 pts
- **surrogacy and embryology** (29 waiting): #24 `pl-6-77-95` 2010-10-29, 51 pts; #25 `pl-6-77-99` 2010-10-29, 51 pts; #32 `pl-6-77-98` 2010-10-29, 45 pts
- **migration** (6 waiting): #52 `pl-10-40-40` 2025-09-12, 34 pts; #79 `pl-7-32-46` 2013-01-25, 28 pts; #97 `pl-9-52-111` 2022-04-08, 22 pts
- **prostitution and trafficking** (1 waiting): #73 `pl-9-70-38` 2023-01-13, 29 pts
- **organ donation** (13 waiting): #35 `pl-7-95-17` 2015-06-25, 42 pts; #36 `pl-7-95-7` 2015-06-25, 42 pts; #62 `pl-7-95-10` 2015-06-25, 32 pts

## How the points work

Kind of vote: whole text +30, motion to reject or inverted +25, amendment or article -10, procedure -30; the last such vote on its bill +10. Watched bill +15 (else tier 1 +5). Values already proposed +15. Margin within 5% +20, 10% +14, 20% +8; near-unanimous (smaller side under 5%) -15. Split groups +3 each (at most +15) and +1 per two members against their group (at most +10). Meaning line ready +10 (quoting the source +3). A campaign outcome +25, on a campaign's ground +10, feeding a brief +10. Within 90 days +15, a year +10, two years +5. Left for a person by Chris +40. No longer on our ground in the store -100. Collated-only readings (an area excluded from the 5CA) are not listed: they place nobody. Ties: newer first.

