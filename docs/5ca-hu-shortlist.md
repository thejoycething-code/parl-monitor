# Hungary 5CA: sign these first

Written by `tools/country_5ca.py --shortlist` (src/shortlist5ca.py) on 2026-10-25, by rules, no AI call. **This list confirms nothing.** It ranks the 20 readings waiting in `config/hu_stance.yaml` (0 proposed, 0 procedural, 20 need reading) so a signer starts with the votes that matter most: the decisive votes on watched bills, close margins, split groups, votes with a meaning line, votes feeding a campaign or a brief, recent first; procedural, near-unanimous and amendment-level votes sink. Read each item (the full reading is in `docs/5ca-hu-readings.md`), then run its command. The full rules are at the end.

The commands sign as **Christopher Joyce**. `--confirm` refuses anyone not named in `config/stance_signers.yaml` (Chris signs for every country) and any reading that still needs reading.

## Top 20

### 1. `2026.10.13.10:15:42` önálló indítvány elfogadva

- **Why first (63 points):** a vote on the whole text; the last such vote on its bill; tier 1; meaning line quotes the source; recent.
- **When / result:** 2026-10-13; Országgyűlés; Elfogadva; Igen 139, Nem 44, Abstain 7
- **On:** A Szuverenitásvédelmi Hivatal megszüntetéséhez kapcsolódó előirányzat-átcsoportosításról
- **Area:** free speech and civil liberties
- **Lobbies:** Igen: TISZA 139. Nem: Fidesz 38, KDNP 6. Abstain: Mi Hazánk 6, KDNP 1
- Meaning: **Igen** = to pass the text “A Szuverenitásvédelmi Hivatal megszüntetéséhez kapcsolódó előirányzat-átcsoportosításról” as a whole; **Nem** = against passing it. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for H/638: CitizenGO's position on 'A Szuverenitásvédelmi Hivatal megszüntetéséhez kapcsolódó előirányzat-átcsoportosításról' needs a human reading. Add a `bill_directions` line or
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for H/638: CitizenGO's position on 'A Szuverenitásvédelmi Hi))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `2026.10.13.10:15:42` in config/hu_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc hu --confirm 2026.10.13.10:15:42 --by 'Christopher Joyce'`

### 2. `2026.06.23.10:41:26` módosító javaslat fenntartása elutasítva

- **Why first (28 points):** amendment-level (lower); watched bill T/122; split TISZA (1 against their group); meaning line ready; this year.
- **When / result:** 2026-06-23; Országgyűlés; Elutasítva; Igen 46, Nem 138
- **On:** A gyűlöletkeltésre alkalmas politikai reklámok visszaszorításáról, a gazdasági reklámok településképi illeszkedésének biztosításáról, valamint egyes beruházási szabályok módosításáról
- **Area:** free speech and civil liberties
- **Lobbies:** Igen: Fidesz 35, Mi Hazánk 6, KDNP 4, TISZA 1. Nem: TISZA 138
- Meaning: **Igen** = to adopt a minority amendment (rejected in committee, kept to a vote by its author) to T/122 (Hate-inciting political advertising; enacted as Act XX of 2026); **Nem** = against adopting it. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: An amendment, an article or one point ('módosító javaslat fenntartása elutasítva'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
- **Auto-check:** left for a person: needs reading (amendment read, side unclear: Official motion text on parlament.hu could not be read because the site showed a bot check, so the amendment content is unknown.)
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `2026.06.23.10:41:26` in config/hu_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc hu --confirm 2026.06.23.10:41:26 --by 'Christopher Joyce'`

### 3. `2026.06.30.10:43:59` összegző módosító javaslat elfogadva

- **Why first (25 points):** amendment-level (lower); watched bill T/123; meaning line ready; this year.
- **When / result:** 2026-06-30; Országgyűlés; Elfogadva; Igen 135, Nem 45, Abstain 6
- **On:** A Szuverenitásvédelmi Hivatal megszüntetéséről
- **Area:** free speech and civil liberties
- **Lobbies:** Igen: TISZA 135. Nem: Fidesz 38, KDNP 7. Abstain: Mi Hazánk 6
- Meaning: **Igen** = to adopt the Legislative Committee's consolidated amendments to T/123 (Abolishes the Sovereignty Protection Office; enacted as Act XXIV of 2026); **Nem** = against adopting it. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: An amendment, an article or one point ('összegző módosító javaslat elfogadva'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
- **Auto-check:** left for a person: needs reading (amendment read, side unclear: Official motion text on parlament.hu could not be read because the site showed a bot check, so the amendment content is unknown.)
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `2026.06.30.10:43:59` in config/hu_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc hu --confirm 2026.06.30.10:43:59 --by 'Christopher Joyce'`

### 4. `2026.06.23.10:39:06` túlterjeszkedő módosító javaslat szabályszerű

- **Why first (25 points):** amendment-level (lower); watched bill T/122; meaning line ready; this year.
- **When / result:** 2026-06-23; Országgyűlés; Elfogadva; Igen 139, Nem 45
- **On:** A gyűlöletkeltésre alkalmas politikai reklámok visszaszorításáról, a gazdasági reklámok településképi illeszkedésének biztosításáról, valamint egyes beruházási szabályok módosításáról
- **Area:** free speech and civil liberties
- **Lobbies:** Igen: TISZA 139. Nem: Fidesz 35, Mi Hazánk 6, KDNP 4
- Meaning: **Igen** = to rule that an amendment going beyond the scope of the bill on curbing hate-inciting political advertising was in order under parliamentary procedure; **Nem** = to rule that the amendment going beyond the scope of the political advertising bill was not in order under parliamentary procedure. _(read by the free session judge)_
- **Proposed:** nothing: An amendment, an article or one point ('túlterjeszkedő módosító javaslat szabályszerű'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
- **Auto-check:** left for a person: needs reading (amendment read, side unclear: Official motion text on parlament.hu could not be read because the site showed a bot check, so the amendment content is unknown.)
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `2026.06.23.10:39:06` in config/hu_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc hu --confirm 2026.06.23.10:39:06 --by 'Christopher Joyce'`

### 5. `2026.06.23.10:40:01` bizottsági javaslat túlterjeszkedő módosító javaslat tárgyalására elfogadva

- **Why first (25 points):** amendment-level (lower); watched bill T/122; meaning line ready; this year.
- **When / result:** 2026-06-23; Országgyűlés; Elfogadva; Igen 139, Nem 45
- **On:** A gyűlöletkeltésre alkalmas politikai reklámok visszaszorításáról, a gazdasági reklámok településképi illeszkedésének biztosításáról, valamint egyes beruházási szabályok módosításáról
- **Area:** free speech and civil liberties
- **Lobbies:** Igen: TISZA 139. Nem: Fidesz 35, Mi Hazánk 6, KDNP 4
- Meaning: **Igen** = to accept the committee's proposal to debate an amendment that goes beyond the scope of the bill on curbing hate-inciting political advertising; **Nem** = to reject the committee's proposal to debate the amendment that goes beyond the scope of the political advertising bill. _(read by the free session judge)_
- **Proposed:** nothing: An amendment, an article or one point ('bizottsági javaslat túlterjeszkedő módosító javaslat tárgyalására elfogadva'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
- **Auto-check:** left for a person: needs reading (amendment read, side unclear: Official motion text on parlament.hu could not be read because the site showed a bot check, so the amendment content is unknown.)
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `2026.06.23.10:40:01` in config/hu_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc hu --confirm 2026.06.23.10:40:01 --by 'Christopher Joyce'`

### 6. `2026.06.23.10:40:39` túlterjeszkedő módosító javaslat elfogadva

- **Why first (25 points):** amendment-level (lower); watched bill T/122; meaning line ready; this year.
- **When / result:** 2026-06-23; Országgyűlés; Elfogadva; Igen 139, Nem 39, Abstain 6
- **On:** A gyűlöletkeltésre alkalmas politikai reklámok visszaszorításáról, a gazdasági reklámok településképi illeszkedésének biztosításáról, valamint egyes beruházási szabályok módosításáról
- **Area:** free speech and civil liberties
- **Lobbies:** Igen: TISZA 139. Nem: Fidesz 35, KDNP 4. Abstain: Mi Hazánk 6
- Meaning: **Igen** = to adopt the amendment, going beyond the scope of the bill, to the bill on curbing hate-inciting political advertising; **Nem** = to reject that amendment, leaving the bill on hate-inciting political advertising as it stood without it. _(read by the free session judge)_
- **Proposed:** nothing: An amendment, an article or one point ('túlterjeszkedő módosító javaslat elfogadva'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
- **Auto-check:** left for a person: needs reading (amendment read, side unclear: Official motion text on parlament.hu could not be read because the site showed a bot check, so the amendment content is unknown.)
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `2026.06.23.10:40:39` in config/hu_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc hu --confirm 2026.06.23.10:40:39 --by 'Christopher Joyce'`

### 7. `2026.06.23.10:42:16` összegző módosító javaslat minősített többséget igénylő része elfogadva

- **Why first (25 points):** amendment-level (lower); watched bill T/122; meaning line ready; this year.
- **When / result:** 2026-06-23; Országgyűlés; Elfogadva; Igen 139, Nem 39, Abstain 6
- **On:** A gyűlöletkeltésre alkalmas politikai reklámok visszaszorításáról, a gazdasági reklámok településképi illeszkedésének biztosításáról, valamint egyes beruházási szabályok módosításáról
- **Area:** free speech and civil liberties
- **Lobbies:** Igen: TISZA 139. Nem: Fidesz 35, KDNP 4. Abstain: Mi Hazánk 6
- Meaning: **Igen** = to adopt the Legislative Committee's consolidated amendments (the part needing a two-thirds majority) to T/122 (Hate-inciting political advertising; enacted as Act XX of 2026); **Nem** = against adopting it. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: An amendment, an article or one point ('összegző módosító javaslat minősített többséget igénylő része elfogadva'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
- **Auto-check:** left for a person: needs reading (amendment read, side unclear: Official motion text on parlament.hu could not be read because the site showed a bot check, so the amendment content is unknown.)
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `2026.06.23.10:42:16` in config/hu_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc hu --confirm 2026.06.23.10:42:16 --by 'Christopher Joyce'`

### 8. `2026.06.23.10:42:51` összegző módosító javaslat egyszerű többséget igénylő része elfogadva

- **Why first (25 points):** amendment-level (lower); watched bill T/122; meaning line ready; this year.
- **When / result:** 2026-06-23; Országgyűlés; Elfogadva; Igen 139, Nem 39, Abstain 6
- **On:** A gyűlöletkeltésre alkalmas politikai reklámok visszaszorításáról, a gazdasági reklámok településképi illeszkedésének biztosításáról, valamint egyes beruházási szabályok módosításáról
- **Area:** free speech and civil liberties
- **Lobbies:** Igen: TISZA 139. Nem: Fidesz 35, KDNP 4. Abstain: Mi Hazánk 6
- Meaning: **Igen** = to adopt the Legislative Committee's consolidated amendments to T/122 (Hate-inciting political advertising; enacted as Act XX of 2026); **Nem** = against adopting it. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: An amendment, an article or one point ('összegző módosító javaslat egyszerű többséget igénylő része elfogadva'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
- **Auto-check:** left for a person: needs reading (amendment read, side unclear: Official motion text on parlament.hu could not be read because the site showed a bot check, so the amendment content is unknown.)
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `2026.06.23.10:42:51` in config/hu_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc hu --confirm 2026.06.23.10:42:51 --by 'Christopher Joyce'`

### 9. `2026.06.22.16:07:12` Országgyűlés az interpellációs választ elfogadta

- **Why first (25 points):** tier 1; meaning line ready; this year.
- **When / result:** 2026-06-22; Országgyűlés; Elfogadva; Igen 115, Nem 45, Abstain 2
- **On:** Hozzáférhetővé teszi-e a kormány az abortusztablettát?
- **Area:** abortion
- **Lobbies:** Igen: TISZA 115. Nem: Fidesz 33, KDNP 7, Mi Hazánk 5. Abstain: TISZA 2
- Meaning: **Igen** = to accept the government's answer to a parliamentary question asking whether it will make the abortion pill accessible; **Nem** = to reject the government's answer to the parliamentary question on making the abortion pill accessible. _(read by the free session judge)_
- **Proposed:** nothing: The kind of vote could not be read from its wording ('Országgyűlés az interpellációs választ elfogadta'): read the question put, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (The kind of vote could not be read from its wording ('Országgyűlés az interpellációs választ elfogadta'): read the question put, then write ))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `2026.06.22.16:07:12` in config/hu_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc hu --confirm 2026.06.22.16:07:12 --by 'Christopher Joyce'`

### 10. `2026.06.08.16:04:34` Országgyűlés az interpellációs választ elfogadta

- **Why first (25 points):** tier 1; meaning line ready; this year.
- **When / result:** 2026-06-08; Országgyűlés; Elfogadva; Igen 132, Nem 47
- **On:** Két igen és két nem? A Tisza-kormány mit gondol az azonos neműek házasságáról?
- **Area:** marriage and family
- **Lobbies:** Igen: TISZA 132. Nem: Fidesz 34, KDNP 8, Mi Hazánk 5
- Meaning: **Igen** = to accept the government's answer to a parliamentary question asking what the Tisza government thinks about same-sex marriage; **Nem** = to reject the government's answer to the parliamentary question on its view of same-sex marriage. _(read by the free session judge)_
- **Proposed:** nothing: The kind of vote could not be read from its wording ('Országgyűlés az interpellációs választ elfogadta'): read the question put, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (The kind of vote could not be read from its wording ('Országgyűlés az interpellációs választ elfogadta'): read the question put, then write ))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `2026.06.08.16:04:34` in config/hu_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc hu --confirm 2026.06.08.16:04:34 --by 'Christopher Joyce'`

### 11. `2026.06.01.16:02:22` Országgyűlés az interpellációs választ elfogadta

- **Why first (25 points):** tier 1; meaning line ready; this year.
- **When / result:** 2026-06-01; Országgyűlés; Elfogadva; Igen 116, Nem 43
- **On:** Ki védi meg a szülők jogait a gyermekek szexuális nevelésében?
- **Area:** parental rights and education, prostitution and trafficking
- **Lobbies:** Igen: TISZA 116. Nem: Fidesz 32, KDNP 6, Mi Hazánk 5
- Meaning: **Igen** = to accept the government's answer to a parliamentary question asking who will protect parents' rights in their children's sex education; **Nem** = to reject the government's answer to the parliamentary question on protecting parents' rights in children's sex education. _(read by the free session judge)_
- **Proposed:** nothing: The kind of vote could not be read from its wording ('Országgyűlés az interpellációs választ elfogadta'): read the question put, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (The kind of vote could not be read from its wording ('Országgyűlés az interpellációs választ elfogadta'): read the question put, then write ))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `2026.06.01.16:02:22` in config/hu_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc hu --confirm 2026.06.01.16:02:22 --by 'Christopher Joyce'`

### 12. `2026.09.14.16:17:27` Országgyűlés az interpellációs választ elfogadta

- **Why first (20 points):** tier 1; recent.
- **When / result:** 2026-09-14; Országgyűlés; Elfogadva; Igen 121, Nem 47
- **On:** Meddig kell még a családoknak a megduplázott családi pótlék bevezetésére várni?
- **Area:** marriage and family
- **Lobbies:** Igen: TISZA 121. Nem: Fidesz 35, KDNP 7, Mi Hazánk 5
- Meaning: none yet (no line from a person, the judge or the rules).
- **Proposed:** nothing: The kind of vote could not be read from its wording ('Országgyűlés az interpellációs választ elfogadta'): read the question put, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (The kind of vote could not be read from its wording ('Országgyűlés az interpellációs választ elfogadta'): read the question put, then write ))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `2026.09.14.16:17:27` in config/hu_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc hu --confirm 2026.09.14.16:17:27 --by 'Christopher Joyce'`

### 13. `2026.10.13.10:03:57` módosító javaslat fenntartása elutasítva

- **Why first (16 points):** amendment-level (lower); tier 1; split TISZA (1 against their group); meaning line quotes the source; recent.
- **When / result:** 2026-10-13; Országgyűlés; Elutasítva; Igen 51, Nem 138
- **On:** Egyes törvényeknek a gyermekek jogainak és biztonságának megerősítését célzó módosításáról
- **Area:** prostitution and trafficking
- **Lobbies:** Igen: Fidesz 37, KDNP 7, Mi Hazánk 6, TISZA 1. Nem: TISZA 138
- Meaning: **Igen** = to adopt a minority amendment (rejected in committee, kept to a vote by its author) to the text “Egyes törvényeknek a gyermekek jogainak és biztonságának megerősítését célzó módosításáról”; **Nem** = against adopting it. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: An amendment, an article or one point ('módosító javaslat fenntartása elutasítva'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (An amendment, an article or one point ('módosító javaslat fenntartása elutasítva'): which side is ours depends on its text, which the store ))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `2026.10.13.10:03:57` in config/hu_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc hu --confirm 2026.10.13.10:03:57 --by 'Christopher Joyce'`

### 14. `2026.10.13.10:07:30` összegző módosító javaslat egyszerű többséget igénylő része elfogadva

- **Why first (16 points):** amendment-level (lower); tier 1; split Fidesz (1 against their group); meaning line quotes the source; recent.
- **When / result:** 2026-10-13; Országgyűlés; Elfogadva; Igen 140, Nem 50
- **On:** Egyes törvényeknek a gyermekek jogainak és biztonságának megerősítését célzó módosításáról
- **Area:** prostitution and trafficking
- **Lobbies:** Igen: TISZA 139, Fidesz 1. Nem: Fidesz 37, KDNP 7, Mi Hazánk 6
- Meaning: **Igen** = to adopt the Legislative Committee's consolidated amendments to the text “Egyes törvényeknek a gyermekek jogainak és biztonságának megerősítését célzó módosításáról”; **Nem** = against adopting it. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: An amendment, an article or one point ('összegző módosító javaslat egyszerű többséget igénylő része elfogadva'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (An amendment, an article or one point ('összegző módosító javaslat egyszerű többséget igénylő része elfogadva'): which side is ours depends ))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `2026.10.13.10:07:30` in config/hu_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc hu --confirm 2026.10.13.10:07:30 --by 'Christopher Joyce'`

### 15. `2026.10.13.10:14:24` módosító javaslat fenntartása elutasítva

- **Why first (16 points):** amendment-level (lower); tier 1; split TISZA (1 against their group); meaning line quotes the source; recent.
- **When / result:** 2026-10-13; Országgyűlés; Elutasítva; Igen 46, Nem 138, Abstain 6
- **On:** A Szuverenitásvédelmi Hivatal megszüntetéséhez kapcsolódó előirányzat-átcsoportosításról
- **Area:** free speech and civil liberties
- **Lobbies:** Igen: Fidesz 38, KDNP 7, TISZA 1. Nem: TISZA 138. Abstain: Mi Hazánk 6
- Meaning: **Igen** = to adopt a minority amendment (rejected in committee, kept to a vote by its author) to the text “A Szuverenitásvédelmi Hivatal megszüntetéséhez kapcsolódó előirányzat-átcsoportosításról”; **Nem** = against adopting it. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: An amendment, an article or one point ('módosító javaslat fenntartása elutasítva'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (An amendment, an article or one point ('módosító javaslat fenntartása elutasítva'): which side is ours depends on its text, which the store ))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `2026.10.13.10:14:24` in config/hu_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc hu --confirm 2026.10.13.10:14:24 --by 'Christopher Joyce'`

### 16. `2026.10.13.10:05:21` módosító javaslat fenntartása elutasítva

- **Why first (13 points):** amendment-level (lower); tier 1; meaning line quotes the source; recent.
- **When / result:** 2026-10-13; Országgyűlés; Elutasítva; Igen 51, Nem 139
- **On:** Egyes törvényeknek a gyermekek jogainak és biztonságának megerősítését célzó módosításáról
- **Area:** prostitution and trafficking
- **Lobbies:** Igen: Fidesz 38, KDNP 7, Mi Hazánk 6. Nem: TISZA 139
- Meaning: **Igen** = to adopt a minority amendment (rejected in committee, kept to a vote by its author) to the text “Egyes törvényeknek a gyermekek jogainak és biztonságának megerősítését célzó módosításáról”; **Nem** = against adopting it. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: An amendment, an article or one point ('módosító javaslat fenntartása elutasítva'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (An amendment, an article or one point ('módosító javaslat fenntartása elutasítva'): which side is ours depends on its text, which the store ))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `2026.10.13.10:05:21` in config/hu_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc hu --confirm 2026.10.13.10:05:21 --by 'Christopher Joyce'`

### 17. `2026.10.13.10:06:52` összegző módosító javaslat minősített többséget igénylő része elfogadva

- **Why first (13 points):** amendment-level (lower); tier 1; meaning line quotes the source; recent.
- **When / result:** 2026-10-13; Országgyűlés; Elfogadva; Igen 139, Nem 51
- **On:** Egyes törvényeknek a gyermekek jogainak és biztonságának megerősítését célzó módosításáról
- **Area:** prostitution and trafficking
- **Lobbies:** Igen: TISZA 139. Nem: Fidesz 38, KDNP 7, Mi Hazánk 6
- Meaning: **Igen** = to adopt the Legislative Committee's consolidated amendments (the part needing a two-thirds majority) to the text “Egyes törvényeknek a gyermekek jogainak és biztonságának megerősítését célzó módosításáról”; **Nem** = against adopting it. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: An amendment, an article or one point ('összegző módosító javaslat minősített többséget igénylő része elfogadva'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (An amendment, an article or one point ('összegző módosító javaslat minősített többséget igénylő része elfogadva'): which side is ours depend))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `2026.10.13.10:06:52` in config/hu_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc hu --confirm 2026.10.13.10:06:52 --by 'Christopher Joyce'`

### 18. `2026.10.13.10:15:07` összegző módosító javaslat elfogadva

- **Why first (13 points):** amendment-level (lower); tier 1; meaning line quotes the source; recent.
- **When / result:** 2026-10-13; Országgyűlés; Elfogadva; Igen 138, Nem 45, Abstain 6
- **On:** A Szuverenitásvédelmi Hivatal megszüntetéséhez kapcsolódó előirányzat-átcsoportosításról
- **Area:** free speech and civil liberties
- **Lobbies:** Igen: TISZA 138. Nem: Fidesz 38, KDNP 7. Abstain: Mi Hazánk 6
- Meaning: **Igen** = to adopt the Legislative Committee's consolidated amendments to the text “A Szuverenitásvédelmi Hivatal megszüntetéséhez kapcsolódó előirányzat-átcsoportosításról”; **Nem** = against adopting it. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: An amendment, an article or one point ('összegző módosító javaslat elfogadva'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (An amendment, an article or one point ('összegző módosító javaslat elfogadva'): which side is ours depends on its text, which the store does))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `2026.10.13.10:15:07` in config/hu_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc hu --confirm 2026.10.13.10:15:07 --by 'Christopher Joyce'`

### 19. `2026.09.15.09:54:08` összegző módosító javaslat elfogadva

- **Why first (1 points):** amendment-level (lower); tier 1; near-unanimous (139-1, lower); split TISZA (1 against their group); meaning line quotes the source; recent.
- **When / result:** 2026-09-15; Országgyűlés; Elfogadva; Igen 139, Nem 1, Abstain 46
- **On:** Az elmúlt rendszer titkosszolgálati tevékenységének teljes körű feltárásáról és az Állambiztonsági Szolgálatok Történeti Levéltáráról
- **Area:** marriage and family
- **Lobbies:** Igen: TISZA 136, KDNP 3. Nem: TISZA 1. Abstain: Fidesz 36, Mi Hazánk 6, KDNP 4
- Meaning: **Igen** = to adopt the Legislative Committee's consolidated amendments to the text “Az elmúlt rendszer titkosszolgálati tevékenységének teljes körű feltárásáról és az…”; **Nem** = against adopting it. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: An amendment, an article or one point ('összegző módosító javaslat elfogadva'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (An amendment, an article or one point ('összegző módosító javaslat elfogadva'): which side is ours depends on its text, which the store does))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `2026.09.15.09:54:08` in config/hu_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc hu --confirm 2026.09.15.09:54:08 --by 'Christopher Joyce'`

### 20. `2026.08.11.09:42:02` összegző módosító javaslat elfogadva

- **Why first (-2 points):** amendment-level (lower); tier 1; near-unanimous (181-0, lower); meaning line quotes the source; recent.
- **When / result:** 2026-08-11; Országgyűlés; Elfogadva; Igen 181, Nem 0, Abstain 5
- **On:** Egyes egészségügyi adatkezelést érintő törvények módosításáról
- **Area:** marriage and family
- **Lobbies:** Igen: TISZA 139, Fidesz 36, KDNP 6. Abstain: Mi Hazánk 5
- Meaning: **Igen** = to adopt the Legislative Committee's consolidated amendments to the text “Egyes egészségügyi adatkezelést érintő törvények módosításáról”; **Nem** = against adopting it. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: An amendment, an article or one point ('összegző módosító javaslat elfogadva'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (An amendment, an article or one point ('összegző módosító javaslat elfogadva'): which side is ours depends on its text, which the store does))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `2026.08.11.09:42:02` in config/hu_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc hu --confirm 2026.08.11.09:42:02 --by 'Christopher Joyce'`

## By area (rank in the whole list)

- **abortion** (1 waiting): #9 `2026.06.22.16:07:12` 2026-06-22, 25 pts
- **parental rights and education** (1 waiting): #11 `2026.06.01.16:02:22` 2026-06-01, 25 pts
- **free speech and civil liberties** (10 waiting): #1 `2026.10.13.10:15:42` 2026-10-13, 63 pts; #2 `2026.06.23.10:41:26` 2026-06-23, 28 pts; #3 `2026.06.30.10:43:59` 2026-06-30, 25 pts
- **marriage and family** (4 waiting): #10 `2026.06.08.16:04:34` 2026-06-08, 25 pts; #12 `2026.09.14.16:17:27` 2026-09-14, 20 pts; #19 `2026.09.15.09:54:08` 2026-09-15, 1 pts
- **prostitution and trafficking** (5 waiting): #11 `2026.06.01.16:02:22` 2026-06-01, 25 pts; #13 `2026.10.13.10:03:57` 2026-10-13, 16 pts; #14 `2026.10.13.10:07:30` 2026-10-13, 16 pts

## How the points work

Kind of vote: whole text +30, motion to reject or inverted +25, amendment or article -10, procedure -30; the last such vote on its bill +10. Watched bill +15 (else tier 1 +5). Values already proposed +15. Margin within 5% +20, 10% +14, 20% +8; near-unanimous (smaller side under 5%) -15. Split groups +3 each (at most +15) and +1 per two members against their group (at most +10). Meaning line ready +10 (quoting the source +3). A campaign outcome +25, on a campaign's ground +10, feeding a brief +10. Within 90 days +15, a year +10, two years +5. Left for a person by Chris +40. No longer on our ground in the store -100. Collated-only readings (an area excluded from the 5CA) are not listed: they place nobody. Ties: newer first.

