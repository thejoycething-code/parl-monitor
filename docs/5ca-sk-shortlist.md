# Slovakia 5CA: sign these first

Written by `tools/country_5ca.py --shortlist` (src/shortlist5ca.py) on 2026-12-20, by rules, no AI call. **This list confirms nothing.** It ranks the 150 readings waiting in `config/sk_stance.yaml` (0 proposed, 16 procedural, 134 need reading) so a signer starts with the votes that matter most: the decisive votes on watched bills, close margins, split groups, votes with a meaning line, votes feeding a campaign or a brief, recent first; procedural, near-unanimous and amendment-level votes sink. Read each item (the full reading is in `docs/5ca-sk-readings.md`), then run its command. The full rules are at the end.

The commands sign as **Christopher Joyce**. `--confirm` refuses anyone not named in `config/stance_signers.yaml` (Chris signs for every country) and any reading that still needs reading.

## Top 20

### 1. `42996` Návrh poslancov Národnej rady Slovenskej republiky Mariana KOTLEBU, Rastislava SCHLOSÁRA, Jany NEHÉZOVEJ, Stanislava DROBNÉHO a Petra KRUPU 

- **Why first (86 points):** a vote on the whole text; the last such vote on its bill; tier 1; close: 28-30; split MOST - HÍD, SME RODINA, SMER - SD (5 against their group); meaning line ready.
- **When / result:** 2019-09-25; Národná rada; Návrh neprešiel; Za 28, Proti 30, Abstain 52
- **On:** Návrh poslancov Národnej rady Slovenskej republiky Mariana KOTLEBU, Rastislava SCHLOSÁRA, Jany NEHÉZOVEJ, Stanislava DROBNÉHO a Petra KRUPU na vydanie zákona, ktorým sa mení a dopĺňa zákon Slovenskej
- **Area:** abortion
- **Lobbies:** Za: ĽS Naše Slovensko 12, ? 6, SME RODINA 5, SMER - SD 3, OĽANO 1, MOST - HÍD 1. Proti: SaS 16, ? 7, MOST - HÍD 3, SMER - SD 2, SME RODINA 2. Abstain: SMER - SD 36, MOST - HÍD 6, SNS 4, ? 4, SME RODINA 2
- Meaning: **Za** = voting for meant agreeing that the Kotleba group's bill amending the 1986 abortion law should be debated in second reading; **Proti** = voting against meant refusing to let the Kotleba group's bill amending the 1986 abortion law move on to second reading. _(read by the free session judge)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for 7/1625: CitizenGO's position on 'Návrh poslancov Národnej rady Slovenskej republiky Mariana KOTLEBU, Rastislava SCHLOSÁRA, Jany NEHÉZOVEJ, Stanislava DROBNÉHO a Petra KRUPU ' n
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for 7/1625: CitizenGO's position on 'Návrh poslancov Národne))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `42996` in config/sk_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc sk --confirm 42996 --by 'Christopher Joyce'`

### 2. `50540` Nárh poslancov Národnej rady Slovenskej republiky Jany BITTÓ CIGÁNIKOVEJ, Jarmily HALGAŠOVEJ a Branislava GRÖHLlNGA na vydanie zákona, ktorý

- **Why first (83 points):** a vote on the whole text; the last such vote on its bill; tier 1; close: 44-45; split SME RODINA, SMER - SD (5 against their group); meaning line ready.
- **When / result:** 2023-06-15; Národná rada; Návrh neprešiel; Za 44, Proti 45, Abstain 37
- **On:** Nárh poslancov Národnej rady Slovenskej republiky Jany BITTÓ CIGÁNIKOVEJ, Jarmily HALGAŠOVEJ a Branislava GRÖHLlNGA na vydanie zákona, ktorým sa dopĺňa zákon Slovenskej národnej rady č. 73/1986 Zb. o
- **Area:** abortion
- **Lobbies:** Za: ? 20, SaS 19, SMER - SD 3, SME RODINA 2. Proti: OĽANO 23, ? 15, SME RODINA 4, SMER - SD 3. Abstain: SMER - SD 16, SME RODINA 9, ? 7, OĽANO 5
- Meaning: **Za** = voting yes supported taking the bill on termination of pregnancy to a second reading, a procedural step rather than a vote on its substance; **Proti** = voting no opposed taking the bill on termination of pregnancy to a second reading, a procedural step rather than a vote on its substance. _(read by the free session judge)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for 8/1679: CitizenGO's position on 'Nárh poslancov Národnej rady Slovenskej republiky Jany BITTÓ CIGÁNIKOVEJ, Jarmily HALGAŠOVEJ a Branislava GRÖHLlNGA na vydanie zákona, ktorý' n
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for 8/1679: CitizenGO's position on 'Nárh poslancov Národnej))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `50540` in config/sk_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc sk --confirm 50540 --by 'Christopher Joyce'`

### 3. `46134` Návrh poslanca Národnej rady Slovenskej republiky Martina ČEPČEKA na vydanie zákona, ktorým sa mení a dopĺňa zákon Slovenskej národnej rady 

- **Why first (78 points):** a motion to reject the text; tier 1; close: 63-59; split OĽANO, SME RODINA, SMER - SD (19 against their group); meaning line ready.
- **When / result:** 2021-06-29; Národná rada; Návrh neprešiel; Za 63, Proti 59, Abstain 5
- **On:** Návrh poslanca Národnej rady Slovenskej republiky Martina ČEPČEKA na vydanie zákona, ktorým sa mení a dopĺňa zákon Slovenskej národnej rady č. 73/1986 Zb. o umelom prerušení tehotenstva v znení neskor
- **Area:** abortion
- **Lobbies:** Za: SMER - SD 18, OĽANO 16, SaS 13, ? 10, ZA ĽUDÍ 5, SME RODINA 1. Proti: OĽANO 25, SME RODINA 16, ? 8, ĽS Naše Slovensko 8, SMER - SD 2. Abstain: SMER - SD 3, OĽANO 2
- Meaning: **Za** = voting Yes supported halting consideration of Čepček's bill amending the abortion law at first reading; the motion did not pass; **Proti** = voting No opposed halting consideration, so the bill amending the abortion law could continue to be debated. _(read by the free session judge)_
- **Proposed:** nothing: A motion to reject the text (the sides are swapped), but no bill direction is on file for 8/595: CitizenGO's position on 'Návrh poslanca Národnej rady Slovenskej republiky Martina ČEPČEKA na vydanie zákona, ktorým sa mení a dopĺňa zákon Slovenskej národnej rad
- **Auto-check:** left for a person: needs reading (no values proposed (A motion to reject the text (the sides are swapped), but no bill direction is on file for 8/595: CitizenGO's position on 'Návrh poslanca Nár))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `46134` in config/sk_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc sk --confirm 46134 --by 'Christopher Joyce'`

### 4. `46135` Návrh poslancov Národnej rady Slovenskej republiky Mariana KOTLEBU, Rastislava SCHLOSÁRA, Magdalény SULANOVEJ a Petra KRUPU na vydanie zákon

- **Why first (77 points):** a motion to reject the text; the last such vote on its bill; tier 1; contested: 68-49; split OĽANO, SME RODINA, SMER - SD (20 against their group); meaning line ready.
- **When / result:** 2021-06-29; Národná rada; Návrh prešiel; Za 68, Proti 49, Abstain 2
- **On:** Návrh poslancov Národnej rady Slovenskej republiky Mariana KOTLEBU, Rastislava SCHLOSÁRA, Magdalény SULANOVEJ a Petra KRUPU na vydanie zákona, ktorým sa mení a dopĺňa zákon Slovenskej národnej rady č.
- **Area:** abortion
- **Lobbies:** Za: SMER - SD 19, OĽANO 18, SaS 13, ? 11, ZA ĽUDÍ 5, SME RODINA 2. Proti: OĽANO 16, SME RODINA 15, ? 8, ĽS Naše Slovensko 8, SMER - SD 2. Abstain: SMER - SD 1, OĽANO 1
- Meaning: **Za** = voting Yes supported halting consideration of Kotleba and colleagues' bill amending the abortion law at first reading; the motion passed; **Proti** = voting No opposed halting consideration, so the bill by Kotleba and colleagues amending the abortion law could continue to be debated. _(read by the free session judge)_
- **Proposed:** nothing: A motion to reject the text (the sides are swapped), but no bill direction is on file for 8/566: CitizenGO's position on 'Návrh poslancov Národnej rady Slovenskej republiky Mariana KOTLEBU, Rastislava SCHLOSÁRA, Magdalény SULANOVEJ a Petra KRUPU na vydanie zák
- **Auto-check:** left for a person: needs reading (no values proposed (A motion to reject the text (the sides are swapped), but no bill direction is on file for 8/566: CitizenGO's position on 'Návrh poslancov Ná))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `46135` in config/sk_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc sk --confirm 46135 --by 'Christopher Joyce'`

### 5. `44187` Návrh poslancov Národnej rady Slovenskej republiky Mariana KOTLEBU, Rastislava SCHLOSÁRA, Magdalény SULANOVEJ, Miroslava URBANA a Eduarda KO

- **Why first (77 points):** a vote on the whole text; the last such vote on its bill; tier 1; contested: 36-48; split OĽANO, SMER - SD (17 against their group); meaning line ready.
- **When / result:** 2020-07-15; Národná rada; Návrh neprešiel; Za 36, Proti 48, Abstain 28
- **On:** Návrh poslancov Národnej rady Slovenskej republiky Mariana KOTLEBU, Rastislava SCHLOSÁRA, Magdalény SULANOVEJ, Miroslava URBANA a Eduarda KOČIŠA na vydanie zákona, ktorým sa mení a dopĺňa zákon Sloven
- **Area:** abortion
- **Lobbies:** Za: OĽANO 16, ĽS Naše Slovensko 14, ? 4, SME RODINA 1, SMER - SD 1. Proti: OĽANO 22, SaS 10, ZA ĽUDÍ 10, SMER - SD 5, ? 1. Abstain: SMER - SD 11, ? 10, OĽANO 5, SME RODINA 2
- Meaning: **Za** = a Yes vote was to send the MPs' bill (print 144), amending Slovakia's abortion act (Act 73/1986), on to second reading; **Proti** = a No vote was to stop that bill (print 144) from moving on to second reading. _(read by the free session judge)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for 8/144: CitizenGO's position on 'Návrh poslancov Národnej rady Slovenskej republiky Mariana KOTLEBU, Rastislava SCHLOSÁRA, Magdalény SULANOVEJ, Miroslava URBANA a Eduarda KO' ne
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for 8/144: CitizenGO's position on 'Návrh poslancov Národnej))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `44187` in config/sk_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc sk --confirm 44187 --by 'Christopher Joyce'`

### 6. `58641` Vládny návrh zákona, ktorým sa mení a dopĺňa zákon č. 301/2005 Z. z. Trestný poriadok v znení neskorších predpisov a ktorým sa menia a dopĺň

- **Why first (75 points):** a vote on the whole text; the last such vote on its bill; watched bill 9/1439; near-unanimous (76-0, lower); meaning line ready; feeds brief sk-vladny-navrh-zakona-ktorym-sa-meni-a-doplna-zako-9-1439 (NOT READY until signed); recent.
- **When / result:** 2026-12-02; Národná rada; Návrh prešiel; Za 76, Proti 0
- **On:** Vládny návrh zákona, ktorým sa mení a dopĺňa zákon č. 301/2005 Z. z. Trestný poriadok v znení neskorších predpisov a ktorým sa menia a dopĺňajú niektoré zákony
- **Area:** parental rights and education, marriage and family, surrogacy and embryology, migration, prostitution and trafficking
- Meaning: **Za** = to pass 9/1439 (Government bill amending the Criminal Procedure Code (Trestný poriadok) and other acts, delivered 27 August…) as a whole; **Proti** = against passing it. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for 9/1439: CitizenGO's position on 'Vládny návrh zákona, ktorým sa mení a dopĺňa zákon č. 301/2005 Z. z. Trestný poriadok v znení neskorších predpisov a ktorým sa menia a dopĺň' n
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for 9/1439: CitizenGO's position on 'Vládny návrh zákona, kt))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `58641` in config/sk_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc sk --confirm 58641 --by 'Christopher Joyce'`

### 7. `41735` Návrh poslanca Národnej rady Slovenskej republiky Richarda VAŠEČKU na vydanie zákona, ktorým sa mení a dopĺňa zákon Slovenskej národnej rady

- **Why first (71 points):** a vote on the whole text; tier 1; contested: 46-31; split MOST - HÍD, OĽANO, SME RODINA, SMER - SD (12 against their group); meaning line ready.
- **When / result:** 2019-02-08; Národná rada; Návrh neprešiel; Za 46, Proti 31, Abstain 40
- **On:** Návrh poslanca Národnej rady Slovenskej republiky Richarda VAŠEČKU na vydanie zákona, ktorým sa mení a dopĺňa zákon Slovenskej národnej rady č. 73/1986 Zb. o umelom prerušení tehotenstva v znení nesko
- **Area:** abortion
- **Lobbies:** Za: ĽS Naše Slovensko 13, SNS 11, OĽANO 10, SMER - SD 6, SME RODINA 3, ? 2, MOST - HÍD 1. Proti: SaS 10, SMER - SD 8, ? 6, SME RODINA 4, OĽANO 2, MOST - HÍD 1. Abstain: SMER - SD 32, MOST - HÍD 5, ? 2, SaS 1
- Meaning: **Za** = a Yes vote was for sending Richard Vašečka's bill amending the act on artificial termination of pregnancy on to a second reading; **Proti** = a No vote was against sending that bill to a second reading. _(read by the free session judge)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for 7/1258: CitizenGO's position on 'Návrh poslanca Národnej rady Slovenskej republiky Richarda VAŠEČKU na vydanie zákona, ktorým sa mení a dopĺňa zákon Slovenskej národnej rady' n
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for 7/1258: CitizenGO's position on 'Návrh poslanca Národnej))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `41735` in config/sk_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc sk --confirm 41735 --by 'Christopher Joyce'`

### 8. `49722` Návrh poslancov Národnej rady Slovenskej republiky Jána SZŐLLŐSA, Anny ZÁBORSKEJ, Vojtecha TÓTHA, Petra VONSA a Jána KEREKRÉTIHO na vydanie 

- **Why first (69 points):** a vote on the whole text; the last such vote on its bill; tier 1; close-ish: 42-37; meaning line ready.
- **When / result:** 2023-03-17; Národná rada; Návrh neprešiel; Za 42, Proti 37, Abstain 44
- **On:** Návrh poslancov Národnej rady Slovenskej republiky Jána SZŐLLŐSA, Anny ZÁBORSKEJ, Vojtecha TÓTHA, Petra VONSA a Jána KEREKRÉTIHO na vydanie zákona, ktorým sa mení a dopĺňa zákon č. 308/1991 Zb. o slob
- **Area:** religious freedom
- **Lobbies:** Za: OĽANO 30, ? 11, SaS 1. Proti: SME RODINA 17, ? 12, SMER - SD 8. Abstain: SaS 17, SMER - SD 14, ? 11, OĽANO 2
- Meaning: **Za** = to let the bill amending Slovakia's 1991 law on freedom of religious belief and church status go on to a second reading; **Proti** = to refuse a second reading, so the bill does not go any further. _(read by the free session judge)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for 8/1483: CitizenGO's position on 'Návrh poslancov Národnej rady Slovenskej republiky Jána SZŐLLŐSA, Anny ZÁBORSKEJ, Vojtecha TÓTHA, Petra VONSA a Jána KEREKRÉTIHO na vydanie ' n
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for 8/1483: CitizenGO's position on 'Návrh poslancov Národne))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `49722` in config/sk_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc sk --confirm 49722 --by 'Christopher Joyce'`

### 9. `47930` Návrh poslanca Národnej rady Slovenskej republiky Martina ČEPČEKA na vydanie zákona, ktorým sa mení a dopĺňa zákon Slovenskej národnej rady 

- **Why first (68 points):** a vote on the whole text; tier 1; close-ish: 43-38; split OĽANO, SME RODINA (6 against their group); meaning line ready.
- **When / result:** 2022-05-06; Národná rada; Návrh neprešiel; Za 43, Proti 38, Abstain 25
- **On:** Návrh poslanca Národnej rady Slovenskej republiky Martina ČEPČEKA na vydanie zákona, ktorým sa mení a dopĺňa zákon Slovenskej národnej rady č. 73/1986 Zb. o umelom prerušení tehotenstva v znení neskor
- **Area:** abortion
- **Lobbies:** Za: SMER - SD 17, ? 14, SME RODINA 7, OĽANO 5. Proti: SaS 17, OĽANO 16, ? 4, SME RODINA 1. Abstain: OĽANO 13, SME RODINA 8, SMER - SD 2, ? 2
- Meaning: **Za** = voting yes meant agreeing that Martin Čepček's bill amending the abortion act and other laws should go on to second reading; **Proti** = voting no meant refusing to send Martin Čepček's bill amending the abortion act and other laws on to second reading. _(read by the free session judge)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for 8/990: CitizenGO's position on 'Návrh poslanca Národnej rady Slovenskej republiky Martina ČEPČEKA na vydanie zákona, ktorým sa mení a dopĺňa zákon Slovenskej národnej rady ' ne
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for 8/990: CitizenGO's position on 'Návrh poslanca Národnej ))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `47930` in config/sk_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc sk --confirm 47930 --by 'Christopher Joyce'`

### 10. `44186` Návrh poslancov Národnej rady Slovenskej republiky Mariana KOTLEBU, Rastislava SCHLOSÁRA, Magdalény SULANOVEJ, Miroslava URBANA a Eduarda KO

- **Why first (68 points):** a vote on the whole text; tier 1; contested: 38-49; split OĽANO, SMER - SD (19 against their group); meaning line ready.
- **When / result:** 2020-07-15; Národná rada; Návrh neprešiel; Za 38, Proti 49, Abstain 26
- **On:** Návrh poslancov Národnej rady Slovenskej republiky Mariana KOTLEBU, Rastislava SCHLOSÁRA, Magdalény SULANOVEJ, Miroslava URBANA a Eduarda KOČIŠA na vydanie zákona, ktorým sa mení a dopĺňa zákon Sloven
- **Area:** abortion
- **Lobbies:** Za: OĽANO 17, ĽS Naše Slovensko 14, ? 4, SMER - SD 2, SME RODINA 1. Proti: OĽANO 21, SaS 10, ZA ĽUDÍ 10, SMER - SD 6, ? 2. Abstain: SMER - SD 10, ? 9, OĽANO 5, SME RODINA 2
- Meaning: **Za** = a Yes vote was to send the MPs' bill (print 143), amending Slovakia's abortion act (Act 73/1986), on to second reading; **Proti** = a No vote was to stop that bill (print 143) from moving on to second reading. _(read by the free session judge)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for 8/143: CitizenGO's position on 'Návrh poslancov Národnej rady Slovenskej republiky Mariana KOTLEBU, Rastislava SCHLOSÁRA, Magdalény SULANOVEJ, Miroslava URBANA a Eduarda KO' ne
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for 8/143: CitizenGO's position on 'Návrh poslancov Národnej))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `44186` in config/sk_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc sk --confirm 44186 --by 'Christopher Joyce'`

### 11. `37068` Návrh poslancov Národnej rady Slovenskej republiky Štefana KUFFU, Mariána KVASNIČKU a Jozefa MIKLOŠKA na vydanie zákona, ktorým sa zrušuje z

- **Why first (67 points):** a vote on the whole text; the last such vote on its bill; tier 1; contested: 19-14; split SMER – SD (2 against their group); meaning line ready.
- **When / result:** 2015-12-10; Národná rada; Návrh neprešiel; Za 19, Proti 14, Abstain 65
- **On:** Návrh poslancov Národnej rady Slovenskej republiky Štefana KUFFU, Mariána KVASNIČKU a Jozefa MIKLOŠKA na vydanie zákona, ktorým sa zrušuje zákon Slovenskej národnej rady č. 73/1986 Zb. o umelom preruš
- **Area:** abortion
- **Lobbies:** Za: KDH 11, OĽaNO 4, SMER – SD 2, ? 2. Proti: ? 7, SMER – SD 5, MOST-HÍD 2. Abstain: SMER – SD 58, MOST-HÍD 6, ? 1
- Meaning: **Za** = voting yes would have sent the bill repealing the 1986 Slovak law on artificial termination of pregnancy on to a second reading; **Proti** = voting no opposed sending that bill, which would repeal the 1986 law on artificial termination of pregnancy, on to a second reading. _(read by the free session judge)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for 6/1842: CitizenGO's position on 'Návrh poslancov Národnej rady Slovenskej republiky Štefana KUFFU, Mariána KVASNIČKU a Jozefa MIKLOŠKA na vydanie zákona, ktorým sa zrušuje z' n
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for 6/1842: CitizenGO's position on 'Návrh poslancov Národne))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `37068` in config/sk_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc sk --confirm 37068 --by 'Christopher Joyce'`

### 12. `30255` Návrh poslancov Národnej rady Slovenskej republiky Juraja DROBU a Martina POLIAČIKA na vydanie zákona, ktorým sa mení a dopĺňa zákon č. 36/2

- **Why first (67 points):** a vote on the whole text; the last such vote on its bill; tier 1; split MOST-HÍD, OĽaNO, SDKÚ – DS (7 against their group); meaning line ready.
- **When / result:** 2012-06-28; Národná rada; Návrh neprešiel; Za 17, Proti 37, Abstain 89
- **On:** Návrh poslancov Národnej rady Slovenskej republiky Juraja DROBU a Martina POLIAČIKA na vydanie zákona, ktorým sa mení a dopĺňa zákon č. 36/2005 Z. z. o rodine a o zmene a doplnení niektorých zákonov v
- **Area:** marriage and family
- **Lobbies:** Za: SaS 10, OĽaNO 4, SDKÚ – DS 2, MOST-HÍD 1. Proti: KDH 12, MOST-HÍD 9, OĽaNO 8, SMER – SD 5, SDKÚ – DS 2, ? 1. Abstain: SMER – SD 77, SDKÚ – DS 5, MOST-HÍD 3, OĽaNO 3, KDH 1
- Meaning: **Za** = yes voted to take the Droba and Poliačik bill amending the Family Act through to a second reading; **Proti** = no voted against taking the Droba and Poliačik bill amending the Family Act through to a second reading. _(read by the free session judge)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for 6/77: CitizenGO's position on 'Návrh poslancov Národnej rady Slovenskej republiky Juraja DROBU a Martina POLIAČIKA na vydanie zákona, ktorým sa mení a dopĺňa zákon č. 36/2' nee
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for 6/77: CitizenGO's position on 'Návrh poslancov Národnej ))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `30255` in config/sk_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc sk --confirm 30255 --by 'Christopher Joyce'`

### 13. `50560` Návrh skupiny poslancov Národnej rady Slovenskej republiky na vydanie zákona o životnom partnerstve a o zmene a doplnení niektorých zákonov 

- **Why first (66 points):** a vote on the whole text; the last such vote on its bill; tier 1; contested: 35-45; split OĽANO (1 against their group); meaning line ready.
- **When / result:** 2023-06-15; Národná rada; Návrh neprešiel; Za 35, Proti 45, Abstain 52
- **On:** Návrh skupiny poslancov Národnej rady Slovenskej republiky na vydanie zákona o životnom partnerstve a o zmene a doplnení niektorých zákonov
- **Area:** marriage and family
- **Lobbies:** Za: SaS 19, ? 15, OĽANO 1. Proti: OĽANO 20, ? 16, SME RODINA 6, SMER - SD 3. Abstain: SMER - SD 24, ? 12, SME RODINA 9, OĽANO 7
- Meaning: **Za** = voting yes supported taking the bill on life partnerships to a second reading, a procedural step rather than a vote on its substance; **Proti** = voting no opposed taking the bill on life partnerships to a second reading, a procedural step rather than a vote on its substance. _(read by the free session judge)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for 8/1663: CitizenGO's position on 'Návrh skupiny poslancov Národnej rady Slovenskej republiky na vydanie zákona o životnom partnerstve a o zmene a doplnení niektorých zákonov' ne
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for 8/1663: CitizenGO's position on 'Návrh skupiny poslancov))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `50560` in config/sk_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc sk --confirm 50560 --by 'Christopher Joyce'`

### 14. `42998` Návrh skupiny poslancov Národnej rady Slovenskej republiky na vydanie zákona, ktorým sa dopĺňa zákon Slovenskej národnej rady č. 73/1986 Zb.

- **Why first (66 points):** a vote on the whole text; the last such vote on its bill; tier 1; split MOST - HÍD, SME RODINA, SMER - SD (4 against their group); meaning line ready.
- **When / result:** 2019-09-25; Národná rada; Návrh neprešiel; Za 68, Proti 4, Abstain 63
- **On:** Návrh skupiny poslancov Národnej rady Slovenskej republiky na vydanie zákona, ktorým sa dopĺňa zákon Slovenskej národnej rady č. 73/1986 Zb. o umelom prerušení tehotenstva v znení neskorších predpisov
- **Area:** abortion
- **Lobbies:** Za: SaS 16, ? 15, ĽS Naše Slovensko 12, OĽANO 9, SME RODINA 7, SMER - SD 5, SNS 3, MOST - HÍD 1. Proti: SMER - SD 2, MOST - HÍD 1, SME RODINA 1. Abstain: SMER - SD 35, SNS 9, ? 9, MOST - HÍD 8, SME RODINA 1, SaS 1
- Meaning: **Za** = a Yes vote backed sending the bill, which would add to Slovakia's 1986 abortion law, on to a second reading; **Proti** = a No vote opposed sending the bill, which would add to Slovakia's 1986 abortion law, on to a second reading. _(read by the free session judge)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for 7/1652: CitizenGO's position on 'Návrh skupiny poslancov Národnej rady Slovenskej republiky na vydanie zákona, ktorým sa dopĺňa zákon Slovenskej národnej rady č. 73/1986 Zb.' n
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for 7/1652: CitizenGO's position on 'Návrh skupiny poslancov))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `42998` in config/sk_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc sk --confirm 42998 --by 'Christopher Joyce'`

### 15. `58530` Vládny návrh zákona, ktorým sa mení a dopĺňa zákon č. 301/2005 Z. z. Trestný poriadok v znení neskorších predpisov a ktorým sa menia a dopĺň

- **Why first (65 points):** a vote on the whole text; watched bill 9/1439; near-unanimous (90-0, lower); meaning line ready; feeds brief sk-vladny-navrh-zakona-ktorym-sa-meni-a-doplna-zako-9-1439 (NOT READY until signed); recent.
- **When / result:** 2026-11-11; Národná rada; Návrh prešiel; Za 90, Proti 0, Abstain 60
- **On:** Vládny návrh zákona, ktorým sa mení a dopĺňa zákon č. 301/2005 Z. z. Trestný poriadok v znení neskorších predpisov a ktorým sa menia a dopĺňajú niektoré zákony
- **Area:** parental rights and education, marriage and family, surrogacy and embryology, migration, prostitution and trafficking
- Meaning: **Za** = to pass 9/1439 (Government bill amending the Criminal Procedure Code (Trestný poriadok) and other acts, delivered 27 August…) as a whole; **Proti** = against passing it. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for 9/1439: CitizenGO's position on 'Vládny návrh zákona, ktorým sa mení a dopĺňa zákon č. 301/2005 Z. z. Trestný poriadok v znení neskorších predpisov a ktorým sa menia a dopĺň' n
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for 9/1439: CitizenGO's position on 'Vládny návrh zákona, kt))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `58530` in config/sk_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc sk --confirm 58530 --by 'Christopher Joyce'`

### 16. `32792` Návrh poslanca Národnej rady Slovenskej republiky Branislava ŠKRIPEKA na vydanie zákona, ktorým sa mení a dopĺňa zákon č. 36/2005 Z. z. o ro

- **Why first (65 points):** a vote on the whole text; the last such vote on its bill; tier 1; split KDH, MOST-HÍD, SMER – SD (3 against their group); meaning line ready.
- **When / result:** 2013-09-24; Národná rada; Návrh neprešiel; Za 17, Proti 68, Abstain 52
- **On:** Návrh poslanca Národnej rady Slovenskej republiky Branislava ŠKRIPEKA na vydanie zákona, ktorým sa mení a dopĺňa zákon č. 36/2005 Z. z. o rodine a o zmene a doplnení niektorých zákonov v znení neskorš
- **Area:** marriage and family
- **Lobbies:** Za: OĽaNO 12, KDH 3, MOST-HÍD 1, SMER – SD 1. Proti: SMER – SD 46, ? 6, MOST-HÍD 5, SaS 5, SDKÚ – DS 5, KDH 1. Abstain: SMER – SD 30, KDH 8, SDKÚ – DS 4, MOST-HÍD 4, ? 3, OĽaNO 3
- Meaning: **Za** = za voted to send Škripek's bill amending the Family Act on to second reading; **Proti** = proti voted against sending Škripek's bill amending the Family Act on to second reading. _(read by the free session judge)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for 6/632: CitizenGO's position on 'Návrh poslanca Národnej rady Slovenskej republiky Branislava ŠKRIPEKA na vydanie zákona, ktorým sa mení a dopĺňa zákon č. 36/2005 Z. z. o ro' ne
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for 6/632: CitizenGO's position on 'Návrh poslanca Národnej ))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `32792` in config/sk_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc sk --confirm 32792 --by 'Christopher Joyce'`

### 17. `42995` Návrh poslanca Národnej rady Slovenskej republiky Richarda VAŠEČKU na vydanie zákona, ktorým sa mení a dopĺňa zákon Slovenskej národnej rady

- **Why first (64 points):** a vote on the whole text; the last such vote on its bill; tier 1; split SME RODINA, SMER - SD (6 against their group); meaning line ready.
- **When / result:** 2019-09-25; Národná rada; Návrh neprešiel; Za 45, Proti 29, Abstain 54
- **On:** Návrh poslanca Národnej rady Slovenskej republiky Richarda VAŠEČKU na vydanie zákona, ktorým sa mení a dopĺňa zákon Slovenskej národnej rady č. 73/1986 Zb. o umelom prerušení tehotenstva v znení nesko
- **Area:** abortion
- **Lobbies:** Za: ĽS Naše Slovensko 12, ? 9, SNS 8, OĽANO 6, SME RODINA 5, SMER - SD 4, MOST - HÍD 1. Proti: SaS 12, ? 9, SMER - SD 6, SME RODINA 2. Abstain: SMER - SD 33, MOST - HÍD 9, ? 6, SaS 2, SME RODINA 2, SNS 2
- Meaning: **Za** = voting for meant agreeing that Richard Vašečka's bill amending the 1986 abortion law should be debated in second reading; **Proti** = voting against meant refusing to let Richard Vašečka's bill amending the 1986 abortion law move on to second reading. _(read by the free session judge)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for 7/1580: CitizenGO's position on 'Návrh poslanca Národnej rady Slovenskej republiky Richarda VAŠEČKU na vydanie zákona, ktorým sa mení a dopĺňa zákon Slovenskej národnej rady' n
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for 7/1580: CitizenGO's position on 'Návrh poslanca Národnej))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `42995` in config/sk_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc sk --confirm 42995 --by 'Christopher Joyce'`

### 18. `31058` Návrh poslancov Národnej rady Slovenskej republiky Lucie NICHOLSONOVEJ, Juraja DROBU a Martina POLIAČIKA na vydanie zákona o registrovanom p

- **Why first (64 points):** a vote on the whole text; the last such vote on its bill; tier 1; split OĽaNO, SDKÚ – DS (6 against their group); meaning line ready.
- **When / result:** 2012-11-06; Národná rada; Návrh neprešiel; Za 14, Proti 94, Abstain 20
- **On:** Návrh poslancov Národnej rady Slovenskej republiky Lucie NICHOLSONOVEJ, Juraja DROBU a Martina POLIAČIKA na vydanie zákona o registrovanom partnerstve a o zmene a doplnení niektorých zákonov
- **Area:** marriage and family
- **Lobbies:** Za: SaS 6, OĽaNO 4, SDKÚ – DS 3, MOST-HÍD 1. Proti: SMER – SD 71, KDH 12, OĽaNO 7, SDKÚ – DS 2, ? 2. Abstain: SMER – SD 7, MOST-HÍD 7, SDKÚ – DS 3, OĽaNO 2, KDH 1
- Meaning: **Za** = yes meant backing the bill on registered partnerships going on to a second reading in the National Council; **Proti** = no meant refusing to let the bill on registered partnerships go on to a second reading. _(read by the free session judge)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for 6/208: CitizenGO's position on 'Návrh poslancov Národnej rady Slovenskej republiky Lucie NICHOLSONOVEJ, Juraja DROBU a Martina POLIAČIKA na vydanie zákona o registrovanom p' ne
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for 6/208: CitizenGO's position on 'Návrh poslancov Národnej))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `31058` in config/sk_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc sk --confirm 31058 --by 'Christopher Joyce'`

### 19. `49573` Návrh poslanca Národnej rady Slovenskej republiky Martina ČEPČEKA na vydanie zákona, ktorým sa mení a dopĺňa zákon Slovenskej národnej rady 

- **Why first (63 points):** a vote on the whole text; the last such vote on its bill; tier 1; split OĽANO, SME RODINA (5 against their group); meaning line ready.
- **When / result:** 2023-02-14; Národná rada; Návrh neprešiel; Za 24, Proti 42, Abstain 46
- **On:** Návrh poslanca Národnej rady Slovenskej republiky Martina ČEPČEKA na vydanie zákona, ktorým sa mení a dopĺňa zákon Slovenskej národnej rady č. 73/1986 Zb. o umelom prerušení tehotenstva v znení neskor
- **Area:** abortion
- **Lobbies:** Za: OĽANO 12, ? 10, SME RODINA 2. Proti: SaS 20, ? 14, SME RODINA 4, OĽANO 3, SMER - SD 1. Abstain: SMER - SD 15, ? 12, OĽANO 11, SME RODINA 8
- Meaning: **Za** = a Yes vote would have sent the bill amending the 1986 abortion law on to a second reading, a procedural step rather than final passage; **Proti** = a No vote opposed sending the bill amending the 1986 abortion law on to a second reading. _(read by the free session judge)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for 8/1369: CitizenGO's position on 'Návrh poslanca Národnej rady Slovenskej republiky Martina ČEPČEKA na vydanie zákona, ktorým sa mení a dopĺňa zákon Slovenskej národnej rady ' n
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for 8/1369: CitizenGO's position on 'Návrh poslanca Národnej))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `49573` in config/sk_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc sk --confirm 49573 --by 'Christopher Joyce'`

### 20. `48542` Návrh poslanca Národnej rady Slovenskej republiky Tomáša VALÁŠKA na vydanie zákona o životnom partnerstve a o zmene a doplnení niektorých zá

- **Why first (63 points):** a vote on the whole text; the last such vote on its bill; tier 1; split OĽANO, SME RODINA (5 against their group); meaning line ready.
- **When / result:** 2022-10-04; Národná rada; Návrh neprešiel; Za 31, Proti 53, Abstain 56
- **On:** Návrh poslanca Národnej rady Slovenskej republiky Tomáša VALÁŠKA na vydanie zákona o životnom partnerstve a o zmene a doplnení niektorých zákonov
- **Area:** marriage and family
- **Lobbies:** Za: SaS 20, ? 6, OĽANO 4, SME RODINA 1. Proti: OĽANO 28, ? 18, SME RODINA 5, SMER - SD 2. Abstain: SMER - SD 25, SME RODINA 11, ? 10, OĽANO 10
- Meaning: **Za** = voting Yes moved Tomáš Valášek's bill enacting a life partnership law, and amending other laws, on to second reading; **Proti** = voting No opposed moving that bill on to second reading, so it stayed at its first reading. _(read by the free session judge)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for 8/1124: CitizenGO's position on 'Návrh poslanca Národnej rady Slovenskej republiky Tomáša VALÁŠKA na vydanie zákona o životnom partnerstve a o zmene a doplnení niektorých zá' n
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for 8/1124: CitizenGO's position on 'Návrh poslanca Národnej))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `48542` in config/sk_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc sk --confirm 48542 --by 'Christopher Joyce'`

## By area (rank in the whole list)

- **abortion** (23 waiting): #1 `42996` 2019-09-25, 86 pts; #2 `50540` 2023-06-15, 83 pts; #3 `46134` 2021-06-29, 78 pts
- **sex-based rights** (7 waiting): #30 `43453` 2019-11-28, 58 pts; #36 `48666` 2022-10-18, 55 pts; #71 `48664` 2022-10-18, 24 pts
- **parental rights and education** (15 waiting): #6 `58641` 2026-12-02, 75 pts; #15 `58530` 2026-11-11, 65 pts; #55 `36390` 2015-09-29, 40 pts
- **free speech and civil liberties** (1 waiting): #119 `48152` 2022-06-16, -2 pts
- **religious freedom** (27 waiting): #8 `49722` 2023-03-17, 69 pts; #25 `38194` 2017-01-31, 62 pts; #33 `38074` 2016-11-30, 58 pts
- **marriage and family** (92 waiting): #6 `58641` 2026-12-02, 75 pts; #12 `30255` 2012-06-28, 67 pts; #13 `50560` 2023-06-15, 66 pts
- **surrogacy and embryology** (13 waiting): #6 `58641` 2026-12-02, 75 pts; #15 `58530` 2026-11-11, 65 pts; #68 `58631` 2026-12-02, 28 pts
- **migration** (13 waiting): #6 `58641` 2026-12-02, 75 pts; #15 `58530` 2026-11-11, 65 pts; #68 `58631` 2026-12-02, 28 pts
- **prostitution and trafficking** (14 waiting): #6 `58641` 2026-12-02, 75 pts; #15 `58530` 2026-11-11, 65 pts; #55 `36390` 2015-09-29, 40 pts

## How the points work

Kind of vote: whole text +30, motion to reject or inverted +25, amendment or article -10, procedure -30; the last such vote on its bill +10. Watched bill +15 (else tier 1 +5). Values already proposed +15. Margin within 5% +20, 10% +14, 20% +8; near-unanimous (smaller side under 5%) -15. Split groups +3 each (at most +15) and +1 per two members against their group (at most +10). Meaning line ready +10 (quoting the source +3). A campaign outcome +25, on a campaign's ground +10, feeding a brief +10. Within 90 days +15, a year +10, two years +5. Left for a person by Chris +40. No longer on our ground in the store -100. Collated-only readings (an area excluded from the 5CA) are not listed: they place nobody. Ties: newer first.

