# Hungary 5CA: readings to sign

Drafted by `tools/country_5ca.py` (src/country5ca.py) from the store's watched and tier-1 votes, by rules, never by a model. **Nothing here places anyone until it is confirmed**: automatically on Chris's delegation when every check passes (11 October 2026, `--auto-confirm`), otherwise by a named person. The Országgyűlés's own record through its W-API (since 20 October 2026); karzat's open data only where the W-API has not replaced a row.

**To amend any reading** (a signer for hu in `config/stance_signers.yaml`): `python3 tools/country_5ca.py --cc hu --amend KEY --yea N --nay N --by NAME --why "..."`, or `--take-out` instead of the values to put it out of play. An amended reading is never touched by the automation again.

**How to sign.** Tick `[x]` on each reading you accept as drafted, then run `python3 tools/country_5ca.py --cc hu --sign-from-doc --by NAME` (it sets `status: confirmed` with `confirmed_by` and `confirmed_on` in `config/hu_stance.yaml`). To change a value, edit the stance file first. A reading that needs reading has no box: write `yea:`/`nay:` in the stance file, set `status: draft`, then confirm it.

Counts: 0 proposed, 0 procedural (evidence only), 16 need reading, 18 confirmed (4 automatically).

## Needs reading (no box: write the values first)

- `2026.10.13.10:15:42` 2026-10-13 önálló indítvány elfogadva [final]: A vote on the whole text or the motion itself, but no bill direction is on file for H/638: CitizenGO's position on 'A Szuverenitásvédelmi Hivatal megszüntetéséhez kapcsolódó előirányzat-átcsoportosításról' needs a human 
  - Meaning: **Igen** = to pass the text “A Szuverenitásvédelmi Hivatal megszüntetéséhez kapcsolódó előirányzat-átcsoportosításról” as a whole; **Nem** = against passing it. _(by rule, from the vote's wording and the bill)_
- `2026.10.13.10:15:07` 2026-10-13 összegző módosító javaslat elfogadva [amendment]: An amendment, an article or one point ('összegző módosító javaslat elfogadva'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Igen** = to adopt the Legislative Committee's consolidated amendments to the text “A Szuverenitásvédelmi Hivatal megszüntetéséhez kapcsolódó előirányzat-átcsoportosításról”; **Nem** = against adopting it. _(by rule, from the vote's wording and the bill)_
- `2026.10.13.10:14:24` 2026-10-13 módosító javaslat fenntartása elutasítva [amendment]: An amendment, an article or one point ('módosító javaslat fenntartása elutasítva'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Igen** = to adopt a minority amendment (rejected in committee, kept to a vote by its author) to the text “A Szuverenitásvédelmi Hivatal megszüntetéséhez kapcsolódó előirányzat-átcsoportosításról”; **Nem** = against adopting it. _(by rule, from the vote's wording and the bill)_
- `2026.10.13.10:07:30` 2026-10-13 összegző módosító javaslat egyszerű többséget igénylő része elfogadva [amendment]: An amendment, an article or one point ('összegző módosító javaslat egyszerű többséget igénylő része elfogadva'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Igen** = to adopt the Legislative Committee's consolidated amendments to the text “Egyes törvényeknek a gyermekek jogainak és biztonságának megerősítését célzó módosításáról”; **Nem** = against adopting it. _(by rule, from the vote's wording and the bill)_
- `2026.10.13.10:06:52` 2026-10-13 összegző módosító javaslat minősített többséget igénylő része elfogadva [amendment]: An amendment, an article or one point ('összegző módosító javaslat minősített többséget igénylő része elfogadva'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Igen** = to adopt the Legislative Committee's consolidated amendments (the part needing a two-thirds majority) to the text “Egyes törvényeknek a gyermekek jogainak és biztonságának megerősítését célzó módosításáról”; **Nem** = against adopting it. _(by rule, from the vote's wording and the bill)_
- `2026.10.13.10:05:21` 2026-10-13 módosító javaslat fenntartása elutasítva [amendment]: An amendment, an article or one point ('módosító javaslat fenntartása elutasítva'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Igen** = to adopt a minority amendment (rejected in committee, kept to a vote by its author) to the text “Egyes törvényeknek a gyermekek jogainak és biztonságának megerősítését célzó módosításáról”; **Nem** = against adopting it. _(by rule, from the vote's wording and the bill)_
- `2026.10.13.10:03:57` 2026-10-13 módosító javaslat fenntartása elutasítva [amendment]: An amendment, an article or one point ('módosító javaslat fenntartása elutasítva'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Igen** = to adopt a minority amendment (rejected in committee, kept to a vote by its author) to the text “Egyes törvényeknek a gyermekek jogainak és biztonságának megerősítését célzó módosításáról”; **Nem** = against adopting it. _(by rule, from the vote's wording and the bill)_
- `2026.09.15.09:54:08` 2026-09-15 összegző módosító javaslat elfogadva [amendment]: An amendment, an article or one point ('összegző módosító javaslat elfogadva'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Igen** = to adopt the Legislative Committee's consolidated amendments to the text “Az elmúlt rendszer titkosszolgálati tevékenységének teljes körű feltárásáról és az…”; **Nem** = against adopting it. _(by rule, from the vote's wording and the bill)_
- `2026.08.11.09:42:02` 2026-08-11 összegző módosító javaslat elfogadva [amendment]: An amendment, an article or one point ('összegző módosító javaslat elfogadva'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Igen** = to adopt the Legislative Committee's consolidated amendments to the text “Egyes egészségügyi adatkezelést érintő törvények módosításáról”; **Nem** = against adopting it. _(by rule, from the vote's wording and the bill)_
- `2026.06.30.10:43:59` 2026-06-30 összegző módosító javaslat elfogadva [amendment]: An amendment, an article or one point ('összegző módosító javaslat elfogadva'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - **Read, side unclear:** Official motion text on parlament.hu could not be read because the site showed a bot check, so the amendment content is unknown.
  - Meaning: **Igen** = to adopt the Legislative Committee's consolidated amendments to T/123 (Abolishes the Sovereignty Protection Office; enacted as Act XXIV of 2026); **Nem** = against adopting it. _(by rule, from the vote's wording and the bill)_
- `2026.06.23.10:42:51` 2026-06-23 összegző módosító javaslat egyszerű többséget igénylő része elfogadva [amendment]: An amendment, an article or one point ('összegző módosító javaslat egyszerű többséget igénylő része elfogadva'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - **Read, side unclear:** Official motion text on parlament.hu could not be read because the site showed a bot check, so the amendment content is unknown.
  - Meaning: **Igen** = to adopt the Legislative Committee's consolidated amendments to T/122 (Hate-inciting political advertising; enacted as Act XX of 2026); **Nem** = against adopting it. _(by rule, from the vote's wording and the bill)_
- `2026.06.23.10:42:16` 2026-06-23 összegző módosító javaslat minősített többséget igénylő része elfogadva [amendment]: An amendment, an article or one point ('összegző módosító javaslat minősített többséget igénylő része elfogadva'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - **Read, side unclear:** Official motion text on parlament.hu could not be read because the site showed a bot check, so the amendment content is unknown.
  - Meaning: **Igen** = to adopt the Legislative Committee's consolidated amendments (the part needing a two-thirds majority) to T/122 (Hate-inciting political advertising; enacted as Act XX of 2026); **Nem** = against adopting it. _(by rule, from the vote's wording and the bill)_
- `2026.06.23.10:41:26` 2026-06-23 módosító javaslat fenntartása elutasítva [amendment]: An amendment, an article or one point ('módosító javaslat fenntartása elutasítva'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - **Read, side unclear:** Official motion text on parlament.hu could not be read because the site showed a bot check, so the amendment content is unknown.
  - Meaning: **Igen** = to adopt a minority amendment (rejected in committee, kept to a vote by its author) to T/122 (Hate-inciting political advertising; enacted as Act XX of 2026); **Nem** = against adopting it. _(by rule, from the vote's wording and the bill)_
- `2026.06.23.10:40:39` 2026-06-23 túlterjeszkedő módosító javaslat elfogadva [amendment]: An amendment, an article or one point ('túlterjeszkedő módosító javaslat elfogadva'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - **Read, side unclear:** Official motion text on parlament.hu could not be read because the site showed a bot check, so the amendment content is unknown.
  - Meaning: **Igen** = to adopt the amendment, going beyond the scope of the bill, to the bill on curbing hate-inciting political advertising; **Nem** = to reject that amendment, leaving the bill on hate-inciting political advertising as it stood without it. _(read by the free session judge)_
- `2026.06.23.10:40:01` 2026-06-23 bizottsági javaslat túlterjeszkedő módosító javaslat tárgyalására elfogadva [amendment]: An amendment, an article or one point ('bizottsági javaslat túlterjeszkedő módosító javaslat tárgyalására elfogadva'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - **Read, side unclear:** Official motion text on parlament.hu could not be read because the site showed a bot check, so the amendment content is unknown.
  - Meaning: **Igen** = to accept the committee's proposal to debate an amendment that goes beyond the scope of the bill on curbing hate-inciting political advertising; **Nem** = to reject the committee's proposal to debate the amendment that goes beyond the scope of the political advertising bill. _(read by the free session judge)_
- `2026.06.23.10:39:06` 2026-06-23 túlterjeszkedő módosító javaslat szabályszerű [amendment]: An amendment, an article or one point ('túlterjeszkedő módosító javaslat szabályszerű'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - **Read, side unclear:** Official motion text on parlament.hu could not be read because the site showed a bot check, so the amendment content is unknown.
  - Meaning: **Igen** = to rule that an amendment going beyond the scope of the bill on curbing hate-inciting political advertising was in order under parliamentary procedure; **Nem** = to rule that the amendment going beyond the scope of the political advertising bill was not in order under parliamentary procedure. _(read by the free session judge)_

## Confirmed

### [x] `2026.09.14.16:17:27` Országgyűlés az interpellációs választ elfogadta

- out of play: A timing question on the doubled family allowance, which both sides back: the vote says nothing about our ground.; confirmed by Christopher Joyce on 2026-10-28

### [x] `2026.07.13.18:19:08` önálló indítvány minősített többséget igénylő része elfogadva

- out of play: No CitizenGO stake (Chris, 12 Oct 2026): Institutional omnibus; no direct 5CA change reported; confirmed by Christopher Joyce on 2026-10-12
- Meaning: **Igen** = to pass T/324 (Seventeenth amendment to the Fundamental Law; passed 13 July 2026 (139-6, two-thirds of all MPs needed)…) as a whole; **Nem** = against passing it. _(by rule, from the vote's wording and the bill)_

### [x] `2026.07.13.18:18:22` összegző módosító javaslat minősített többséget igénylő része elfogadva

- out of play: No CitizenGO stake (Chris, 12 Oct 2026): Institutional omnibus; no direct 5CA change reported; confirmed by Christopher Joyce on 2026-10-12
- Meaning: **Igen** = to adopt the Legislative Committee's consolidated amendments (the part needing a two-thirds majority) to T/324 (Seventeenth amendment to the Fundamental Law; passed 13 July 2026 (139-6, two-thirds of all MPs needed)…); **Nem** = against adopting it. _(by rule, from the vote's wording and the bill)_

### [x] `2026.07.13.18:17:32` módosító javaslat fenntartása elutasítva

- out of play: No CitizenGO stake (Chris, 12 Oct 2026): Institutional omnibus; no direct 5CA change reported; confirmed by Christopher Joyce on 2026-10-12
- Meaning: **Igen** = to adopt a minority amendment (rejected in committee, kept to a vote by its author) to T/324 (Seventeenth amendment to the Fundamental Law; passed 13 July 2026 (139-6, two-thirds of all MPs needed)…); **Nem** = against adopting it. _(by rule, from the vote's wording and the bill)_

### [x] `2026.07.13.18:16:48` módosító javaslat fenntartása elutasítva

- out of play: No CitizenGO stake (Chris, 12 Oct 2026): Institutional omnibus; no direct 5CA change reported; confirmed by Christopher Joyce on 2026-10-12
- Meaning: **Igen** = to adopt a minority amendment (rejected in committee, kept to a vote by its author) to T/324 (Seventeenth amendment to the Fundamental Law; passed 13 July 2026 (139-6, two-thirds of all MPs needed)…); **Nem** = against adopting it. _(by rule, from the vote's wording and the bill)_

### [x] `2026.07.13.18:16:02` módosító javaslat fenntartása elutasítva

- out of play: No CitizenGO stake (Chris, 12 Oct 2026): Institutional omnibus; no direct 5CA change reported; confirmed by Christopher Joyce on 2026-10-12
- Meaning: **Igen** = to adopt a minority amendment (rejected in committee, kept to a vote by its author) to T/324 (Seventeenth amendment to the Fundamental Law; passed 13 July 2026 (139-6, two-thirds of all MPs needed)…); **Nem** = against adopting it. _(by rule, from the vote's wording and the bill)_

### [x] `2026.07.06.14:22:31` sürgősségi javaslat elfogadva

- out of play: No CitizenGO stake (Chris, 12 Oct 2026): Institutional omnibus; no direct 5CA change reported; confirmed by Christopher Joyce on 2026-10-12
- Meaning: **Igen** = to speed up the handling of T/324 (Seventeenth amendment to the Fundamental Law; passed 13 July 2026 (139-6, two-thirds of all MPs needed)…) (urgency or a shorter deadline); **Nem** = against speeding it up. _(by rule, from the vote's wording and the bill)_

### [x] `2026.06.30.10:45:32` önálló indítvány egyszerű többséget igénylő része elfogadva

- Igen +2 / Nem -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Igen** = to pass T/123 (Abolishes the Sovereignty Protection Office; enacted as Act XXIV of 2026) as a whole; **Nem** = against passing it. _(by rule, from the vote's wording and the bill)_

### [x] `2026.06.30.10:44:57` önálló indítvány minősített többséget igénylő része elfogadva

- Igen +2 / Nem -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Igen** = to pass T/123 (Abolishes the Sovereignty Protection Office; enacted as Act XXIV of 2026) as a whole; **Nem** = against passing it. _(by rule, from the vote's wording and the bill)_

### [x] `2026.06.23.10:44:38` önálló indítvány egyszerű többséget igénylő része elfogadva

- Igen -2 / Nem +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Igen** = to pass T/122 (Hate-inciting political advertising; enacted as Act XX of 2026) as a whole; **Nem** = against passing it. _(by rule, from the vote's wording and the bill)_

### [x] `2026.06.23.10:44:01` önálló indítvány minősített többséget igénylő része elfogadva

- Igen -2 / Nem +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Igen** = to pass T/122 (Hate-inciting political advertising; enacted as Act XX of 2026) as a whole; **Nem** = against passing it. _(by rule, from the vote's wording and the bill)_

### [x] `2026.06.22.16:43:58` Országgyűlés az interpellációs választ elfogadta

- out of play: A migration interpellation (area 11): migration is never scored (settled positions, area 11 none).; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Igen** = to accept the government's answer to a parliamentary question asking whether it rejects the migration demands of Amnesty International and the Helsinki Committee; **Nem** = to reject the government's answer to the parliamentary question on the migration demands of Amnesty International and the Helsinki Committee. _(read by the free session judge)_

### [x] `2026.06.22.16:07:12` Országgyűlés az interpellációs választ elfogadta

- Igen -1 / Nem +1; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Igen** = to accept the government's answer to a parliamentary question asking whether it will make the abortion pill accessible; **Nem** = to reject the government's answer to the parliamentary question on making the abortion pill accessible. _(read by the free session judge)_

### [x] `2026.06.15.17:20:04` önálló indítvány minősített többséget igénylő része elfogadva

- out of play: No CitizenGO stake (Chris, 12 Oct 2026): Institutional omnibus; no direct 5CA change reported; confirmed by Christopher Joyce on 2026-10-12
- Meaning: **Igen** = to pass T/51 (Sixteenth amendment to the Fundamental Law; passed 15 June 2026 (135-50-6, two-thirds of all MPs needed)…) as a whole; **Nem** = against passing it. _(by rule, from the vote's wording and the bill)_

### [x] `2026.06.15.17:19:04` összegző módosító javaslat minősített többséget igénylő része elfogadva

- out of play: No CitizenGO stake (Chris, 12 Oct 2026): Institutional omnibus; no direct 5CA change reported; confirmed by Christopher Joyce on 2026-10-12
- Meaning: **Igen** = to adopt the Legislative Committee's consolidated amendments (the part needing a two-thirds majority) to T/51 (Sixteenth amendment to the Fundamental Law; passed 15 June 2026 (135-50-6, two-thirds of all MPs needed)…); **Nem** = against adopting it. _(by rule, from the vote's wording and the bill)_

### [x] `2026.06.08.16:04:34` Országgyűlés az interpellációs választ elfogadta

- Igen -1 / Nem +1; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Igen** = to accept the government's answer to a parliamentary question asking what the Tisza government thinks about same-sex marriage; **Nem** = to reject the government's answer to the parliamentary question on its view of same-sex marriage. _(read by the free session judge)_

### [x] `2026.06.01.16:02:22` Országgyűlés az interpellációs választ elfogadta

- Igen -1 / Nem +1; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Igen** = to accept the government's answer to a parliamentary question asking who will protect parents' rights in their children's sex education; **Nem** = to reject the government's answer to the parliamentary question on protecting parents' rights in children's sex education. _(read by the free session judge)_

### [x] `2026.05.26.15:52:39` Országgyűlés az interpellációs választ elfogadta

- out of play: A migration interpellation (area 11): migration is never scored (settled positions, area 11 none).; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Igen** = to accept the government's answer to a parliamentary question asking what its plan is regarding the EU Migration Pact; **Nem** = to reject the government's answer to the parliamentary question on its plan regarding the EU Migration Pact. _(read by the free session judge)_

## Bill directions on file (inputs to the drafts; they place nobody)

- `T/122` against: Hate-inciting political advertising; enacted as Act XX of 2026. (confirmed)
- `T/294` with: Bans symbols 'referring to sexual and gender orientations' (the rainbow-flag ban). Not in the gazette by 9 October 2026. (confirmed)
- `T/123` with: Abolishes the Sovereignty Protection Office set up in 2023 to investigate foreign-funded NGOs and media; passing it removes a tool for surveilling civil society and campaigners. (confirmed)

