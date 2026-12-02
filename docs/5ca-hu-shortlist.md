# Hungary 5CA: sign these first

Written by `tools/country_5ca.py --shortlist` (src/shortlist5ca.py) on 2026-12-02, by rules, no AI call. **This list confirms nothing.** It ranks the 436 readings waiting in `config/hu_stance.yaml` (0 proposed, 8 procedural, 428 need reading) so a signer starts with the votes that matter most: the decisive votes on watched bills, close margins, split groups, votes with a meaning line, votes feeding a campaign or a brief, recent first; procedural, near-unanimous and amendment-level votes sink. Read each item (the full reading is in `docs/5ca-hu-readings.md`), then run its command. The full rules are at the end.

The commands sign as **Christopher Joyce**. `--confirm` refuses anyone not named in `config/stance_signers.yaml` (Chris signs for every country) and any reading that still needs reading.

## Top 20

### 1. `2007.12.17.21:43:00` önálló indítvány elfogadva

- **Why first (71 points):** a vote on the whole text; the last such vote on its bill; tier 1; close-ish: 185-154; split MDF, MSZP (7 against their group); meaning line quotes the source.
- **When / result:** 2007-12-17; Országgyűlés; Elfogadva; Igen 185, Nem 154, Abstain 9
- **On:** A bejegyzett élettársi kapcsolatról
- **Area:** marriage and family
- **Lobbies:** Igen: MSZP 164, SZDSZ 18, MDF 3. Nem: Fidesz 128, KDNP 18, MSZP 4, MDF 3, független 1. Abstain: MSZP 5, MDF 3, független 1
- Meaning: **Igen** = to pass the text “önálló indítvány elfogadva” as a whole; **Nem** = against passing it. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for T/4411: CitizenGO's position on 'A bejegyzett élettársi kapcsolatról' needs a human reading. Add a `bill_directions` line or write yea/nay here.
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for T/4411: CitizenGO's position on 'A bejegyzett élettársi ))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `2007.12.17.21:43:00` in config/hu_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc hu --confirm 2007.12.17.21:43:00 --by 'Christopher Joyce'`

### 2. `2026.10.13.10:15:42` önálló indítvány elfogadva

- **Why first (70 points):** a vote on the whole text; the last such vote on its bill; tier 1; meaning line ready; recent.
- **When / result:** 2026-10-13; Országgyűlés; Elfogadva; Igen 139, Nem 44, Abstain 7
- **On:** A Szuverenitásvédelmi Hivatal megszüntetéséhez kapcsolódó előirányzat-átcsoportosításról
- **Area:** free speech and civil liberties
- **Lobbies:** Igen: TISZA 139. Nem: Fidesz 38, KDNP 6. Abstain: Mi Hazánk 6, KDNP 1
- Meaning: **Igen** = yes voted to adopt the stand-alone proposal on the budget reallocation linked to abolishing the Sovereignty Protection Office; **Nem** = no voted against that stand-alone proposal, so the budget reallocation was not approved in this vote. _(read by the free session judge)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for H/638: CitizenGO's position on 'A Szuverenitásvédelmi Hivatal megszüntetéséhez kapcsolódó előirányzat-átcsoportosításról' needs a human reading. Add a `bill_directions` line or
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for H/638: CitizenGO's position on 'A Szuverenitásvédelmi Hi))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `2026.10.13.10:15:42` in config/hu_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc hu --confirm 2026.10.13.10:15:42 --by 'Christopher Joyce'`

### 3. `2025.04.14.17:20:48` önálló indítvány minősített többséget igénylő része elfogadva

- **Why first (70 points):** a vote on the whole text; the last such vote on its bill; watched bill HU4; meaning line ready.
- **When / result:** 2025-04-14; Országgyűlés; Elfogadva; Igen 140, Nem 21
- **On:** Magyarország Alaptörvényének tizenötödik módosítása
- **Lobbies:** Igen: Fidesz 115, KDNP 19, Mi Hazánk 5, Nemzetiségi képviselő 1. Nem: MSZP 8, Párbeszéd 6, független 4, Momentum 3
- Meaning: **Igen** = to pass HU4 (every amendment to the Fundamental Law is triaged and read in full, whatever its words (Chris, 10 October…) as a whole; **Nem** = against passing it. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for this item: CitizenGO's position on 'Magyarország Alaptörvényének tizenötödik módosítása' needs a human reading. Add a `bill_directions` line or write yea/nay here.
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for this item: CitizenGO's position on 'Magyarország Alaptör))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `2025.04.14.17:20:48` in config/hu_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc hu --confirm 2025.04.14.17:20:48 --by 'Christopher Joyce'`

### 4. `2025.03.18.14:11:07` önálló indítvány elfogadva

- **Why first (67 points):** a vote on the whole text; the last such vote on its bill; tier 1; split DK, független (2 against their group); meaning line ready.
- **When / result:** 2025-03-18; Országgyűlés; Elfogadva; Igen 136, Nem 27
- **On:** A gyülekezési jogról szóló 2018. évi LV. törvénynek a gyermekek védelmével összefüggő, valamint az ehhez kapcsolódó törvények módosításáról
- **Area:** parental rights and education, free speech and civil liberties
- **Lobbies:** Igen: Fidesz 103, KDNP 17, Jobbik 7, Mi Hazánk 6, független 1, DK 1, Nemzetiségi képviselő 1. Nem: DK 11, független 6, MSZP 6, Párbeszéd 4
- Meaning: **Igen** = a Yes vote passed as a whole the bill changing the freedom of assembly law to protect children; **Nem** = a No vote opposed passing as a whole the bill changing the freedom of assembly law to protect children. _(read by the free session judge)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for T/11201: CitizenGO's position on 'A gyülekezési jogról szóló 2018. évi LV. törvénynek a gyermekek védelmével összefüggő, valamint az ehhez kapcsolódó törvények módosításáról' n
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for T/11201: CitizenGO's position on 'A gyülekezési jogról s))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `2025.03.18.14:11:07` in config/hu_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc hu --confirm 2025.03.18.14:11:07 --by 'Christopher Joyce'`

### 5. `2022.05.24.13:14:41` önálló indítvány egyszerű többséget igénylő része elfogadva

- **Why first (65 points):** a vote on the whole text; the last such vote on its bill; watched bill T/48; meaning line ready.
- **When / result:** 2022-05-24; Országgyűlés; Elfogadva; Igen 135, Nem 45
- **On:** A gyermekek digitális eszközök káros hatásai elleni további védelméről
- **Area:** parental rights and education
- **Lobbies:** Igen: Fidesz 116, KDNP 18, Nemzetiségi képviselő 1. Nem: DK 9, MSZP 9, Jobbik 8, Momentum 7, Mi Hazánk 6, LMP 3, Párbeszéd 3
- Meaning: **Igen** = to pass T/48 (Protecting children from the harms of digital devices) as a whole; **Nem** = against passing it. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for T/48: CitizenGO's position on 'A gyermekek digitális eszközök káros hatásai elleni további védelméről' needs a human reading. Add a `bill_directions` line or write yea/nay here
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for T/48: CitizenGO's position on 'A gyermekek digitális esz))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `2022.05.24.13:14:41` in config/hu_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc hu --confirm 2022.05.24.13:14:41 --by 'Christopher Joyce'`

### 6. `2010.07.22.20:46:17` önálló indítvány elfogadva

- **Why first (64 points):** a vote on the whole text; the last such vote on its bill; watched bill T/573; near-unanimous (317-2, lower); split MSZP (2 against their group); meaning line ready; feeds brief hu-a-pedofil-bunelkovetok-kemia-kasztraciojanak-kul-t-573 (NOT READY until signed).
- **When / result:** 2010-07-22; Országgyűlés; Elfogadva; Igen 317, Nem 2, Abstain 28
- **On:** A pedofil bűnelkövetők kémia kasztrációjának külföldi példákra történő bevezetése érdekében egyes büntetőjogi jogszabályok megalkotásáról és módosításáról
- **Area:** parental rights and education, prostitution and trafficking
- **Lobbies:** Igen: Fidesz 226, Jobbik 42, KDNP 35, LMP 11, MSZP 2, független 1. Nem: MSZP 2. Abstain: MSZP 27, LMP 1
- Meaning: **Igen** = to pass T/573 (Chemical castration for paedophile offenders) as a whole; **Nem** = against passing it. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for T/573: CitizenGO's position on 'A pedofil bűnelkövetők kémia kasztrációjának külföldi példákra történő bevezetése érdekében egyes büntetőjogi jogszabályok megalkotásáról és' ne
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for T/573: CitizenGO's position on 'A pedofil bűnelkövetők k))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `2010.07.22.20:46:17` in config/hu_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc hu --confirm 2010.07.22.20:46:17 --by 'Christopher Joyce'`

### 7. `2012.12.17.18:57:52` önálló indítvány elfogadva

- **Why first (62 points):** a vote on the whole text; watched bill HU4; split Fidesz, független (3 against their group); meaning line ready.
- **When / result:** 2012-12-17; Országgyűlés; Elfogadva; Igen 263, Nem 87
- **On:** Magyarország Alaptörvényének harmadik módosítása
- **Lobbies:** Igen: Fidesz 224, KDNP 37, független 2. Nem: MSZP 40, Jobbik 34, LMP 8, független 4, Fidesz 1
- Meaning: **Igen** = to pass HU4 (every amendment to the Fundamental Law is triaged and read in full, whatever its words (Chris, 10 October…) as a whole; **Nem** = against passing it. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for T/9400: CitizenGO's position on 'Magyarország Alaptörvényének harmadik módosítása' needs a human reading. Add a `bill_directions` line or write yea/nay here.
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for T/9400: CitizenGO's position on 'Magyarország Alaptörvén))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `2012.12.17.18:57:52` in config/hu_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc hu --confirm 2012.12.17.18:57:52 --by 'Christopher Joyce'`

### 8. `2012.10.29.17:45:55` önálló indítvány elfogadva

- **Why first (62 points):** a vote on the whole text; watched bill HU4; split Fidesz, független (2 against their group); meaning line ready.
- **When / result:** 2012-10-29; Országgyűlés; Elfogadva; Igen 262, Nem 84
- **On:** Magyarország Alaptörvényének második módosítása
- **Lobbies:** Igen: Fidesz 224, KDNP 37, független 1. Nem: MSZP 40, Jobbik 36, LMP 4, független 3, Fidesz 1
- Meaning: **Igen** = to pass HU4 (every amendment to the Fundamental Law is triaged and read in full, whatever its words (Chris, 10 October…) as a whole; **Nem** = against passing it. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for T/8404: CitizenGO's position on 'Magyarország Alaptörvényének második módosítása' needs a human reading. Add a `bill_directions` line or write yea/nay here.
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for T/8404: CitizenGO's position on 'Magyarország Alaptörvén))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `2012.10.29.17:45:55` in config/hu_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc hu --confirm 2012.10.29.17:45:55 --by 'Christopher Joyce'`

### 9. `2024.12.17.16:53:55` önálló indítvány minősített többséget igénylő része elfogadva

- **Why first (60 points):** a vote on the whole text; watched bill HU4; meaning line ready.
- **When / result:** 2024-12-17; Országgyűlés; Elfogadva; Igen 135, Nem 53
- **On:** Magyarország Alaptörvényének tizennegyedik módosítása
- **Lobbies:** Igen: Fidesz 115, KDNP 19, Nemzetiségi képviselő 1. Nem: DK 13, Jobbik 8, MSZP 8, Momentum 6, Mi Hazánk 5, LMP 5, Párbeszéd 5, független 3
- Meaning: **Igen** = to pass HU4 (every amendment to the Fundamental Law is triaged and read in full, whatever its words (Chris, 10 October…) as a whole; **Nem** = against passing it. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for this item: CitizenGO's position on 'Magyarország Alaptörvényének tizennegyedik módosítása' needs a human reading. Add a `bill_directions` line or write yea/nay here.
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for this item: CitizenGO's position on 'Magyarország Alaptör))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `2024.12.17.16:53:55` in config/hu_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc hu --confirm 2024.12.17.16:53:55 --by 'Christopher Joyce'`

### 10. `2013.09.16.18:24:40` önálló indítvány elfogadva

- **Why first (59 points):** a vote on the whole text; watched bill HU4; split független (3 against their group); meaning line ready.
- **When / result:** 2013-09-16; Országgyűlés; Elfogadva; Igen 260, Nem 41, Abstain 35
- **On:** Magyarország Alaptörvényének ötödik módosítása
- **Lobbies:** Igen: Fidesz 223, KDNP 34, független 3. Nem: MSZP 30, független 6, LMP 5. Abstain: Jobbik 34, független 1
- Meaning: **Igen** = to pass HU4 (every amendment to the Fundamental Law is triaged and read in full, whatever its words (Chris, 10 October…) as a whole; **Nem** = against passing it. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for T/12015: CitizenGO's position on 'Magyarország Alaptörvényének ötödik módosítása' needs a human reading. Add a `bill_directions` line or write yea/nay here.
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for T/12015: CitizenGO's position on 'Magyarország Alaptörvé))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `2013.09.16.18:24:40` in config/hu_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc hu --confirm 2013.09.16.18:24:40 --by 'Christopher Joyce'`

### 11. `2020.12.15.11:44:03` önálló indítvány elfogadva

- **Why first (58 points):** a vote on the whole text; watched bill HU4; split független (1 against their group); meaning line ready.
- **When / result:** 2020-12-15; Országgyűlés; Elfogadva; Igen 134, Nem 45, Abstain 5
- **On:** Magyarország Alaptörvényének kilencedik módosítása
- **Lobbies:** Igen: Fidesz 116, KDNP 16, Nemzetiségi képviselő 1, független 1. Nem: Jobbik 16, MSZP 13, LMP 6, független 5, Párbeszéd 5. Abstain: független 5
- Meaning: **Igen** = to pass HU4 (every amendment to the Fundamental Law is triaged and read in full, whatever its words (Chris, 10 October…) as a whole; **Nem** = against passing it. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for T/13647: CitizenGO's position on 'Magyarország Alaptörvényének kilencedik módosítása' needs a human reading. Add a `bill_directions` line or write yea/nay here.
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for T/13647: CitizenGO's position on 'Magyarország Alaptörvé))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `2020.12.15.11:44:03` in config/hu_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc hu --confirm 2020.12.15.11:44:03 --by 'Christopher Joyce'`

### 12. `2012.06.04.14:16:47` önálló indítvány elfogadva

- **Why first (58 points):** a vote on the whole text; watched bill HU4; split független (1 against their group); meaning line ready.
- **When / result:** 2012-06-04; Országgyűlés; Elfogadva; Igen 261, Nem 79
- **On:** Magyarország Alaptörvényének első módosítása
- **Lobbies:** Igen: Fidesz 224, KDNP 36, független 1. Nem: MSZP 39, Jobbik 24, LMP 14, független 2
- Meaning: **Igen** = to pass HU4 (every amendment to the Fundamental Law is triaged and read in full, whatever its words (Chris, 10 October…) as a whole; **Nem** = against passing it. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for T/6817: CitizenGO's position on 'Magyarország Alaptörvényének első módosítása' needs a human reading. Add a `bill_directions` line or write yea/nay here.
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for T/6817: CitizenGO's position on 'Magyarország Alaptörvén))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `2012.06.04.14:16:47` in config/hu_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc hu --confirm 2012.06.04.14:16:47 --by 'Christopher Joyce'`

### 13. `2009.04.20.18:20:47` önálló indítvány elfogadva

- **Why first (56 points):** a vote on the whole text; the last such vote on its bill; tier 1; contested: 199-159; meaning line quotes the source.
- **When / result:** 2009-04-20; Országgyűlés; Elfogadva; Igen 199, Nem 159, Abstain 8
- **On:** A bejegyzett élettársi kapcsolatról, az ezzel összefüggő, valamint az élettársi viszony igazolásának megkönnyítéséhez szükséges egyes törvények módosításáról
- **Area:** marriage and family
- **Lobbies:** Igen: MSZP 183, SZDSZ 16. Nem: Fidesz 131, KDNP 22, független 6. Abstain: független 8
- Meaning: **Igen** = to pass the text “A bejegyzett élettársi kapcsolatról, az ezzel összefüggő, valamint az élettársi viszony…” as a whole; **Nem** = against passing it. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for T/8847: CitizenGO's position on 'A bejegyzett élettársi kapcsolatról, az ezzel összefüggő, valamint az élettársi viszony igazolásának megkönnyítéséhez szükséges egyes törvén' n
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for T/8847: CitizenGO's position on 'A bejegyzett élettársi ))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `2009.04.20.18:20:47` in config/hu_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc hu --confirm 2009.04.20.18:20:47 --by 'Christopher Joyce'`

### 14. `2023.12.13.13:36:48` önálló indítvány elfogadva

- **Why first (55 points):** a vote on the whole text; the last such vote on its bill; tier 1; meaning line ready.
- **When / result:** 2023-12-13; Országgyűlés; Elfogadva; Igen 116, Nem 43
- **On:** A központi költségvetés címrendjének a Szuverenitásvédelmi Hivatallal összefüggő módosításáról
- **Area:** free speech and civil liberties
- **Lobbies:** Igen: Fidesz 93, KDNP 17, Mi Hazánk 5, Nemzetiségi képviselő 1. Nem: DK 12, MSZP 9, Jobbik 6, Momentum 6, LMP 5, Párbeszéd 3, független 2
- Meaning: **Igen** = voting Yes supported passing, as a whole, the bill amending the central budget's chapter structure for the Sovereignty Protection Office; **Nem** = voting No opposed passing that bill as a whole. _(read by the free session judge)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for H/6223: CitizenGO's position on 'A központi költségvetés címrendjének a Szuverenitásvédelmi Hivatallal összefüggő módosításáról' needs a human reading. Add a `bill_directions` 
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for H/6223: CitizenGO's position on 'A központi költségvetés))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `2023.12.13.13:36:48` in config/hu_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc hu --confirm 2023.12.13.13:36:48 --by 'Christopher Joyce'`

### 15. `2023.12.13.13:41:22` önálló indítvány elfogadva

- **Why first (55 points):** a vote on the whole text; the last such vote on its bill; tier 1; meaning line ready.
- **When / result:** 2023-12-13; Országgyűlés; Elfogadva; Igen 128, Nem 14, Abstain 18
- **On:** A Hungary Helps Programról
- **Area:** religious freedom
- **Lobbies:** Igen: Fidesz 93, KDNP 17, Mi Hazánk 6, Jobbik 6, LMP 5, Nemzetiségi képviselő 1. Nem: DK 12, független 2. Abstain: MSZP 9, Momentum 6, Párbeszéd 3
- Meaning: **Igen** = voting Yes supported passing, as a whole, the bill on the Hungary Helps Programme; **Nem** = voting No opposed passing the bill on the Hungary Helps Programme as a whole. _(read by the free session judge)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for T/6069: CitizenGO's position on 'A Hungary Helps Programról' needs a human reading. Add a `bill_directions` line or write yea/nay here.
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for T/6069: CitizenGO's position on 'A Hungary Helps Program))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `2023.12.13.13:41:22` in config/hu_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc hu --confirm 2023.12.13.13:41:22 --by 'Christopher Joyce'`

### 16. `2023.12.12.18:15:24` önálló indítvány minősített többséget igénylő része elfogadva

- **Why first (55 points):** a vote on the whole text; watched bill HU4; meaning line ready.
- **When / result:** 2023-12-12; Országgyűlés; Elfogadva; Igen 135, Nem 34, Abstain 6
- **On:** Magyarország Alaptörvényének tizenkettedik módosítása
- **Lobbies:** Igen: Fidesz 115, KDNP 19, Nemzetiségi képviselő 1. Nem: MSZP 10, Momentum 9, Jobbik 6, Párbeszéd 5, LMP 3, független 1. Abstain: Mi Hazánk 6
- Meaning: **Igen** = to pass HU4 (every amendment to the Fundamental Law is triaged and read in full, whatever its words (Chris, 10 October…) as a whole; **Nem** = against passing it. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for this item: CitizenGO's position on 'Magyarország Alaptörvényének tizenkettedik módosítása' needs a human reading. Add a `bill_directions` line or write yea/nay here.
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for this item: CitizenGO's position on 'Magyarország Alaptör))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `2023.12.12.18:15:24` in config/hu_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc hu --confirm 2023.12.12.18:15:24 --by 'Christopher Joyce'`

### 17. `2022.06.14.10:51:18` önálló indítvány egyszerű többséget igénylő része elfogadva

- **Why first (55 points):** a vote on the whole text; the last such vote on its bill; tier 1; meaning line ready.
- **When / result:** 2022-06-14; Országgyűlés; Elfogadva; Igen 133, Nem 51
- **On:** Célkeresztben a házasság?
- **Area:** marriage and family
- **Lobbies:** Igen: Fidesz 114, KDNP 18, Nemzetiségi képviselő 1. Nem: DK 13, MSZP 9, Jobbik 8, Momentum 8, Mi Hazánk 5, LMP 4, Párbeszéd 4
- Meaning: **Igen** = a Yes vote approved the simple-majority part of this standalone proposal, which covers passing its text; **Nem** = a No vote opposed the simple-majority part of this standalone proposal, which covers passing its text. _(read by the free session judge)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for A/166: CitizenGO's position on 'Célkeresztben a házasság?' needs a human reading. Add a `bill_directions` line or write yea/nay here.
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for A/166: CitizenGO's position on 'Célkeresztben a házasság))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `2022.06.14.10:51:18` in config/hu_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc hu --confirm 2022.06.14.10:51:18 --by 'Christopher Joyce'`

### 18. `2022.05.24.13:14:07` önálló indítvány minősített többséget igénylő része elfogadva

- **Why first (55 points):** a vote on the whole text; watched bill T/48; meaning line ready.
- **When / result:** 2022-05-24; Országgyűlés; Elfogadva; Igen 136, Nem 45
- **On:** A gyermekek digitális eszközök káros hatásai elleni további védelméről
- **Area:** parental rights and education
- **Lobbies:** Igen: Fidesz 117, KDNP 18, Nemzetiségi képviselő 1. Nem: DK 9, MSZP 9, Jobbik 8, Momentum 7, Mi Hazánk 6, LMP 3, Párbeszéd 3
- Meaning: **Igen** = to pass T/48 (Protecting children from the harms of digital devices) as a whole; **Nem** = against passing it. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for T/48: CitizenGO's position on 'A gyermekek digitális eszközök káros hatásai elleni további védelméről' needs a human reading. Add a `bill_directions` line or write yea/nay here
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for T/48: CitizenGO's position on 'A gyermekek digitális esz))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `2022.05.24.13:14:07` in config/hu_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc hu --confirm 2022.05.24.13:14:07 --by 'Christopher Joyce'`

### 19. `2020.05.05.10:28:06` önálló indítvány elfogadva

- **Why first (55 points):** a vote on the whole text; the last such vote on its bill; tier 1; split Fidesz, független (2 against their group); meaning line quotes the source.
- **When / result:** 2020-05-05; Országgyűlés; Elfogadva; Igen 115, Nem 35, Abstain 3
- **On:** A gyermekek és nők védelmének fontosságáról, valamint az Isztambuli Egyezményhez való csatlakozás elutasításáról
- **Area:** sex-based rights
- **Lobbies:** Igen: Fidesz 98, KDNP 15, Nemzetiségi képviselő 1, független 1. Nem: MSZP 14, DK 8, LMP 5, Párbeszéd 4, független 3, Fidesz 1. Abstain: független 3
- Meaning: **Igen** = to pass the text “A gyermekek és nők védelmének fontosságáról, valamint az Isztambuli Egyezményhez való…” as a whole; **Nem** = against passing it. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for P/10393: CitizenGO's position on 'A gyermekek és nők védelmének fontosságáról, valamint az Isztambuli Egyezményhez való csatlakozás elutasításáról' needs a human reading. Add a
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for P/10393: CitizenGO's position on 'A gyermekek és nők véd))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `2020.05.05.10:28:06` in config/hu_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc hu --confirm 2020.05.05.10:28:06 --by 'Christopher Joyce'`

### 20. `2019.04.01.16:14:01` önálló indítvány elfogadva

- **Why first (55 points):** a vote on the whole text; the last such vote on its bill; tier 1; split Fidesz, független (3 against their group); meaning line quotes the source.
- **When / result:** 2019-04-01; Országgyűlés; Elfogadva; Igen 176, Nem 10, Abstain 6
- **On:** A családvédelmi akcióterv bevezetéséhez szükséges törvénymódosításokról
- **Area:** marriage and family
- **Lobbies:** Igen: Fidesz 115, Jobbik 22, KDNP 17, MSZP 11, LMP 6, független 4, Nemzetiségi képviselő 1. Nem: DK 7, független 2, Fidesz 1. Abstain: Párbeszéd 5, független 1
- Meaning: **Igen** = to pass the text “A családvédelmi akcióterv bevezetéséhez szükséges törvénymódosításokról” as a whole; **Nem** = against passing it. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for T/5132: CitizenGO's position on 'A családvédelmi akcióterv bevezetéséhez szükséges törvénymódosításokról' needs a human reading. Add a `bill_directions` line or write yea/nay h
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for T/5132: CitizenGO's position on 'A családvédelmi akcióte))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `2019.04.01.16:14:01` in config/hu_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc hu --confirm 2019.04.01.16:14:01 --by 'Christopher Joyce'`

## By area (rank in the whole list)

- **abortion** (1 waiting): #141 `2014.02.13.15:12:38` 2014-02-13, 18 pts
- **assisted dying** (1 waiting): #166 `2024.02.26.16:35:44` 2024-02-26, 15 pts
- **sex-based rights** (15 waiting): #19 `2020.05.05.10:28:06` 2020-05-05, 55 pts; #70 `2006.07.10.19:14:25` 2006-07-10, 29 pts; #105 `2016.06.13.11:52:54` 2016-06-13, 21 pts
- **parental rights and education** (63 waiting): #4 `2025.03.18.14:11:07` 2025-03-18, 67 pts; #5 `2022.05.24.13:14:41` 2022-05-24, 65 pts; #6 `2010.07.22.20:46:17` 2010-07-22, 64 pts
- **free speech and civil liberties** (80 waiting): #2 `2026.10.13.10:15:42` 2026-10-13, 70 pts; #4 `2025.03.18.14:11:07` 2025-03-18, 67 pts; #14 `2023.12.13.13:36:48` 2023-12-13, 55 pts
- **religious freedom** (112 waiting): #15 `2023.12.13.13:41:22` 2023-12-13, 55 pts; #22 `2019.04.01.16:15:30` 2019-04-01, 52 pts; #23 `2013.07.05.10:17:38` 2013-07-05, 52 pts
- **marriage and family** (107 waiting): #1 `2007.12.17.21:43:00` 2007-12-17, 71 pts; #13 `2009.04.20.18:20:47` 2009-04-20, 56 pts; #17 `2022.06.14.10:51:18` 2022-06-14, 55 pts
- **surrogacy and embryology** (1 waiting): #189 `2017.10.30.15:53:07` 2017-10-30, 15 pts
- **prostitution and trafficking** (38 waiting): #6 `2010.07.22.20:46:17` 2010-07-22, 64 pts; #35 `2021.06.15.13:32:44` 2021-06-15, 43 pts; #54 `2020.03.10.14:08:12` 2020-03-10, 33 pts

## How the points work

Kind of vote: whole text +30, motion to reject or inverted +25, amendment or article -10, procedure -30; the last such vote on its bill +10. Watched bill +15 (else tier 1 +5). Values already proposed +15. Margin within 5% +20, 10% +14, 20% +8; near-unanimous (smaller side under 5%) -15. Split groups +3 each (at most +15) and +1 per two members against their group (at most +10). Meaning line ready +10 (quoting the source +3). A campaign outcome +25, on a campaign's ground +10, feeding a brief +10. Within 90 days +15, a year +10, two years +5. Left for a person by Chris +40. No longer on our ground in the store -100. Collated-only readings (an area excluded from the 5CA) are not listed: they place nobody. Ties: newer first.

