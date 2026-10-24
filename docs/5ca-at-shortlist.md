# Austria 5CA: sign these first

Written by `tools/country_5ca.py --shortlist` (src/shortlist5ca.py) on 2026-10-24, by rules, no AI call. **This list confirms nothing.** It ranks the 171 readings waiting in `config/at_stance.yaml` (1 proposed, 3 procedural, 167 need reading) so a signer starts with the votes that matter most: the decisive votes on watched bills, close margins, split groups, votes with a meaning line, votes feeding a campaign or a brief, recent first; procedural, near-unanimous and amendment-level votes sink. Read each item (the full reading is in `docs/5ca-at-readings.md`), then run its command. The full rules are at the end.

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

### 5. `XXIV/UEA/736@NR/2011-11-18#1` Unselbständiger Entschließungsantrag

- **Why first (68 points):** a vote on the whole text; the last such vote on its bill; tier 1; close: 12-12; meaning line quotes the source.
- **When / result:** 2011-11-18; Nationalrat; abgelehnt
- **On:** Bereitstellung von Budgetmitteln für eine Studie zum Thema "Zwangsverheiratung" (FPÖ)
- **Area:** prostitution and trafficking
- **Lobbies:** Dafür: FPÖ 11, GRÜNE 1. Dagegen: ÖVP 8, SPÖ 4 (counts include members DERIVED from their group's vote, X5)
- Meaning: **Dafür** = to adopt the resolution motion on the text “Bereitstellung von Budgetmitteln für eine Studie zum Thema "Zwangsverheiratung" (FPÖ)”; **Dagegen** = against adopting the resolution. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for XXIV/UEA/736: CitizenGO's position on 'Bereitstellung von Budgetmitteln für eine Studie zum Thema "Zwangsverheiratung" (FPÖ)' needs a human reading. Add a `bill_directions` lin
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for XXIV/UEA/736: CitizenGO's position on 'Bereitstellung vo))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `XXIV/UEA/736@NR/2011-11-18#1` in config/at_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc at --confirm 'XXIV/UEA/736@NR/2011-11-18#1' --by 'Christopher Joyce'`

### 6. `XXIV/UEA/639@NR/2011-04-28#1` Unselbständiger Entschließungsantrag

- **Why first (68 points):** a vote on the whole text; the last such vote on its bill; tier 1; close: 11-12; meaning line quotes the source.
- **When / result:** 2011-04-28; Nationalrat; angenommen
- **On:** Überarbeitung des europäischen Rechtsrahmens für die Vorratsdatenspeicherung (SPÖ, ÖVP)
- **Area:** free speech and civil liberties
- **Lobbies:** Dafür: ÖVP 7, SPÖ 4. Dagegen: FPÖ 11, GRÜNE 1 (counts include members DERIVED from their group's vote, X5)
- Meaning: **Dafür** = to adopt the resolution motion on the text “Überarbeitung des europäischen Rechtsrahmens für die Vorratsdatenspeicherung (SPÖ, ÖVP)”; **Dagegen** = against adopting the resolution. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for XXIV/UEA/639: CitizenGO's position on 'Überarbeitung des europäischen Rechtsrahmens für die Vorratsdatenspeicherung (SPÖ, ÖVP)' needs a human reading. Add a `bill_directions` l
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for XXIV/UEA/639: CitizenGO's position on 'Überarbeitung des))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `XXIV/UEA/639@NR/2011-04-28#1` in config/at_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc at --confirm 'XXIV/UEA/639@NR/2011-04-28#1' --by 'Christopher Joyce'`

### 7. `XXIV/UEA/640@NR/2011-04-28#1` Unselbständiger Entschließungsantrag

- **Why first (68 points):** a vote on the whole text; the last such vote on its bill; tier 1; close: 12-11; meaning line quotes the source.
- **When / result:** 2011-04-28; Nationalrat; angenommen
- **On:** Evaluierung der legislativen Maßnahmen zur Umsetzung der Richtlinie über die Vorratsdatenspeicherung (ÖVP, SPÖ)
- **Area:** free speech and civil liberties
- **Lobbies:** Dafür: ÖVP 7, SPÖ 4, GRÜNE 1. Dagegen: FPÖ 11 (counts include members DERIVED from their group's vote, X5)
- Meaning: **Dafür** = to adopt the resolution motion on the text “Evaluierung der legislativen Maßnahmen zur Umsetzung der Richtlinie über die…”; **Dagegen** = against adopting the resolution. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for XXIV/UEA/640: CitizenGO's position on 'Evaluierung der legislativen Maßnahmen zur Umsetzung der Richtlinie über die Vorratsdatenspeicherung (ÖVP, SPÖ)' needs a human reading. A
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for XXIV/UEA/640: CitizenGO's position on 'Evaluierung der l))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `XXIV/UEA/640@NR/2011-04-28#1` in config/at_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc at --confirm 'XXIV/UEA/640@NR/2011-04-28#1' --by 'Christopher Joyce'`

### 8. `XXIV/A/1632@NR/2013-05-23#1` Antrag, den ablehnenden Ausschussbericht zur Kenntnis zu nehmen

- **Why first (63 points):** a motion to reject the text; the last such vote on its bill; tier 1; close: 13-12; meaning line quotes the source.
- **When / result:** 2013-05-23; Nationalrat; angenommen
- **On:** Einführung eines Straftatbestandes "Zwangsehe" (FPÖ)
- **Area:** prostitution and trafficking
- **Lobbies:** Dafür: ÖVP 8, SPÖ 4, GRÜNE 1. Dagegen: FPÖ 12 (counts include members DERIVED from their group's vote, X5)
- Meaning: **Dafür** = to reject the text “Einführung eines Straftatbestandes "Zwangsehe" (FPÖ)” outright at this stage (a motion to reject); **Dagegen** = against rejecting it, so it goes on. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: A motion to reject the text (the sides are swapped), but no bill direction is on file for XXIV/A/1632: CitizenGO's position on 'Einführung eines Straftatbestandes "Zwangsehe" (FPÖ)' needs a human reading. Add a `bill_directions` line or write yea/nay here.
- **Auto-check:** left for a person: needs reading (no values proposed (A motion to reject the text (the sides are swapped), but no bill direction is on file for XXIV/A/1632: CitizenGO's position on 'Einführung e))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `XXIV/A/1632@NR/2013-05-23#1` in config/at_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc at --confirm 'XXIV/A/1632@NR/2013-05-23#1' --by 'Christopher Joyce'`

### 9. `XXIV/A/1381@NR/2013-04-26#1` Antrag, den ablehnenden Ausschussbericht zur Kenntnis zu nehmen

- **Why first (63 points):** a motion to reject the text; the last such vote on its bill; tier 1; close: 12-13; meaning line quotes the source.
- **When / result:** 2013-04-26; Nationalrat; angenommen
- **On:** Verbot des Klonens von Tieren zur Lebensmittelerzeugung (GRÜNE)
- **Area:** surrogacy and embryology
- **Lobbies:** Dafür: ÖVP 8, SPÖ 4. Dagegen: FPÖ 12, GRÜNE 1 (counts include members DERIVED from their group's vote, X5)
- Meaning: **Dafür** = to reject the text “Verbot des Klonens von Tieren zur Lebensmittelerzeugung (GRÜNE)” outright at this stage (a motion to reject); **Dagegen** = against rejecting it, so it goes on. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: A motion to reject the text (the sides are swapped), but no bill direction is on file for XXIV/A/1381: CitizenGO's position on 'Verbot des Klonens von Tieren zur Lebensmittelerzeugung (GRÜNE)' needs a human reading. Add a `bill_directions` line or write yea/na
- **Auto-check:** left for a person: needs reading (no values proposed (A motion to reject the text (the sides are swapped), but no bill direction is on file for XXIV/A/1381: CitizenGO's position on 'Verbot des K))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `XXIV/A/1381@NR/2013-04-26#1` in config/at_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc at --confirm 'XXIV/A/1381@NR/2013-04-26#1' --by 'Christopher Joyce'`

### 10. `XXIV/A/1785@NR/2012-01-19#1` Antrag, den ablehnenden Ausschussbericht zur Kenntnis zu nehmen

- **Why first (63 points):** a motion to reject the text; the last such vote on its bill; tier 1; close: 12-12; meaning line quotes the source.
- **When / result:** 2012-01-19; Nationalrat; angenommen
- **On:** Erstellung einer Studie zum Thema Zwangsverheiratung (FPÖ)
- **Area:** prostitution and trafficking
- **Lobbies:** Dafür: ÖVP 8, SPÖ 4. Dagegen: FPÖ 11, GRÜNE 1 (counts include members DERIVED from their group's vote, X5)
- Meaning: **Dafür** = to reject the text “Erstellung einer Studie zum Thema Zwangsverheiratung (FPÖ)” outright at this stage (a motion to reject); **Dagegen** = against rejecting it, so it goes on. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: A motion to reject the text (the sides are swapped), but no bill direction is on file for XXIV/A/1785: CitizenGO's position on 'Erstellung einer Studie zum Thema Zwangsverheiratung (FPÖ)' needs a human reading. Add a `bill_directions` line or write yea/nay her
- **Auto-check:** left for a person: needs reading (no values proposed (A motion to reject the text (the sides are swapped), but no bill direction is on file for XXIV/A/1785: CitizenGO's position on 'Erstellung e))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `XXIV/A/1785@NR/2012-01-19#1` in config/at_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc at --confirm 'XXIV/A/1785@NR/2012-01-19#1' --by 'Christopher Joyce'`

### 11. `XXIV/A/1421@NR/2011-07-08#1` Antrag, den ablehnenden Ausschussbericht zur Kenntnis zu nehmen

- **Why first (63 points):** a motion to reject the text; the last such vote on its bill; tier 1; close: 12-11; meaning line quotes the source.
- **When / result:** 2011-07-08; Nationalrat; angenommen
- **On:** "JA zum Leben" konsequent stärken - Ausweitung der Spendenabsetzbarkeit auf Lebensschutzorganisationen (FPÖ)
- **Area:** abortion
- **Lobbies:** Dafür: ÖVP 7, SPÖ 4, GRÜNE 1. Dagegen: FPÖ 11 (counts include members DERIVED from their group's vote, X5)
- Meaning: **Dafür** = to reject the text “"JA zum Leben" konsequent stärken - Ausweitung der Spendenabsetzbarkeit auf…” outright at this stage (a motion to reject); **Dagegen** = against rejecting it, so it goes on. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: A motion to reject the text (the sides are swapped), but no bill direction is on file for XXIV/A/1421: CitizenGO's position on '"JA zum Leben" konsequent stärken - Ausweitung der Spendenabsetzbarkeit auf Lebensschutzorganisationen (FPÖ)' needs a human reading.
- **Auto-check:** left for a person: needs reading (no values proposed (A motion to reject the text (the sides are swapped), but no bill direction is on file for XXIV/A/1421: CitizenGO's position on '"JA zum Lebe))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `XXIV/A/1421@NR/2011-07-08#1` in config/at_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc at --confirm 'XXIV/A/1421@NR/2011-07-08#1' --by 'Christopher Joyce'`

### 12. `XXIV/A/1261@NR/2011-07-06#1` Antrag, den ablehnenden Ausschussbericht zur Kenntnis zu nehmen

- **Why first (63 points):** a motion to reject the text; the last such vote on its bill; tier 1; close: 11-12; meaning line quotes the source.
- **When / result:** 2011-07-06; Nationalrat; angenommen
- **On:** Verfolgung von religiösen Minderheiten in Afghanistan und notwendigen Einsatz der EU für Minderheitenschutz (GRÜNE)
- **Area:** religious freedom
- **Lobbies:** Dafür: ÖVP 7, SPÖ 4. Dagegen: FPÖ 11, GRÜNE 1 (counts include members DERIVED from their group's vote, X5)
- Meaning: **Dafür** = to reject the text “Verfolgung von religiösen Minderheiten in Afghanistan und notwendigen Einsatz der EU für…” outright at this stage (a motion to reject); **Dagegen** = against rejecting it, so it goes on. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: A motion to reject the text (the sides are swapped), but no bill direction is on file for XXIV/A/1261: CitizenGO's position on 'Verfolgung von religiösen Minderheiten in Afghanistan und notwendigen Einsatz der EU für Minderheitenschutz (GRÜNE)' needs a human r
- **Auto-check:** left for a person: needs reading (no values proposed (A motion to reject the text (the sides are swapped), but no bill direction is on file for XXIV/A/1261: CitizenGO's position on 'Verfolgung v))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `XXIV/A/1261@NR/2011-07-06#1` in config/at_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc at --confirm 'XXIV/A/1261@NR/2011-07-06#1' --by 'Christopher Joyce'`

### 13. `XXVII/UEA/466@XXVII/NRSITZ/85#TEXTOBJ_237798` Unselbständiger Entschließungsantrag

- **Why first (62 points):** a vote on the whole text; the last such vote on its bill; tier 1; close-ish: 47-55; meaning line quotes the source.
- **When / result:** 2021-02-24; Nationalrat; abgelehnt
- **On:** Blutspende-Diskriminierung von schwulen und bisexuellen Männern, sowie Transgenderpersonen endlich beenden!
- **Area:** sex-based rights
- **Lobbies:** Dafür: FPÖ 20, SPÖ 19, NEOS 8. Dagegen: ÖVP 42, GRÜNE 13 (counts include members DERIVED from their group's vote, X5)
- Meaning: **Dafür** = to adopt the resolution motion on the text “Blutspende-Diskriminierung von schwulen und bisexuellen Männern, sowie…”; **Dagegen** = against adopting the resolution. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for XXVII/UEA/466: CitizenGO's position on 'Blutspende-Diskriminierung von schwulen und bisexuellen Männern, sowie Transgenderpersonen endlich beenden!' needs a human reading. Add 
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for XXVII/UEA/466: CitizenGO's position on 'Blutspende-Diskr))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `XXVII/UEA/466@XXVII/NRSITZ/85#TEXTOBJ_237798` in config/at_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc at --confirm 'XXVII/UEA/466@XXVII/NRSITZ/85#TEXTOBJ_237798' --by 'Christopher Joyce'`

### 14. `XXVII/I/463@XXVII/NRSITZ/69#TEXTOBJ_231604+2` Gesetzesvorschlag in dritter Lesung

- **Why first (62 points):** a vote on the whole text; the last such vote on its bill; tier 1; close-ish: 55-46; meaning line quotes the source.
- **When / result:** 2020-12-10; Nationalrat; angenommen
- **On:** Kommunikationsplattformen-Gesetz; KommAustria-Gesetz, Änderung
- **Area:** free speech and civil liberties
- **Lobbies:** Dafür: ÖVP 42, GRÜNE 13. Dagegen: FPÖ 20, SPÖ 18, NEOS 8 (counts include members DERIVED from their group's vote, X5)
- Meaning: **Dafür** = to pass the text “Kommunikationsplattformen-Gesetz; KommAustria-Gesetz, Änderung” at third reading; **Dagegen** = against passing it. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for XXVII/I/463: CitizenGO's position on 'Kommunikationsplattformen-Gesetz; KommAustria-Gesetz, Änderung' needs a human reading. Add a `bill_directions` line or write yea/nay here.
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for XXVII/I/463: CitizenGO's position on 'Kommunikationsplat))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `XXVII/I/463@XXVII/NRSITZ/69#TEXTOBJ_231604+2` in config/at_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc at --confirm 'XXVII/I/463@XXVII/NRSITZ/69#TEXTOBJ_231604+2' --by 'Christopher Joyce'`

### 15. `XXVII/UEA/385@XXVII/NRSITZ/69#TEXTOBJ_231604` Unselbständiger Entschließungsantrag

- **Why first (62 points):** a vote on the whole text; the last such vote on its bill; tier 1; close-ish: 46-55; meaning line quotes the source.
- **When / result:** 2020-12-10; Nationalrat; abgelehnt
- **On:** Begleitmaßnahmen zur tatsächlichen Wirksamkeit der Rechtsmittel bezüglich "Hass im Netz" für Kinder und Jugendliche
- **Area:** free speech and civil liberties
- **Lobbies:** Dafür: FPÖ 20, SPÖ 18, NEOS 8. Dagegen: ÖVP 42, GRÜNE 13 (counts include members DERIVED from their group's vote, X5)
- Meaning: **Dafür** = to adopt the resolution motion on the text “Begleitmaßnahmen zur tatsächlichen Wirksamkeit der Rechtsmittel bezüglich "Hass im Netz"…”; **Dagegen** = against adopting the resolution. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for XXVII/UEA/385: CitizenGO's position on 'Begleitmaßnahmen zur tatsächlichen Wirksamkeit der Rechtsmittel bezüglich "Hass im Netz" für Kinder und Jugendliche' needs a human readi
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for XXVII/UEA/385: CitizenGO's position on 'Begleitmaßnahmen))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `XXVII/UEA/385@XXVII/NRSITZ/69#TEXTOBJ_231604` in config/at_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc at --confirm 'XXVII/UEA/385@XXVII/NRSITZ/69#TEXTOBJ_231604' --by 'Christopher Joyce'`

### 16. `XXV/UEA/910@XXV/NRSITZ/188#Seite_0363.html` Unselbständiger Entschließungsantrag

- **Why first (62 points):** a vote on the whole text; the last such vote on its bill; tier 1; close-ish: 18-21; meaning line quotes the source.
- **When / result:** 2017-06-28; Nationalrat; abgelehnt
- **On:** Erstellung einer Statistik über Kinderehen in Österreich (FPÖ)
- **Area:** marriage and family
- **Lobbies:** Dafür: FPÖ 13, NEOS 3, GRÜNE 2. Dagegen: ÖVP 14, SPÖ 7 (counts include members DERIVED from their group's vote, X5)
- Meaning: **Dafür** = to adopt the resolution motion on the text “Erstellung einer Statistik über Kinderehen in Österreich (FPÖ)”; **Dagegen** = against adopting the resolution. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for XXV/UEA/910: CitizenGO's position on 'Erstellung einer Statistik über Kinderehen in Österreich (FPÖ)' needs a human reading. Add a `bill_directions` line or write yea/nay here.
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for XXV/UEA/910: CitizenGO's position on 'Erstellung einer S))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `XXV/UEA/910@XXV/NRSITZ/188#Seite_0363.html` in config/at_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc at --confirm 'XXV/UEA/910@XXV/NRSITZ/188#Seite_0363.html' --by 'Christopher Joyce'`

### 17. `XXV/I/1586@XXV/NRSITZ/179#Seite_0238.html` Gesetzesvorschlag in dritter Lesung

- **Why first (62 points):** a vote on the whole text; the last such vote on its bill; tier 1; close-ish: 21-18; meaning line quotes the source.
- **When / result:** 2017-05-16; Nationalrat; angenommen
- **On:** Integrationsgesetz, Anti-Gesichtsverhüllungsgesetz; Niederlassungs- und Aufenthaltsgesetz, Asylgesetz u.a., Änderung
- **Area:** religious freedom
- **Lobbies:** Dafür: ÖVP 14, SPÖ 7. Dagegen: FPÖ 13, NEOS 3, GRÜNE 2 (counts include members DERIVED from their group's vote, X5)
- Meaning: **Dafür** = to pass the text “Integrationsgesetz, Anti-Gesichtsverhüllungsgesetz; Niederlassungs- und…” at third reading; **Dagegen** = against passing it. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for XXV/I/1586: CitizenGO's position on 'Integrationsgesetz, Anti-Gesichtsverhüllungsgesetz; Niederlassungs- und Aufenthaltsgesetz, Asylgesetz u.a., Änderung' needs a human reading
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for XXV/I/1586: CitizenGO's position on 'Integrationsgesetz,))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `XXV/I/1586@XXV/NRSITZ/179#Seite_0238.html` in config/at_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc at --confirm 'XXV/I/1586@XXV/NRSITZ/179#Seite_0238.html' --by 'Christopher Joyce'`

### 18. `XXVII/I/2202@XXVII/NRSITZ/241#TEXTOBJ_310825` Gesetzesvorschlag in zweiter Lesung

- **Why first (58 points):** a vote on the whole text; tier 1; close: 57-54; meaning line quotes the source.
- **When / result:** 2023-11-24; Nationalrat; angenommen
- **On:** Meldegesetz, Personenstandsgesetz u.a., Änderung
- **Area:** sex-based rights
- **Lobbies:** Dafür: ÖVP 44, GRÜNE 13. Dagegen: FPÖ 23, SPÖ 23, NEOS 8 (counts include members DERIVED from their group's vote, X5)
- Meaning: **Dafür** = to pass the text “Meldegesetz, Personenstandsgesetz u.a., Änderung” at second reading; **Dagegen** = against passing it. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for XXVII/I/2202: CitizenGO's position on 'Meldegesetz, Personenstandsgesetz u.a., Änderung' needs a human reading. Add a `bill_directions` line or write yea/nay here.
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for XXVII/I/2202: CitizenGO's position on 'Meldegesetz, Pers))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `XXVII/I/2202@XXVII/NRSITZ/241#TEXTOBJ_310825` in config/at_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc at --confirm 'XXVII/I/2202@XXVII/NRSITZ/241#TEXTOBJ_310825' --by 'Christopher Joyce'`

### 19. `XXVII/I/2202@XXVII/NRSITZ/241#TEXTOBJ_310825+2` Gesetzesvorschlag in dritter Lesung

- **Why first (58 points):** a vote on the whole text; tier 1; close: 57-54; meaning line quotes the source.
- **When / result:** 2023-11-24; Nationalrat; angenommen
- **On:** Meldegesetz, Personenstandsgesetz u.a., Änderung
- **Area:** sex-based rights
- **Lobbies:** Dafür: ÖVP 44, GRÜNE 13. Dagegen: FPÖ 23, SPÖ 23, NEOS 8 (counts include members DERIVED from their group's vote, X5)
- Meaning: **Dafür** = to pass the text “Meldegesetz, Personenstandsgesetz u.a., Änderung” at third reading; **Dagegen** = against passing it. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: A vote on the whole text or the motion itself, but no bill direction is on file for XXVII/I/2202: CitizenGO's position on 'Meldegesetz, Personenstandsgesetz u.a., Änderung' needs a human reading. Add a `bill_directions` line or write yea/nay here.
- **Auto-check:** left for a person: needs reading (no values proposed (A vote on the whole text or the motion itself, but no bill direction is on file for XXVII/I/2202: CitizenGO's position on 'Meldegesetz, Pers))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `XXVII/I/2202@XXVII/NRSITZ/241#TEXTOBJ_310825+2` in config/at_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc at --confirm 'XXVII/I/2202@XXVII/NRSITZ/241#TEXTOBJ_310825+2' --by 'Christopher Joyce'`

### 20. `XXVII/A/1600@XXVII/NRSITZ/111#TEXTOBJ_247941` Antrag, den ablehnenden Ausschussbericht zur Kenntnis zu nehmen

- **Why first (57 points):** a motion to reject the text; the last such vote on its bill; tier 1; close-ish: 55-49; meaning line quotes the source.
- **When / result:** 2021-06-16; Nationalrat; angenommen
- **On:** Konversionstherapien stoppen – einstimmigen Entschließungsantrag aus 2019 endlich umsetzen
- **Area:** conversion practices
- **Lobbies:** Dafür: ÖVP 42, GRÜNE 13. Dagegen: SPÖ 21, FPÖ 20, NEOS 8 (counts include members DERIVED from their group's vote, X5)
- Meaning: **Dafür** = to reject the text “Konversionstherapien stoppen - einstimmigen Entschließungsantrag aus 2019 endlich…” outright at this stage (a motion to reject); **Dagegen** = against rejecting it, so it goes on. _(by rule, from the vote's wording and the bill)_
- **Proposed:** nothing: A motion to reject the text (the sides are swapped), but no bill direction is on file for XXVII/A/1600: CitizenGO's position on 'Konversionstherapien stoppen – einstimmigen Entschließungsantrag aus 2019 endlich umsetzen' needs a human reading. Add a `bill_dire
- **Auto-check:** left for a person: needs reading (no values proposed (A motion to reject the text (the sides are swapped), but no bill direction is on file for XXVII/A/1600: CitizenGO's position on 'Konversions))
- **Sign:** first write `yea:`/`nay:` and the why lines (or `placeable: false` and a `reason:`) under `XXVII/A/1600@XXVII/NRSITZ/111#TEXTOBJ_247941` in config/at_stance.yaml and set `status: draft`, then `python3 tools/country_5ca.py --cc at --confirm 'XXVII/A/1600@XXVII/NRSITZ/111#TEXTOBJ_247941' --by 'Christopher Joyce'`

## By area (rank in the whole list)

- **abortion** (9 waiting): #11 `XXIV/A/1421@NR/2011-07-08#1` 2011-07-08, 63 pts; #40 `XXVI/UEA/208@XXVI/NRSITZ/70#Seite_0134.html` 2019-04-24, 48 pts; #41 `XXV/UEA/891@XXV/NRSITZ/183#Seite_0225.html` 2017-06-07, 48 pts
- **assisted dying** (10 waiting): #1 `XXVIII/I/525@BR/BRSITZ/993#22` 2026-07-15, 85 pts; #34 `XXVII/I/1177@BR/BRSITZ/936#TEXTOBJ_259712` 2021-12-22, 48 pts; #56 `XXVII/I/1177@XXVII/NRSITZ/137#TEXTOBJ_259177` 2021-12-16, 38 pts
- **gender medicine and children** (1 waiting): #27 `XXVII/UEA/1219@XXVII/NRSITZ/259#TEXTOBJ_322050` 2024-04-17, 48 pts
- **conversion practices** (12 waiting): #3 `XXVII/UEA/1024@XXVII/NRSITZ/202#TEXTOBJ_291396` 2023-03-01, 68 pts; #20 `XXVII/A/1600@XXVII/NRSITZ/111#TEXTOBJ_247941` 2021-06-16, 57 pts; #61 `XXVII/A/1600@XXVII/NRSITZ/111#RU_247710` 2021-06-16, 38 pts
- **sex-based rights** (49 waiting): #2 `XXVII/I/2202@BR/BRSITZ/960#TEXTOBJ_311435` 2023-12-07, 68 pts; #4 `XXVII/UEA/985@XXVII/NRSITZ/191#TEXTOBJ_287070` 2022-12-15, 68 pts; #13 `XXVII/UEA/466@XXVII/NRSITZ/85#TEXTOBJ_237798` 2021-02-24, 62 pts
- **parental rights and education** (5 waiting): #32 `XXVII/UEA/1023@XXVII/NRSITZ/202#TEXTOBJ_291396` 2023-03-01, 48 pts; #39 `XXVI/A/911@XXVI/NRSITZ/86#Seite_0284.html+2` 2019-07-03, 48 pts; #47 `XXVII/A/927@XXVII/NRSITZ/64#TEXTOBJ_230253` 2020-11-20, 43 pts
- **free speech and civil liberties** (23 waiting): #6 `XXIV/UEA/639@NR/2011-04-28#1` 2011-04-28, 68 pts; #7 `XXIV/UEA/640@NR/2011-04-28#1` 2011-04-28, 68 pts; #14 `XXVII/I/463@XXVII/NRSITZ/69#TEXTOBJ_231604+2` 2020-12-10, 62 pts
- **religious freedom** (31 waiting): #12 `XXIV/A/1261@NR/2011-07-06#1` 2011-07-06, 63 pts; #17 `XXV/I/1586@XXV/NRSITZ/179#Seite_0238.html` 2017-05-16, 62 pts; #21 `XXVII/I/850@BR/BRSITZ/929#TEXTOBJ_251587` 2021-07-15, 56 pts
- **marriage and family** (5 waiting): #16 `XXV/UEA/910@XXV/NRSITZ/188#Seite_0363.html` 2017-06-28, 62 pts; #26 `XXVII/UEA/1237@XXVII/NRSITZ/266#TEXTOBJ_325496` 2024-06-12, 48 pts; #36 `XXVII/UEA/496@XXVII/NRSITZ/91#TEXTOBJ_240814` 2021-03-25, 48 pts
- **surrogacy and embryology** (16 waiting): #9 `XXIV/A/1381@NR/2013-04-26#1` 2013-04-26, 63 pts; #28 `XXVII/A/3754@BR/BRSITZ/961#TEXTOBJ_314345` 2023-12-20, 48 pts; #30 `XXVII/A/3755@XXVII/NRSITZ/247#TEXTOBJ_313433+2` 2023-12-15, 48 pts
- **prostitution and trafficking** (10 waiting): #5 `XXIV/UEA/736@NR/2011-11-18#1` 2011-11-18, 68 pts; #8 `XXIV/A/1632@NR/2013-05-23#1` 2013-05-23, 63 pts; #10 `XXIV/A/1785@NR/2012-01-19#1` 2012-01-19, 63 pts

## How the points work

Kind of vote: whole text +30, motion to reject or inverted +25, amendment or article -10, procedure -30; the last such vote on its bill +10. Watched bill +15 (else tier 1 +5). Values already proposed +15. Margin within 5% +20, 10% +14, 20% +8; near-unanimous (smaller side under 5%) -15. Split groups +3 each (at most +15) and +1 per two members against their group (at most +10). Meaning line ready +10 (quoting the source +3). A campaign outcome +25, on a campaign's ground +10, feeding a brief +10. Within 90 days +15, a year +10, two years +5. Left for a person by Chris +40. No longer on our ground in the store -100. Collated-only readings (an area excluded from the 5CA) are not listed: they place nobody. Ties: newer first.

