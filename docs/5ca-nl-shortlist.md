# Netherlands 5CA: sign these first

Written by `tools/country_5ca.py --shortlist` (src/shortlist5ca.py) on 2026-10-18, by rules, no AI call. **This list confirms nothing.** It ranks the 257 readings waiting in `config/nl_stance.yaml` (5 proposed, 9 procedural, 243 need reading) so a signer starts with the votes that matter most: the decisive votes on watched bills, close margins, split groups, votes with a meaning line, votes feeding a campaign or a brief, recent first; procedural, near-unanimous and amendment-level votes sink. Read each item (the full reading is in `docs/5ca-nl-readings.md`), then run its command. The full rules are at the end.

The commands sign as **Christopher Joyce**. `--confirm` refuses anyone not named in `config/stance_signers.yaml` (Chris signs for every country) and any reading that still needs reading.

**All the proposed ones below in one go**, once each is read and agreed (leave out any you do not accept):

    python3 tools/country_5ca.py --cc nl --confirm 6635723a-e3cc-4550-a6b8-6b46bff4d84d ba6e2dfc-ab90-47d3-b071-a2238a16ea94 2d5c9c42-272a-4de5-b34d-81ca4306fd86 5416a403-cc30-48f3-a092-b9781ce6b303 714640ac-f7b8-4297-8f79-6d1c16cf5b93 --by 'Christopher Joyce'

## Top 20

### 1. `1f870bad-d142-455d-8fb2-7e99a5db09e3` Motie: Motie van de leden Bikker en Diederik van Dijk over voorkomen dat Nederlandse kennis en technologie over kiembaanmodificatie worden i

- **Why first (95 points):** a vote on the whole text; the last such vote on its bill; watched bill 36416; close: 72-70; meaning line ready; this year.
- **When / result:** 2025-12-09; Tweede Kamer; Aangenomen. (72-70); Voor 72, Tegen 70
- **On:** ["Voorstel van wet van de leden Paternotte en Bevers tot wijziging van de Embryowet in verband met de afschaffing van het tijdelijk verbod op het doen ontstaan van embryo’s voor wetenschappelijk onder
- **Area:** surrogacy and embryology
- **Lobbies:** Voor: PVV 25, CDA 17, JA21 9, FVD 7, BBB 4, ChristenUnie 3, DENK 3, 50PLUS 2, SGP 2. Tegen: D66 25, VVD 20, GroenLinks-PvdA 19, SP 3, PvdD 2, Volt 1
- Meaning: **Voor** = to adopt the motion 36416 (Initiative bill (Paternotte, Bevers) lifting the temporary ban on creating embryos for research); **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: A motion tabled in the dossier of 36416 (against): its own text decides which side is ours, not the bill's direction. Read it, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (A motion tabled in the dossier of 36416 (against): its own text decides which side is ours, not the bill's direction. Read it, then write ye))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `1f870bad-d142-455d-8fb2-7e99a5db09e3` in config/nl_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc nl --confirm 1f870bad-d142-455d-8fb2-7e99a5db09e3 --by 'Christopher Joyce'`

### 2. `6635723a-e3cc-4550-a6b8-6b46bff4d84d` Motie: Motie van het lid Bikker over in Europees verband zicht houden op internationale ontwikkelingen op het terrein van embryo-onderzoek

- **Why first (75 points):** a vote on the whole text; the last such vote on its bill; watched bill 36677; values proposed: one tick to sign; near-unanimous (150-0, lower); meaning line ready; this year.
- **When / result:** 2026-06-02; Tweede Kamer; Aangenomen.; Voor 150, Tegen 0
- **On:** ["Wijziging van de Embryowet naar aanleiding van de derde wetsevaluatie"]
- **Area:** surrogacy and embryology
- **Lobbies:** Voor: VVD 31, D66 29, CDA 20, PVV 19, FVD 10, JA21 9, Groep Markuszower 7, BBB 3, ChristenUnie 3, DENK 3, PvdD 3, SGP 3, SP 3, 50PLUS 2, GroenLinks-PvdA 1, Volt 1 (counts include members DERIVED from their group's vote, X5)
- Meaning: **Voor** = to adopt the motion 36677 (the vehicle for amendments on creating embryos and on IVG gametes (17 matched items this Kamer)); **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- **Proposed:** Voor +2, Tegen -2
  - Voted Voor on 2026Z10359 (Asks the government to monitor international developments in embryo research in the EU, a ): for passing it, with CitizenGO's position.
- **Auto-check:** left for a person: not placeable (unanimous (Voor 150, Tegen 0): it tells nobody apart)
- **Sign:** `python3 tools/country_5ca.py --cc nl --confirm 6635723a-e3cc-4550-a6b8-6b46bff4d84d --by 'Christopher Joyce'`

### 3. `ba6e2dfc-ab90-47d3-b071-a2238a16ea94` Motie: Motie van het lid Bikker over een ethische reflectie door de Gezondheidsraad op nieuwe technieken om een embryo tot stand te brengen

- **Why first (75 points):** a vote on the whole text; the last such vote on its bill; watched bill 36677; values proposed: one tick to sign; near-unanimous (150-0, lower); meaning line ready; this year.
- **When / result:** 2026-06-02; Tweede Kamer; Aangenomen.; Voor 150, Tegen 0
- **On:** ["Wijziging van de Embryowet naar aanleiding van de derde wetsevaluatie"]
- **Area:** surrogacy and embryology
- **Lobbies:** Voor: VVD 31, D66 29, CDA 20, PVV 19, FVD 10, JA21 9, Groep Markuszower 7, BBB 3, ChristenUnie 3, DENK 3, PvdD 3, SGP 3, SP 3, 50PLUS 2, GroenLinks-PvdA 1, Volt 1 (counts include members DERIVED from their group's vote, X5)
- Meaning: **Voor** = to adopt the motion 36677 (the vehicle for amendments on creating embryos and on IVG gametes (17 matched items this Kamer)); **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- **Proposed:** Voor +2, Tegen -2
  - Voted Voor on 2026Z10356 (Asks the Health Council for an ethical reflection on new techniques for creating embryos, ): for passing it, with CitizenGO's position.
- **Auto-check:** left for a person: not placeable (unanimous (Voor 150, Tegen 0): it tells nobody apart)
- **Sign:** `python3 tools/country_5ca.py --cc nl --confirm ba6e2dfc-ab90-47d3-b071-a2238a16ea94 --by 'Christopher Joyce'`

### 4. `308c6fcb-4a64-424f-9e9f-eb6f13eae1d5` Motie: Motie van het lid Diederik van Dijk over de maatschappelijke dialoog over (on)vruchtbaarheid bevorderen

- **Why first (75 points):** a vote on the whole text; the last such vote on its bill; watched bill 36416; meaning line ready; this year.
- **When / result:** 2025-12-09; Tweede Kamer; Verworpen.; Voor 43, Tegen 107
- **On:** ["Voorstel van wet van de leden Paternotte en Bevers tot wijziging van de Embryowet in verband met de afschaffing van het tijdelijk verbod op het doen ontstaan van embryo’s voor wetenschappelijk onder
- **Area:** surrogacy and embryology
- **Lobbies:** Voor: PVV 19, FVD 10, BBB 3, ChristenUnie 3, SGP 3. Tegen: VVD 31, D66 29, CDA 20, JA21 9, DENK 3, PvdD 3, SP 3, 50PLUS 2, GroenLinks-PvdA 1, Volt 1 (counts include members DERIVED from their group's vote, X5)
- Meaning: **Voor** = to adopt the motion 36416 (Initiative bill (Paternotte, Bevers) lifting the temporary ban on creating embryos for research); **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: A motion tabled in the dossier of 36416 (against): its own text decides which side is ours, not the bill's direction. Read it, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (A motion tabled in the dossier of 36416 (against): its own text decides which side is ours, not the bill's direction. Read it, then write ye))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `308c6fcb-4a64-424f-9e9f-eb6f13eae1d5` in config/nl_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc nl --confirm 308c6fcb-4a64-424f-9e9f-eb6f13eae1d5 --by 'Christopher Joyce'`

### 5. `450c9b10-7f4f-45a0-80b2-23889bdffe3a` Motie: Motie van het lid Krul c.s. over onderzoek naar alternatieven van onderzoek met speciaal daarvoor gekweekte embryo's langjarig door l

- **Why first (75 points):** a vote on the whole text; the last such vote on its bill; watched bill 36416; meaning line ready; this year.
- **When / result:** 2025-12-09; Tweede Kamer; Aangenomen.; Voor 127, Tegen 23
- **On:** ["Voorstel van wet van de leden Paternotte en Bevers tot wijziging van de Embryowet in verband met de afschaffing van het tijdelijk verbod op het doen ontstaan van embryo’s voor wetenschappelijk onder
- **Area:** surrogacy and embryology
- **Lobbies:** Voor: VVD 31, D66 29, CDA 20, PVV 19, FVD 10, JA21 9, BBB 3, ChristenUnie 3, DENK 3, SGP 3, SP 3, 50PLUS 2, Volt 1. Tegen: PvdD 3, GroenLinks-PvdA 1 (counts include members DERIVED from their group's vote, X5)
- Meaning: **Voor** = to adopt the motion 36416 (Initiative bill (Paternotte, Bevers) lifting the temporary ban on creating embryos for research); **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: A motion tabled in the dossier of 36416 (against): its own text decides which side is ours, not the bill's direction. Read it, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (A motion tabled in the dossier of 36416 (against): its own text decides which side is ours, not the bill's direction. Read it, then write ye))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `450c9b10-7f4f-45a0-80b2-23889bdffe3a` in config/nl_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc nl --confirm 450c9b10-7f4f-45a0-80b2-23889bdffe3a --by 'Christopher Joyce'`

### 6. `73100562-d9b8-4e0f-bf4f-5c1e04414d1e` Motie: Motie van het lid Stultiens over de academische vrijheid beter in de wet borgen

- **Why first (73 points):** a vote on the whole text; the last such vote on its bill; tier 1; close: 72-78; meaning line quotes the source.
- **When / result:** 2025-10-02; Tweede Kamer; Verworpen.; Voor 72, Tegen 78
- **On:** ["Hoger Onderwijs-, Onderzoek- en Wetenschapsbeleid"]
- **Area:** free speech and civil liberties
- **Lobbies:** Voor: D66 40, NSC 28, GroenLinks-PvdA 26, SP 17, ChristenUnie 10, PvdD 8, DENK 6, FVD 4, Volt 3. Tegen: VVD 75, PVV 44, CDA 25, BBB 9, SGP 5, JA21 3 (counts include members DERIVED from their group's vote, X5)
- Meaning: **Voor** = to adopt the motion “Motie: Motie van het lid Stultiens over de academische vrijheid beter in de wet borgen”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for 2025Z18358, 31288: CitizenGO's position on '["Hoger Onderwijs-, Onderzoek- en Wetenschapsbeleid"]' needs a human reading. Add a `bill_directions` line or write yea/nay here.
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for 2025Z18358, 31288: CitizenGO's position on '["Hoger Onde))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `73100562-d9b8-4e0f-bf4f-5c1e04414d1e` in config/nl_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc nl --confirm 73100562-d9b8-4e0f-bf4f-5c1e04414d1e --by 'Christopher Joyce'`

### 7. `a10da565-7bff-462b-b35a-ed56b6964187` Motie: Gewijzigde motie van het lid Stoffer c.s. over zich actief verzetten tegen pogingen om abortus als mensenrecht op te nemen in Europes

- **Why first (73 points):** a vote on the whole text; the last such vote on its bill; tier 1; close: 77-73; meaning line quotes the source.
- **When / result:** 2025-10-02; Tweede Kamer; Aangenomen.; Voor 77, Tegen 73
- **On:** ["Initiatiefnota van de leden Sjoerdsma en Paulusma over toegang tot abortus is een mensenrecht"]
- **Area:** abortion
- **Lobbies:** Voor: PVV 44, NSC 28, ChristenUnie 10, BBB 9, DENK 6, SGP 5, FVD 4, JA21 3. Tegen: VVD 75, D66 40, GroenLinks-PvdA 26, CDA 25, SP 17, PvdD 8, Volt 3 (counts include members DERIVED from their group's vote, X5)
- Meaning: **Voor** = to adopt the motion “Motie: Gewijzigde motie van het lid Stoffer c.s. over zich actief verzetten tegen…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for 2025Z18595, 36247: CitizenGO's position on '["Initiatiefnota van de leden Sjoerdsma en Paulusma over toegang tot abortus is een mensenrecht"]' needs a human reading. Add a `bil
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for 2025Z18595, 36247: CitizenGO's position on '["Initiatief))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `a10da565-7bff-462b-b35a-ed56b6964187` in config/nl_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc nl --confirm a10da565-7bff-462b-b35a-ed56b6964187 --by 'Christopher Joyce'`

### 8. `51d3baff-36c4-400d-9f29-63a4093fe338` Motie: Motie van het lid Hirsch c.s. over het weer voeren van een feministisch buitenlandbeleid

- **Why first (73 points):** a vote on the whole text; the last such vote on its bill; tier 1; close: 71-76; meaning line quotes the source.
- **When / result:** 2025-09-23; Tweede Kamer; Verworpen.; Voor 71, Tegen 76
- **On:** ["Initiatiefnota van de leden Sjoerdsma en Paulusma over toegang tot abortus is een mensenrecht"]
- **Area:** abortion
- **Lobbies:** Voor: D66 40, NSC 28, GroenLinks-PvdA 26, CDA 25, SP 17, PvdD 8, DENK 6, Volt 3. Tegen: VVD 75, PVV 44, ChristenUnie 10, BBB 9, SGP 5, JA21 3 (counts include members DERIVED from their group's vote, X5)
- Meaning: **Voor** = to adopt the motion “Motie: Motie van het lid Hirsch c.s. over het weer voeren van een feministisch…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for 2025Z16327, 36247: CitizenGO's position on '["Initiatiefnota van de leden Sjoerdsma en Paulusma over toegang tot abortus is een mensenrecht"]' needs a human reading. Add a `bil
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for 2025Z16327, 36247: CitizenGO's position on '["Initiatief))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `51d3baff-36c4-400d-9f29-63a4093fe338` in config/nl_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc nl --confirm 51d3baff-36c4-400d-9f29-63a4093fe338 --by 'Christopher Joyce'`

### 9. `7b2e845b-de2b-4937-8c05-74c986771f12` Motie: Motie van het lid Boomsma c.s. over een commissie van wijzen aanstellen voor advies over euthanasie bij mensen tot 30 jaar die ernsti

- **Why first (73 points):** a vote on the whole text; the last such vote on its bill; tier 1; close: 73-76; meaning line quotes the source.
- **When / result:** 2025-06-25; Tweede Kamer; Verworpen.; Voor 73, Tegen 76
- **On:** ["Initiatiefnota van het lid De Korte over een kritische reflectie op euthanasie bij psychisch lijden van jonge mensen"]
- **Area:** assisted dying
- **Lobbies:** Voor: PVV 44, NSC 29, CDA 25, ChristenUnie 10, DENK 6, SGP 5, FVD 4. Tegen: VVD 74, D66 40, GroenLinks-PvdA 26, SP 17, BBB 9, PvdD 8, JA21 3, Volt 3 (counts include members DERIVED from their group's vote, X5)
- Meaning: **Voor** = to adopt the motion “Motie: Motie van het lid Boomsma c.s. over een commissie van wijzen aanstellen voor…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for 2025Z12326, 36624: CitizenGO's position on '["Initiatiefnota van het lid De Korte over een kritische reflectie op euthanasie bij psychisch lijden van jonge mensen"]' needs a hu
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for 2025Z12326, 36624: CitizenGO's position on '["Initiatief))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `7b2e845b-de2b-4937-8c05-74c986771f12` in config/nl_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc nl --confirm 7b2e845b-de2b-4937-8c05-74c986771f12 --by 'Christopher Joyce'`

### 10. `938d68a1-0f16-44bf-bcc0-f6e4a9a7c9da` Motie: Motie van de leden Bikker en Diederik van Dijk over een noodventiel in de Wet toetsing levensbeëindiging op verzoek en hulp bij zelfd

- **Why first (73 points):** a vote on the whole text; the last such vote on its bill; tier 1; close: 75-74; meaning line quotes the source.
- **When / result:** 2025-06-25; Tweede Kamer; Aangenomen.; Voor 75, Tegen 74
- **On:** ["Initiatiefnota van het lid De Korte over een kritische reflectie op euthanasie bij psychisch lijden van jonge mensen"]
- **Area:** assisted dying
- **Lobbies:** Voor: PVV 44, NSC 29, ChristenUnie 10, BBB 9, DENK 6, SGP 5, FVD 4. Tegen: VVD 74, D66 40, GroenLinks-PvdA 26, CDA 25, SP 17, PvdD 8, JA21 3, Volt 3 (counts include members DERIVED from their group's vote, X5)
- Meaning: **Voor** = to adopt the motion “Motie: Motie van de leden Bikker en Diederik van Dijk over een noodventiel in de Wet…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for 2025Z12329, 36624: CitizenGO's position on '["Initiatiefnota van het lid De Korte over een kritische reflectie op euthanasie bij psychisch lijden van jonge mensen"]' needs a hu
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for 2025Z12329, 36624: CitizenGO's position on '["Initiatief))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `938d68a1-0f16-44bf-bcc0-f6e4a9a7c9da` in config/nl_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc nl --confirm 938d68a1-0f16-44bf-bcc0-f6e4a9a7c9da --by 'Christopher Joyce'`

### 11. `322b18a0-a79f-48cf-be0c-f0b7f906190a` Motie: Motie van het lid Sneller over wetteksten en beleidsregels zo formuleren dat ze alvast geschikt zijn voor meerouderschap en meerouder

- **Why first (73 points):** a vote on the whole text; the last such vote on its bill; tier 1; close: 73-77; meaning line quotes the source.
- **When / result:** 2025-04-08; Tweede Kamer; Verworpen.; Voor 73, Tegen 77
- **On:** ["Personen- en familierecht"]
- **Area:** marriage and family
- **Lobbies:** Voor: VVD 73, D66 40, GroenLinks-PvdA 26, CDA 25, SP 17, PvdD 8, Volt 3. Tegen: PVV 44, NSC 29, ChristenUnie 10, BBB 9, DENK 6, SGP 5, FVD 4, JA21 3 (counts include members DERIVED from their group's vote, X5)
- Meaning: **Voor** = to adopt the motion “Motie: Motie van het lid Sneller over wetteksten en beleidsregels zo formuleren dat ze…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for 2025Z06461, 33836: CitizenGO's position on '["Personen- en familierecht"]' needs a human reading. Add a `bill_directions` line or write yea/nay here.
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for 2025Z06461, 33836: CitizenGO's position on '["Personen- ))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `322b18a0-a79f-48cf-be0c-f0b7f906190a` in config/nl_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc nl --confirm 322b18a0-a79f-48cf-be0c-f0b7f906190a --by 'Christopher Joyce'`

### 12. `ff2cae4f-93fc-4282-b7d6-57c6c28da409` Motie: Motie van het lid Hijink over abortuszorg in het ziekenhuis vrijstellen van het eigen risico

- **Why first (73 points):** a vote on the whole text; the last such vote on its bill; watched bill 35737; contested: 62-88; meaning line ready.
- **When / result:** 2022-02-10; Tweede Kamer; Verworpen.; Voor 62, Tegen 88
- **On:** ["Voorstel van wet van de leden Paternotte, Kuiken, Ellemeet en Tellegen tot wijziging van Wet afbreking zwangerschap in verband met het afschaffen van de verplichte minimale beraadtermijn voor de afb
- **Area:** abortion
- **Lobbies:** Voor: PVV 37, GroenLinks 15, SP 15, PvdA 12, BBB 8, PvdD 7, DENK 4, JA21 3, Volt 3, BIJ1 1, Fractie Den Haan 1. Tegen: VVD 69, D66 36, CDA 24, ChristenUnie 10, FVD 5, Groep Van Haga 3, SGP 3 (counts include members DERIVED from their group's vote, X5)
- Meaning: **Voor** = to adopt the motion 35737 (Initiative bill abolishing the compulsory minimum reflection period (beraadtermijn) for abortion); **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: A motion tabled in the dossier of 35737 (against): its own text decides which side is ours, not the bill's direction. Read it, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (A motion tabled in the dossier of 35737 (against): its own text decides which side is ours, not the bill's direction. Read it, then write ye))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `ff2cae4f-93fc-4282-b7d6-57c6c28da409` in config/nl_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc nl --confirm ff2cae4f-93fc-4282-b7d6-57c6c28da409 --by 'Christopher Joyce'`

### 13. `3f35abc6-e420-4a10-bee1-7cc687a1eed7` Motie: Motie van het lid Diederik van Dijk c.s. over het onderzoeken van de situatie van Syrische christenen

- **Why first (72 points):** a vote on the whole text; the last such vote on its bill; tier 1; close-ish: 79-70; meaning line quotes the source; this year.
- **When / result:** 2026-06-23; Tweede Kamer; Aangenomen.; Voor 79, Tegen 70
- **On:** ["Vreemdelingenbeleid"]
- **Area:** religious freedom, migration
- **Lobbies:** Voor: VVD 78, PRO 20, SP 17, JA21 11, BBB 10, ChristenUnie 10, PvdD 8, Groep Markuszower 7, DENK 6, SGP 5, 50PLUS 4, Volt 3. Tegen: D66 57, PVV 47, CDA 39, FVD 8 (counts include members DERIVED from their group's vote, X5)
- Meaning: **Voor** = to adopt the motion “Motie: Motie van het lid Diederik van Dijk c.s. over het onderzoeken van de situatie van…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for 2026Z13492, 19637: CitizenGO's position on '["Vreemdelingenbeleid"]' needs a human reading. Add a `bill_directions` line or write yea/nay here.
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for 2026Z13492, 19637: CitizenGO's position on '["Vreemdelin))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `3f35abc6-e420-4a10-bee1-7cc687a1eed7` in config/nl_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc nl --confirm 3f35abc6-e420-4a10-bee1-7cc687a1eed7 --by 'Christopher Joyce'`

### 14. `b71a979e-4662-4084-a00c-1a19352befa8` Motie: Motie van de leden Kostić en Zalinyan over zich met medestanders in de EU inzetten voor een verbod op pfas-houdende bestrijdingsmidde

- **Why first (72 points):** a vote on the whole text; the last such vote on its bill; tier 1; close-ish: 79-70; meaning line quotes the source; this year.
- **When / result:** 2026-06-23; Tweede Kamer; Aangenomen.; Voor 79, Tegen 70
- **On:** ["Gezondheid en milieu"]
- **Area:** abortion
- **Lobbies:** Voor: D66 57, CDA 39, PRO 20, SP 17, ChristenUnie 10, PvdD 8, DENK 6, 50PLUS 4, Volt 3. Tegen: VVD 78, PVV 47, JA21 11, BBB 10, FVD 8, Groep Markuszower 7, SGP 5 (counts include members DERIVED from their group's vote, X5)
- Meaning: **Voor** = to adopt the motion “Motie: Motie van de leden Kostić en Zalinyan over zich met medestanders in de EU inzetten…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for 2026Z13568, 28089: CitizenGO's position on '["Gezondheid en milieu"]' needs a human reading. Add a `bill_directions` line or write yea/nay here.
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for 2026Z13568, 28089: CitizenGO's position on '["Gezondheid))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `b71a979e-4662-4084-a00c-1a19352befa8` in config/nl_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc nl --confirm b71a979e-4662-4084-a00c-1a19352befa8 --by 'Christopher Joyce'`

### 15. `2d5c9c42-272a-4de5-b34d-81ca4306fd86` Wetgeving: Implementatie van Richtlijn (EU) 2024/1712 van het Europees Parlement en de Raad van 13 juni 2024 tot wijziging van Richtlijn 201

- **Why first (70 points):** a vote on the whole text; the last such vote on its bill; tier 1; values proposed: one tick to sign; near-unanimous (150-0, lower); meaning line ready; recent.
- **When / result:** 2026-10-06; Tweede Kamer; Aangenomen.; Voor 150, Tegen 0
- **On:** ["Implementatie van Richtlijn (EU) 2024/1712 van het Europees Parlement en de Raad van 13 juni 2024 tot wijziging van Richtlijn 2011/36/EU inzake de voorkoming enbestrijding van mensenhandel en de bes
- **Area:** prostitution and trafficking
- **Lobbies:** Voor: VVD 31, D66 29, CDA 20, PRO 20, PVV 19, FVD 10, JA21 9, Groep Markuszower 7, BBB 3, ChristenUnie 3, DENK 3, PvdD 3, SGP 3, SP 3, 50PLUS 2, Volt 1 (counts include members DERIVED from their group's vote, X5)
- Meaning: **Voor** = to pass, as a whole, the Dutch bill implementing the revised EU directive on preventing and combating human trafficking; **Tegen** = against passing that bill. _(read by the free session judge)_
- **Proposed:** Voor +2, Tegen -2
  - Voted Voor on 2025Z18907 (Implements EU Directive 2024/1712 strengthening prevention of trafficking and protection o): for passing it, with CitizenGO's position.
- **Auto-check:** left for a person: not placeable (unanimous (Voor 150, Tegen 0): it tells nobody apart)
- **Sign:** `python3 tools/country_5ca.py --cc nl --confirm 2d5c9c42-272a-4de5-b34d-81ca4306fd86 --by 'Christopher Joyce'`

### 16. `5416a403-cc30-48f3-a092-b9781ce6b303` Motie: Motie van het lid Bikker c.s. over terugdringing van de vraag naar diensten van slachtoffers van mensenhandel als thema opnemen in de

- **Why first (70 points):** a vote on the whole text; the last such vote on its bill; tier 1; values proposed: one tick to sign; near-unanimous (150-0, lower); meaning line ready; recent.
- **When / result:** 2026-10-06; Tweede Kamer; Aangenomen.; Voor 150, Tegen 0
- **On:** ["Implementatie van Richtlijn (EU) 2024/1712 van het Europees Parlement en de Raad van 13 juni 2024 tot wijziging van Richtlijn 2011/36/EU inzake de voorkoming enbestrijding van mensenhandel en de bes
- **Area:** prostitution and trafficking
- **Lobbies:** Voor: VVD 31, D66 29, CDA 20, PRO 20, PVV 19, FVD 10, JA21 9, Groep Markuszower 7, BBB 3, ChristenUnie 3, DENK 3, PvdD 3, SGP 3, SP 3, 50PLUS 2, Volt 1 (counts include members DERIVED from their group's vote, X5)
- Meaning: **Voor** = to adopt a motion asking that reducing demand for the services of trafficking victims be a theme in the continued "Together against trafficking" programme; **Tegen** = against adopting that motion. _(read by the free session judge)_
- **Proposed:** Voor +2, Tegen -2
  - Voted Voor on 2026Z20238 (Asks that reducing demand for services of trafficking victims be a theme in the Together a): for passing it, with CitizenGO's position.
- **Auto-check:** left for a person: not placeable (unanimous (Voor 150, Tegen 0): it tells nobody apart)
- **Sign:** `python3 tools/country_5ca.py --cc nl --confirm 5416a403-cc30-48f3-a092-b9781ce6b303 --by 'Christopher Joyce'`

### 17. `714640ac-f7b8-4297-8f79-6d1c16cf5b93` Motie: Motie van de leden Boomsma en Bikker over in ieder geval dit jaar nog een nieuwe actiedag met lokprofielen op onlineplatforms organis

- **Why first (70 points):** a vote on the whole text; the last such vote on its bill; tier 1; values proposed: one tick to sign; near-unanimous (150-0, lower); meaning line ready; recent.
- **When / result:** 2026-09-22; Tweede Kamer; Aangenomen.; Voor 150, Tegen 0
- **On:** ["Mensenhandel"]
- **Area:** prostitution and trafficking
- **Lobbies:** Voor: VVD 31, D66 29, CDA 20, PRO 20, PVV 19, FVD 10, JA21 9, Groep Markuszower 7, BBB 3, ChristenUnie 3, DENK 3, PvdD 3, SGP 3, SP 3, 50PLUS 2, Volt 1 (counts include members DERIVED from their group's vote, X5)
- Meaning: **Voor** = to adopt a motion asking for at least one more action day this year using decoy profiles on online platforms to catch trafficking; **Tegen** = against adopting that motion. _(read by the free session judge)_
- **Proposed:** Voor +2, Tegen -2
  - Voted Voor on 2026Z18345 (Asks for a new action day this year using decoy profiles on online platforms to detect tra): for passing it, with CitizenGO's position.
- **Auto-check:** left for a person: not placeable (unanimous (Voor 150, Tegen 0): it tells nobody apart)
- **Sign:** `python3 tools/country_5ca.py --cc nl --confirm 714640ac-f7b8-4297-8f79-6d1c16cf5b93 --by 'Christopher Joyce'`

### 18. `ed614a5b-c9c5-411c-8d04-48bdd723d83c` Motie: Motie van de leden Diederik van Dijk en Bikker over de nota van wijziging aan de Raad van State voorleggen alvorens over het wetsvoor

- **Why first (70 points):** a vote on the whole text; the last such vote on its bill; watched bill 36178; meaning line ready.
- **When / result:** 2025-09-09; Tweede Kamer; Verworpen.; Voor 57, Tegen 92
- **On:** ["Voorstel van wet van de leden Paulusma, Becker, Westerveld, Van Nispen en Kostić tot wijziging van het Wetboek van Strafrecht en enige andere wetten in verband met het strafbaar stellen van handelin
- **Area:** conversion practices, sex-based rights
- **Lobbies:** Voor: PVV 44, ChristenUnie 10, BBB 9, DENK 6, SGP 5, FVD 4. Tegen: VVD 74, D66 40, NSC 28, GroenLinks-PvdA 26, CDA 25, SP 17, PvdD 8, JA21 3, Volt 3 (counts include members DERIVED from their group's vote, X5)
- Meaning: **Voor** = to adopt the motion 36178 (criminalises conversion practices, explicitly including gender identity and expression); **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: A motion tabled in the dossier of 36178 (against): its own text decides which side is ours, not the bill's direction. Read it, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (A motion tabled in the dossier of 36178 (against): its own text decides which side is ours, not the bill's direction. Read it, then write ye))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `ed614a5b-c9c5-411c-8d04-48bdd723d83c` in config/nl_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc nl --confirm ed614a5b-c9c5-411c-8d04-48bdd723d83c --by 'Christopher Joyce'`

### 19. `ed802fbe-421f-4acd-9887-72978abce150` Motie: Gewijzigde motie van het lid Mutluer over de Kamer zo snel mogelijk de inventarisatie aangaande de behoefte aan een steunpunt doen to

- **Why first (70 points):** a vote on the whole text; the last such vote on its bill; watched bill 36178; meaning line ready.
- **When / result:** 2025-09-09; Tweede Kamer; Aangenomen.; Voor 100, Tegen 49
- **On:** ["Voorstel van wet van de leden Paulusma, Becker, Westerveld, Van Nispen en Kostić tot wijziging van het Wetboek van Strafrecht en enige andere wetten in verband met het strafbaar stellen van handelin
- **Area:** conversion practices, sex-based rights
- **Lobbies:** Voor: VVD 74, D66 40, NSC 28, GroenLinks-PvdA 26, CDA 25, SP 17, ChristenUnie 10, PvdD 8, DENK 6, FVD 4, Volt 3. Tegen: PVV 44, BBB 9, SGP 5, JA21 3 (counts include members DERIVED from their group's vote, X5)
- Meaning: **Voor** = to adopt the motion 36178 (criminalises conversion practices, explicitly including gender identity and expression); **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: A motion tabled in the dossier of 36178 (against): its own text decides which side is ours, not the bill's direction. Read it, then write yea/nay.
- **Auto-check:** left for a person: needs reading (no values proposed (A motion tabled in the dossier of 36178 (against): its own text decides which side is ours, not the bill's direction. Read it, then write ye))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `ed802fbe-421f-4acd-9887-72978abce150` in config/nl_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc nl --confirm ed802fbe-421f-4acd-9887-72978abce150 --by 'Christopher Joyce'`

### 20. `d062d763-ec35-4bf7-9ea0-f1f6d970507f` Motie: Motie van de leden Krul en Ceder over initiatief nemen voor een kopgroep met gelijkgestemde landen om mogelijke aanscherpingen van de

- **Why first (68 points):** a vote on the whole text; the last such vote on its bill; tier 1; close: 73-72; meaning line quotes the source.
- **When / result:** 2024-10-15; Tweede Kamer; Aangenomen. (73-72); Voor 73, Tegen 72
- **On:** ["Uitvoering van verordening (EU) 2022/2065 van het Europees Parlement en de Raad van 19 oktober 2022 betreffende een eengemaakte markt voor digitale diensten en tot wijziging van Richtlijn 2000/31/EG
- **Area:** free speech and civil liberties
- **Lobbies:** Voor: GroenLinks-PvdA 24, NSC 19, D66 9, CDA 5, SP 5, ChristenUnie 3, DENK 3, PvdD 3, Volt 2. Tegen: PVV 36, VVD 22, BBB 7, FVD 3, SGP 3, JA21 1
- Meaning: **Voor** = to adopt the motion “Motie: Motie van de leden Krul en Ceder over initiatief nemen voor een kopgroep met…”; **Tegen** = against adopting the motion. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for 2024Z15373, 36531: CitizenGO's position on '["Uitvoering van verordening (EU) 2022/2065 van het Europees Parlement en de Raad van 19 oktober 2022 betreffende een eengemaakte ma
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for 2024Z15373, 36531: CitizenGO's position on '["Uitvoering))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `d062d763-ec35-4bf7-9ea0-f1f6d970507f` in config/nl_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc nl --confirm d062d763-ec35-4bf7-9ea0-f1f6d970507f --by 'Christopher Joyce'`

## By area (rank in the whole list)

- **abortion** (52 waiting): #7 `a10da565-7bff-462b-b35a-ed56b6964187` 2025-10-02, 73 pts; #8 `51d3baff-36c4-400d-9f29-63a4093fe338` 2025-09-23, 73 pts; #12 `ff2cae4f-93fc-4282-b7d6-57c6c28da409` 2022-02-10, 73 pts
- **assisted dying** (16 waiting): #9 `7b2e845b-de2b-4937-8c05-74c986771f12` 2025-06-25, 73 pts; #10 `938d68a1-0f16-44bf-bcc0-f6e4a9a7c9da` 2025-06-25, 73 pts; #31 `a8903a0e-cd23-4e45-94a2-eade1c09d19b` 2025-06-25, 67 pts
- **gender medicine and children** (20 waiting): #21 `e4495a2f-7299-41bd-a2e8-0e19f0d4967e` 2024-04-23, 68 pts; #22 `962eac9e-a697-4ac1-a3bf-829f7b60084e` 2024-01-30, 68 pts; #26 `69755ebc-4c98-4611-b922-444f70845a96` 2021-02-25, 68 pts
- **conversion practices** (5 waiting): #18 `ed614a5b-c9c5-411c-8d04-48bdd723d83c` 2025-09-09, 70 pts; #19 `ed802fbe-421f-4acd-9887-72978abce150` 2025-09-09, 70 pts; #182 `789602b2-ed4f-4eee-8993-d7d47ecb06c8` 2021-01-26, 48 pts
- **sex-based rights** (20 waiting): #18 `ed614a5b-c9c5-411c-8d04-48bdd723d83c` 2025-09-09, 70 pts; #19 `ed802fbe-421f-4acd-9887-72978abce150` 2025-09-09, 70 pts; #21 `e4495a2f-7299-41bd-a2e8-0e19f0d4967e` 2024-04-23, 68 pts
- **parental rights and education** (19 waiting): #39 `ad2389d7-3e64-4dcb-99b7-5328a98800ae` 2024-12-03, 67 pts; #47 `111360c7-7eec-4831-ae9b-edae78c5da2a` 2026-10-06, 63 pts; #48 `14000375-2145-423f-975b-1d1a3ad29eeb` 2024-10-15, 62 pts
- **free speech and civil liberties** (31 waiting): #6 `73100562-d9b8-4e0f-bf4f-5c1e04414d1e` 2025-10-02, 73 pts; #20 `d062d763-ec35-4bf7-9ea0-f1f6d970507f` 2024-10-15, 68 pts; #24 `cc857e23-a976-456c-a47a-f4718802ed48` 2023-02-21, 68 pts
- **religious freedom** (15 waiting): #13 `3f35abc6-e420-4a10-bee1-7cc687a1eed7` 2026-06-23, 72 pts; #27 `e9b935ec-c7d6-4125-b9ef-2351559e21cd` 2025-10-02, 67 pts; #33 `47d6d09f-0d60-4b6b-b8cd-653331e889b0` 2025-06-17, 67 pts
- **marriage and family** (11 waiting): #11 `322b18a0-a79f-48cf-be0c-f0b7f906190a` 2025-04-08, 73 pts; #34 `b8eea955-0068-42a6-bd4c-b1d9b907475c` 2025-04-08, 67 pts; #38 `53f0b05d-48af-436f-91ed-90b3262d34d6` 2025-01-21, 67 pts
- **surrogacy and embryology** (29 waiting): #1 `1f870bad-d142-455d-8fb2-7e99a5db09e3` 2025-12-09, 95 pts; #2 `6635723a-e3cc-4550-a6b8-6b46bff4d84d` 2026-06-02, 75 pts; #3 `ba6e2dfc-ab90-47d3-b071-a2238a16ea94` 2026-06-02, 75 pts
- **migration** (6 waiting): #13 `3f35abc6-e420-4a10-bee1-7cc687a1eed7` 2026-06-23, 72 pts; #62 `e655d02e-3190-431c-bae5-b56fc599d024` 2026-02-10, 58 pts; #99 `7ce72a3e-0715-4ada-9cf6-a3cd5da858b5` 2025-01-28, 53 pts
- **prostitution and trafficking** (73 waiting): #15 `2d5c9c42-272a-4de5-b34d-81ca4306fd86` 2026-10-06, 70 pts; #16 `5416a403-cc30-48f3-a092-b9781ce6b303` 2026-10-06, 70 pts; #17 `714640ac-f7b8-4297-8f79-6d1c16cf5b93` 2026-09-22, 70 pts

## How the points work

Kind of vote: whole text +30, motion to reject or inverted +25, amendment or article -10, procedure -30; the last such vote on its bill +10. Watched bill +15 (else tier 1 +5). Values already proposed +15. Margin within 5% +20, 10% +14, 20% +8; near-unanimous (smaller side under 5%) -15. Split groups +3 each (at most +15) and +1 per two members against their group (at most +10). Meaning line ready +10 (quoting the source +3). A campaign outcome +25, on a campaign's ground +10, feeding a brief +10. Within 90 days +15, a year +10, two years +5. Left for a person by Chris +40. No longer on our ground in the store -100. Collated-only readings (an area excluded from the 5CA) are not listed: they place nobody. Ties: newer first.

