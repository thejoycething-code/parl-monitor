# Austria 5CA: sign these first

Written by `tools/country_5ca.py --shortlist` (src/shortlist5ca.py) on 2026-10-18, by rules, no AI call. **This list confirms nothing.** It ranks the 70 readings waiting in `config/at_stance.yaml` (1 proposed, 3 procedural, 66 need reading) so a signer starts with the votes that matter most: the decisive votes on watched bills, close margins, split groups, votes with a meaning line, votes feeding a campaign or a brief, recent first; procedural, near-unanimous and amendment-level votes sink. Read each item (the full reading is in `docs/5ca-at-readings.md`), then run its command. The full rules are at the end.

The commands sign as **Christopher Joyce**. `--confirm` refuses anyone not named in `config/stance_signers.yaml` (Chris signs for every country) and any reading that still needs reading.

**All the proposed ones below in one go**, once each is read and agreed (leave out any you do not accept):

    python3 tools/country_5ca.py --cc at --confirm 'XXVIII/I/525@BR/BRSITZ/993#22' --by 'Christopher Joyce'

## Top 20

### 1. `XXVIII/I/525@BR/BRSITZ/993#22` Antrag, keinen Einspruch zu erheben,

- **Why first (85 points):** a vote on the whole text; the last such vote on its bill; watched bill XXVIII/I/525; values proposed: one tick to sign; near-unanimous (56-0, lower); meaning line ready; feeds brief at-sterbeverfugungsgesetz-novelle-2026-stvfg-nov-20-xxviii-i-525 (NOT READY until signed); this year.
- **When / result:** 2026-07-15; Bundesrat; angenommen
- **On:** Sterbeverfügungsgesetz-Novelle 2026 – StVfG-Nov 2026
- **Area:** assisted dying
- **Lobbies:** Dafür: ÖVP 22, SPÖ 18, FPÖ 16 (counts include members DERIVED from their group's vote, X5)
- Meaning: **Dafür** = to raise no objection to XXVIII/I/525 (Sterbeverfügungsgesetz-Novelle 2026 (Regierungsvorlage)), letting the law proceed; **Dagegen** = for objecting to it, sending it back to the Nationalrat. _(by rule, from the vote's wording and the bill)_
- **Proposed:** Dafür -2, Dagegen +2
  - Voted Dafür on XXVIII/I/525 (Lets assisted-suicide declarations be renewed for five years by a simplified doctor's conf): for passing it, against CitizenGO's position.
- **Auto-check:** left for a person: not placeable (unanimous (Dafür 56, Dagegen 0): it tells nobody apart)
- **Sign:** `python3 tools/country_5ca.py --cc at --confirm 'XXVIII/I/525@BR/BRSITZ/993#22' --by 'Christopher Joyce'`

### 2. `XXVII/I/2202@BR/BRSITZ/960#TEXTOBJ_311435` Antrag, keinen Einspruch zu erheben

- **Why first (68 points):** a vote on the whole text; the last such vote on its bill; tier 1; close: 17-16; meaning line quotes the source.
- **When / result:** 2023-12-07; Bundesrat; angenommen
- **On:** Meldegesetz, Personenstandsgesetz u.a., Änderung
- **Area:** sex-based rights
- **Lobbies:** Dafür: ÖVP 17. Dagegen: FPÖ 9, SPÖ 7 (counts include members DERIVED from their group's vote, X5)
- Meaning: **Dafür** = to raise no objection to the text “Meldegesetz, Personenstandsgesetz u.a., Änderung”, letting the law proceed; **Dagegen** = for objecting to it, sending it back to the Nationalrat. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for XXVII/I/2202: CitizenGO's position on 'Meldegesetz, Personenstandsgesetz u.a., Änderung' needs a human reading. Add a `bill_directions` line or write yea/nay here.
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for XXVII/I/2202: CitizenGO's position on 'Meldegesetz, Pers))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `XXVII/I/2202@BR/BRSITZ/960#TEXTOBJ_311435` in config/at_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc at --confirm 'XXVII/I/2202@BR/BRSITZ/960#TEXTOBJ_311435' --by 'Christopher Joyce'`

### 3. `XXVII/UEA/1024@XXVII/NRSITZ/202#TEXTOBJ_291396` Unselbständiger Entschließungsantrag

- **Why first (68 points):** a vote on the whole text; the last such vote on its bill; tier 1; close: 51-56; meaning line quotes the source.
- **When / result:** 2023-03-01; Nationalrat; abgelehnt
- **On:** Konversionstherapien stoppen
- **Area:** conversion practices
- **Lobbies:** Dafür: SPÖ 22, FPÖ 21, NEOS 8. Dagegen: ÖVP 43, GRÜNE 13 (counts include members DERIVED from their group's vote, X5)
- Meaning: **Dafür** = to adopt the resolution motion on the text “Unselbständiger Entschließungsantrag”; **Dagegen** = against adopting the resolution. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for XXVII/UEA/1024: CitizenGO's position on 'Konversionstherapien stoppen' needs a human reading. Add a `bill_directions` line or write yea/nay here.
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for XXVII/UEA/1024: CitizenGO's position on 'Konversionsther))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `XXVII/UEA/1024@XXVII/NRSITZ/202#TEXTOBJ_291396` in config/at_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc at --confirm 'XXVII/UEA/1024@XXVII/NRSITZ/202#TEXTOBJ_291396' --by 'Christopher Joyce'`

### 4. `XXVII/UEA/985@XXVII/NRSITZ/191#TEXTOBJ_287070` Unselbständiger Entschließungsantrag

- **Why first (68 points):** a vote on the whole text; the last such vote on its bill; tier 1; close: 51-56; meaning line quotes the source.
- **When / result:** 2022-12-15; Nationalrat; abgelehnt
- **On:** Gewalt gegen Frauen – Forderung einer einheitlichen Definition des Begriffs "Femizid" zur verbesserten kriminalstatistischen Erfassung und Prävention von geschlechtsmotivierten Frauenmorden
- **Area:** sex-based rights
- **Lobbies:** Dafür: SPÖ 22, FPÖ 21, NEOS 8. Dagegen: ÖVP 43, GRÜNE 13 (counts include members DERIVED from their group's vote, X5)
- Meaning: **Dafür** = to adopt the resolution motion on the text “Gewalt gegen Frauen - Forderung einer einheitlichen Definition des Begriffs "Femizid" zur…”; **Dagegen** = against adopting the resolution. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for XXVII/UEA/985: CitizenGO's position on 'Gewalt gegen Frauen – Forderung einer einheitlichen Definition des Begriffs "Femizid" zur verbesserten kriminalstatistischen Erfassung u
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for XXVII/UEA/985: CitizenGO's position on 'Gewalt gegen Fra))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `XXVII/UEA/985@XXVII/NRSITZ/191#TEXTOBJ_287070` in config/at_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc at --confirm 'XXVII/UEA/985@XXVII/NRSITZ/191#TEXTOBJ_287070' --by 'Christopher Joyce'`

### 5. `XXVII/UEA/466@XXVII/NRSITZ/85#TEXTOBJ_237798` Unselbständiger Entschließungsantrag

- **Why first (62 points):** a vote on the whole text; the last such vote on its bill; tier 1; close-ish: 47-55; meaning line quotes the source.
- **When / result:** 2021-02-24; Nationalrat; abgelehnt
- **On:** Blutspende-Diskriminierung von schwulen und bisexuellen Männern, sowie Transgenderpersonen endlich beenden!
- **Area:** sex-based rights
- **Lobbies:** Dafür: FPÖ 20, SPÖ 19, NEOS 8. Dagegen: ÖVP 42, GRÜNE 13 (counts include members DERIVED from their group's vote, X5)
- Meaning: **Dafür** = to adopt the resolution motion on the text “Blutspende-Diskriminierung von schwulen und bisexuellen Männern, sowie…”; **Dagegen** = against adopting the resolution. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for XXVII/UEA/466: CitizenGO's position on 'Blutspende-Diskriminierung von schwulen und bisexuellen Männern, sowie Transgenderpersonen endlich beenden!' needs a human reading. Add 
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for XXVII/UEA/466: CitizenGO's position on 'Blutspende-Diskr))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `XXVII/UEA/466@XXVII/NRSITZ/85#TEXTOBJ_237798` in config/at_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc at --confirm 'XXVII/UEA/466@XXVII/NRSITZ/85#TEXTOBJ_237798' --by 'Christopher Joyce'`

### 6. `XXVII/I/463@XXVII/NRSITZ/69#TEXTOBJ_231604+2` Gesetzesvorschlag in dritter Lesung

- **Why first (62 points):** a vote on the whole text; the last such vote on its bill; tier 1; close-ish: 55-46; meaning line quotes the source.
- **When / result:** 2020-12-10; Nationalrat; angenommen
- **On:** Kommunikationsplattformen-Gesetz; KommAustria-Gesetz, Änderung
- **Area:** free speech and civil liberties
- **Lobbies:** Dafür: ÖVP 42, GRÜNE 13. Dagegen: FPÖ 20, SPÖ 18, NEOS 8 (counts include members DERIVED from their group's vote, X5)
- Meaning: **Dafür** = to pass the text “Kommunikationsplattformen-Gesetz; KommAustria-Gesetz, Änderung” at third reading; **Dagegen** = against passing it. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for XXVII/I/463: CitizenGO's position on 'Kommunikationsplattformen-Gesetz; KommAustria-Gesetz, Änderung' needs a human reading. Add a `bill_directions` line or write yea/nay here.
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for XXVII/I/463: CitizenGO's position on 'Kommunikationsplat))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `XXVII/I/463@XXVII/NRSITZ/69#TEXTOBJ_231604+2` in config/at_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc at --confirm 'XXVII/I/463@XXVII/NRSITZ/69#TEXTOBJ_231604+2' --by 'Christopher Joyce'`

### 7. `XXVII/UEA/385@XXVII/NRSITZ/69#TEXTOBJ_231604` Unselbständiger Entschließungsantrag

- **Why first (62 points):** a vote on the whole text; the last such vote on its bill; tier 1; close-ish: 46-55; meaning line quotes the source.
- **When / result:** 2020-12-10; Nationalrat; abgelehnt
- **On:** Begleitmaßnahmen zur tatsächlichen Wirksamkeit der Rechtsmittel bezüglich "Hass im Netz" für Kinder und Jugendliche
- **Area:** free speech and civil liberties
- **Lobbies:** Dafür: FPÖ 20, SPÖ 18, NEOS 8. Dagegen: ÖVP 42, GRÜNE 13 (counts include members DERIVED from their group's vote, X5)
- Meaning: **Dafür** = to adopt the resolution motion on the text “Begleitmaßnahmen zur tatsächlichen Wirksamkeit der Rechtsmittel bezüglich "Hass im Netz"…”; **Dagegen** = against adopting the resolution. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for XXVII/UEA/385: CitizenGO's position on 'Begleitmaßnahmen zur tatsächlichen Wirksamkeit der Rechtsmittel bezüglich "Hass im Netz" für Kinder und Jugendliche' needs a human readi
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for XXVII/UEA/385: CitizenGO's position on 'Begleitmaßnahmen))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `XXVII/UEA/385@XXVII/NRSITZ/69#TEXTOBJ_231604` in config/at_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc at --confirm 'XXVII/UEA/385@XXVII/NRSITZ/69#TEXTOBJ_231604' --by 'Christopher Joyce'`

### 8. `XXVII/I/2202@XXVII/NRSITZ/241#TEXTOBJ_310825` Gesetzesvorschlag in zweiter Lesung

- **Why first (58 points):** a vote on the whole text; tier 1; close: 57-54; meaning line quotes the source.
- **When / result:** 2023-11-24; Nationalrat; angenommen
- **On:** Meldegesetz, Personenstandsgesetz u.a., Änderung
- **Area:** sex-based rights
- **Lobbies:** Dafür: ÖVP 44, GRÜNE 13. Dagegen: FPÖ 23, SPÖ 23, NEOS 8 (counts include members DERIVED from their group's vote, X5)
- Meaning: **Dafür** = to pass the text “Meldegesetz, Personenstandsgesetz u.a., Änderung” at second reading; **Dagegen** = against passing it. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for XXVII/I/2202: CitizenGO's position on 'Meldegesetz, Personenstandsgesetz u.a., Änderung' needs a human reading. Add a `bill_directions` line or write yea/nay here.
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for XXVII/I/2202: CitizenGO's position on 'Meldegesetz, Pers))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `XXVII/I/2202@XXVII/NRSITZ/241#TEXTOBJ_310825` in config/at_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc at --confirm 'XXVII/I/2202@XXVII/NRSITZ/241#TEXTOBJ_310825' --by 'Christopher Joyce'`

### 9. `XXVII/I/2202@XXVII/NRSITZ/241#TEXTOBJ_310825+2` Gesetzesvorschlag in dritter Lesung

- **Why first (58 points):** a vote on the whole text; tier 1; close: 57-54; meaning line quotes the source.
- **When / result:** 2023-11-24; Nationalrat; angenommen
- **On:** Meldegesetz, Personenstandsgesetz u.a., Änderung
- **Area:** sex-based rights
- **Lobbies:** Dafür: ÖVP 44, GRÜNE 13. Dagegen: FPÖ 23, SPÖ 23, NEOS 8 (counts include members DERIVED from their group's vote, X5)
- Meaning: **Dafür** = to pass the text “Meldegesetz, Personenstandsgesetz u.a., Änderung” at third reading; **Dagegen** = against passing it. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for XXVII/I/2202: CitizenGO's position on 'Meldegesetz, Personenstandsgesetz u.a., Änderung' needs a human reading. Add a `bill_directions` line or write yea/nay here.
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for XXVII/I/2202: CitizenGO's position on 'Meldegesetz, Pers))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `XXVII/I/2202@XXVII/NRSITZ/241#TEXTOBJ_310825+2` in config/at_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc at --confirm 'XXVII/I/2202@XXVII/NRSITZ/241#TEXTOBJ_310825+2' --by 'Christopher Joyce'`

### 10. `XXVII/A/1600@XXVII/NRSITZ/111#TEXTOBJ_247941` Antrag, den ablehnenden Ausschussbericht zur Kenntnis zu nehmen

- **Why first (57 points):** a motion to reject the text; the last such vote on its bill; tier 1; close-ish: 55-49; meaning line quotes the source.
- **When / result:** 2021-06-16; Nationalrat; angenommen
- **On:** Konversionstherapien stoppen – einstimmigen Entschließungsantrag aus 2019 endlich umsetzen
- **Area:** conversion practices
- **Lobbies:** Dafür: ÖVP 42, GRÜNE 13. Dagegen: SPÖ 21, FPÖ 20, NEOS 8 (counts include members DERIVED from their group's vote, X5)
- Meaning: **Dafür** = to reject the text “Konversionstherapien stoppen - einstimmigen Entschließungsantrag aus 2019 endlich umsetzen” outright at this stage (a motion to reject); **Dagegen** = against rejecting it, so it goes on. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: A motion to reject the text (the sides are swapped), but no bill direction is on file for XXVII/A/1600: CitizenGO's position on 'Konversionstherapien stoppen – einstimmigen Entschließungsantrag aus 2019 endlich umsetzen' needs a human reading. Add a `bill_dire
- **Auto-check:** left for a person: needs reading (no values proposed (A motion to reject the text (the sides are swapped), but no bill direction is on file for XXVII/A/1600: CitizenGO's position on 'Konversions))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `XXVII/A/1600@XXVII/NRSITZ/111#TEXTOBJ_247941` in config/at_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc at --confirm 'XXVII/A/1600@XXVII/NRSITZ/111#TEXTOBJ_247941' --by 'Christopher Joyce'`

### 11. `XXVII/I/850@BR/BRSITZ/929#TEXTOBJ_251587` Antrag, keinen Einspruch zu erheben

- **Why first (56 points):** a vote on the whole text; the last such vote on its bill; tier 1; contested: 9-6; meaning line quotes the source.
- **When / result:** 2021-07-15; Bundesrat; angenommen
- **On:** Bundesgesetz über die Rechtspersönlichkeit von religiösen Bekenntnisgemeinschaften, Islamgesetz, Änderung
- **Area:** religious freedom
- **Lobbies:** Dafür: ÖVP 7, SPÖ 2. Dagegen: FPÖ 6 (counts include members DERIVED from their group's vote, X5)
- Meaning: **Dafür** = to raise no objection to the text “Bundesgesetz über die Rechtspersönlichkeit von religiösen Bekenntnisgemeinschaften…”, letting the law proceed; **Dagegen** = for objecting to it, sending it back to the Nationalrat. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for XXVII/I/850: CitizenGO's position on 'Bundesgesetz über die Rechtspersönlichkeit von religiösen Bekenntnisgemeinschaften, Islamgesetz, Änderung' needs a human reading. Add a `b
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for XXVII/I/850: CitizenGO's position on 'Bundesgesetz über ))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `XXVII/I/850@BR/BRSITZ/929#TEXTOBJ_251587` in config/at_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc at --confirm 'XXVII/I/850@BR/BRSITZ/929#TEXTOBJ_251587' --by 'Christopher Joyce'`

### 12. `XXVII/I/463@XXVII/NRSITZ/69#TEXTOBJ_231604` Gesetzesvorschlag in zweiter Lesung

- **Why first (52 points):** a vote on the whole text; tier 1; close-ish: 55-46; meaning line quotes the source.
- **When / result:** 2020-12-10; Nationalrat; angenommen
- **On:** Kommunikationsplattformen-Gesetz; KommAustria-Gesetz, Änderung
- **Area:** free speech and civil liberties
- **Lobbies:** Dafür: ÖVP 42, GRÜNE 13. Dagegen: FPÖ 20, SPÖ 18, NEOS 8 (counts include members DERIVED from their group's vote, X5)
- Meaning: **Dafür** = to pass the text “Kommunikationsplattformen-Gesetz; KommAustria-Gesetz, Änderung” at second reading; **Dagegen** = against passing it. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for XXVII/I/463: CitizenGO's position on 'Kommunikationsplattformen-Gesetz; KommAustria-Gesetz, Änderung' needs a human reading. Add a `bill_directions` line or write yea/nay here.
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for XXVII/I/463: CitizenGO's position on 'Kommunikationsplat))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `XXVII/I/463@XXVII/NRSITZ/69#TEXTOBJ_231604` in config/at_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc at --confirm 'XXVII/I/463@XXVII/NRSITZ/69#TEXTOBJ_231604' --by 'Christopher Joyce'`

### 13. `XXVII/UEA/1237@XXVII/NRSITZ/266#TEXTOBJ_325496` Unselbständiger Entschließungsantrag

- **Why first (48 points):** a vote on the whole text; the last such vote on its bill; tier 1; meaning line quotes the source.
- **When / result:** 2024-06-12; Nationalrat; abgelehnt
- **On:** Kindergrundsicherung – Jedes Kind hat das Recht auf ein Aufwachsen ohne finanzielle Sorgen!
- **Area:** marriage and family
- **Lobbies:** Dafür: SPÖ 23, NEOS 8. Dagegen: ÖVP 44, FPÖ 23, GRÜNE 13 (counts include members DERIVED from their group's vote, X5)
- Meaning: **Dafür** = to adopt the resolution motion on the text “Kindergrundsicherung - Jedes Kind hat das Recht auf ein Aufwachsen ohne finanzielle…”; **Dagegen** = against adopting the resolution. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for XXVII/UEA/1237: CitizenGO's position on 'Kindergrundsicherung – Jedes Kind hat das Recht auf ein Aufwachsen ohne finanzielle Sorgen!' needs a human reading. Add a `bill_directi
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for XXVII/UEA/1237: CitizenGO's position on 'Kindergrundsich))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `XXVII/UEA/1237@XXVII/NRSITZ/266#TEXTOBJ_325496` in config/at_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc at --confirm 'XXVII/UEA/1237@XXVII/NRSITZ/266#TEXTOBJ_325496' --by 'Christopher Joyce'`

### 14. `XXVII/UEA/1219@XXVII/NRSITZ/259#TEXTOBJ_322050` Unselbständiger Entschließungsantrag

- **Why first (48 points):** a vote on the whole text; the last such vote on its bill; tier 1; meaning line quotes the source.
- **When / result:** 2024-04-17; Nationalrat; abgelehnt
- **On:** Verbot von Off-Label-Verschreibung von "Pubertätsblockern"
- **Area:** gender medicine and children
- **Lobbies:** Dafür: FPÖ 23. Dagegen: ÖVP 44, SPÖ 23, GRÜNE 13, NEOS 8 (counts include members DERIVED from their group's vote, X5)
- Meaning: **Dafür** = to adopt the resolution motion on the text “Verbot von Off-Label-Verschreibung von "Pubertätsblockern"”; **Dagegen** = against adopting the resolution. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for XXVII/UEA/1219: CitizenGO's position on 'Verbot von Off-Label-Verschreibung von "Pubertätsblockern"' needs a human reading. Add a `bill_directions` line or write yea/nay here.
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for XXVII/UEA/1219: CitizenGO's position on 'Verbot von Off-))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `XXVII/UEA/1219@XXVII/NRSITZ/259#TEXTOBJ_322050` in config/at_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc at --confirm 'XXVII/UEA/1219@XXVII/NRSITZ/259#TEXTOBJ_322050' --by 'Christopher Joyce'`

### 15. `XXVII/A/3754@BR/BRSITZ/961#TEXTOBJ_314345` Antrag, keinen Einspruch zu erheben

- **Why first (48 points):** a vote on the whole text; the last such vote on its bill; tier 1; meaning line quotes the source.
- **When / result:** 2023-12-20; Bundesrat; angenommen
- **On:** Abstammungsrechts-Anpassungsgesetz 2023 – AbAG 2023
- **Area:** surrogacy and embryology
- **Lobbies:** Dafür: ÖVP 17, SPÖ 7. Dagegen: FPÖ 9 (counts include members DERIVED from their group's vote, X5)
- Meaning: **Dafür** = to raise no objection to the text “Abstammungsrechts-Anpassungsgesetz 2023 - AbAG 2023”, letting the law proceed; **Dagegen** = for objecting to it, sending it back to the Nationalrat. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for XXVII/A/3754: CitizenGO's position on 'Abstammungsrechts-Anpassungsgesetz 2023 – AbAG 2023' needs a human reading. Add a `bill_directions` line or write yea/nay here.
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for XXVII/A/3754: CitizenGO's position on 'Abstammungsrechts))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `XXVII/A/3754@BR/BRSITZ/961#TEXTOBJ_314345` in config/at_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc at --confirm 'XXVII/A/3754@BR/BRSITZ/961#TEXTOBJ_314345' --by 'Christopher Joyce'`

### 16. `XXVII/I/2354@BR/BRSITZ/961#TEXTOBJ_314345` Antrag, keinen Einspruch zu erheben

- **Why first (48 points):** a vote on the whole text; the last such vote on its bill; tier 1; meaning line quotes the source.
- **When / result:** 2023-12-20; Bundesrat; angenommen
- **On:** Personenstandsgesetz, Änderung
- **Area:** sex-based rights
- **Lobbies:** Dafür: ÖVP 17, SPÖ 7. Dagegen: FPÖ 9 (counts include members DERIVED from their group's vote, X5)
- Meaning: **Dafür** = to raise no objection to the text “Antrag, keinen Einspruch zu erheben”, letting the law proceed; **Dagegen** = for objecting to it, sending it back to the Nationalrat. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for XXVII/I/2354: CitizenGO's position on 'Personenstandsgesetz, Änderung' needs a human reading. Add a `bill_directions` line or write yea/nay here.
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for XXVII/I/2354: CitizenGO's position on 'Personenstandsges))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `XXVII/I/2354@BR/BRSITZ/961#TEXTOBJ_314345` in config/at_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc at --confirm 'XXVII/I/2354@BR/BRSITZ/961#TEXTOBJ_314345' --by 'Christopher Joyce'`

### 17. `XXVII/A/3755@XXVII/NRSITZ/247#TEXTOBJ_313433+2` Entschließungsantrag

- **Why first (48 points):** a vote on the whole text; the last such vote on its bill; tier 1; meaning line quotes the source.
- **When / result:** 2023-12-15; Nationalrat; angenommen
- **On:** Einrichtung eines zentralen Registers über Samen- und Eizellspenden
- **Area:** surrogacy and embryology
- **Lobbies:** Dafür: ÖVP 44, FPÖ 23, GRÜNE 13, NEOS 8. Dagegen: SPÖ 23 (counts include members DERIVED from their group's vote, X5)
- Meaning: **Dafür** = to adopt the resolution motion on the text “Einrichtung eines zentralen Registers über Samen- und Eizellspenden”; **Dagegen** = against adopting the resolution. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for XXVII/A/3755: CitizenGO's position on 'Einrichtung eines zentralen Registers über Samen- und Eizellspenden' needs a human reading. Add a `bill_directions` line or write yea/nay
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for XXVII/A/3755: CitizenGO's position on 'Einrichtung eines))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `XXVII/A/3755@XXVII/NRSITZ/247#TEXTOBJ_313433+2` in config/at_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc at --confirm 'XXVII/A/3755@XXVII/NRSITZ/247#TEXTOBJ_313433+2' --by 'Christopher Joyce'`

### 18. `XXVII/UEA/1176@XXVII/NRSITZ/247#TEXTOBJ_313917` Unselbständiger Entschließungsantrag

- **Why first (48 points):** a vote on the whole text; the last such vote on its bill; tier 1; meaning line quotes the source.
- **When / result:** 2023-12-15; Nationalrat; abgelehnt
- **On:** Den Digital Services Act in der Praxis zum Leben erwecken
- **Area:** free speech and civil liberties
- **Lobbies:** Dafür: SPÖ 23. Dagegen: ÖVP 44, FPÖ 23, GRÜNE 13, NEOS 8 (counts include members DERIVED from their group's vote, X5)
- Meaning: **Dafür** = to adopt the resolution motion on the text “Den Digital Services Act in der Praxis zum Leben erwecken”; **Dagegen** = against adopting the resolution. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for XXVII/UEA/1176: CitizenGO's position on 'Den Digital Services Act in der Praxis zum Leben erwecken' needs a human reading. Add a `bill_directions` line or write yea/nay here.
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for XXVII/UEA/1176: CitizenGO's position on 'Den Digital Ser))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `XXVII/UEA/1176@XXVII/NRSITZ/247#TEXTOBJ_313917` in config/at_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc at --confirm 'XXVII/UEA/1176@XXVII/NRSITZ/247#TEXTOBJ_313917' --by 'Christopher Joyce'`

### 19. `XXVII/UEA/1023@XXVII/NRSITZ/202#TEXTOBJ_291396` Unselbständiger Entschließungsantrag

- **Why first (48 points):** a vote on the whole text; the last such vote on its bill; tier 1; meaning line quotes the source.
- **When / result:** 2023-03-01; Nationalrat; abgelehnt
- **On:** endlich qualitätsvolle sexuelle Bildung garantieren
- **Area:** parental rights and education
- **Lobbies:** Dafür: SPÖ 22, NEOS 8. Dagegen: ÖVP 43, FPÖ 21, GRÜNE 13 (counts include members DERIVED from their group's vote, X5)
- Meaning: **Dafür** = to adopt the resolution motion on the text “endlich qualitätsvolle sexuelle Bildung garantieren”; **Dagegen** = against adopting the resolution. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for XXVII/UEA/1023: CitizenGO's position on 'endlich qualitätsvolle sexuelle Bildung garantieren' needs a human reading. Add a `bill_directions` line or write yea/nay here.
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for XXVII/UEA/1023: CitizenGO's position on 'endlich qualitä))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `XXVII/UEA/1023@XXVII/NRSITZ/202#TEXTOBJ_291396` in config/at_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc at --confirm 'XXVII/UEA/1023@XXVII/NRSITZ/202#TEXTOBJ_291396' --by 'Christopher Joyce'`

### 20. `XXVII/A/2824@XXVII/NRSITZ/191#TEXTOBJ_286874+2` Entschließungsantrag

- **Why first (48 points):** a vote on the whole text; the last such vote on its bill; tier 1; meaning line quotes the source.
- **When / result:** 2022-12-15; Nationalrat; angenommen
- **On:** Schutz ethnischer, kultureller und religiöser Minderheiten vor Verfolgung
- **Area:** religious freedom
- **Lobbies:** Dafür: ÖVP 43, SPÖ 22, GRÜNE 13, NEOS 8. Dagegen: FPÖ 21 (counts include members DERIVED from their group's vote, X5)
- Meaning: **Dafür** = to adopt the resolution motion on the text “Schutz ethnischer, kultureller und religiöser Minderheiten vor Verfolgung”; **Dagegen** = against adopting the resolution. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for XXVII/A/2824: CitizenGO's position on 'Schutz ethnischer, kultureller und religiöser Minderheiten vor Verfolgung' needs a human reading. Add a `bill_directions` line or write y
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for XXVII/A/2824: CitizenGO's position on 'Schutz ethnischer))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `XXVII/A/2824@XXVII/NRSITZ/191#TEXTOBJ_286874+2` in config/at_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc at --confirm 'XXVII/A/2824@XXVII/NRSITZ/191#TEXTOBJ_286874+2' --by 'Christopher Joyce'`

## By area (rank in the whole list)

- **abortion** (2 waiting): #68 `XXVII/BI/31@XXVII/NRSITZ/89#TEXTOBJ_240227` 2021-03-24, -10 pts; #69 `XXVII/BI/7@XXVII/NRSITZ/89#TEXTOBJ_240227` 2021-03-24, -10 pts
- **assisted dying** (8 waiting): #1 `XXVIII/I/525@BR/BRSITZ/993#22` 2026-07-15, 85 pts; #21 `XXVII/I/1177@BR/BRSITZ/936#TEXTOBJ_259712` 2021-12-22, 48 pts; #34 `XXVII/I/1177@XXVII/NRSITZ/137#TEXTOBJ_259177` 2021-12-16, 38 pts
- **gender medicine and children** (1 waiting): #14 `XXVII/UEA/1219@XXVII/NRSITZ/259#TEXTOBJ_322050` 2024-04-17, 48 pts
- **conversion practices** (8 waiting): #3 `XXVII/UEA/1024@XXVII/NRSITZ/202#TEXTOBJ_291396` 2023-03-01, 68 pts; #10 `XXVII/A/1600@XXVII/NRSITZ/111#TEXTOBJ_247941` 2021-06-16, 57 pts; #39 `XXVII/A/1600@XXVII/NRSITZ/111#RU_247710` 2021-06-16, 38 pts
- **sex-based rights** (16 waiting): #2 `XXVII/I/2202@BR/BRSITZ/960#TEXTOBJ_311435` 2023-12-07, 68 pts; #4 `XXVII/UEA/985@XXVII/NRSITZ/191#TEXTOBJ_287070` 2022-12-15, 68 pts; #5 `XXVII/UEA/466@XXVII/NRSITZ/85#TEXTOBJ_237798` 2021-02-24, 62 pts
- **parental rights and education** (2 waiting): #19 `XXVII/UEA/1023@XXVII/NRSITZ/202#TEXTOBJ_291396` 2023-03-01, 48 pts; #26 `XXVII/A/927@XXVII/NRSITZ/64#TEXTOBJ_230253` 2020-11-20, 43 pts
- **free speech and civil liberties** (10 waiting): #6 `XXVII/I/463@XXVII/NRSITZ/69#TEXTOBJ_231604+2` 2020-12-10, 62 pts; #7 `XXVII/UEA/385@XXVII/NRSITZ/69#TEXTOBJ_231604` 2020-12-10, 62 pts; #12 `XXVII/I/463@XXVII/NRSITZ/69#TEXTOBJ_231604` 2020-12-10, 52 pts
- **religious freedom** (12 waiting): #11 `XXVII/I/850@BR/BRSITZ/929#TEXTOBJ_251587` 2021-07-15, 56 pts; #20 `XXVII/A/2824@XXVII/NRSITZ/191#TEXTOBJ_286874+2` 2022-12-15, 48 pts; #33 `XXVII/A/2824@XXVII/NRSITZ/191#TEXTOBJ_286874` 2022-12-15, 38 pts
- **marriage and family** (2 waiting): #13 `XXVII/UEA/1237@XXVII/NRSITZ/266#TEXTOBJ_325496` 2024-06-12, 48 pts; #23 `XXVII/UEA/496@XXVII/NRSITZ/91#TEXTOBJ_240814` 2021-03-25, 48 pts
- **surrogacy and embryology** (7 waiting): #15 `XXVII/A/3754@BR/BRSITZ/961#TEXTOBJ_314345` 2023-12-20, 48 pts; #17 `XXVII/A/3755@XXVII/NRSITZ/247#TEXTOBJ_313433+2` 2023-12-15, 48 pts; #28 `XXVII/A/3754@XXVII/NRSITZ/247#TEXTOBJ_313919` 2023-12-15, 38 pts
- **prostitution and trafficking** (2 waiting): #43 `XXVII/A/724@XXVII/NRSITZ/47#TEXTOBJ_223045+2` 2020-07-09, 33 pts; #50 `XXVII/A/724@XXVII/NRSITZ/47#TEXTOBJ_223045` 2020-07-09, 23 pts

## How the points work

Kind of vote: whole text +30, motion to reject or inverted +25, amendment or article -10, procedure -30; the last such vote on its bill +10. Watched bill +15 (else tier 1 +5). Values already proposed +15. Margin within 5% +20, 10% +14, 20% +8; near-unanimous (smaller side under 5%) -15. Split groups +3 each (at most +15) and +1 per two members against their group (at most +10). Meaning line ready +10 (quoting the source +3). A campaign outcome +25, on a campaign's ground +10, feeding a brief +10. Within 90 days +15, a year +10, two years +5. Left for a person by Chris +40. No longer on our ground in the store -100. Collated-only readings (an area excluded from the 5CA) are not listed: they place nobody. Ties: newer first.

