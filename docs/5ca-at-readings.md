# Austria 5CA: readings to sign

Drafted by `tools/country_5ca.py` (src/country5ca.py) from the store's watched and tier-1 votes, by rules, never by a model. **Nothing here places anyone until it is confirmed**: automatically on Chris's delegation when every check passes (11 October 2026, `--auto-confirm`), otherwise by a named person. Only the Klub's vote is recorded: every member row is DERIVED (X5). Committee votes are not sheeted (no membership list).

**To amend any reading** (a signer for at in `config/stance_signers.yaml`): `python3 tools/country_5ca.py --cc at --amend KEY --yea N --nay N --by NAME --why "..."`, or `--take-out` instead of the values to put it out of play. An amended reading is never touched by the automation again.

**How to sign.** Tick `[x]` on each reading you accept as drafted, then run `python3 tools/country_5ca.py --cc at --sign-from-doc --by NAME` (it sets `status: confirmed` with `confirmed_by` and `confirmed_on` in `config/at_stance.yaml`). To change a value, edit the stance file first. A reading that needs reading has no box: write `yea:`/`nay:` in the stance file, set `status: draft`, then confirm it.

Counts: 53 proposed, 97 procedural (evidence only), 13 need reading, 21 confirmed (19 automatically). 7 more are collated only (an area excluded from the 5CA, e.g. migration): they place nobody and need no one.

## Proposed readings

### [ ] `BR/UEA-BR/792@BR/BRSITZ/985#142.2` Antrag

- **When / result:** 2025-12-18; Bundesrat; abgelehnt
- **On:** Kopftuchverbot für Lehrerinnen und Schulpersonal
- **Lobbies:** Dafür: FPÖ 16. Dagegen: ÖVP 22, SPÖ 18 (counts include members DERIVED from their group's vote, X5)
- Meaning: **Dafür** = to support a motion on a headscarf ban for female teachers and other school staff; **Dagegen** = to oppose the motion on a headscarf ban for female teachers and other school staff. _(read by the free session judge)_
- **Proposed direction:** Dafür +2 (Voted Dafür (for passing it) on 'Kopftuchverbot für Lehrerinnen und Schulpersonal': with CitizenGO's position.); Dagegen -2 (Voted Dagegen on 'Kopftuchverbot für Lehrerinnen und Schulpersonal': against CitizenGO's position.)
- **Reasoning:** Area 8. Bill direction drafted: passing it is WITH us. A headscarf ban: religious-symbol bans are with us, veils included (Chris, 12 October 2026). Drafted by Claude for Chris, 28 October 2026 (decisions page: 'Claude drafts directions for Chris').
- **Auto-check:** left for a person: direction not settled (no bill direction applies); 1 more

### [ ] `BR/UEA-BR/761@BR/BRSITZ/980#28` Antrag

- **When / result:** 2025-07-17; Bundesrat; abgelehnt
- **On:** Kopftuchverbot an Österreichs Schulen
- **Lobbies:** Dafür: FPÖ 16. Dagegen: ÖVP 22, SPÖ 18 (counts include members DERIVED from their group's vote, X5)
- Meaning: **Dafür** = to support a motion on a headscarf ban in Austrian schools; **Dagegen** = to oppose the motion on a headscarf ban in Austrian schools. _(read by the free session judge)_
- **Proposed direction:** Dafür +2 (Voted Dafür (for passing it) on 'Kopftuchverbot an Österreichs Schulen': with CitizenGO's position.); Dagegen -2 (Voted Dagegen on 'Kopftuchverbot an Österreichs Schulen': against CitizenGO's position.)
- **Reasoning:** Area 8. Bill direction drafted: passing it is WITH us. A headscarf ban: religious-symbol bans are with us, veils included (Chris, 12 October 2026). Drafted by Claude for Chris, 28 October 2026 (decisions page: 'Claude drafts directions for Chris').
- **Auto-check:** left for a person: direction not settled (no bill direction applies); 1 more

### [ ] `XXVII/UEA/1219@XXVII/NRSITZ/259#TEXTOBJ_322050` Unselbständiger Entschließungsantrag

- **When / result:** 2024-04-17; Nationalrat; abgelehnt
- **On:** Verbot von Off-Label-Verschreibung von "Pubertätsblockern"
- **Lobbies:** Dafür: FPÖ 23. Dagegen: ÖVP 44, SPÖ 23, GRÜNE 13, NEOS 8 (counts include members DERIVED from their group's vote, X5)
- Meaning: **Dafür** = to adopt the resolution motion on XXVII/UEA/1219 (Verbot von Off-Label-Verschreibung von "Pubertätsblockern": Bans off-label puberty blockers: with us (area 3)); **Dagegen** = against adopting the resolution. _(by rule, from the vote's wording and the bill)_
- **Proposed direction:** Dafür +2 (Voted Dafür (for passing it) on 'Verbot von Off-Label-Verschreibung von "Pubertätsblockern"': with CitizenGO's position.); Dagegen -2 (Voted Dagegen on 'Verbot von Off-Label-Verschreibung von "Pubertätsblockern"': against CitizenGO's position.)
- **Reasoning:** Area 3. Bill direction drafted: passing it is WITH us. Bans off-label puberty blockers: with us (area 3). Drafted by Claude for Chris, 28 October 2026 (decisions page: 'Claude drafts directions for Chris').
- **Auto-check:** left for a person: direction not settled (no bill direction applies)

### [ ] `XXVII/I/2354@BR/BRSITZ/961#TEXTOBJ_314345` Antrag, keinen Einspruch zu erheben

- **When / result:** 2023-12-20; Bundesrat; angenommen
- **On:** Personenstandsgesetz, Änderung
- **Lobbies:** Dafür: ÖVP 17, SPÖ 7. Dagegen: FPÖ 9 (counts include members DERIVED from their group's vote, X5)
- Meaning: **Dafür** = to raise no objection to XXVII/I/2354 (Personenstandsgesetz, Änderung: The civil-status change tied to the 2023 parentage law ('removing unequal…), letting the law proceed; **Dagegen** = for objecting to it, sending it back to the Nationalrat. _(by rule, from the vote's wording and the bill)_
- **Proposed direction:** Dafür -2 (Voted Dafür (for passing it) on 'Personenstandsgesetz, Änderung': against CitizenGO's position.); Dagegen +2 (Voted Dagegen on 'Personenstandsgesetz, Änderung': with CitizenGO's position.)
- **Reasoning:** Area 5. Bill direction drafted: passing it is AGAINST us. The civil-status change tied to the 2023 parentage law ('removing unequal treatment in parenthood'): against us (areas 9 and 10). Drafted by Claude for Chris, 28 October 2026 (decisions page: 'Claude drafts directions for Chris').
- **Auto-check:** left for a person: direction not settled (no bill direction applies)

### [ ] `XXVII/A/3754@BR/BRSITZ/961#TEXTOBJ_314345` Antrag, keinen Einspruch zu erheben

- **When / result:** 2023-12-20; Bundesrat; angenommen
- **On:** Abstammungsrechts-Anpassungsgesetz 2023 – AbAG 2023
- **Lobbies:** Dafür: ÖVP 17, SPÖ 7. Dagegen: FPÖ 9 (counts include members DERIVED from their group's vote, X5)
- Meaning: **Dafür** = to raise no objection to XXVII/A/3754 (Abstammungsrechts-Anpassungsgesetz 2023 - AbAG 2023: Parentage law adjusted so a mother's female partner…), letting the law proceed; **Dagegen** = for objecting to it, sending it back to the Nationalrat. _(by rule, from the vote's wording and the bill)_
- **Proposed direction:** Dafür -2 (Voted Dafür (for passing it) on 'Abstammungsrechts-Anpassungsgesetz 2023 – AbAG 2023': against CitizenGO's position.); Dagegen +2 (Voted Dagegen on 'Abstammungsrechts-Anpassungsgesetz 2023 – AbAG 2023': with CitizenGO's position.)
- **Reasoning:** Area 10. Bill direction drafted: passing it is AGAINST us. Parentage law adjusted so a mother's female partner becomes the child's second parent after donor conception: against us (areas 9 and 10). Drafted by Claude for Chris, 28 October 2026 (decisions page: 'Claude drafts directions for Chris').
- **Auto-check:** left for a person: direction not settled (no bill direction applies)

### [ ] `BR/UEA-BR/677@BR/BRSITZ/961#TEXTOBJ_314189` Antrag

- **When / result:** 2023-12-20; Bundesrat; abgelehnt
- **On:** Den Digital Services Act in der Praxis zum Leben erwecken
- **Lobbies:** Dafür: SPÖ 7. Dagegen: ÖVP 17, FPÖ 9 (counts include members DERIVED from their group's vote, X5)
- Meaning: **Dafür** = supporting the SPÖ motion to bring the Digital Services Act to life in practice; **Dagegen** = opposing the SPÖ motion to bring the Digital Services Act to life in practice. _(read by the free session judge)_
- **Proposed direction:** Dafür -2 (Voted Dafür (for passing it) on 'Den Digital Services Act in der Praxis zum Leben erwecken': against CitizenGO's position.); Dagegen +2 (Voted Dagegen on 'Den Digital Services Act in der Praxis zum Leben erwecken': with CitizenGO's position.)
- **Reasoning:** Area 7. Bill direction drafted: passing it is AGAINST us. SPÖ call to enforce the Digital Services Act harder against platforms: against us (area 7, online-speech overreach). Drafted by Claude for Chris, 28 October 2026 (decisions page: 'Claude drafts directions for Chris').
- **Auto-check:** left for a person: direction not settled (no bill direction applies); 1 more

### [ ] `XXVII/UEA/1176@XXVII/NRSITZ/247#TEXTOBJ_313917` Unselbständiger Entschließungsantrag

- **When / result:** 2023-12-15; Nationalrat; abgelehnt
- **On:** Den Digital Services Act in der Praxis zum Leben erwecken
- **Lobbies:** Dafür: SPÖ 23. Dagegen: ÖVP 44, FPÖ 23, GRÜNE 13, NEOS 8 (counts include members DERIVED from their group's vote, X5)
- Meaning: **Dafür** = to adopt the resolution motion on XXVII/UEA/1176 (Den Digital Services Act in der Praxis zum Leben erwecken: SPÖ call to enforce the Digital Services Act…); **Dagegen** = against adopting the resolution. _(by rule, from the vote's wording and the bill)_
- **Proposed direction:** Dafür -2 (Voted Dafür (for passing it) on 'Den Digital Services Act in der Praxis zum Leben erwecken': against CitizenGO's position.); Dagegen +2 (Voted Dagegen on 'Den Digital Services Act in der Praxis zum Leben erwecken': with CitizenGO's position.)
- **Reasoning:** Area 7. Bill direction drafted: passing it is AGAINST us. SPÖ call to enforce the Digital Services Act harder against platforms: against us (area 7, online-speech overreach). Drafted by Claude for Chris, 28 October 2026 (decisions page: 'Claude drafts directions for Chris').
- **Auto-check:** left for a person: direction not settled (no bill direction applies)

### [ ] `XXVII/I/2354@XXVII/NRSITZ/247#TEXTOBJ_313433+2` Gesetzesvorschlag in dritter Lesung

- **When / result:** 2023-12-15; Nationalrat; angenommen
- **On:** Personenstandsgesetz, Änderung
- **Lobbies:** Dafür: ÖVP 44, SPÖ 23, GRÜNE 13, NEOS 8. Dagegen: FPÖ 23 (counts include members DERIVED from their group's vote, X5)
- Meaning: **Dafür** = to pass XXVII/I/2354 (Personenstandsgesetz, Änderung: The civil-status change tied to the 2023 parentage law ('removing unequal…) at third reading; **Dagegen** = against passing it. _(by rule, from the vote's wording and the bill)_
- **Proposed direction:** Dafür -2 (Voted Dafür (for passing it) on 'Personenstandsgesetz, Änderung': against CitizenGO's position.); Dagegen +2 (Voted Dagegen on 'Personenstandsgesetz, Änderung': with CitizenGO's position.)
- **Reasoning:** Area 5. Bill direction drafted: passing it is AGAINST us. The civil-status change tied to the 2023 parentage law ('removing unequal treatment in parenthood'): against us (areas 9 and 10). Drafted by Claude for Chris, 28 October 2026 (decisions page: 'Claude drafts directions for Chris').
- **Auto-check:** left for a person: direction not settled (no bill direction applies)

### [ ] `XXVII/I/2354@XXVII/NRSITZ/247#TEXTOBJ_313433` Gesetzesvorschlag in zweiter Lesung

- **When / result:** 2023-12-15; Nationalrat; angenommen
- **On:** Personenstandsgesetz, Änderung
- **Lobbies:** Dafür: ÖVP 44, SPÖ 23, GRÜNE 13, NEOS 8. Dagegen: FPÖ 23 (counts include members DERIVED from their group's vote, X5)
- Meaning: **Dafür** = to pass XXVII/I/2354 (Personenstandsgesetz, Änderung: The civil-status change tied to the 2023 parentage law ('removing unequal…) at second reading; **Dagegen** = against passing it. _(by rule, from the vote's wording and the bill)_
- **Proposed direction:** Dafür -2 (Voted Dafür (for passing it) on 'Personenstandsgesetz, Änderung': against CitizenGO's position.); Dagegen +2 (Voted Dagegen on 'Personenstandsgesetz, Änderung': with CitizenGO's position.)
- **Reasoning:** Area 5. Bill direction drafted: passing it is AGAINST us. The civil-status change tied to the 2023 parentage law ('removing unequal treatment in parenthood'): against us (areas 9 and 10). Drafted by Claude for Chris, 28 October 2026 (decisions page: 'Claude drafts directions for Chris').
- **Auto-check:** left for a person: direction not settled (no bill direction applies)

### [ ] `XXVII/A/3755@XXVII/NRSITZ/247#TEXTOBJ_313433+2` Entschließungsantrag

- **When / result:** 2023-12-15; Nationalrat; angenommen
- **On:** Einrichtung eines zentralen Registers über Samen- und Eizellspenden
- **Lobbies:** Dafür: ÖVP 44, FPÖ 23, GRÜNE 13, NEOS 8. Dagegen: SPÖ 23 (counts include members DERIVED from their group's vote, X5)
- Meaning: **Dafür** = to adopt the resolution motion on XXVII/A/3755 (Einrichtung eines zentralen Registers über Samen- und Eizellspenden: A central register of sperm and egg…); **Dagegen** = against adopting the resolution. _(by rule, from the vote's wording and the bill)_
- **Proposed direction:** Dafür +2 (Voted Dafür (for passing it) on 'Einrichtung eines zentralen Registers über Samen- und Eizellspenden': with CitizenGO's position.); Dagegen -2 (Voted Dagegen on 'Einrichtung eines zentralen Registers über Samen- und Eizellspenden': against CitizenGO's position.)
- **Reasoning:** Area 10. Bill direction drafted: passing it is WITH us. A central register of sperm and egg donations, so donor-conceived children can learn their origins: with us (area 10: it regulates rather than eases IVF). Flag for Chris. Drafted by Claude for Chris, 28 October 2026 (decisions page: 'Claude drafts directions for Chris').
- **Auto-check:** left for a person: direction not settled (no bill direction applies)

### [ ] `XXVII/A/3755@XXVII/NRSITZ/247#TEXTOBJ_313433` Entschließungsantrag

- **When / result:** 2023-12-15; Nationalrat; angenommen
- **On:** Einrichtung eines zentralen Registers über Samen- und Eizellspenden
- **Lobbies:** Dafür: ÖVP 44, FPÖ 23, GRÜNE 13, NEOS 8. Dagegen: SPÖ 23 (counts include members DERIVED from their group's vote, X5)
- Meaning: **Dafür** = to adopt the resolution motion on XXVII/A/3755 (Einrichtung eines zentralen Registers über Samen- und Eizellspenden: A central register of sperm and egg…); **Dagegen** = against adopting the resolution. _(by rule, from the vote's wording and the bill)_
- **Proposed direction:** Dafür +2 (Voted Dafür (for passing it) on 'Einrichtung eines zentralen Registers über Samen- und Eizellspenden': with CitizenGO's position.); Dagegen -2 (Voted Dagegen on 'Einrichtung eines zentralen Registers über Samen- und Eizellspenden': against CitizenGO's position.)
- **Reasoning:** Area 10. Bill direction drafted: passing it is WITH us. A central register of sperm and egg donations, so donor-conceived children can learn their origins: with us (area 10: it regulates rather than eases IVF). Flag for Chris. Drafted by Claude for Chris, 28 October 2026 (decisions page: 'Claude drafts directions for Chris').
- **Auto-check:** left for a person: direction not settled (no bill direction applies)

### [ ] `XXVII/A/3754@XXVII/NRSITZ/247#TEXTOBJ_313919+2` Gesetzesvorschlag in dritter Lesung

- **When / result:** 2023-12-15; Nationalrat; angenommen; Dafür 129, Dagegen 25
- **On:** Abstammungsrechts-Anpassungsgesetz 2023 – AbAG 2023
- Meaning: **Dafür** = to pass XXVII/A/3754 (Abstammungsrechts-Anpassungsgesetz 2023 - AbAG 2023: Parentage law adjusted so a mother's female partner…) at third reading; **Dagegen** = against passing it. _(by rule, from the vote's wording and the bill)_
- **Proposed direction:** Dafür -2 (Voted Dafür (for passing it) on 'Abstammungsrechts-Anpassungsgesetz 2023 – AbAG 2023': against CitizenGO's position.); Dagegen +2 (Voted Dagegen on 'Abstammungsrechts-Anpassungsgesetz 2023 – AbAG 2023': with CitizenGO's position.)
- **Reasoning:** Area 10. Bill direction drafted: passing it is AGAINST us. Parentage law adjusted so a mother's female partner becomes the child's second parent after donor conception: against us (areas 9 and 10). Drafted by Claude for Chris, 28 October 2026 (decisions page: 'Claude drafts directions for Chris').
- **Auto-check:** left for a person: direction not settled (no bill direction applies)

### [ ] `XXVII/A/3754@XXVII/NRSITZ/247#TEXTOBJ_313919` Gesetzesvorschlag in zweiter Lesung

- **When / result:** 2023-12-15; Nationalrat; angenommen
- **On:** Abstammungsrechts-Anpassungsgesetz 2023 – AbAG 2023
- **Lobbies:** Dafür: ÖVP 44, SPÖ 23, GRÜNE 13, NEOS 8. Dagegen: FPÖ 23 (counts include members DERIVED from their group's vote, X5)
- Meaning: **Dafür** = to pass XXVII/A/3754 (Abstammungsrechts-Anpassungsgesetz 2023 - AbAG 2023: Parentage law adjusted so a mother's female partner…) at second reading; **Dagegen** = against passing it. _(by rule, from the vote's wording and the bill)_
- **Proposed direction:** Dafür -2 (Voted Dafür (for passing it) on 'Abstammungsrechts-Anpassungsgesetz 2023 – AbAG 2023': against CitizenGO's position.); Dagegen +2 (Voted Dagegen on 'Abstammungsrechts-Anpassungsgesetz 2023 – AbAG 2023': with CitizenGO's position.)
- **Reasoning:** Area 10. Bill direction drafted: passing it is AGAINST us. Parentage law adjusted so a mother's female partner becomes the child's second parent after donor conception: against us (areas 9 and 10). Drafted by Claude for Chris, 28 October 2026 (decisions page: 'Claude drafts directions for Chris').
- **Auto-check:** left for a person: direction not settled (no bill direction applies)

### [ ] `XXVII/I/2202@BR/BRSITZ/960#TEXTOBJ_311435` Antrag, keinen Einspruch zu erheben

- **When / result:** 2023-12-07; Bundesrat; angenommen
- **On:** Meldegesetz, Personenstandsgesetz u.a., Änderung
- **Lobbies:** Dafür: ÖVP 17. Dagegen: FPÖ 9, SPÖ 7 (counts include members DERIVED from their group's vote, X5)
- Meaning: **Dafür** = to raise no objection to XXVII/I/2202 (Meldegesetz, Personenstandsgesetz u.a., Änderung: Moves civil-status and registration procedures onto the…), letting the law proceed; **Dagegen** = for objecting to it, sending it back to the Nationalrat. _(by rule, from the vote's wording and the bill)_
- **Proposed direction:** Dafür -2 (Voted Dafür (for passing it) on 'Meldegesetz, Personenstandsgesetz u.a., Änderung': against CitizenGO's position.); Dagegen +2 (Voted Dagegen on 'Meldegesetz, Personenstandsgesetz u.a., Änderung': with CitizenGO's position.)
- **Reasoning:** Area 5. Bill direction drafted: passing it is AGAINST us. Moves civil-status and registration procedures onto the E-ID (ID Austria) framework: against us (area 7, 'against Digital ID', Chris, 20 October 2026). Flag: the rest of the bill is technical. Drafted by Claude for Chris, 28 October 2026 (decisions page: 'Claude drafts directions for Chris').
- **Auto-check:** left for a person: direction not settled (no bill direction applies)

### [ ] `XXVII/I/2202@XXVII/NRSITZ/241#TEXTOBJ_310825+2` Gesetzesvorschlag in dritter Lesung

- **When / result:** 2023-11-24; Nationalrat; angenommen
- **On:** Meldegesetz, Personenstandsgesetz u.a., Änderung
- **Lobbies:** Dafür: ÖVP 44, GRÜNE 13. Dagegen: FPÖ 23, SPÖ 23, NEOS 8 (counts include members DERIVED from their group's vote, X5)
- Meaning: **Dafür** = to pass XXVII/I/2202 (Meldegesetz, Personenstandsgesetz u.a., Änderung: Moves civil-status and registration procedures onto the…) at third reading; **Dagegen** = against passing it. _(by rule, from the vote's wording and the bill)_
- **Proposed direction:** Dafür -2 (Voted Dafür (for passing it) on 'Meldegesetz, Personenstandsgesetz u.a., Änderung': against CitizenGO's position.); Dagegen +2 (Voted Dagegen on 'Meldegesetz, Personenstandsgesetz u.a., Änderung': with CitizenGO's position.)
- **Reasoning:** Area 5. Bill direction drafted: passing it is AGAINST us. Moves civil-status and registration procedures onto the E-ID (ID Austria) framework: against us (area 7, 'against Digital ID', Chris, 20 October 2026). Flag: the rest of the bill is technical. Drafted by Claude for Chris, 28 October 2026 (decisions page: 'Claude drafts directions for Chris').
- **Auto-check:** left for a person: direction not settled (no bill direction applies)

### [ ] `XXVII/I/2202@XXVII/NRSITZ/241#TEXTOBJ_310825` Gesetzesvorschlag in zweiter Lesung

- **When / result:** 2023-11-24; Nationalrat; angenommen
- **On:** Meldegesetz, Personenstandsgesetz u.a., Änderung
- **Lobbies:** Dafür: ÖVP 44, GRÜNE 13. Dagegen: FPÖ 23, SPÖ 23, NEOS 8 (counts include members DERIVED from their group's vote, X5)
- Meaning: **Dafür** = to pass XXVII/I/2202 (Meldegesetz, Personenstandsgesetz u.a., Änderung: Moves civil-status and registration procedures onto the…) at second reading; **Dagegen** = against passing it. _(by rule, from the vote's wording and the bill)_
- **Proposed direction:** Dafür -2 (Voted Dafür (for passing it) on 'Meldegesetz, Personenstandsgesetz u.a., Änderung': against CitizenGO's position.); Dagegen +2 (Voted Dagegen on 'Meldegesetz, Personenstandsgesetz u.a., Änderung': with CitizenGO's position.)
- **Reasoning:** Area 5. Bill direction drafted: passing it is AGAINST us. Moves civil-status and registration procedures onto the E-ID (ID Austria) framework: against us (area 7, 'against Digital ID', Chris, 20 October 2026). Flag: the rest of the bill is technical. Drafted by Claude for Chris, 28 October 2026 (decisions page: 'Claude drafts directions for Chris').
- **Auto-check:** left for a person: direction not settled (no bill direction applies)

### [ ] `XXVII/A/1910@XXVII/NRSITZ/222#TEXTOBJ_300254` Antrag, den ablehnenden Ausschussbericht zur Kenntnis zu nehmen

- **When / result:** 2023-07-05; Nationalrat; angenommen
- **On:** ORF ohne Genderideologie
- **Lobbies:** Dafür: ÖVP 43, SPÖ 23, GRÜNE 13, NEOS 8. Dagegen: FPÖ 23 (counts include members DERIVED from their group's vote, X5)
- Meaning: **Dafür** = to reject XXVII/A/1910 (ORF ohne Genderideologie: FPÖ motion to keep gender ideology out of the ORF: with us (area 5)) outright at this stage (a motion to reject); **Dagegen** = against rejecting it, so it goes on. _(by rule, from the vote's wording and the bill)_
- **Proposed direction:** Dafür -2 (Voted Dafür (to reject it) on 'ORF ohne Genderideologie': against CitizenGO's position.); Dagegen +2 (Voted Dagegen on 'ORF ohne Genderideologie': with CitizenGO's position.)
- **Reasoning:** Area 5. Bill direction drafted: passing it is WITH us. FPÖ motion to keep gender ideology out of the ORF: with us (area 5). A motion to reject the text, so the sides are swapped. Drafted by Claude for Chris, 28 October 2026 (decisions page: 'Claude drafts directions for Chris').
- **Auto-check:** left for a person: direction not settled (no bill direction applies)

### [ ] `XXVII/UEA/1024@XXVII/NRSITZ/202#TEXTOBJ_291396` Unselbständiger Entschließungsantrag

- **When / result:** 2023-03-01; Nationalrat; abgelehnt
- **On:** Konversionstherapien stoppen
- **Lobbies:** Dafür: SPÖ 22, FPÖ 21, NEOS 8. Dagegen: ÖVP 43, GRÜNE 13 (counts include members DERIVED from their group's vote, X5)
- Meaning: **Dafür** = to adopt the resolution motion on XXVII/UEA/1024 (Konversionstherapien stoppen: A conversion-practices ban: against us (area 4; 'Conversion practice bans will…); **Dagegen** = against adopting the resolution. _(by rule, from the vote's wording and the bill)_
- **Proposed direction:** Dafür -2 (Voted Dafür (for passing it) on 'Konversionstherapien stoppen': against CitizenGO's position.); Dagegen +2 (Voted Dagegen on 'Konversionstherapien stoppen': with CitizenGO's position.)
- **Reasoning:** Area 4. Bill direction drafted: passing it is AGAINST us. A conversion-practices ban: against us (area 4; 'Conversion practice bans will harm parental rights and free speech', Chris, 20 October 2026). Drafted by Claude for Chris, 28 October 2026 (decisions page: 'Claude drafts directions for Chris').
- **Auto-check:** left for a person: direction not settled (no bill direction applies)

### [ ] `XXVII/UEA/1023@XXVII/NRSITZ/202#TEXTOBJ_291396` Unselbständiger Entschließungsantrag

- **When / result:** 2023-03-01; Nationalrat; abgelehnt
- **On:** endlich qualitätsvolle sexuelle Bildung garantieren
- **Lobbies:** Dafür: SPÖ 22, NEOS 8. Dagegen: ÖVP 43, FPÖ 21, GRÜNE 13 (counts include members DERIVED from their group's vote, X5)
- Meaning: **Dafür** = to adopt the resolution motion on XXVII/UEA/1023 (endlich qualitätsvolle sexuelle Bildung garantieren: SPÖ-NEOS call to guarantee 'quality sexual education'…); **Dagegen** = against adopting the resolution. _(by rule, from the vote's wording and the bill)_
- **Proposed direction:** Dafür -2 (Voted Dafür (for passing it) on 'endlich qualitätsvolle sexuelle Bildung garantieren': against CitizenGO's position.); Dagegen +2 (Voted Dagegen on 'endlich qualitätsvolle sexuelle Bildung garantieren': with CitizenGO's position.)
- **Reasoning:** Area 6. Bill direction drafted: passing it is AGAINST us. SPÖ-NEOS call to guarantee 'quality sexual education' (outside sex-ed associations in schools): against us (area 6). Drafted by Claude for Chris, 28 October 2026 (decisions page: 'Claude drafts directions for Chris').
- **Auto-check:** left for a person: direction not settled (no bill direction applies)

### [ ] `XXVII/A/2824@XXVII/NRSITZ/191#TEXTOBJ_286874+2` Entschließungsantrag

- **When / result:** 2022-12-15; Nationalrat; angenommen
- **On:** Schutz ethnischer, kultureller und religiöser Minderheiten vor Verfolgung
- **Lobbies:** Dafür: ÖVP 43, SPÖ 22, GRÜNE 13, NEOS 8. Dagegen: FPÖ 21 (counts include members DERIVED from their group's vote, X5)
- Meaning: **Dafür** = to adopt the resolution motion on XXVII/A/2824 (Schutz ethnischer, kultureller und religiöser Minderheiten vor Verfolgung: Protection of ethnic, cultural and…); **Dagegen** = against adopting the resolution. _(by rule, from the vote's wording and the bill)_
- **Proposed direction:** Dafür +2 (Voted Dafür (for passing it) on 'Schutz ethnischer, kultureller und religiöser Minderheiten vor Verfolgung': with CitizenGO's position.); Dagegen -2 (Voted Dagegen on 'Schutz ethnischer, kultureller und religiöser Minderheiten vor Verfolgung': against CitizenGO's position.)
- **Reasoning:** Area 8. Bill direction drafted: passing it is WITH us. Protection of ethnic, cultural and religious minorities from persecution: with us (area 8). Drafted by Claude for Chris, 28 October 2026 (decisions page: 'Claude drafts directions for Chris').
- **Auto-check:** left for a person: direction not settled (no bill direction applies)

### [ ] `XXVII/A/2824@XXVII/NRSITZ/191#TEXTOBJ_286874` Entschließungsantrag

- **When / result:** 2022-12-15; Nationalrat; angenommen
- **On:** Schutz ethnischer, kultureller und religiöser Minderheiten vor Verfolgung
- **Lobbies:** Dafür: ÖVP 43, SPÖ 22, GRÜNE 13, NEOS 8. Dagegen: FPÖ 21 (counts include members DERIVED from their group's vote, X5)
- Meaning: **Dafür** = to adopt the resolution motion on XXVII/A/2824 (Schutz ethnischer, kultureller und religiöser Minderheiten vor Verfolgung: Protection of ethnic, cultural and…); **Dagegen** = against adopting the resolution. _(by rule, from the vote's wording and the bill)_
- **Proposed direction:** Dafür +2 (Voted Dafür (for passing it) on 'Schutz ethnischer, kultureller und religiöser Minderheiten vor Verfolgung': with CitizenGO's position.); Dagegen -2 (Voted Dagegen on 'Schutz ethnischer, kultureller und religiöser Minderheiten vor Verfolgung': against CitizenGO's position.)
- **Reasoning:** Area 8. Bill direction drafted: passing it is WITH us. Protection of ethnic, cultural and religious minorities from persecution: with us (area 8). Drafted by Claude for Chris, 28 October 2026 (decisions page: 'Claude drafts directions for Chris').
- **Auto-check:** left for a person: direction not settled (no bill direction applies)

### [ ] `XXVII/I/1177@BR/BRSITZ/936#TEXTOBJ_259712` Antrag, keinen Einspruch zu erheben

- **When / result:** 2021-12-22; Bundesrat; angenommen
- **On:** Sterbeverfügungsgesetz; Suchtmittelgesetz, Strafgesetzbuch, Änderung
- **Lobbies:** Dafür: ÖVP 10, SPÖ 2. Dagegen: FPÖ 7 (counts include members DERIVED from their group's vote, X5)
- Meaning: **Dafür** = to raise no objection to XXVII/I/1177 (Sterbeverfügungsgesetz; Suchtmittelgesetz, Strafgesetzbuch, Änderung: The 2021 law that legalised assisted…), letting the law proceed; **Dagegen** = for objecting to it, sending it back to the Nationalrat. _(by rule, from the vote's wording and the bill)_
- **Proposed direction:** Dafür -2 (Voted Dafür (for passing it) on 'Sterbeverfügungsgesetz; Suchtmittelgesetz, Strafgesetzbuch, Änderung': against CitizenGO's position.); Dagegen +2 (Voted Dagegen on 'Sterbeverfügungsgesetz; Suchtmittelgesetz, Strafgesetzbuch, Änderung': with CitizenGO's position.)
- **Reasoning:** Area 2. Bill direction drafted: passing it is AGAINST us. The 2021 law that legalised assisted suicide in Austria: against us (area 2). Drafted by Claude for Chris, 28 October 2026 (decisions page: 'Claude drafts directions for Chris').
- **Auto-check:** left for a person: direction not settled (no bill direction applies)

### [ ] `XXVII/I/1177@XXVII/NRSITZ/137#TEXTOBJ_259177+2` Gesetzesvorschlag in dritter Lesung

- **When / result:** 2021-12-16; Nationalrat; angenommen
- **On:** Sterbeverfügungsgesetz; Suchtmittelgesetz, Strafgesetzbuch, Änderung
- **Lobbies:** Dafür: ÖVP 43, SPÖ 21, GRÜNE 13, NEOS 8. Dagegen: FPÖ 20 (counts include members DERIVED from their group's vote, X5)
- Meaning: **Dafür** = to pass XXVII/I/1177 (Sterbeverfügungsgesetz; Suchtmittelgesetz, Strafgesetzbuch, Änderung: The 2021 law that legalised assisted…) at third reading; **Dagegen** = against passing it. _(by rule, from the vote's wording and the bill)_
- **Proposed direction:** Dafür -2 (Voted Dafür (for passing it) on 'Sterbeverfügungsgesetz; Suchtmittelgesetz, Strafgesetzbuch, Änderung': against CitizenGO's position.); Dagegen +2 (Voted Dagegen on 'Sterbeverfügungsgesetz; Suchtmittelgesetz, Strafgesetzbuch, Änderung': with CitizenGO's position.)
- **Reasoning:** Area 2. Bill direction drafted: passing it is AGAINST us. The 2021 law that legalised assisted suicide in Austria: against us (area 2). Drafted by Claude for Chris, 28 October 2026 (decisions page: 'Claude drafts directions for Chris').
- **Auto-check:** left for a person: direction not settled (no bill direction applies)

### [ ] `XXVII/I/1177@XXVII/NRSITZ/137#TEXTOBJ_259177` Gesetzesvorschlag in zweiter Lesung

- **When / result:** 2021-12-16; Nationalrat; angenommen
- **On:** Sterbeverfügungsgesetz; Suchtmittelgesetz, Strafgesetzbuch, Änderung
- **Lobbies:** Dafür: ÖVP 43, SPÖ 21, GRÜNE 13, NEOS 8. Dagegen: FPÖ 20 (counts include members DERIVED from their group's vote, X5)
- Meaning: **Dafür** = to pass XXVII/I/1177 (Sterbeverfügungsgesetz; Suchtmittelgesetz, Strafgesetzbuch, Änderung: The 2021 law that legalised assisted…) at second reading; **Dagegen** = against passing it. _(by rule, from the vote's wording and the bill)_
- **Proposed direction:** Dafür -2 (Voted Dafür (for passing it) on 'Sterbeverfügungsgesetz; Suchtmittelgesetz, Strafgesetzbuch, Änderung': against CitizenGO's position.); Dagegen +2 (Voted Dagegen on 'Sterbeverfügungsgesetz; Suchtmittelgesetz, Strafgesetzbuch, Änderung': with CitizenGO's position.)
- **Reasoning:** Area 2. Bill direction drafted: passing it is AGAINST us. The 2021 law that legalised assisted suicide in Austria: against us (area 2). Drafted by Claude for Chris, 28 October 2026 (decisions page: 'Claude drafts directions for Chris').
- **Auto-check:** left for a person: direction not settled (no bill direction applies)

### [ ] `XXVII/UEA/706@XXVII/NRSITZ/131#TEXTOBJ_256603` Unselbständiger Entschließungsantrag

- **When / result:** 2021-11-19; Nationalrat; angenommen
- **On:** Angriff auf Meinungsfreiheit und LGTBIQ-Rechte in Polen
- **Lobbies:** Dafür: ÖVP 42, SPÖ 21, GRÜNE 13, NEOS 8. Dagegen: FPÖ 20 (counts include members DERIVED from their group's vote, X5)
- Meaning: **Dafür** = to adopt the resolution motion on XXVII/UEA/706 (Angriff auf Meinungsfreiheit und LGTBIQ-Rechte in Polen: Condemns Poland over 'LGBT-free zones' and related…); **Dagegen** = against adopting the resolution. _(by rule, from the vote's wording and the bill)_
- **Proposed direction:** Dafür -2 (Voted Dafür (for passing it) on 'Angriff auf Meinungsfreiheit und LGTBIQ-Rechte in Polen': against CitizenGO's position.); Dagegen +2 (Voted Dagegen on 'Angriff auf Meinungsfreiheit und LGTBIQ-Rechte in Polen': with CitizenGO's position.)
- **Reasoning:** Area 7. Bill direction drafted: passing it is AGAINST us. Condemns Poland over 'LGBT-free zones' and related measures: against us (areas 5 and 9). FPÖ alone opposed. Drafted by Claude for Chris, 28 October 2026 (decisions page: 'Claude drafts directions for Chris').
- **Auto-check:** left for a person: direction not settled (no bill direction applies)

### [ ] `XXVII/A/1600@XXVII/NRSITZ/111#TEXTOBJ_247941` Antrag, den ablehnenden Ausschussbericht zur Kenntnis zu nehmen

- **When / result:** 2021-06-16; Nationalrat; angenommen
- **On:** Konversionstherapien stoppen – einstimmigen Entschließungsantrag aus 2019 endlich umsetzen
- **Lobbies:** Dafür: ÖVP 42, GRÜNE 13. Dagegen: SPÖ 21, FPÖ 20, NEOS 8 (counts include members DERIVED from their group's vote, X5)
- Meaning: **Dafür** = to reject XXVII/A/1600 (Konversionstherapien stoppen - einstimmigen Entschließungsantrag aus 2019 endlich umsetzen: A…) outright at this stage (a motion to reject); **Dagegen** = against rejecting it, so it goes on. _(by rule, from the vote's wording and the bill)_
- **Proposed direction:** Dafür +2 (Voted Dafür (to reject it) on 'Konversionstherapien stoppen – einstimmigen Entschließungsantrag aus 2019 endlich umsetzen': with CitizenGO's position.); Dagegen -2 (Voted Dagegen on 'Konversionstherapien stoppen – einstimmigen Entschließungsantrag aus 2019 endlich umsetzen': against CitizenGO's position.)
- **Reasoning:** Area 4. Bill direction drafted: passing it is AGAINST us. A conversion-practices ban: against us (area 4; 'Conversion practice bans will harm parental rights and free speech', Chris, 20 October 2026). A motion to reject the text, so the sides are swapped. Drafted by Claude for Chris, 28 October 2026 (decisions page: 'Claude drafts directions for Chris').
- **Auto-check:** left for a person: direction not settled (no bill direction applies)

### [ ] `XXVII/UEA/496@XXVII/NRSITZ/91#TEXTOBJ_240814` Unselbständiger Entschließungsantrag

- **When / result:** 2021-03-25; Nationalrat; abgelehnt
- **On:** Erstellung einer Statistik über Kinderehen in Österreich
- **Lobbies:** Dafür: FPÖ 20, NEOS 8. Dagegen: ÖVP 42, SPÖ 19, GRÜNE 13 (counts include members DERIVED from their group's vote, X5)
- Meaning: **Dafür** = to adopt the resolution motion on XXVII/UEA/496 (Erstellung einer Statistik über Kinderehen in Österreich: A statistic on child marriages in Austria, to see…); **Dagegen** = against adopting the resolution. _(by rule, from the vote's wording and the bill)_
- **Proposed direction:** Dafür +2 (Voted Dafür (for passing it) on 'Erstellung einer Statistik über Kinderehen in Österreich': with CitizenGO's position.); Dagegen -2 (Voted Dagegen on 'Erstellung einer Statistik über Kinderehen in Österreich': against CitizenGO's position.)
- **Reasoning:** Area 9. Bill direction drafted: passing it is WITH us. A statistic on child marriages in Austria, to see and end them: with us (area 9). Flag: no signed line on child marriage. Drafted by Claude for Chris, 28 October 2026 (decisions page: 'Claude drafts directions for Chris').
- **Auto-check:** left for a person: direction not settled (no bill direction applies)

### [ ] `XXVII/I/463@XXVII/NRSITZ/69#TEXTOBJ_231604+2` Gesetzesvorschlag in dritter Lesung

- **When / result:** 2020-12-10; Nationalrat; angenommen
- **On:** Kommunikationsplattformen-Gesetz; KommAustria-Gesetz, Änderung
- **Lobbies:** Dafür: ÖVP 42, GRÜNE 13. Dagegen: FPÖ 20, SPÖ 18, NEOS 8 (counts include members DERIVED from their group's vote, X5)
- Meaning: **Dafür** = to pass XXVII/I/463 (Kommunikationsplattformen-Gesetz; KommAustria-Gesetz, Änderung: The 'Hass im Netz' platforms law: platforms…) at third reading; **Dagegen** = against passing it. _(by rule, from the vote's wording and the bill)_
- **Proposed direction:** Dafür -2 (Voted Dafür (for passing it) on 'Kommunikationsplattformen-Gesetz; KommAustria-Gesetz, Änderung': against CitizenGO's position.); Dagegen +2 (Voted Dagegen on 'Kommunikationsplattformen-Gesetz; KommAustria-Gesetz, Änderung': with CitizenGO's position.)
- **Reasoning:** Area 7. Bill direction drafted: passing it is AGAINST us. The 'Hass im Netz' platforms law: platforms must take down reported content within 24 hours to 7 days on pain of fines, which is online-speech overreach: against us (area 7). Drafted by Claude for Chris, 28 October 2026 (decisions page: 'Claude drafts directions for Chris').
- **Auto-check:** left for a person: direction not settled (no bill direction applies)

### [ ] `XXVII/I/463@XXVII/NRSITZ/69#TEXTOBJ_231604` Gesetzesvorschlag in zweiter Lesung

- **When / result:** 2020-12-10; Nationalrat; angenommen
- **On:** Kommunikationsplattformen-Gesetz; KommAustria-Gesetz, Änderung
- **Lobbies:** Dafür: ÖVP 42, GRÜNE 13. Dagegen: FPÖ 20, SPÖ 18, NEOS 8 (counts include members DERIVED from their group's vote, X5)
- Meaning: **Dafür** = to pass XXVII/I/463 (Kommunikationsplattformen-Gesetz; KommAustria-Gesetz, Änderung: The 'Hass im Netz' platforms law: platforms…) at second reading; **Dagegen** = against passing it. _(by rule, from the vote's wording and the bill)_
- **Proposed direction:** Dafür -2 (Voted Dafür (for passing it) on 'Kommunikationsplattformen-Gesetz; KommAustria-Gesetz, Änderung': against CitizenGO's position.); Dagegen +2 (Voted Dagegen on 'Kommunikationsplattformen-Gesetz; KommAustria-Gesetz, Änderung': with CitizenGO's position.)
- **Reasoning:** Area 7. Bill direction drafted: passing it is AGAINST us. The 'Hass im Netz' platforms law: platforms must take down reported content within 24 hours to 7 days on pain of fines, which is online-speech overreach: against us (area 7). Drafted by Claude for Chris, 28 October 2026 (decisions page: 'Claude drafts directions for Chris').
- **Auto-check:** left for a person: direction not settled (no bill direction applies)

### [ ] `XXVII/A/927@XXVII/NRSITZ/64#TEXTOBJ_230253` Antrag, den ablehnenden Ausschussbericht zur Kenntnis zu nehmen

- **When / result:** 2020-11-20; Nationalrat; angenommen
- **On:** Sicherstellung einer weltanschaulich neutralen Sexualerziehung
- **Lobbies:** Dafür: ÖVP 42, SPÖ 18, GRÜNE 13, NEOS 8. Dagegen: FPÖ 20 (counts include members DERIVED from their group's vote, X5)
- Meaning: **Dafür** = to reject XXVII/A/927 (Sicherstellung einer weltanschaulich neutralen Sexualerziehung: ÖVP-FPÖ line that school sex education be…) outright at this stage (a motion to reject); **Dagegen** = against rejecting it, so it goes on. _(by rule, from the vote's wording and the bill)_
- **Proposed direction:** Dafür -2 (Voted Dafür (to reject it) on 'Sicherstellung einer weltanschaulich neutralen Sexualerziehung': against CitizenGO's position.); Dagegen +2 (Voted Dagegen on 'Sicherstellung einer weltanschaulich neutralen Sexualerziehung': with CitizenGO's position.)
- **Reasoning:** Area 6. Bill direction drafted: passing it is WITH us. ÖVP-FPÖ line that school sex education be ideologically neutral and given by teachers, not outside associations: with us (area 6, parental rights). Flag: the 2019 trigger was criticism of the Christian group TeenSTAR, so Chris may read it otherwise. A motion to reject the text, so the sides are swapped. Drafted by Claude for Chris, 28 October 2026 (decisions page: 'Claude drafts directions for Chris').
- **Auto-check:** left for a person: direction not settled (no bill direction applies)

### [ ] `XXVII/UEA/223@XXVII/NRSITZ/36#TEXTOBJ_219711` Unselbständiger Entschließungsantrag

- **When / result:** 2020-06-17; Nationalrat; abgelehnt
- **On:** 3. Geschlechtseintrag – VfGH-Erkenntnis endlich umsetzen!
- **Lobbies:** Dafür: SPÖ 18, NEOS 8. Dagegen: ÖVP 42, FPÖ 20, GRÜNE 13 (counts include members DERIVED from their group's vote, X5)
- Meaning: **Dafür** = to adopt the resolution motion on XXVII/UEA/223 (3); **Dagegen** = against adopting the resolution. _(by rule, from the vote's wording and the bill)_
- **Proposed direction:** Dafür -2 (Voted Dafür (for passing it) on '3. Geschlechtseintrag – VfGH-Erkenntnis endlich umsetzen!': against CitizenGO's position.); Dagegen +2 (Voted Dagegen on '3. Geschlechtseintrag – VfGH-Erkenntnis endlich umsetzen!': with CitizenGO's position.)
- **Reasoning:** Area 5. Bill direction drafted: passing it is AGAINST us. Asks to implement a third gender entry: against us (area 5, sex-based rights). Drafted by Claude for Chris, 28 October 2026 (decisions page: 'Claude drafts directions for Chris').
- **Auto-check:** left for a person: direction not settled (no bill direction applies)

### [ ] `XXVII/A/476@XXVII/NRSITZ/27#Seite_0198.html` Antrag, den ablehnenden Ausschussbericht zur Kenntnis zu nehmen

- **When / result:** 2020-04-28; Nationalrat; angenommen
- **On:** Meinungsfreiheit statt schleichender Zensur
- **Lobbies:** Dafür: ÖVP 42, SPÖ 18, GRÜNE 13. Dagegen: FPÖ 20, NEOS 8 (counts include members DERIVED from their group's vote, X5)
- Meaning: **Dafür** = to reject XXVII/A/476 (Meinungsfreiheit statt schleichender Zensur: FPÖ motion against creeping censorship: with us (area 7, free…) outright at this stage (a motion to reject); **Dagegen** = against rejecting it, so it goes on. _(by rule, from the vote's wording and the bill)_
- **Proposed direction:** Dafür -2 (Voted Dafür (to reject it) on 'Meinungsfreiheit statt schleichender Zensur': against CitizenGO's position.); Dagegen +2 (Voted Dagegen on 'Meinungsfreiheit statt schleichender Zensur': with CitizenGO's position.)
- **Reasoning:** Area 7. Bill direction drafted: passing it is WITH us. FPÖ motion against creeping censorship: with us (area 7, free speech). A motion to reject the text, so the sides are swapped. Drafted by Claude for Chris, 28 October 2026 (decisions page: 'Claude drafts directions for Chris').
- **Auto-check:** left for a person: direction not settled (no bill direction applies)

### [ ] `XXVI/A/911@XXVI/NRSITZ/86#Seite_0284.html+2` Entschließungsantrag

- **When / result:** 2019-07-03; Nationalrat; angenommen
- **On:** Sicherstellung einer weltanschaulich neutralen Sexualerziehung (ÖVP, FPÖ)
- **Lobbies:** Dafür: ÖVP 32, FPÖ 25. Dagegen: SPÖ 15, NEOS 4 (counts include members DERIVED from their group's vote, X5)
- Meaning: **Dafür** = to adopt the resolution motion on XXVI/A/911 (Sicherstellung einer weltanschaulich neutralen Sexualerziehung (ÖVP, FPÖ): ÖVP-FPÖ line that school sex…); **Dagegen** = against adopting the resolution. _(by rule, from the vote's wording and the bill)_
- **Proposed direction:** Dafür +2 (Voted Dafür (for passing it) on 'Sicherstellung einer weltanschaulich neutralen Sexualerziehung (ÖVP, FPÖ)': with CitizenGO's position.); Dagegen -2 (Voted Dagegen on 'Sicherstellung einer weltanschaulich neutralen Sexualerziehung (ÖVP, FPÖ)': against CitizenGO's position.)
- **Reasoning:** Area 6. Bill direction drafted: passing it is WITH us. ÖVP-FPÖ line that school sex education be ideologically neutral and given by teachers, not outside associations: with us (area 6, parental rights). Flag: the 2019 trigger was criticism of the Christian group TeenSTAR, so Chris may read it otherwise. Drafted by Claude for Chris, 28 October 2026 (decisions page: 'Claude drafts directions for Chris').
- **Auto-check:** left for a person: direction not settled (no bill direction applies)

### [ ] `XXVI/A/911@XXVI/NRSITZ/86#Seite_0284.html` Entschließungsantrag

- **When / result:** 2019-07-03; Nationalrat; angenommen
- **On:** Sicherstellung einer weltanschaulich neutralen Sexualerziehung (ÖVP, FPÖ)
- **Lobbies:** Dafür: ÖVP 32, FPÖ 25. Dagegen: SPÖ 15, NEOS 4 (counts include members DERIVED from their group's vote, X5)
- Meaning: **Dafür** = to adopt the resolution motion on XXVI/A/911 (Sicherstellung einer weltanschaulich neutralen Sexualerziehung (ÖVP, FPÖ): ÖVP-FPÖ line that school sex…); **Dagegen** = against adopting the resolution. _(by rule, from the vote's wording and the bill)_
- **Proposed direction:** Dafür +2 (Voted Dafür (for passing it) on 'Sicherstellung einer weltanschaulich neutralen Sexualerziehung (ÖVP, FPÖ)': with CitizenGO's position.); Dagegen -2 (Voted Dagegen on 'Sicherstellung einer weltanschaulich neutralen Sexualerziehung (ÖVP, FPÖ)': against CitizenGO's position.)
- **Reasoning:** Area 6. Bill direction drafted: passing it is WITH us. ÖVP-FPÖ line that school sex education be ideologically neutral and given by teachers, not outside associations: with us (area 6, parental rights). Flag: the 2019 trigger was criticism of the Christian group TeenSTAR, so Chris may read it otherwise. Drafted by Claude for Chris, 28 October 2026 (decisions page: 'Claude drafts directions for Chris').
- **Auto-check:** left for a person: direction not settled (no bill direction applies)

### [ ] `XXVI/A/708@XXVI/NRSITZ/74#Seite_0258.html` Antrag, den ablehnenden Ausschussbericht zur Kenntnis zu nehmen

- **When / result:** 2019-05-15; Nationalrat; angenommen
- **On:** Zeitgemäße Sexualpädagogik im Schulunterricht! (SPÖ)
- **Lobbies:** Dafür: ÖVP 30, FPÖ 24. Dagegen: SPÖ 14, NEOS 4 (counts include members DERIVED from their group's vote, X5)
- Meaning: **Dafür** = to reject XXVI/A/708 (Zeitgemäße Sexualpädagogik im Schulunterricht! (SPÖ): SPÖ call for 'modern sexual pedagogy' in schools…) outright at this stage (a motion to reject); **Dagegen** = against rejecting it, so it goes on. _(by rule, from the vote's wording and the bill)_
- **Proposed direction:** Dafür +2 (Voted Dafür (to reject it) on 'Zeitgemäße Sexualpädagogik im Schulunterricht! (SPÖ)': with CitizenGO's position.); Dagegen -2 (Voted Dagegen on 'Zeitgemäße Sexualpädagogik im Schulunterricht! (SPÖ)': against CitizenGO's position.)
- **Reasoning:** Area 6. Bill direction drafted: passing it is AGAINST us. SPÖ call for 'modern sexual pedagogy' in schools: against us (area 6). A motion to reject the text, so the sides are swapped. Drafted by Claude for Chris, 28 October 2026 (decisions page: 'Claude drafts directions for Chris').
- **Auto-check:** left for a person: direction not settled (no bill direction applies)

### [ ] `XXVI/UEA/208@XXVI/NRSITZ/70#Seite_0134.html` Unselbständiger Entschließungsantrag

- **When / result:** 2019-04-24; Nationalrat; abgelehnt
- **On:** Frauen*Volksbegehren 2.0 - Durchführung von Schwangerschaftsabbrüchen in öffentlichen Krankenhäusern (SPÖ)
- **Lobbies:** Dafür: SPÖ 14, NEOS 4. Dagegen: ÖVP 30, FPÖ 24 (counts include members DERIVED from their group's vote, X5)
- Meaning: **Dafür** = to adopt the resolution motion on XXVI/UEA/208 (Frauen*Volksbegehren 2.0 - Durchführung von Schwangerschaftsabbrüchen in öffentlichen Krankenhäusern (SPÖ)…); **Dagegen** = against adopting the resolution. _(by rule, from the vote's wording and the bill)_
- **Proposed direction:** Dafür -2 (Voted Dafür (for passing it) on 'Frauen*Volksbegehren 2.0 - Durchführung von Schwangerschaftsabbrüchen in öffentlichen Kran': against CitizenGO's position.); Dagegen +2 (Voted Dagegen on 'Frauen*Volksbegehren 2.0 - Durchführung von Schwangerschaftsabbrüchen in öffentlichen Kran': with CitizenGO's position.)
- **Reasoning:** Area 1. Bill direction drafted: passing it is AGAINST us. Abortions in public hospitals: against us (area 1). Drafted by Claude for Chris, 28 October 2026 (decisions page: 'Claude drafts directions for Chris').
- **Auto-check:** left for a person: direction not settled (no bill direction applies)

### [ ] `XXV/UEA/910@XXV/NRSITZ/188#Seite_0363.html` Unselbständiger Entschließungsantrag

- **When / result:** 2017-06-28; Nationalrat; abgelehnt
- **On:** Erstellung einer Statistik über Kinderehen in Österreich (FPÖ)
- **Lobbies:** Dafür: FPÖ 13, NEOS 3, GRÜNE 2. Dagegen: ÖVP 14, SPÖ 7 (counts include members DERIVED from their group's vote, X5)
- Meaning: **Dafür** = to adopt the resolution motion on XXV/UEA/910 (Erstellung einer Statistik über Kinderehen in Österreich (FPÖ): A statistic on child marriages in Austria, to…); **Dagegen** = against adopting the resolution. _(by rule, from the vote's wording and the bill)_
- **Proposed direction:** Dafür +2 (Voted Dafür (for passing it) on 'Erstellung einer Statistik über Kinderehen in Österreich (FPÖ)': with CitizenGO's position.); Dagegen -2 (Voted Dagegen on 'Erstellung einer Statistik über Kinderehen in Österreich (FPÖ)': against CitizenGO's position.)
- **Reasoning:** Area 9. Bill direction drafted: passing it is WITH us. A statistic on child marriages in Austria, to see and end them: with us (area 9). Flag: no signed line on child marriage. Drafted by Claude for Chris, 28 October 2026 (decisions page: 'Claude drafts directions for Chris').
- **Auto-check:** left for a person: direction not settled (no bill direction applies)

### [ ] `XXV/UEA/891@XXV/NRSITZ/183#Seite_0225.html` Unselbständiger Entschließungsantrag

- **When / result:** 2017-06-07; Nationalrat; abgelehnt
- **On:** Erhebung anonymisierter statistischer Daten in Zusammenhang mit Schwangerschaftsabbrüchen (FPÖ)
- **Lobbies:** Dafür: FPÖ 13. Dagegen: ÖVP 14, SPÖ 7, NEOS 3, GRÜNE 2 (counts include members DERIVED from their group's vote, X5)
- Meaning: **Dafür** = to adopt the resolution motion on XXV/UEA/891 (Erhebung anonymisierter statistischer Daten in Zusammenhang mit Schwangerschaftsabbrüchen (FPÖ): Anonymous…); **Dagegen** = against adopting the resolution. _(by rule, from the vote's wording and the bill)_
- **Proposed direction:** Dafür +2 (Voted Dafür (for passing it) on 'Erhebung anonymisierter statistischer Daten in Zusammenhang mit Schwangerschaftsabbrüchen ': with CitizenGO's position.); Dagegen -2 (Voted Dagegen on 'Erhebung anonymisierter statistischer Daten in Zusammenhang mit Schwangerschaftsabbrüchen ': against CitizenGO's position.)
- **Reasoning:** Area 1. Bill direction drafted: passing it is WITH us. Anonymous abortion statistics and research into motives: with us (area 1). Drafted by Claude for Chris, 28 October 2026 (decisions page: 'Claude drafts directions for Chris').
- **Auto-check:** left for a person: direction not settled (no bill direction applies)

### [ ] `BR/UEA-BR/265@BR/BRSITZ/868#Seite_0061.html` Antrag

- **When / result:** 2017-06-01; Bundesrat; abgelehnt; Dafür 11, Dagegen 47
- **On:** Kopftuchverbot in Kindergärten, Schulen, Universitäten, im öffentlichen Dienst und öffentlichen Gebäuden (FPÖ)
- Meaning: **Dafür** = a Yes vote backed the FPÖ motion to ban headscarves in kindergartens, schools, universities, the public service and public buildings; **Dagegen** = a No vote opposed the FPÖ motion to ban headscarves in kindergartens, schools, universities, the public service and public buildings. _(read by the free session judge)_
- **Proposed direction:** Dafür +2 (Voted Dafür (for passing it) on 'Kopftuchverbot in Kindergärten, Schulen, Universitäten, im öffentlichen Dienst und öffentl': with CitizenGO's position.); Dagegen -2 (Voted Dagegen on 'Kopftuchverbot in Kindergärten, Schulen, Universitäten, im öffentlichen Dienst und öffentl': against CitizenGO's position.)
- **Reasoning:** Area 8. Bill direction drafted: passing it is WITH us. A headscarf ban: religious-symbol bans are with us, veils included (Chris, 12 October 2026). Drafted by Claude for Chris, 28 October 2026 (decisions page: 'Claude drafts directions for Chris').
- **Auto-check:** left for a person: direction not settled (no bill direction applies); 1 more

### [ ] `XXV/UEA/858@XXV/NRSITZ/179#Seite_0239.html` Unselbständiger Entschließungsantrag

- **When / result:** 2017-05-16; Nationalrat; abgelehnt
- **On:** Kopftuchverbot in Kindergärten, Schulen, Universitäten, im öffentlichen Dienst und öffentlichen Gebäuden (FPÖ)
- **Lobbies:** Dafür: FPÖ 13. Dagegen: ÖVP 14, SPÖ 7, NEOS 3, GRÜNE 2 (counts include members DERIVED from their group's vote, X5)
- Meaning: **Dafür** = to adopt the resolution motion on XXV/UEA/858 (Kopftuchverbot in Kindergärten, Schulen, Universitäten, im öffentlichen Dienst und öffentlichen Gebäuden…); **Dagegen** = against adopting the resolution. _(by rule, from the vote's wording and the bill)_
- **Proposed direction:** Dafür +2 (Voted Dafür (for passing it) on 'Kopftuchverbot in Kindergärten, Schulen, Universitäten, im öffentlichen Dienst und öffentl': with CitizenGO's position.); Dagegen -2 (Voted Dagegen on 'Kopftuchverbot in Kindergärten, Schulen, Universitäten, im öffentlichen Dienst und öffentl': against CitizenGO's position.)
- **Reasoning:** Area 8. Bill direction drafted: passing it is WITH us. A headscarf ban: religious-symbol bans are with us, veils included (Chris, 12 October 2026). Drafted by Claude for Chris, 28 October 2026 (decisions page: 'Claude drafts directions for Chris').
- **Auto-check:** left for a person: direction not settled (no bill direction applies)

### [ ] `XXV/I/1586@XXV/NRSITZ/179#Seite_0238.html` Gesetzesvorschlag in dritter Lesung

- **When / result:** 2017-05-16; Nationalrat; angenommen
- **On:** Integrationsgesetz, Anti-Gesichtsverhüllungsgesetz; Niederlassungs- und Aufenthaltsgesetz, Asylgesetz u.a., Änderung
- **Lobbies:** Dafür: ÖVP 14, SPÖ 7. Dagegen: FPÖ 13, NEOS 3, GRÜNE 2 (counts include members DERIVED from their group's vote, X5)
- Meaning: **Dafür** = to pass XXV/I/1586 (Integrationsgesetz, Anti-Gesichtsverhüllungsgesetz; Niederlassungs- und Aufenthaltsgesetz, Asylgesetz u.a.…) at third reading; **Dagegen** = against passing it. _(by rule, from the vote's wording and the bill)_
- **Proposed direction:** Dafür +2 (Voted Dafür (for passing it) on 'Integrationsgesetz, Anti-Gesichtsverhüllungsgesetz; Niederlassungs- und Aufenthaltsgesetz,': with CitizenGO's position.); Dagegen -2 (Voted Dagegen on 'Integrationsgesetz, Anti-Gesichtsverhüllungsgesetz; Niederlassungs- und Aufenthaltsgesetz,': against CitizenGO's position.)
- **Reasoning:** Area 8. Bill direction drafted: passing it is WITH us. The 2017 face-veil ban (with the integration law): religious-symbol bans are with us, veils included (Chris, 12 October 2026). Flag: the bill also carried integration and asylum measures (area 11, not scored). Drafted by Claude for Chris, 28 October 2026 (decisions page: 'Claude drafts directions for Chris').
- **Auto-check:** left for a person: direction not settled (no bill direction applies)

### [ ] `XXV/UEA/747@XXV/NRSITZ/142#Seite_0134.html` Unselbständiger Entschließungsantrag

- **When / result:** 2016-09-13; Nationalrat; abgelehnt
- **On:** Kopftuchverbot an Schulen, Universitäten und im öffentlichen Dienst (FPÖ)
- **Lobbies:** Dafür: FPÖ 13. Dagegen: ÖVP 14, SPÖ 7, GRÜNE 2 (counts include members DERIVED from their group's vote, X5)
- Meaning: **Dafür** = to adopt the resolution motion on XXV/UEA/747 (Kopftuchverbot an Schulen, Universitäten und im öffentlichen Dienst (FPÖ): A headscarf ban: religious-symbol…); **Dagegen** = against adopting the resolution. _(by rule, from the vote's wording and the bill)_
- **Proposed direction:** Dafür +2 (Voted Dafür (for passing it) on 'Kopftuchverbot an Schulen, Universitäten und im öffentlichen Dienst (FPÖ)': with CitizenGO's position.); Dagegen -2 (Voted Dagegen on 'Kopftuchverbot an Schulen, Universitäten und im öffentlichen Dienst (FPÖ)': against CitizenGO's position.)
- **Reasoning:** Area 8. Bill direction drafted: passing it is WITH us. A headscarf ban: religious-symbol bans are with us, veils included (Chris, 12 October 2026). Drafted by Claude for Chris, 28 October 2026 (decisions page: 'Claude drafts directions for Chris').
- **Auto-check:** left for a person: direction not settled (no bill direction applies)

### [ ] `XXV/UEA/449@XXV/NRSITZ/77#Seite_0087.html` Unselbständiger Entschließungsantrag

- **When / result:** 2015-06-08; Nationalrat; abgelehnt
- **On:** Ablehnung der Ermächtigung zur Sammlung von Fingerabdrücken und IP-Adressen im Finanzstrafgesetz sowie der Vorratsdatenspeicherung (GRÜNE)
- **Lobbies:** Dafür: FPÖ 13, GRÜNE 2, NEOS 2. Dagegen: ÖVP 14, SPÖ 7 (counts include members DERIVED from their group's vote, X5)
- Meaning: **Dafür** = to adopt the resolution motion on XXV/UEA/449 (Ablehnung der Ermächtigung zur Sammlung von Fingerabdrücken und IP-Adressen im Finanzstrafgesetz sowie der…); **Dagegen** = against adopting the resolution. _(by rule, from the vote's wording and the bill)_
- **Proposed direction:** Dafür +2 (Voted Dafür (for passing it) on 'Ablehnung der Ermächtigung zur Sammlung von Fingerabdrücken und IP-Adressen im Finanzstraf': with CitizenGO's position.); Dagegen -2 (Voted Dagegen on 'Ablehnung der Ermächtigung zur Sammlung von Fingerabdrücken und IP-Adressen im Finanzstraf': against CitizenGO's position.)
- **Reasoning:** Area 7. Bill direction drafted: passing it is WITH us. Against fingerprint and IP-address collection in the fiscal penal code and against data retention: with us (area 7, privacy). Drafted by Claude for Chris, 28 October 2026 (decisions page: 'Claude drafts directions for Chris').
- **Auto-check:** left for a person: direction not settled (no bill direction applies)

### [ ] `XXV/UEA/448@XXV/NRSITZ/77#Seite_0087.html` Unselbständiger Entschließungsantrag

- **When / result:** 2015-06-08; Nationalrat; abgelehnt
- **On:** keine Neuauflage der Vorratsdatenspeicherung (NEOS)
- **Lobbies:** Dafür: FPÖ 13, GRÜNE 2, NEOS 2. Dagegen: ÖVP 14, SPÖ 7 (counts include members DERIVED from their group's vote, X5)
- Meaning: **Dafür** = to adopt the resolution motion on XXV/UEA/448 (keine Neuauflage der Vorratsdatenspeicherung (NEOS): No return of data retention: with us (area 7, privacy)); **Dagegen** = against adopting the resolution. _(by rule, from the vote's wording and the bill)_
- **Proposed direction:** Dafür +2 (Voted Dafür (for passing it) on 'keine Neuauflage der Vorratsdatenspeicherung (NEOS)': with CitizenGO's position.); Dagegen -2 (Voted Dagegen on 'keine Neuauflage der Vorratsdatenspeicherung (NEOS)': against CitizenGO's position.)
- **Reasoning:** Area 7. Bill direction drafted: passing it is WITH us. No return of data retention: with us (area 7, privacy). Drafted by Claude for Chris, 28 October 2026 (decisions page: 'Claude drafts directions for Chris').
- **Auto-check:** left for a person: direction not settled (no bill direction applies)

### [ ] `XXV/UEA/364@XXV/NRSITZ/66#Seite_0054.html` Unselbständiger Entschließungsantrag

- **When / result:** 2015-03-26; Nationalrat; abgelehnt
- **On:** Schaffung von Beratungsstellen für ungewollt Schwangere und statistische Erfassung von Schwangerschaftsabbrüchen (STRONACH)
- **Lobbies:** Dafür: FPÖ 13. Dagegen: ÖVP 14, SPÖ 7, GRÜNE 2, NEOS 2 (counts include members DERIVED from their group's vote, X5)
- Meaning: **Dafür** = to adopt the resolution motion on XXV/UEA/364 (Schaffung von Beratungsstellen für ungewollt Schwangere und statistische Erfassung von…); **Dagegen** = against adopting the resolution. _(by rule, from the vote's wording and the bill)_
- **Proposed direction:** Dafür +2 (Voted Dafür (for passing it) on 'Schaffung von Beratungsstellen für ungewollt Schwangere und statistische Erfassung von Sch': with CitizenGO's position.); Dagegen -2 (Voted Dagegen on 'Schaffung von Beratungsstellen für ungewollt Schwangere und statistische Erfassung von Sch': against CitizenGO's position.)
- **Reasoning:** Area 1. Bill direction drafted: passing it is WITH us. Counselling centres for women with unplanned pregnancies and abortion statistics: with us (area 1). Drafted by Claude for Chris, 28 October 2026 (decisions page: 'Claude drafts directions for Chris').
- **Auto-check:** left for a person: direction not settled (no bill direction applies)

### [ ] `BR/GO-BR/787@BR/BRSITZ/838#Seite_0083.html` Antrag

- **When / result:** 2015-02-05; Bundesrat; abgelehnt; Dafür 8, Dagegen 51
- **On:** Antrag, Einspruch zu erheben betr. Fortpflanzungsmedizinrechts-Änderungsgesetz 2015 (FPÖ)
- Meaning: **Dafür** = a Yes vote backed lodging a Bundesrat objection (Einspruch) to the 2015 Reproductive Medicine Amendment Act, which would have delayed its passage; **Dagegen** = a No vote opposed lodging that objection, so the 2015 Reproductive Medicine Amendment Act could proceed without it. _(read by the free session judge)_
- **Proposed direction:** Dafür +2 (Voted Dafür (to object to it) on 'Antrag, Einspruch zu erheben betr. Fortpflanzungsmedizinrechts-Änderungsgesetz 2015 (FPÖ)': with CitizenGO's position.); Dagegen -2 (Voted Dagegen on 'Antrag, Einspruch zu erheben betr. Fortpflanzungsmedizinrechts-Änderungsgesetz 2015 (FPÖ)': against CitizenGO's position.)
- **Reasoning:** Area 10. Bill direction drafted: passing it is AGAINST us. The 2015 reproductive-medicine law: opens IVF to lesbian couples and allows egg donation and preimplantation diagnosis: against us (area 10). A motion to object to the bill, so the sides are swapped. Drafted by Claude for Chris, 28 October 2026 (decisions page: 'Claude drafts directions for Chris').
- **Auto-check:** left for a person: direction not settled (no bill direction applies); 1 more

### [ ] `XXV/I/445@XXV/NRSITZ/59#Seite_0110.html` Gesetzesvorschlag in dritter Lesung

- **When / result:** 2015-01-21; Nationalrat; angenommen; Dafür 113, Dagegen 48
- **On:** Fortpflanzungsmedizinrechts-Änderungsgesetz 2015 (FMedRÄG 2015)
- Meaning: **Dafür** = to pass XXV/I/445 (Fortpflanzungsmedizinrechts-Änderungsgesetz 2015 (FMedRÄG 2015): The 2015 reproductive-medicine law: opens…) at third reading; **Dagegen** = against passing it. _(by rule, from the vote's wording and the bill)_
- **Proposed direction:** Dafür -2 (Voted Dafür (for passing it) on 'Fortpflanzungsmedizinrechts-Änderungsgesetz 2015 (FMedRÄG 2015)': against CitizenGO's position.); Dagegen +2 (Voted Dagegen on 'Fortpflanzungsmedizinrechts-Änderungsgesetz 2015 (FMedRÄG 2015)': with CitizenGO's position.)
- **Reasoning:** Area 10. Bill direction drafted: passing it is AGAINST us. The 2015 reproductive-medicine law: opens IVF to lesbian couples and allows egg donation and preimplantation diagnosis: against us (area 10). Drafted by Claude for Chris, 28 October 2026 (decisions page: 'Claude drafts directions for Chris').
- **Auto-check:** left for a person: direction not settled (no bill direction applies)

### [ ] `XXIV/A/1632@NR/2013-05-23#1` Antrag, den ablehnenden Ausschussbericht zur Kenntnis zu nehmen

- **When / result:** 2013-05-23; Nationalrat; angenommen
- **On:** Einführung eines Straftatbestandes "Zwangsehe" (FPÖ)
- **Lobbies:** Dafür: ÖVP 8, SPÖ 4, GRÜNE 1. Dagegen: FPÖ 12 (counts include members DERIVED from their group's vote, X5)
- Meaning: **Dafür** = to reject XXIV/A/1632 (Einführung eines Straftatbestandes "Zwangsehe" (FPÖ): A criminal offence of forced marriage: with us (area 12)) outright at this stage (a motion to reject); **Dagegen** = against rejecting it, so it goes on. _(by rule, from the vote's wording and the bill)_
- **Proposed direction:** Dafür -2 (Voted Dafür (to reject it) on 'Einführung eines Straftatbestandes "Zwangsehe" (FPÖ)': against CitizenGO's position.); Dagegen +2 (Voted Dagegen on 'Einführung eines Straftatbestandes "Zwangsehe" (FPÖ)': with CitizenGO's position.)
- **Reasoning:** Area 12. Bill direction drafted: passing it is WITH us. A criminal offence of forced marriage: with us (area 12). Flag: no signed line on forced marriage. A motion to reject the text, so the sides are swapped. Drafted by Claude for Chris, 28 October 2026 (decisions page: 'Claude drafts directions for Chris').
- **Auto-check:** left for a person: direction not settled (no bill direction applies)

### [ ] `XXIV/A/1785@NR/2012-01-19#1` Antrag, den ablehnenden Ausschussbericht zur Kenntnis zu nehmen

- **When / result:** 2012-01-19; Nationalrat; angenommen
- **On:** Erstellung einer Studie zum Thema Zwangsverheiratung (FPÖ)
- **Lobbies:** Dafür: ÖVP 8, SPÖ 4. Dagegen: FPÖ 11, GRÜNE 1 (counts include members DERIVED from their group's vote, X5)
- Meaning: **Dafür** = to reject XXIV/A/1785 (Erstellung einer Studie zum Thema Zwangsverheiratung (FPÖ): A study on forced marriage, to fight it: with us…) outright at this stage (a motion to reject); **Dagegen** = against rejecting it, so it goes on. _(by rule, from the vote's wording and the bill)_
- **Proposed direction:** Dafür -2 (Voted Dafür (to reject it) on 'Erstellung einer Studie zum Thema Zwangsverheiratung (FPÖ)': against CitizenGO's position.); Dagegen +2 (Voted Dagegen on 'Erstellung einer Studie zum Thema Zwangsverheiratung (FPÖ)': with CitizenGO's position.)
- **Reasoning:** Area 12. Bill direction drafted: passing it is WITH us. A study on forced marriage, to fight it: with us (area 12). Flag: no signed line on forced marriage. A motion to reject the text, so the sides are swapped. Drafted by Claude for Chris, 28 October 2026 (decisions page: 'Claude drafts directions for Chris').
- **Auto-check:** left for a person: direction not settled (no bill direction applies)

### [ ] `XXIV/A/1665@NR/2011-12-06#1` Antrag, den ablehnenden Ausschussbericht zur Kenntnis zu nehmen

- **When / result:** 2011-12-06; Nationalrat; angenommen
- **On:** besseren Schutz der Opfer von Menschenhandel und effizientere Verfolgung von Menschenhändlern (GRÜNE)
- **Lobbies:** Dafür: FPÖ 11, ÖVP 8, SPÖ 4. Dagegen: GRÜNE 1 (counts include members DERIVED from their group's vote, X5)
- Meaning: **Dafür** = to reject XXIV/A/1665 (besseren Schutz der Opfer von Menschenhandel und effizientere Verfolgung von Menschenhändlern (GRÜNE): Better…) outright at this stage (a motion to reject); **Dagegen** = against rejecting it, so it goes on. _(by rule, from the vote's wording and the bill)_
- **Proposed direction:** Dafür -2 (Voted Dafür (to reject it) on 'besseren Schutz der Opfer von Menschenhandel und effizientere Verfolgung von Menschenhändl': against CitizenGO's position.); Dagegen +2 (Voted Dagegen on 'besseren Schutz der Opfer von Menschenhandel und effizientere Verfolgung von Menschenhändl': with CitizenGO's position.)
- **Reasoning:** Area 12. Bill direction drafted: passing it is WITH us. Better protection of trafficking victims and prosecution of traffickers: with us (area 12). A motion to reject the text, so the sides are swapped. Drafted by Claude for Chris, 28 October 2026 (decisions page: 'Claude drafts directions for Chris').
- **Auto-check:** left for a person: direction not settled (no bill direction applies)

### [ ] `XXIV/UEA/736@NR/2011-11-18#1` Unselbständiger Entschließungsantrag

- **When / result:** 2011-11-18; Nationalrat; abgelehnt
- **On:** Bereitstellung von Budgetmitteln für eine Studie zum Thema "Zwangsverheiratung" (FPÖ)
- **Lobbies:** Dafür: FPÖ 11, GRÜNE 1. Dagegen: ÖVP 8, SPÖ 4 (counts include members DERIVED from their group's vote, X5)
- Meaning: **Dafür** = to adopt the resolution motion on XXIV/UEA/736 (Bereitstellung von Budgetmitteln für eine Studie zum Thema "Zwangsverheiratung" (FPÖ): A study on forced…); **Dagegen** = against adopting the resolution. _(by rule, from the vote's wording and the bill)_
- **Proposed direction:** Dafür +2 (Voted Dafür (for passing it) on 'Bereitstellung von Budgetmitteln für eine Studie zum Thema "Zwangsverheiratung" (FPÖ)': with CitizenGO's position.); Dagegen -2 (Voted Dagegen on 'Bereitstellung von Budgetmitteln für eine Studie zum Thema "Zwangsverheiratung" (FPÖ)': against CitizenGO's position.)
- **Reasoning:** Area 12. Bill direction drafted: passing it is WITH us. A study on forced marriage, to fight it: with us (area 12). Flag: no signed line on forced marriage. Drafted by Claude for Chris, 28 October 2026 (decisions page: 'Claude drafts directions for Chris').
- **Auto-check:** left for a person: direction not settled (no bill direction applies)

### [ ] `XXIV/A/1421@NR/2011-07-08#1` Antrag, den ablehnenden Ausschussbericht zur Kenntnis zu nehmen

- **When / result:** 2011-07-08; Nationalrat; angenommen
- **On:** "JA zum Leben" konsequent stärken - Ausweitung der Spendenabsetzbarkeit auf Lebensschutzorganisationen (FPÖ)
- **Lobbies:** Dafür: ÖVP 7, SPÖ 4, GRÜNE 1. Dagegen: FPÖ 11 (counts include members DERIVED from their group's vote, X5)
- Meaning: **Dafür** = to reject XXIV/A/1421 ("JA zum Leben" konsequent stärken - Ausweitung der Spendenabsetzbarkeit auf Lebensschutzorganisationen (FPÖ)…) outright at this stage (a motion to reject); **Dagegen** = against rejecting it, so it goes on. _(by rule, from the vote's wording and the bill)_
- **Proposed direction:** Dafür -2 (Voted Dafür (to reject it) on '"JA zum Leben" konsequent stärken - Ausweitung der Spendenabsetzbarkeit auf Lebensschutzor': against CitizenGO's position.); Dagegen +2 (Voted Dagegen on '"JA zum Leben" konsequent stärken - Ausweitung der Spendenabsetzbarkeit auf Lebensschutzor': with CitizenGO's position.)
- **Reasoning:** Area 1. Bill direction drafted: passing it is WITH us. FPÖ motion to make donations to pro-life organisations tax-deductible: with us (area 1). A motion to reject the text, so the sides are swapped. Drafted by Claude for Chris, 28 October 2026 (decisions page: 'Claude drafts directions for Chris').
- **Auto-check:** left for a person: direction not settled (no bill direction applies)

### [ ] `XXIV/A/1261@NR/2011-07-06#1` Antrag, den ablehnenden Ausschussbericht zur Kenntnis zu nehmen

- **When / result:** 2011-07-06; Nationalrat; angenommen
- **On:** Verfolgung von religiösen Minderheiten in Afghanistan und notwendigen Einsatz der EU für Minderheitenschutz (GRÜNE)
- **Lobbies:** Dafür: ÖVP 7, SPÖ 4. Dagegen: FPÖ 11, GRÜNE 1 (counts include members DERIVED from their group's vote, X5)
- Meaning: **Dafür** = to reject XXIV/A/1261 (Verfolgung von religiösen Minderheiten in Afghanistan und notwendigen Einsatz der EU für Minderheitenschutz…) outright at this stage (a motion to reject); **Dagegen** = against rejecting it, so it goes on. _(by rule, from the vote's wording and the bill)_
- **Proposed direction:** Dafür -2 (Voted Dafür (to reject it) on 'Verfolgung von religiösen Minderheiten in Afghanistan und notwendigen Einsatz der EU für M': against CitizenGO's position.); Dagegen +2 (Voted Dagegen on 'Verfolgung von religiösen Minderheiten in Afghanistan und notwendigen Einsatz der EU für M': with CitizenGO's position.)
- **Reasoning:** Area 8. Bill direction drafted: passing it is WITH us. Against the persecution of religious minorities in Afghanistan: with us (area 8). A motion to reject the text, so the sides are swapped. Drafted by Claude for Chris, 28 October 2026 (decisions page: 'Claude drafts directions for Chris').
- **Auto-check:** left for a person: direction not settled (no bill direction applies)

## Procedural (evidence only once confirmed)

### [ ] `XXVIII/I/525@XXVIII/NRSITZ/87#205.1` Abänderungsantrag der Abgeordneten Mag. Johanna Jachs, Mag. Selma Yildirim, Mag. Sophie Marie Wotschke, Kolleginnen und Kollegen (AA-78)

- 2026-07-07; Not scored (amendment reading, 2026-10-12): Amendment only moves a date in the assisted-dying register provision from 1 January to 1 February 2027 for technical reasons.
- Meaning: **Dafür** = to adopt the amendment moved by Mag. Johanna Jachs and others to XXVIII/I/525 (Sterbeverfügungsgesetz-Novelle 2026 (Regierungsvorlage)); **Dagegen** = against adopting it. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `XXVIII/AA/78@XXVIII/NRSITZ/87#210` Antrag

- 2026-07-07; Not placeable: The AA-78 amendment only moves a register date (amendment reading, 12 October 2026): not scored.
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `XXVIII/A/295@XXVIII/NRSITZ/83#2.7` Antrag des Abgeordneten David Stögmüller auf Fristsetzung zur Berichterstattung durch den Gleichbehandlungsausschuss (855/GO)

- 2026-06-11; Procedural (Antrag des Abgeordneten David Stögmüller auf Fristsetzung zur Berichterstattung durch den Gleichbehandlungsausschuss (85): it decides the timetable or the handling, not the substance, so neither lobby tells members apart on our ground.
- Meaning: **Dafür** = to set a deadline for the Equal Treatment Committee to report on the bill protecting people from conversion measures, so it can reach a vote; **Dagegen** = to refuse to set that deadline, leaving the committee to report on the conversion measures protection bill in its own time. _(read by the free session judge)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `BR/UEA-BR/771@BR/BRSITZ/981#45.5` Antrag

- 2025-10-09; Not placeable: Outside CitizenGO's settled positions: gun storage rules.
- Meaning: **Dafür** = to support a motion calling for clear laws on safe storage of weapons, to protect against suicides and the killing of women; **Dagegen** = to oppose the motion calling for clear laws on safe storage of weapons. _(read by the free session judge)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `XXVII/UEA/1237@XXVII/NRSITZ/266#TEXTOBJ_325496` Unselbständiger Entschließungsantrag

- 2024-06-12; Not placeable: Child basic income: family-benefit design has no settled position (as Hungary's family allowance, 28 October 2026).
- Meaning: **Dafür** = a Yes vote backed a non-binding resolution on the child basic security scheme (Kindergrundsicherung), stating every child has the right to grow up without financial worries; **Dagegen** = a No vote opposed that non-binding resolution on the child basic security scheme (Kindergrundsicherung). _(read by the free session judge)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `XXVII/A/2265@XXVII/NRSITZ/249#TEXTOBJ_315320` Antrag der Abgeordneten Henrike Brandstötter auf Fristsetzung zur Berichterstattung durch den Gleichbehandlungsausschuss (1475/GO)

- 2024-01-31; Procedural (Antrag der Abgeordneten Henrike Brandstötter auf Fristsetzung zur Berichterstattung durch den Gleichbehandlungsausschuss): it decides the timetable or the handling, not the substance, so neither lobby tells members apart on our ground.
- Meaning: **Dafür** = voting for the procedural motion, setting a deadline for the equal treatment committee to report on a NEOS proposal for a femicide coordination office; **Dagegen** = voting against the procedural motion, so no deadline would be set for the committee's report on the NEOS femicide coordination proposal. _(read by the free session judge)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `BR/UEA-BR/613@BR/BRSITZ/948#TEXTOBJ_287353` Antrag

- 2022-12-20; Not placeable: Outside CitizenGO's settled positions: violence against women (a femicide definition).
- Meaning: **Dafür** = a Yes vote backed the motion calling for one legal definition of "femicide" so that gender-motivated killings of women are recorded and prevented better in crime statistics; **Dagegen** = a No vote opposed the motion calling for one legal definition of "femicide" in crime statistics. _(read by the free session judge)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `XXVII/UEA/989@XXVII/NRSITZ/191#TEXTOBJ_286874` Unselbständiger Entschließungsantrag

- 2022-12-15; Unanimous: a vote everyone cast the same way tells no member apart (as the Bundesrat Sterbeverfügung vote, Chris, 28 October 2026).
- Meaning: **Dafür** = to adopt the resolution motion on XXVII/UEA/989 (Auftreten gegen Christenverfolgung: Against the persecution of Christians: with us (area 8)); **Dagegen** = against adopting the resolution. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `XXVII/UEA/985@XXVII/NRSITZ/191#TEXTOBJ_287070` Unselbständiger Entschließungsantrag

- 2022-12-15; Not placeable: Outside CitizenGO's settled positions: violence against women (a femicide definition).
- Meaning: **Dafür** = a Yes backed a uniform legal definition of "Femizid" to improve crime statistics on gender-motivated killings of women and prevention; **Dagegen** = a No rejected that call for a uniform definition of "Femizid", so the resolution was not adopted. _(read by the free session judge)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `XXVII/A/2824@XXVII/NRSITZ/191#RU_286853` Unselbständiger Entschließungsantrag der Abgeordneten Dr. Susanne Fürst, Kolleginnen und Kollegen betreffend Auftreten gegen Christenverfolgung (989/UEA)

- 2022-12-15; Unanimous: a vote everyone cast the same way tells no member apart (as the Bundesrat Sterbeverfügung vote, Chris, 28 October 2026).
- Meaning: **Dafür** = to adopt the resolution motion on XXVII/A/2824 (Schutz ethnischer, kultureller und religiöser Minderheiten vor Verfolgung: Protection of ethnic, cultural and…); **Dagegen** = against adopting the resolution. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `XXVII/PET/60@NR/2022-10-13#1` Antrag, den Ausschussbericht zur Kenntnis zu nehmen

- 2022-10-13; Not placeable: Outside CitizenGO's settled positions: violence against women.
- Meaning: **Dafür** = a Yes vote agreed to note the committee's report on a petition calling for an end to femicide and violence against women; **Dagegen** = a No vote refused to note the committee's report on a petition calling for an end to femicide and violence against women. _(read by the free session judge)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `XXVII/I/850@BR/BRSITZ/929#TEXTOBJ_251587` Antrag, keinen Einspruch zu erheben

- 2021-07-15; Not placeable: 2021 Islam law amendment (more state oversight of mosques and funding after the Vienna attack): neither a symbol ban nor a freedom measure, so no settled position covers it. For Chris.
- Meaning: **Dafür** = voting Yes agreed that the Federal Council would raise no objection to the amendment to the Islam Act on legal personality of religious communities; **Dagegen** = voting No meant objecting to the amendment to the Islam Act on legal personality of religious communities, which would send it back to the Nationalrat. _(read by the free session judge)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `XXVII/I/850@XXVII/NRSITZ/115#TEXTOBJ_249829+2` Gesetzesvorschlag in dritter Lesung

- 2021-07-07; Not placeable: 2021 Islam law amendment (more state oversight of mosques and funding after the Vienna attack): neither a symbol ban nor a freedom measure, so no settled position covers it. For Chris.
- Meaning: **Dafür** = voting Yes passed, at third reading, the federal law on the legal personality of religious communities, which amends the Islam Act; **Dagegen** = voting No opposed passing, at third reading, the federal law on the legal personality of religious communities, which amends the Islam Act. _(read by the free session judge)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `XXVII/I/850@XXVII/NRSITZ/115#TEXTOBJ_249829` Gesetzesvorschlag in zweiter Lesung

- 2021-07-07; Not placeable: 2021 Islam law amendment (more state oversight of mosques and funding after the Vienna attack): neither a symbol ban nor a freedom measure, so no settled position covers it. For Chris.
- Meaning: **Dafür** = voting Yes passed, at second reading, the federal law on the legal personality of religious communities, which amends the Islam Act; **Dagegen** = voting No opposed passing, at second reading, the federal law on the legal personality of religious communities, which amends the Islam Act. _(read by the free session judge)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `XXVII/I/850@XXVII/NRSITZ/115#RU_249608` Unselbständiger Entschließungsantrag der Abgeordneten Mag. Jörg Leichtfried, Kolleginnen und Kollegen betreffend Schutz personenbezogener Daten/Religionsatlas/G

- 2021-07-07; Not placeable: 2021 Islam law amendment (more state oversight of mosques and funding after the Vienna attack): neither a symbol ban nor a freedom measure, so no settled position covers it. For Chris.
- Meaning: **Dafür** = voting Yes supported a non-binding resolution on data protection, the religion atlas and equal treatment of all religious communities, linked to the Islam Act amendment; **Dagegen** = voting No opposed a non-binding resolution on data protection, the religion atlas and equal treatment of all religious communities, linked to the Islam Act amendment. _(read by the free session judge)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `XXVII/I/898@NR/2021-06-16#1` Abstimmung über die dem Auschussbericht beigedruckten Entschließung 63/AEA

- 2021-06-16; Unanimous: a vote everyone cast the same way tells no member apart (as the Bundesrat Sterbeverfügung vote, Chris, 28 October 2026).
- Meaning: **Dafür** = voting Yes adopted the committee's resolution urging that the unanimous 2019 motion to stop conversion therapies be finally implemented; **Dagegen** = voting No opposed the committee's resolution urging that the unanimous 2019 motion to stop conversion therapies be finally implemented. _(read by the free session judge)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `XXVII/A/1600@XXVII/NRSITZ/111#Seite_0229.html` Abstimmung über die dem Auschussbericht beigedruckten Entschließung 63/AEA

- 2021-06-16; Unanimous: a vote everyone cast the same way tells no member apart (as the Bundesrat Sterbeverfügung vote, Chris, 28 October 2026).
- Meaning: **Dafür** = voting Yes adopted the committee's resolution urging that the unanimous 2019 motion to stop conversion therapies be finally implemented; **Dagegen** = voting No opposed the committee's resolution urging that the unanimous 2019 motion to stop conversion therapies be finally implemented. _(read by the free session judge)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `XXVII/BI/7@XXVII/NRSITZ/89#TEXTOBJ_240227` Antrag, den Ausschussbericht zur Kenntnis zu nehmen

- 2021-03-24; Unanimous: a vote everyone cast the same way tells no member apart (as the Bundesrat Sterbeverfügung vote, Chris, 28 October 2026).
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `XXVII/BI/31@XXVII/NRSITZ/89#TEXTOBJ_240227` Antrag, den Ausschussbericht zur Kenntnis zu nehmen

- 2021-03-24; Unanimous: a vote everyone cast the same way tells no member apart (as the Bundesrat Sterbeverfügung vote, Chris, 28 October 2026).
- Meaning: **Dafür** = voting Yes agreed to note the committee report on "Facts help!", a call for nationwide anonymised abortion statistics and anonymous research into reasons for abortion; **Dagegen** = voting No refused to note the committee report on "Facts help!", a call for nationwide anonymised abortion statistics and anonymous research into reasons for abortion. _(read by the free session judge)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `XXVII/UEA/466@XXVII/NRSITZ/85#TEXTOBJ_237798` Unselbständiger Entschließungsantrag

- 2021-02-24; Not placeable: Outside CitizenGO's settled positions: blood-donation rules.
- Meaning: **Dafür** = voting yes backed the SPÖ resolution to end blood donation discrimination against gay and bisexual men and transgender people; **Dagegen** = voting no opposed the SPÖ resolution to end blood donation discrimination against gay and bisexual men and transgender people. _(read by the free session judge)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `XXVII/UEA/385@XXVII/NRSITZ/69#TEXTOBJ_231604` Unselbständiger Entschließungsantrag

- 2020-12-10; Not placeable: Opposition call for more 'hate on the net' remedies for children: direction unclear without the text.
- Meaning: **Dafür** = a yes vote supported the SPÖ's non-binding resolution asking for measures to make legal remedies against online hate effective for children and young people; **Dagegen** = a no vote opposed the SPÖ's non-binding resolution, so the call for support measures against online hate for young people was not adopted. _(read by the free session judge)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `XXVII/A/724@XXVII/NRSITZ/47#TEXTOBJ_223045+2` Entschließungsantrag

- 2020-07-09; Unanimous: a vote everyone cast the same way tells no member apart (as the Bundesrat Sterbeverfügung vote, Chris, 28 October 2026).
- Meaning: **Dafür** = to adopt the resolution motion on XXVII/A/724 (Maßnahmen zur Bekämpfung des Menschenhandels: Measures against human trafficking: with us (area 12)); **Dagegen** = against adopting the resolution. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `XXVII/A/724@XXVII/NRSITZ/47#TEXTOBJ_223045` Entschließungsantrag

- 2020-07-09; Unanimous: a vote everyone cast the same way tells no member apart (as the Bundesrat Sterbeverfügung vote, Chris, 28 October 2026).
- Meaning: **Dafür** = to adopt the resolution motion on XXVII/A/724 (Maßnahmen zur Bekämpfung des Menschenhandels: Measures against human trafficking: with us (area 12)); **Dagegen** = against adopting the resolution. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `XXVII/A/721@XXVII/NRSITZ/45#Seite_0278.html+2` Entschließungsantrag

- 2020-07-08; Unanimous: a vote everyone cast the same way tells no member apart (as the Bundesrat Sterbeverfügung vote, Chris, 28 October 2026).
- Meaning: **Dafür** = to adopt the resolution motion on XXVII/A/721 (Sonderbeauftragter der Europäischen Kommission für Religionsfreiheit: Promotes freedom of religion or belief…); **Dagegen** = against adopting the resolution. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `XXVII/A/721@XXVII/NRSITZ/45#Seite_0278.html` Entschließungsantrag

- 2020-07-08; Unanimous: a vote everyone cast the same way tells no member apart (as the Bundesrat Sterbeverfügung vote, Chris, 28 October 2026).
- Meaning: **Dafür** = to adopt the resolution motion on XXVII/A/721 (Sonderbeauftragter der Europäischen Kommission für Religionsfreiheit: Promotes freedom of religion or belief…); **Dagegen** = against adopting the resolution. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `XXVII/UEA/42@XXVII/NRSITZ/12#Seite_0127.html` Unselbständiger Entschließungsantrag

- 2020-02-27; Unanimous: a vote everyone cast the same way tells no member apart (as the Bundesrat Sterbeverfügung vote, Chris, 28 October 2026).
- Meaning: **Dafür** = to adopt the resolution motion on XXVII/UEA/42 (Achtung, Schutz und Gewährleistung der Presse- und Meinungsfreiheit in Europa: Calls for press freedom and…); **Dagegen** = against adopting the resolution. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `XXVI/AA/154@XXVI/NRSITZ/89#Seite_0226.html` Antrag

- 2019-09-25; Not placeable: Outside CitizenGO's settled positions: domestic-violence protection.
- Meaning: **Dafür** = yes supported the SPÖ motion on the 2019 Violence Protection Act; the House rejected it; **Dagegen** = no opposed the SPÖ motion on the 2019 Violence Protection Act, and the House rejected it. _(read by the free session judge)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `XXVI/AA/152@XXVI/NRSITZ/89#Seite_0226.html` Antrag

- 2019-09-25; Not placeable: Outside CitizenGO's settled positions: domestic-violence protection.
- Meaning: **Dafür** = yes supported the SPÖ motion on the 2019 Violence Protection Act; the House rejected it; **Dagegen** = no opposed the SPÖ motion on the 2019 Violence Protection Act, and the House rejected it. _(read by the free session judge)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `XXVI/AA/151@XXVI/NRSITZ/89#Seite_0224.html` Antrag

- 2019-09-25; Not placeable: Outside CitizenGO's settled positions: domestic-violence protection.
- Meaning: **Dafür** = yes supported the ÖVP motion on the 2019 Violence Protection Act; the House rejected it; **Dagegen** = no opposed the ÖVP motion on the 2019 Violence Protection Act, and the House rejected it. _(read by the free session judge)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `XXVI/A/970@XXVI/NRSITZ/89#Seite_0226.html` Gesetzesvorschlag in dritter Lesung

- 2019-09-25; Not placeable: Outside CitizenGO's settled positions: domestic-violence protection.
- Meaning: **Dafür** = voting for meant passing the Violence Protection Act 2019 at its third reading, the final vote on the bill; **Dagegen** = voting against meant opposing the passage of the Violence Protection Act 2019 at its third reading. _(read by the free session judge)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `XXVI/A/970@XXVI/NRSITZ/89#Seite_0218.html` Unselbständiger Entschließungsantrag der Abgeordneten Dr. Dagmar Belakowitsch, Kolleginnen und Kollegen betreffend Prüfung des legistischen Anpassungsbedarfs du

- 2019-09-25; Not placeable: Outside CitizenGO's settled positions: domestic-violence protection.
- Meaning: **Dafür** = voting for backed non-binding resolution 298/UEA, asking for a review of any legal adjustments needed after the 19 September 2019 decisions on long-term insured and heavy-labour workers; **Dagegen** = voting against opposed non-binding resolution 298/UEA, which sought a review of legal adjustments after the 19 September 2019 decisions. _(read by the free session judge)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `XXVI/A/970@XXVI/NRSITZ/89#Seite_0214.html` Unselbständiger Entschließungsantrag der Abgeordneten Josef Muchitsch, Kolleginnen und Kollegen betreffend abschlagsfreie Pensionen mit 540 Beitragsmonaten (297

- 2019-09-25; Not placeable: Outside CitizenGO's settled positions: domestic-violence protection.
- Meaning: **Dafür** = voting for backed non-binding resolution 297/UEA, calling for pensions without reductions after 540 months of contributions; **Dagegen** = voting against opposed non-binding resolution 297/UEA, which called for pensions without reductions after 540 months of contributions. _(read by the free session judge)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `XXVI/A/970@XXVI/NRSITZ/89#Seite_0210.html` Unselbständiger Entschließungsantrag der Abgeordneten Mag. Michael Hammer, Kolleginnen und Kollegen betreffend Prüfung der Auswirkungen durch Beschlussfassungen

- 2019-09-25; Not placeable: Outside CitizenGO's settled positions: domestic-violence protection.
- Meaning: **Dafür** = voting for backed non-binding resolution 296/UEA, asking for an examination of the effects of the 19 September 2019 decisions on long-term insured and heavy-labour workers; **Dagegen** = voting against opposed non-binding resolution 296/UEA, which sought an examination of the effects of the 19 September 2019 decisions. _(read by the free session judge)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `XXVI/A/970@XXVI/NRSITZ/89#Seite_0203.html` Abänderungsantrag der Abgeordneten Alois Stöger, diplômé, Kolleginnen und Kollegen (AA-154)

- 2019-09-25; Not placeable: Outside CitizenGO's settled positions: domestic-violence protection.
- Meaning: **Dafür** = voting for backed amendment AA-154, moved by Alois Stöger and others, to the Violence Protection Act 2019; **Dagegen** = voting against kept the Violence Protection Act 2019 without amendment AA-154. _(read by the free session judge)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `XXVI/A/970@XXVI/NRSITZ/89#Seite_0195.html` Abänderungsantrag der Abgeordneten Josef Muchitsch, Kolleginnen und Kollegen (AA-152)

- 2019-09-25; Not placeable: Outside CitizenGO's settled positions: domestic-violence protection.
- Meaning: **Dafür** = voting for backed amendment AA-152, moved by Josef Muchitsch and others, to the Violence Protection Act 2019; **Dagegen** = voting against kept the Violence Protection Act 2019 without amendment AA-152. _(read by the free session judge)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `XXVI/A/970@XXVI/NRSITZ/89#Seite_0190.html` Unselbständiger Entschließungsantrag der Abgeordneten Dr. Irmgard Griss, Kolleginnen und Kollegen betreffend Pakt für den Rechtsstaat (295/UEA)

- 2019-09-25; Not placeable: Outside CitizenGO's settled positions: domestic-violence protection.
- Meaning: **Dafür** = voting for backed non-binding resolution 295/UEA, calling for a pact for the rule of law; **Dagegen** = voting against opposed non-binding resolution 295/UEA, which called for a pact for the rule of law. _(read by the free session judge)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `XXVI/A/970@XXVI/NRSITZ/89#Seite_0181.html` Unselbständiger Entschließungsantrag der Abgeordneten Dr. Alfred J. Noll, Dr. Johannes Jarolim, Kolleginnen und Kollegen betreffend ein höheres Justizbudget für

- 2019-09-25; Not placeable: Outside CitizenGO's settled positions: domestic-violence protection.
- Meaning: **Dafür** = voting for backed non-binding resolution 294/UEA, calling for a higher justice budget to protect people from crime; **Dagegen** = voting against opposed non-binding resolution 294/UEA on a higher justice budget for protection against crime. _(read by the free session judge)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `XXVI/A/970@XXVI/NRSITZ/89#Seite_0152.html+2` Unselbständiger Entschließungsantrag der Abgeordneten Mag. Michaela Steinacker, Mag. Harald Stefan, Kolleginnen und Kollegen betreffend Gewährleistung einer fun

- 2019-09-25; Not placeable: Outside CitizenGO's settled positions: domestic-violence protection.
- Meaning: **Dafür** = voting for backed non-binding resolution 293/UEA on guaranteeing a functioning and capable justice system; **Dagegen** = voting against opposed non-binding resolution 293/UEA on guaranteeing a functioning and capable justice system. _(read by the free session judge)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `XXVI/A/970@XXVI/NRSITZ/89#Seite_0152.html` Abänderungsantrag der Abgeordneten Mag. Michaela Steinacker, Kolleginnen und Kollegen (AA-151)

- 2019-09-25; Not placeable: Outside CitizenGO's settled positions: domestic-violence protection.
- Meaning: **Dafür** = voting for backed amendment AA-151, moved by Michaela Steinacker and others, to the Violence Protection Act 2019; **Dagegen** = voting against kept the Violence Protection Act 2019 without amendment AA-151. _(read by the free session judge)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `XXVI/A/970@XXVI/NRSITZ/89#Seite_0147.html` Unselbständiger Entschließungsantrag der Abgeordneten Gabriele Heinisch-Hosek, Kolleginnen und Kollegen betreffend "Echte Verbesserungen im Gewaltschutz statt R

- 2019-09-25; Not placeable: Outside CitizenGO's settled positions: domestic-violence protection.
- Meaning: **Dafür** = voting for backed non-binding resolution 292/UEA, calling for real improvements to violence protection rather than setbacks for women and children; **Dagegen** = voting against opposed non-binding resolution 292/UEA on violence protection for women and children. _(read by the free session judge)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `XXVI/AA/99@XXVI/NRSITZ/84#Seite_0175.html` Antrag

- 2019-07-02; Unanimous: a vote everyone cast the same way tells no member apart (as the Bundesrat Sterbeverfügung vote, Chris, 28 October 2026).
- Meaning: **Dafür** = yes backed the SPÖ and ÖVP motion to stop conversion therapies, and the House adopted it; **Dagegen** = no opposed the SPÖ and ÖVP motion to stop conversion therapies. _(read by the free session judge)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `XXVI/A/558@XXVI/NRSITZ/84#Seite_0175.html+2` Entschließungsantrag

- 2019-07-02; Unanimous: a vote everyone cast the same way tells no member apart (as the Bundesrat Sterbeverfügung vote, Chris, 28 October 2026).
- Meaning: **Dafür** = to adopt the resolution motion on XXVI/A/558 (Konversionstherapien stoppen (SPÖ): A conversion-practices ban: against us (area 4; 'Conversion practice bans…); **Dagegen** = against adopting the resolution. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `XXVI/A/558@XXVI/NRSITZ/84#Seite_0175.html` Entschließungsantrag

- 2019-07-02; Unanimous: a vote everyone cast the same way tells no member apart (as the Bundesrat Sterbeverfügung vote, Chris, 28 October 2026).
- Meaning: **Dafür** = to adopt the resolution motion on XXVI/A/558 (Konversionstherapien stoppen (SPÖ): A conversion-practices ban: against us (area 4; 'Conversion practice bans…); **Dagegen** = against adopting the resolution. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `XXVI/A/558@XXVI/NRSITZ/84#Seite_0172.html` Abänderungsantrag der Abgeordneten Mario Lindner, Gabriela Schwarz, Kolleginnen und Kollegen (AA-99)

- 2019-07-02; Unanimous: a vote everyone cast the same way tells no member apart (as the Bundesrat Sterbeverfügung vote, Chris, 28 October 2026).
- Meaning: **Dafür** = to adopt the amendment moved by Mario Lindner and others to XXVI/A/558 (Konversionstherapien stoppen (SPÖ): A conversion-practices ban: against us (area 4; 'Conversion practice bans…); **Dagegen** = against adopting it. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `XXVI/BI/55@XXVI/NRSITZ/76#Seite_0227.html` Antrag, den Ausschussbericht zur Kenntnis zu nehmen

- 2019-05-16; Unanimous: a vote everyone cast the same way tells no member apart (as the Bundesrat Sterbeverfügung vote, Chris, 28 October 2026).
- Meaning: **Dafür** = yes agreed to take note of the committee report on the motion titled 'No marriage for all!'; **Dagegen** = no opposed taking note of the committee report on the motion titled 'No marriage for all!'. _(read by the free session judge)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `XXVI/A/605@XXVI/NRSITZ/66#Seite_0231.html+2` Entschließungsantrag

- 2019-03-27; Unanimous: a vote everyone cast the same way tells no member apart (as the Bundesrat Sterbeverfügung vote, Chris, 28 October 2026).
- Meaning: **Dafür** = to adopt the resolution motion on XXVI/A/605 (entschlossene Bekämpfung von Schlepperei und Menschenhandel (ÖVP, FPÖ): Fighting people-smuggling and…); **Dagegen** = against adopting the resolution. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `XXVI/A/605@XXVI/NRSITZ/66#Seite_0231.html` Entschließungsantrag

- 2019-03-27; Unanimous: a vote everyone cast the same way tells no member apart (as the Bundesrat Sterbeverfügung vote, Chris, 28 October 2026).
- Meaning: **Dafür** = to adopt the resolution motion on XXVI/A/605 (entschlossene Bekämpfung von Schlepperei und Menschenhandel (ÖVP, FPÖ): Fighting people-smuggling and…); **Dagegen** = against adopting the resolution. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `XXVI/PET/14@XXVI/NRSITZ/63#Seite_0270.html` Antrag, den Ausschussbericht zur Kenntnis zu nehmen

- 2019-02-27; Unanimous: a vote everyone cast the same way tells no member apart (as the Bundesrat Sterbeverfügung vote, Chris, 28 October 2026).
- Meaning: **Dafür** = yes agreed to take note of the committee report on examining the possibility and consequences of decriminalising assisted suicide; **Dagegen** = no opposed taking note of the committee report on examining the possibility and consequences of decriminalising assisted suicide. _(read by the free session judge)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `XXVI/A/403@XXVI/NRSITZ/45#Seite_0090.html+2` Entschließungsantrag

- 2018-10-25; Unanimous: a vote everyone cast the same way tells no member apart (as the Bundesrat Sterbeverfügung vote, Chris, 28 October 2026).
- Meaning: **Dafür** = to adopt the resolution motion on XXVI/A/403 (Fortführung des Einsatzes für die Rechte von verfolgten Christen in aller Welt (ÖVP, FPÖ): For persecuted…); **Dagegen** = against adopting the resolution. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `XXVI/A/403@XXVI/NRSITZ/45#Seite_0090.html` Entschließungsantrag

- 2018-10-25; Unanimous: a vote everyone cast the same way tells no member apart (as the Bundesrat Sterbeverfügung vote, Chris, 28 October 2026).
- Meaning: **Dafür** = to adopt the resolution motion on XXVI/A/403 (Fortführung des Einsatzes für die Rechte von verfolgten Christen in aller Welt (ÖVP, FPÖ): For persecuted…); **Dagegen** = against adopting the resolution. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `XXVI/A/100@XXVI/NRSITZ/15#Seite_0166.html+2` Entschließungsantrag

- 2018-03-21; Unanimous: a vote everyone cast the same way tells no member apart (as the Bundesrat Sterbeverfügung vote, Chris, 28 October 2026).
- Meaning: **Dafür** = to adopt the resolution motion on XXVI/A/100 (Verfolgung religiöser Minderheiten wie Christen und Bahá‘í im Jemen und das religiös motivierte Todesurteil…); **Dagegen** = against adopting the resolution. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `XXVI/A/100@XXVI/NRSITZ/15#Seite_0166.html` Entschließungsantrag

- 2018-03-21; Unanimous: a vote everyone cast the same way tells no member apart (as the Bundesrat Sterbeverfügung vote, Chris, 28 October 2026).
- Meaning: **Dafür** = to adopt the resolution motion on XXVI/A/100 (Verfolgung religiöser Minderheiten wie Christen und Bahá‘í im Jemen und das religiös motivierte Todesurteil…); **Dagegen** = against adopting the resolution. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `XXVI/BI/10@XXVI/NRSITZ/11#Seite_0053.html` Antrag, den Ausschussbericht zur Kenntnis zu nehmen

- 2018-03-01; Unanimous: a vote everyone cast the same way tells no member apart (as the Bundesrat Sterbeverfügung vote, Chris, 28 October 2026).
- Meaning: **Dafür** = a Yes vote backed the motion to note the committee report on a proposal for a nationwide anonymised statistic on abortions and their reasons; **Dagegen** = a No vote opposed the motion to note the committee report on a proposal for a nationwide anonymised statistic on abortions and their reasons. _(read by the free session judge)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `XXV/PET/102@XXV/NRSITZ/171#Seite_0247.html` Antrag, den Ausschussbericht zur Kenntnis zu nehmen

- 2017-03-29; Procedural: taking note of a committee report closes the item; it is not a vote on its ask.
- Meaning: **Dafür** = a Yes vote noted the committee report on a petition for anonymised statistical recording of abortions in Austria; **Dagegen** = a No vote declined to note the committee report on that petition for anonymised statistical recording of abortions in Austria. _(read by the free session judge)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `XXV/BI/69@XXV/NRSITZ/171#Seite_0247.html` Antrag, den Ausschussbericht zur Kenntnis zu nehmen

- 2017-03-29; Procedural: taking note of a committee report closes the item; it is not a vote on its ask.
- Meaning: **Dafür** = a Yes vote noted the committee report on a proposal for a nationwide anonymised statistic on abortions and research into their reasons; **Dagegen** = a No vote declined to note the committee report on that proposal for a nationwide anonymised abortion statistic and research into its reasons. _(read by the free session judge)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `XXV/PET/73@XXV/NRSITZ/146#Seite_0195.html` Antrag, den Ausschussbericht zur Kenntnis zu nehmen

- 2016-10-12; Procedural: taking note of a committee report closes the item; it is not a vote on its ask.
- Meaning: **Dafür** = a Yes vote noted the committee report on a petition about examining the decriminalisation of assisted suicide; **Dagegen** = a No vote declined to note the committee report on that petition about examining the decriminalisation of assisted suicide. _(read by the free session judge)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `XXV/BI/56@XXV/NRSITZ/86#Seite_0199.html` Antrag, den Ausschussbericht zur Kenntnis zu nehmen

- 2015-07-09; Not placeable: Petition against the 2015 Islam law, 'for the equality of all citizens': no settled position covers it.
- Meaning: **Dafür** = a Yes vote agreed to take note of the committee report on the item titled 'No to the draft new Islam Act'; **Dagegen** = a No vote declined to take note of the committee report on the item titled 'No to the draft new Islam Act'. _(read by the free session judge)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `XXV/A/612@XXV/NRSITZ/44#Seite_0083.html+2` Gesetzesvorschlag in dritter Lesung

- 2014-10-22; Not placeable: Technical civil-status change: no settled position.
- Meaning: **Dafür** = yes meant passing the bill amending the Civil Status Act and Citizenship Act at third reading; **Dagegen** = no meant opposing passing that bill at third reading. _(read by the free session judge)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `XXV/A/612@XXV/NRSITZ/44#Seite_0083.html` Gesetzesvorschlag in zweiter Lesung

- 2014-10-22; Not placeable: Technical civil-status change: no settled position.
- Meaning: **Dafür** = yes meant passing the bill amending the Civil Status Act and Citizenship Act at second reading; **Dagegen** = no meant opposing passing that bill at second reading. _(read by the free session judge)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `XXV/A/97@XXV/NRSITZ/36#Seite_0213.html+2` Entschließungsantrag

- 2014-07-09; Not placeable: Outside CitizenGO's settled positions: animal cloning for food.
- Meaning: **Dafür** = yes meant adopting the Greens' resolution on banning imports of cloned animals and food made from them, and of food from clones' offspring; **Dagegen** = no meant opposing the Greens' resolution on banning imports of cloned animals and food made from them, and of food from clones' offspring. _(read by the free session judge)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `XXV/A/97@XXV/NRSITZ/36#Seite_0213.html` Entschließungsantrag

- 2014-07-09; Not placeable: Outside CitizenGO's settled positions: animal cloning for food.
- Meaning: **Dafür** = yes meant adopting the Greens' resolution on banning imports of cloned animals and food made from them, and of food from clones' offspring; **Dagegen** = no meant opposing the Greens' resolution on banning imports of cloned animals and food made from them, and of food from clones' offspring. _(read by the free session judge)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `XXIV/A/1982@NR/2013-07-04#1` Antrag, den ablehnenden Ausschussbericht zur Kenntnis zu nehmen

- 2013-07-04; Not placeable: Outside CitizenGO's settled positions: domestic-violence protection.
- Meaning: **Dafür** = a Yes vote agreed to take note of the committee report recommending rejection of the Greens' bill on closing protection gaps in the second Violence Protection Act; **Dagegen** = a No vote opposed taking note of the committee's report recommending rejection of the Greens' bill on closing protection gaps in the Violence Protection Act. _(read by the free session judge)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `XXIV/AEA/88@NR/2013-06-13#1` Antrag

- 2013-06-13; Unanimous: a vote everyone cast the same way tells no member apart (as the Bundesrat Sterbeverfügung vote, Chris, 28 October 2026).
- Meaning: **Dafür** = a Yes vote backed the motion calling for press and opinion freedom in China to be respected, and the motion was adopted; **Dagegen** = a No vote opposed the motion calling for press and opinion freedom in China to be respected. _(read by the free session judge)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `XXIV/A/1381@NR/2013-04-26#1` Antrag, den ablehnenden Ausschussbericht zur Kenntnis zu nehmen

- 2013-04-26; Not placeable: Outside CitizenGO's settled positions: animal cloning for food.
- Meaning: **Dafür** = yes voted to take note of the committee's negative report, setting aside the Greens' proposal to ban cloning animals for food; **Dagegen** = no voted against taking note of the negative report, so the Greens' proposal to ban cloning animals for food stayed on the agenda. _(read by the free session judge)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `XXIV/AEA/82@NR/2013-02-28#1` Antrag

- 2013-02-28; Unanimous: a vote everyone cast the same way tells no member apart (as the Bundesrat Sterbeverfügung vote, Chris, 28 October 2026).
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `XXIV/A/1953@NR/2013-02-27#3` Entschließungsantrag

- 2013-02-27; Unanimous: a vote everyone cast the same way tells no member apart (as the Bundesrat Sterbeverfügung vote, Chris, 28 October 2026).
- Meaning: **Dafür** = to adopt the resolution motion on XXIV/A/1953 (Erhaltung des Klosters Mor Gabriel und Unterstützung der Rechte der christlichen Minderheit in der Türkei…); **Dagegen** = against adopting the resolution. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `XXIV/A/1953@NR/2013-02-27#2` Entschließungsantrag

- 2013-02-27; Unanimous: a vote everyone cast the same way tells no member apart (as the Bundesrat Sterbeverfügung vote, Chris, 28 October 2026).
- Meaning: **Dafür** = to adopt the resolution motion on XXIV/A/1953 (Erhaltung des Klosters Mor Gabriel und Unterstützung der Rechte der christlichen Minderheit in der Türkei…); **Dagegen** = against adopting the resolution. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `XXIV/AEA/77@NR/2013-01-31#1` Antrag

- 2013-01-31; Not placeable: ÖVP-SPÖ resolution to review data retention and data security: direction unclear without the text.
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `XXIV/I/1907@NR/2012-12-05#3` Gesetzesvorschlag in dritter Lesung

- 2012-12-05; Not placeable: The 2013 civil-status law creating the central civil-status register: no settled position on civil registers. For Chris if privacy should cover it.
- Meaning: **Dafür** = a vote to give final approval to the bill on civil status, citizenship and registration law as a whole, at third reading; **Dagegen** = a vote against final approval of the bill as a whole, so it would not be finally approved. _(read by the free session judge)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `XXIV/I/1907@NR/2012-12-05#2` Gesetzesvorschlag in zweiter Lesung

- 2012-12-05; Not placeable: The 2013 civil-status law creating the central civil-status register: no settled position on civil registers. For Chris if privacy should cover it.
- Meaning: **Dafür** = a vote to approve the bill on civil status, citizenship and registration law at second reading, the article-by-article stage before the final vote; **Dagegen** = a vote against approving the bill's articles at second reading, so the bill would not advance at this stage. _(read by the free session judge)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `XXIV/I/1907@NR/2012-12-05#1` Abänderungsantrag der Abgeordneten Otto Pendl, Günter Kößl, Kolleginnen und Kollegen (AA-283)

- 2012-12-05; Not placeable: The 2013 civil-status law creating the central civil-status register: no settled position on civil registers. For Chris if privacy should cover it.
- Meaning: **Dafür** = a vote to adopt the amendment by Otto Pendl, Günter Kößl and colleagues to the bill on civil status, citizenship and registration law; **Dagegen** = a vote against the amendment, so the bill would proceed without that change. _(read by the free session judge)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `XXIV/AA/283@NR/2012-12-05#1` Antrag

- 2012-12-05; Not placeable: The 2013 civil-status law creating the central civil-status register: no settled position on civil registers. For Chris if privacy should cover it.
- Meaning: **Dafür** = yes meant passing the Personal Status Act 2013 on civil registration, with linked amendments to citizenship, registration and name change laws; **Dagegen** = no meant opposing the Personal Status Act 2013 and its linked amendments to citizenship, registration and name change laws. _(read by the free session judge)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `XXIV/BI/37@NR/2012-06-14#1` Antrag, den Ausschussbericht zur Kenntnis zu nehmen

- 2012-06-14; Procedural: taking note of a committee report closes the item; it is not a vote on its ask.
- Meaning: **Dafür** = yes meant agreeing to take note of the committee report on the citizens' initiative to stop data retention; **Dagegen** = no meant refusing to take note of the committee report on the citizens' initiative to stop data retention. _(read by the free session judge)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `XXIV/PET/136@NR/2012-03-29#1` Antrag, den Ausschussbericht zur Kenntnis zu nehmen

- 2012-03-29; Procedural: taking note of a committee report closes the item; it is not a vote on its ask.
- Meaning: **Dafür** = voting yes accepted the motion to take note of the committee report on a petition to amend section 107a of the Criminal Code, protecting freedom of opinion; **Dagegen** = voting no opposed taking note of that committee report on the petition to amend section 107a of the Criminal Code. _(read by the free session judge)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `XXIV/A/1666@NR/2011-12-06#2` Entschließungsantrag

- 2011-12-06; Not placeable: Outside CitizenGO's settled positions: police relations with minorities.
- Meaning: **Dafür** = yes voted to adopt the Greens' resolution calling for a study of police relations with ethnic, linguistic and religious minorities in Austria; **Dagegen** = a No vote meant opposing the Greens' resolution, so no study would be called for. _(read by the free session judge)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `XXIV/A/1666@NR/2011-12-06#1` Entschließungsantrag

- 2011-12-06; Not placeable: Outside CitizenGO's settled positions: police relations with minorities.
- Meaning: **Dafür** = yes voted to adopt the Greens' resolution calling for a study of police relations with ethnic, linguistic and religious minorities in Austria; **Dagegen** = a No vote meant opposing the Greens' resolution, so no study would be called for. _(read by the free session judge)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `XXIV/A/1557@NR/2011-12-06#1` Antrag, den Ausschussbericht zur Kenntnis zu nehmen

- 2011-12-06; Not placeable: Green motion on preimplantation diagnosis: the motion's ask is not on the page, and the only vote is procedural.
- Meaning: **Dafür** = voting yes accepted the motion to take note of the committee report on the Greens' motion on preimplantation genetic diagnosis (PID); **Dagegen** = voting no opposed taking note of the committee report on the Greens' motion on preimplantation genetic diagnosis (PID). _(read by the free session judge)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `XXIV/UEA/671@NR/2011-07-06#1` Unselbständiger Entschließungsantrag

- 2011-07-06; Unanimous: a vote everyone cast the same way tells no member apart (as the Bundesrat Sterbeverfügung vote, Chris, 28 October 2026).
- Meaning: **Dafür** = to adopt the resolution motion on XXIV/UEA/671 (humanitäre Situation in Syrien, Lage der syrischen Flüchtlinge und Schutz von Mitgliedern religiöser…); **Dagegen** = against adopting the resolution. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `XXIV/UEA/640@NR/2011-04-28#1` Unselbständiger Entschließungsantrag

- 2011-04-28; Not placeable: Asks to evaluate how data retention was implemented: direction unclear without the text.
- Meaning: **Dafür** = a Yes vote adopted the non-binding resolution on evaluating the legislation that implements the data retention directive; **Dagegen** = a No vote was against adopting that non-binding resolution. _(read by the free session judge)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `XXIV/UEA/639@NR/2011-04-28#1` Unselbständiger Entschließungsantrag

- 2011-04-28; Not placeable: Asks to revise the EU data-retention framework: whether it means less or more retention is unclear without the text.
- Meaning: **Dafür** = a Yes vote adopted the non-binding resolution on revising the European legal framework for data retention; **Dagegen** = a No vote was against adopting that non-binding resolution. _(read by the free session judge)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `XXIV/UEA/501@NR/2010-11-18#1` Unselbständiger Entschließungsantrag

- 2010-11-18; Unanimous: a vote everyone cast the same way tells no member apart (as the Bundesrat Sterbeverfügung vote, Chris, 28 October 2026).
- Meaning: **Dafür** = to adopt the resolution motion on XXIV/UEA/501 (Durchsetzung der Religionsfreiheit als elementares Menschenrecht (SPÖ, ÖVP): Promotes freedom of religion or…); **Dagegen** = against adopting the resolution. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `XXIV/BI/18@NR/2010-04-22#1` Antrag, den Ausschussbericht zur Kenntnis zu nehmen

- 2010-04-22; Procedural: taking note of a committee report closes the item; it is not a vote on its ask.
- Meaning: **Dafür** = voting Dafür agreed to take note of the committee report on preventing mandatory data retention; **Dagegen** = voting Dagegen refused to take note of the committee report on preventing mandatory data retention. _(read by the free session judge)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `XXIV/A/773@NR/2009-11-19#2` Entschließungsantrag

- 2009-11-19; Unanimous: a vote everyone cast the same way tells no member apart (as the Bundesrat Sterbeverfügung vote, Chris, 28 October 2026).
- Meaning: **Dafür** = to adopt the resolution motion on XXIV/A/773 (weltweite Unterstützung von Meinungsfreiheit und Menschenrechtsverteidigern/innen (ÖVP, SPÖ): Support for…); **Dagegen** = against adopting the resolution. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `XXIV/A/773@NR/2009-11-19#1` Entschließungsantrag

- 2009-11-19; Unanimous: a vote everyone cast the same way tells no member apart (as the Bundesrat Sterbeverfügung vote, Chris, 28 October 2026).
- Meaning: **Dafür** = to adopt the resolution motion on XXIV/A/773 (weltweite Unterstützung von Meinungsfreiheit und Menschenrechtsverteidigern/innen (ÖVP, SPÖ): Support for…); **Dagegen** = against adopting the resolution. _(by rule, from the vote's wording and the bill)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `XXIV/AA/17@NR/2009-03-11#1` Antrag

- 2009-03-11; Not placeable: Outside CitizenGO's settled positions: domestic-violence protection.
- Meaning: **Dafür** = voting Dafür backed the motion on the second Protection Against Violence Act; **Dagegen** = voting Dagegen opposed the motion on the second Protection Against Violence Act. _(read by the free session judge)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `XXIV/AA/16@NR/2009-03-11#1` Antrag

- 2009-03-11; Not placeable: Outside CitizenGO's settled positions: domestic-violence protection.
- Meaning: **Dafür** = voting Dafür backed the motion on the second Protection Against Violence Act; **Dagegen** = voting Dagegen opposed the motion on the second Protection Against Violence Act. _(read by the free session judge)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `XXIV/AA/15@NR/2009-03-11#1` Antrag

- 2009-03-11; Not placeable: Outside CitizenGO's settled positions: domestic-violence protection.
- Meaning: **Dafür** = voting Dafür backed the motion on the second Protection Against Violence Act; **Dagegen** = voting Dagegen opposed the motion on the second Protection Against Violence Act. _(read by the free session judge)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `XXIV/AA/14@NR/2009-03-11#1` Antrag

- 2009-03-11; Not placeable: Outside CitizenGO's settled positions: domestic-violence protection.
- Meaning: **Dafür** = voting Dafür backed the motion on the second Protection Against Violence Act; **Dagegen** = voting Dagegen opposed the motion on the second Protection Against Violence Act. _(read by the free session judge)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `XXIV/AA/13@NR/2009-03-11#1` Antrag

- 2009-03-11; Not placeable: Outside CitizenGO's settled positions: domestic-violence protection.
- Meaning: **Dafür** = voting Dafür backed the motion on the second Protection Against Violence Act; **Dagegen** = voting Dagegen opposed the motion on the second Protection Against Violence Act. _(read by the free session judge)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `XXIV/A/271@NR/2009-03-11#7` Gesetzesvorschlag in dritter Lesung

- 2009-03-11; Not placeable: Outside CitizenGO's settled positions: domestic-violence protection.
- Meaning: **Dafür** = a Yes vote passed the second Protection from Violence Act as a whole at third reading; **Dagegen** = a No vote opposed passing the second Protection from Violence Act as a whole at third reading. _(read by the free session judge)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `XXIV/A/271@NR/2009-03-11#6` Gesetzesvorschlag in zweiter Lesung

- 2009-03-11; Not placeable: Outside CitizenGO's settled positions: domestic-violence protection.
- Meaning: **Dafür** = a Yes vote approved the text of the second Protection from Violence Act at second reading; **Dagegen** = a No vote opposed approving the text of the second Protection from Violence Act at second reading. _(read by the free session judge)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `XXIV/A/271@NR/2009-03-11#5` Abänderungsantrag der Abgeordneten Mag. Heribert Donnerbauer, Dr. Johannes Jarolim, Kolleginnen und Kollegen (AA-17)

- 2009-03-11; Not placeable: Outside CitizenGO's settled positions: domestic-violence protection.
- Meaning: **Dafür** = a Yes vote supported the Donnerbauer and Jarolim amendment to the second Protection from Violence Act, which was adopted; **Dagegen** = a No vote opposed that amendment to the second Protection from Violence Act, which was adopted. _(read by the free session judge)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `XXIV/A/271@NR/2009-03-11#4` Abänderungsantrag der Abgeordneten Mag. Albert Steinhauser, Kolleginnen und Kollegen (AA-16)

- 2009-03-11; Not placeable: Outside CitizenGO's settled positions: domestic-violence protection.
- Meaning: **Dafür** = a Yes vote supported Albert Steinhauser's amendment to the second Protection from Violence Act; the chamber rejected it; **Dagegen** = a No vote opposed adopting that amendment to the second Protection from Violence Act. _(read by the free session judge)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `XXIV/A/271@NR/2009-03-11#3` Abänderungsantrag der Abgeordneten Mag. Harald Stefan, Kolleginnen und Kollegen (AA-15)

- 2009-03-11; Not placeable: Outside CitizenGO's settled positions: domestic-violence protection.
- Meaning: **Dafür** = a Yes vote supported Harald Stefan's amendment to the second Protection from Violence Act; the chamber rejected it; **Dagegen** = a No vote opposed adopting that amendment to the second Protection from Violence Act. _(read by the free session judge)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `XXIV/A/271@NR/2009-03-11#2` Abänderungsantrag der Abgeordneten Herbert Scheibner, Kolleginnen und Kollegen (AA-14)

- 2009-03-11; Not placeable: Outside CitizenGO's settled positions: domestic-violence protection.
- Meaning: **Dafür** = a Yes vote supported Herbert Scheibner's amendment to the second Protection from Violence Act; the chamber rejected it; **Dagegen** = a No vote opposed adopting that amendment to the second Protection from Violence Act. _(read by the free session judge)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `XXIV/A/271@NR/2009-03-11#1` Abänderungsantrag der Abgeordneten Dr. Peter Fichtenbauer, Kolleginnen und Kollegen (AA-13)

- 2009-03-11; Not placeable: Outside CitizenGO's settled positions: domestic-violence protection.
- Meaning: **Dafür** = a Yes vote supported Peter Fichtenbauer's amendment to the second Protection from Violence Act; the chamber rejected it; **Dagegen** = a No vote opposed adopting that amendment to the second Protection from Violence Act. _(read by the free session judge)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

### [ ] `XXIV/UEA/94@NR/2009-02-26#1` Unselbständiger Entschließungsantrag

- 2009-02-26; Not placeable: Childcare-allowance repayment: family-benefit design has no settled position (as Hungary's family allowance, 28 October 2026).
- Meaning: **Dafür** = a Yes vote supported the BZÖ resolution to make the childcare allowance subsidy non-repayable family support, cancelling past repayment duties; the chamber rejected it; **Dagegen** = a No vote opposed the BZÖ resolution to make the childcare allowance subsidy non-repayable family support and cancel repayment duties retrospectively. _(read by the free session judge)_
- **Auto-check:** left for a person: not placeable (struck or procedural: evidence only, signed by a person)

## Needs reading (no box: write the values first)

- `XXVIII/UEA/241@NR/2026-12-10#1` 2026-12-10 Unselbständiger Entschließungsantrag [final]: A vote on the whole text or the motion itself, but no bill direction is on file for XXVIII/UEA/241: CitizenGO's position on 'Wiederaufnahme der Kindergrundsicherung in die Regierungsarbeit und rasche Umsetzung (GRÜNE)' n
  - Meaning: **Dafür** = to adopt the resolution motion on the text “Wiederaufnahme der Kindergrundsicherung in die Regierungsarbeit und rasche Umsetzung…”; **Dagegen** = against adopting the resolution. _(by rule, from the vote's wording and the bill)_
- `XXVII/AA/364@XXVII/NRSITZ/247#TEXTOBJ_313433` 2023-12-15 Antrag [other]: The kind of vote could not be read from its wording ('Antrag'): read the question put, then write yea/nay.
  - Meaning: **Dafür** = supporting the 2023 Act adjusting Austria's law on legal parentage (AbAG 2023); **Dagegen** = opposing the 2023 Act adjusting Austria's law on legal parentage (AbAG 2023). _(read by the free session judge)_
- `XXVII/A/3754@XXVII/NRSITZ/247#RU_313394` 2023-12-15 Abänderungsantrag der Abgeordneten Mag. Michaela Steinacker, Mag. Agnes Sirkka Prammer, Kolleginnen und Kolleg [amendment]: An amendment, an article or one point ('Abänderungsantrag der Abgeordneten Mag. Michaela Steinacker, Mag. Agnes Sirkka Prammer, Kolleginnen und Kollegen (AA-364'): which side is ours depends on its text, which the store 
  - Meaning: **Dafür** = to adopt the amendment moved by Mag. Michaela Steinacker and others to XXVII/A/3754 (Abstammungsrechts-Anpassungsgesetz 2023 - AbAG 2023: Parentage law adjusted so a mother's female partner…); **Dagegen** = against adopting it. _(by rule, from the vote's wording and the bill)_
- `XXVII/I/2202@XXVII/NRSITZ/241#RU_310845` 2023-11-24 Abänderungsantrag der Abgeordneten Dr. Christian Stocker, Mag. Georg Bürstmayr, Kolleginnen und Kollegen (AA-3 [amendment]: An amendment, an article or one point ('Abänderungsantrag der Abgeordneten Dr. Christian Stocker, Mag. Georg Bürstmayr, Kolleginnen und Kollegen (AA-350)'): which side is ours depends on its text, which the store does no
  - Meaning: **Dafür** = to adopt the amendment moved by Dr. Christian Stocker and others to XXVII/I/2202 (Meldegesetz, Personenstandsgesetz u.a., Änderung: Moves civil-status and registration procedures onto the…); **Dagegen** = against adopting it. _(by rule, from the vote's wording and the bill)_
- `XXVII/AA/350@XXVII/NRSITZ/241#TEXTOBJ_310825` 2023-11-24 Antrag [other]: The kind of vote could not be read from its wording ('Antrag'): read the question put, then write yea/nay.
  - Meaning: **Dafür** = yes backed the ÖVP and Green motion on Austria's registration, civil status and name-change laws; **Dagegen** = no rejected the ÖVP and Green motion on Austria's registration, civil status and name-change laws. _(read by the free session judge)_
- `XXVII/A/943@XXVII/NRSITZ/139#Seite_0298.html` 2022-01-20 Antrag der Abgeordneten Mag. Meri Disoski, Nico Marchetti, Kolleginnen und Kollegen auf Rückverweisung an den  [other]: The kind of vote could not be read from its wording ('Antrag der Abgeordneten Mag. Meri Disoski, Nico Marchetti, Kolleginnen und Kollegen auf Rückverweisung an den Gleichbeha'): read the question put, then write yea/nay.
  - Meaning: **Dafür** = voting Yes sent the NEOS motion to stop conversion therapies back to the Equal Treatment Committee for further work; **Dagegen** = voting No rejected sending the NEOS motion to stop conversion therapies back to the Equal Treatment Committee. _(read by the free session judge)_
- `XXVII/I/1177@XXVII/NRSITZ/137#RU_259075` 2021-12-16 Abänderungsantrag der Abgeordneten Mag. Michaela Steinacker, Mag. Agnes Sirkka Prammer, Kolleginnen und Kolleg [amendment]: An amendment, an article or one point ('Abänderungsantrag der Abgeordneten Mag. Michaela Steinacker, Mag. Agnes Sirkka Prammer, Kolleginnen und Kollegen (AA-204'): which side is ours depends on its text, which the store 
  - Meaning: **Dafür** = to adopt the amendment moved by Mag. Michaela Steinacker and others to XXVII/I/1177 (Sterbeverfügungsgesetz; Suchtmittelgesetz, Strafgesetzbuch, Änderung: The 2021 law that legalised assisted…); **Dagegen** = against adopting it. _(by rule, from the vote's wording and the bill)_
- `XXVII/AA/204@XXVII/NRSITZ/137#TEXTOBJ_259177` 2021-12-16 Antrag [other]: The kind of vote could not be read from its wording ('Antrag'): read the question put, then write yea/nay.
  - Meaning: **Dafür** = voting Yes adopted the ÖVP and Green motion concerning the laws on end-of-life directives, narcotics and the criminal code; **Dagegen** = voting No opposed the ÖVP and Green motion concerning the laws on end-of-life directives, narcotics and the criminal code. _(read by the free session judge)_
- `XXVII/I/463@XXVII/NRSITZ/69#RU_231547` 2020-12-10 Abänderungsantrag der Abgeordneten Eva-Maria Himmelbauer, BSc, Mag. Agnes Sirkka Prammer, Kolleginnen und Koll [amendment]: An amendment, an article or one point ('Abänderungsantrag der Abgeordneten Eva-Maria Himmelbauer, BSc, Mag. Agnes Sirkka Prammer, Kolleginnen und Kollegen (AA-9'): which side is ours depends on its text, which the store 
  - Meaning: **Dafür** = to adopt the amendment moved by Eva-Maria Himmelbauer and others to XXVII/I/463 (Kommunikationsplattformen-Gesetz; KommAustria-Gesetz, Änderung: The 'Hass im Netz' platforms law: platforms…); **Dagegen** = against adopting it. _(by rule, from the vote's wording and the bill)_
- `XXVII/AA/91@XXVII/NRSITZ/69#TEXTOBJ_231604` 2020-12-10 Antrag [other]: The kind of vote could not be read from its wording ('Antrag'): read the question put, then write yea/nay.
- `XXV/I/445@BR/BRSITZ/838#Seite_0065.html` 2015-02-05 Antrag der Bundesräte Monika Mühlwerth, Kolleginnen und Kollegen , Einspruch zu erheben (787/GO-BR/2015) [other]: The kind of vote could not be read from its wording ('Antrag der Bundesräte Monika Mühlwerth, Kolleginnen und Kollegen , Einspruch zu erheben (787/GO-BR/2015)'): read the question put, then write yea/nay.
  - Meaning: **Dafür** = a Yes vote backed lodging a Bundesrat objection (Einspruch) to the 2015 Reproductive Medicine Amendment Act, which would have delayed its passage; **Dagegen** = a No vote opposed lodging that objection, so the 2015 Reproductive Medicine Amendment Act could proceed without it. _(read by the free session judge)_
- `XXIV/I/2086@NR/2013-01-31#1` 2013-01-31 Abstimmung über die dem Auschussbericht beigedruckten Entschließung 77/AEA [other]: The kind of vote could not be read from its wording ('Abstimmung über die dem Auschussbericht beigedruckten Entschließung 77/AEA'): read the question put, then write yea/nay.
- `XXIV/BI/37@NR/2013-01-31#1` 2013-01-31 Abstimmung über die dem Auschussbericht beigedruckten Entschließung 77/AEA [other]: The kind of vote could not be read from its wording ('Abstimmung über die dem Auschussbericht beigedruckten Entschließung 77/AEA'): read the question put, then write yea/nay.

## Confirmed

### [x] `XXVIII/I/525@BR/BRSITZ/993#22` Antrag, keinen Einspruch zu erheben,

- out of play: Unanimous (56-0) no-objection vote in the Bundesrat: it tells no member apart. Not placeable (Chris, decisions page, 28 October 2026).; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Dafür** = to raise no objection to XXVIII/I/525 (Sterbeverfügungsgesetz-Novelle 2026 (Regierungsvorlage)), letting the law proceed; **Dagegen** = for objecting to it, sending it back to the Nationalrat. _(by rule, from the vote's wording and the bill)_

### [x] `XXVIII/I/525@XXVIII/NRSITZ/87#210+2` Gesetzesvorschlag in dritter Lesung

- Dafür -2 / Dagegen +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Dafür** = to pass XXVIII/I/525 (Sterbeverfügungsgesetz-Novelle 2026 (Regierungsvorlage)) at third reading; **Dagegen** = against passing it. _(by rule, from the vote's wording and the bill)_

### [x] `XXVIII/I/525@XXVIII/NRSITZ/87#210` Gesetzesvorschlag in zweiter Lesung

- Dafür -2 / Dagegen +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Dafür** = to pass XXVIII/I/525 (Sterbeverfügungsgesetz-Novelle 2026 (Regierungsvorlage)) at second reading; **Dagegen** = against passing it. _(by rule, from the vote's wording and the bill)_

### [x] `XXVIII/A/504@XXVIII/NRSITZ/87#106` Antrag, den ablehnenden Ausschussbericht zur Kenntnis zu nehmen

- Dafür -2 / Dagegen +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Dafür** = to reject XXVIII/A/504 (Schluss mit Gender-Ideologie an Schulen! (motion)) outright at this stage (a motion to reject); **Dagegen** = against rejecting it, so it goes on. _(by rule, from the vote's wording and the bill)_

### [x] `XXVIII/A/507@XXVIII/NRSITZ/81#112.1` Antrag, den ablehnenden Ausschussbericht zur Kenntnis zu nehmen

- Dafür -2 / Dagegen +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Dafür** = to accept the committee's negative report on the motion to protect women's sport by requiring participation by biological sex, so the motion is not taken forward; **Dagegen** = to refuse to accept the committee's negative report, keeping the motion on protecting women's sport by biological sex alive. _(read by the free session judge)_

### [x] `XXVIII/A/506@XXVIII/NRSITZ/81#112.2` Antrag, den ablehnenden Ausschussbericht zur Kenntnis zu nehmen

- Dafür -2 / Dagegen +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Dafür** = to accept the committee's negative report on the motion to protect women's sport by requiring participation by biological sex, so the motion is not taken forward; **Dagegen** = to refuse to accept the committee's negative report, keeping the motion on protecting women's sport by biological sex alive. _(read by the free session judge)_

### [x] `XXVIII/UEA/177@XXVIII/NRSITZ/73#76.2` Unselbständiger Entschließungsantrag

- Dafür -2 / Dagegen +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Dafür** = adopts a non-binding resolution calling for effective protection zones shielding people from anti-abortion protesters; **Dagegen** = rejects the non-binding resolution calling for protection zones against anti-abortion protesters. _(read by the free session judge)_

### [x] `XXVIII/UEA/158@XXVIII/NRSITZ/57#37.2` Unselbständiger Entschließungsantrag

- Dafür +2 / Dagegen -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Dafür** = to adopt a resolution calling for a headscarf ban for female teachers and other school staff; **Dagegen** = to reject that resolution. _(read by the free session judge)_

### [x] `XXVIII/UEA/139@XXVIII/NRSITZ/44#214.2` Unselbständiger Entschließungsantrag

- Dafür +2 / Dagegen -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Dafür** = to adopt a resolution calling for women's sport to be protected by requiring participants to compete according to their biological sex; **Dagegen** = to reject that resolution. _(read by the free session judge)_

### [x] `XXVIII/UEA/121@XXVIII/NRSITZ/41#121.7` Unselbständiger Entschließungsantrag

- out of play: No CitizenGO stake (Chris, 12 Oct 2026): taxonomy misfile: area 5 tagged on a weapons motion; confirmed by Christopher Joyce on 2026-10-12
- Meaning: **Dafür** = to adopt a resolution calling for clear laws on the safe storage of weapons, to protect against suicides and the killing of women; **Dagegen** = to reject that resolution. _(read by the free session judge)_

### [x] `XXVIII/UEA/117@XXVIII/NRSITZ/39#85` Unselbständiger Entschließungsantrag

- Dafür +2 / Dagegen -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Dafür** = voted to adopt the non-binding resolution motion on the subject of a headscarf ban in Austrian schools; **Dagegen** = voted against adopting that resolution motion on a headscarf ban in Austrian schools. _(read by the free session judge)_

### [x] `XXVIII/UEA/106@XXVIII/NRSITZ/37#175` Unselbständiger Entschließungsantrag

- Dafür -2 / Dagegen +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Dafür** = to adopt the resolution motion on XXVIII/UEA/106 (Umwandlung von Eingetragener Partnerschaft in Ehe ermöglichen! (motion in plenary)); **Dagegen** = against adopting the resolution. _(by rule, from the vote's wording and the bill)_

### [x] `XXVIII/UEA/26@XXVIII/NRSITZ/15#73` Unselbständiger Entschließungsantrag

- Dafür +2 / Dagegen -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Dafür** = to adopt the resolution motion on XXVIII/UEA/26 (Schutz der biologischen Geschlechter vor woker Genderideologie (motion)); **Dagegen** = against adopting the resolution. _(by rule, from the vote's wording and the bill)_

### [x] `XXVII/A/1600@XXVII/NRSITZ/111#RU_247730` Unselbständiger Entschließungsantrag der Abgeordneten Mag. Yannick Shetty, Kolleginnen und Kollegen betreffend Angriffe auf LGBTIQ-Rechte in Ungarn aufs Schärfs

- Dafür -2 / Dagegen +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-11-01 (auto-checks v1 (2026-10-11))
- Meaning: **Dafür** = to adopt the resolution motion on XXVII/A/1600 (Konversionstherapien stoppen - einstimmigen Entschließungsantrag aus 2019 endlich umsetzen: A…); **Dagegen** = against adopting the resolution. _(by rule, from the vote's wording and the bill)_

### [x] `XXVII/A/1600@XXVII/NRSITZ/111#RU_247710` Unselbständiger Entschließungsantrag der Abgeordneten Nico Marchetti, Dr. Ewa Ernst-Dziedzic, Kolleginnen und Kollegen betreffend Schutz der LGBTIQ-Rechte in Eu

- Dafür -2 / Dagegen +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-11-01 (auto-checks v1 (2026-10-11))
- Meaning: **Dafür** = to adopt the resolution motion on XXVII/A/1600 (Konversionstherapien stoppen - einstimmigen Entschließungsantrag aus 2019 endlich umsetzen: A…); **Dagegen** = against adopting the resolution. _(by rule, from the vote's wording and the bill)_

### [x] `XXVI/A/605@XXVI/NRSITZ/66#Seite_0223.html` Unselbständiger Entschließungsantrag der Abgeordneten Dr. Alma Zadić, LL.M., Kolleginnen und Kollegen betreffend Kooperation zwischen EU und Libyen im Bereich G

- Dafür +2 / Dagegen -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-11-01 (auto-checks v1 (2026-10-11))
- Meaning: **Dafür** = to adopt the resolution motion on XXVI/A/605 (entschlossene Bekämpfung von Schlepperei und Menschenhandel (ÖVP, FPÖ): Fighting people-smuggling and…); **Dagegen** = against adopting the resolution. _(by rule, from the vote's wording and the bill)_

### [x] `XXV/I/1586@XXV/NRSITZ/179#Seite_0222.html` Unselbständiger Entschließungsantrag der Abgeordneten Heinz-Christian Strache, Kolleginnen und Kollegen betreffend Umsetzung der Ankündigungspolitik von Bundesm

- Dafür +2 / Dagegen -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-11-01 (auto-checks v1 (2026-10-11))
- Meaning: **Dafür** = to adopt the resolution motion on XXV/I/1586 (Integrationsgesetz, Anti-Gesichtsverhüllungsgesetz; Niederlassungs- und Aufenthaltsgesetz, Asylgesetz u.a.…); **Dagegen** = against adopting the resolution. _(by rule, from the vote's wording and the bill)_

### [x] `XXV/I/1586@XXV/NRSITZ/179#Seite_0208.html` Unselbständiger Entschließungsantrag der Abgeordneten Heinz-Christian Strache, Kolleginnen und Kollegen betreffend Kopftuchverbot in Kindergärten, Schulen, Univ

- Dafür +2 / Dagegen -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-11-01 (auto-checks v1 (2026-10-11))
- Meaning: **Dafür** = to adopt the resolution motion on XXV/I/1586 (Integrationsgesetz, Anti-Gesichtsverhüllungsgesetz; Niederlassungs- und Aufenthaltsgesetz, Asylgesetz u.a.…); **Dagegen** = against adopting the resolution. _(by rule, from the vote's wording and the bill)_

### [x] `XXV/I/445@XXV/NRSITZ/59#Seite_0082.html` Unselbständiger Entschließungsantrag der Abgeordneten Erwin Spindelberger, Dorothea Schittenhelm, Dr. Eva Mückstein, Kolleginnen und Kollegen betreffend vereinf

- Dafür -2 / Dagegen +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-11-01 (auto-checks v1 (2026-10-11))
- Meaning: **Dafür** = to adopt the resolution motion on XXV/I/445 (Fortpflanzungsmedizinrechts-Änderungsgesetz 2015 (FMedRÄG 2015): The 2015 reproductive-medicine law: opens…); **Dagegen** = against adopting the resolution. _(by rule, from the vote's wording and the bill)_

### [x] `XXV/I/445@XXV/NRSITZ/59#Seite_0072.html` Unselbständiger Entschließungsantrag der Abgeordneten Dr. Marcus Franz, Kolleginnen und Kollegen betreffend "Definition des Embryo ab dem Zeitpunkt der Befrucht

- Dafür -2 / Dagegen +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-11-01 (auto-checks v1 (2026-10-11))
- Meaning: **Dafür** = to adopt the resolution motion on XXV/I/445 (Fortpflanzungsmedizinrechts-Änderungsgesetz 2015 (FMedRÄG 2015): The 2015 reproductive-medicine law: opens…); **Dagegen** = against adopting the resolution. _(by rule, from the vote's wording and the bill)_

### [x] `XXIV/A/1953@NR/2013-02-27#1` Unselbständiger Entschließungsantrag der Abgeordneten Josef A. Riemer, Kolleginnen und Kollegen betreffend Weltkulturerbe Kloster Mor Gabriel (997/UEA)

- Dafür +2 / Dagegen -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-11-01 (auto-checks v1 (2026-10-11))
- Meaning: **Dafür** = to adopt the resolution motion on XXIV/A/1953 (Erhaltung des Klosters Mor Gabriel und Unterstützung der Rechte der christlichen Minderheit in der Türkei…); **Dagegen** = against adopting the resolution. _(by rule, from the vote's wording and the bill)_

## Collated only (an area excluded from the 5CA; places nobody, needs no one)

- `XXVIII/I/475@BR/BRSITZ/991#80` 2026-06-03 Antrag, keinen Einspruch zu erheben,
- `XXVIII/I/475@XXVIII/NRSITZ/77#70+2` 2026-05-20 Gesetzesvorschlag in dritter Lesung
- `XXVIII/I/475@XXVIII/NRSITZ/77#70` 2026-05-20 Gesetzesvorschlag in zweiter Lesung
- `XXVII/AEA/25@XXVII/NRSITZ/47#TEXTOBJ_223045` 2020-07-09 Antrag
- `XXIV/I/1935@NR/2012-11-13#2` 2012-11-13 Gesetzesvorschlag in dritter Lesung
- `XXIV/I/1935@NR/2012-11-13#1` 2012-11-13 Gesetzesvorschlag in zweiter Lesung
- `XXIV/A/1370@NR/2011-07-08#1` 2011-07-08 Antrag, den ablehnenden Ausschussbericht zur Kenntnis zu nehmen

## Bill directions on file (inputs to the drafts; they place nobody)

- `XXVIII/A/1021` with: Es-gibt-nur-zwei-Geschlechter-Novelle (Gesetzesantrag, 23 September 2026). No taxonomy term in the title. (draft)
- `XXVIII/I/281` with: Bundesverfassungsgesetz über die zwei biologischen Geschlechter: committee report. taxonomy-de has 'biologisches Geschlecht' in the singular only. (draft)
- `XXVIII/UEA/26` with: Schutz der biologischen Geschlechter vor woker Genderideologie (motion). (draft)
- `XXVIII/A/504` with: Schluss mit Gender-Ideologie an Schulen! (motion). (draft)
- `XXVIII/A/934` against: Umwandlung von Eingetragener Partnerschaft in Ehe ermöglichen! (motion). (draft)
- `XXVIII/UEA/106` against: Umwandlung von Eingetragener Partnerschaft in Ehe ermöglichen! (motion in plenary). (draft)
- `XXVIII/A/1054` with: Anti-Gesichtsverhüllungsgesetz- und Strafgesetzbuch-Novelle 2026 (Gesetzesantrag). (confirmed)
- `XXVIII/A/1059` with: Verschärfung des Schutzes vor Zwangsverschleierung und Anpassung des Anti-Gesichtsverhüllungsgesetzes (motion). (confirmed)
- `XXVIII/A/959` against: Lückenschluss im Medienrecht: Hass im Netz bekämpfen (motion). (draft)
- `XXVIII/UEA/117` with: Motion for a headscarf ban for pupils in Austrian schools; Chris ruled on 12 October 2026 that religious-symbol bans are all with us, veils included (reversing his 11 October call on Belgium). (confirmed)
- `XXVIII/UEA/158` with: Motion for a headscarf ban for female teachers and school staff; Chris ruled on 12 October 2026 that religious-symbol bans are all with us, veils included (reversing his 11 October call on Belgium). (confirmed)
- `XXVIII/UEA/177` against: Motion demanding buffer zones against pro-life activists near abortion facilities; passing it would restrict pro-life speech and prayer, against CitizenGO. (confirmed)
- `XXVIII/I/475` with: Tightens bans on advertising organs for profit and brokering organs, targeting organ-tourism firms, and clarifies research on retrieved organs; passing it curbs organ trafficking. (confirmed)
- `XXVIII/I/525` against: Lets assisted-suicide declarations be renewed for five years by a simplified doctor's confirmation, after a court ruling; passing it makes assisted suicide easier to access. (confirmed)
- `XXVIII/UEA/139` with: Motion requiring participation in women's sport by biological sex; passing it protects sex-based rights in sport. (confirmed)
- `XXVIII/A/506` with: Motion requiring participation in women's sport by biological sex; passing it protects sex-based rights, so taking note of the negative report rejects a measure CitizenGO backs. (confirmed)
- `XXVIII/A/507` with: Motion requiring participation in women's sport by biological sex; passing it protects sex-based rights, so taking note of the negative report rejects a measure CitizenGO backs. (confirmed)
- `BR/UEA-BR/761` with: Kopftuchverbot an Österreichs Schulen: A headscarf ban: religious-symbol bans are with us, veils included (Chris, 12 October 2026). (draft)
- `BR/UEA-BR/792` with: Kopftuchverbot für Lehrerinnen und Schulpersonal: A headscarf ban: religious-symbol bans are with us, veils included (Chris, 12 October 2026). (draft)
- `XXVII/UEA/42` with: Achtung, Schutz und Gewährleistung der Presse- und Meinungsfreiheit in Europa: Calls for press freedom and free speech in Europe: with us (area 7). (draft)
- `XXVII/A/476` with: Meinungsfreiheit statt schleichender Zensur: FPÖ motion against creeping censorship: with us (area 7, free speech). (draft)
- `XXVII/UEA/223` against: 3. Geschlechtseintrag – VfGH-Erkenntnis endlich umsetzen!: Asks to implement a third gender entry: against us (area 5, sex-based rights). (draft)
- `XXVII/A/721` with: Sonderbeauftragter der Europäischen Kommission für Religionsfreiheit: Promotes freedom of religion or belief: with us (area 8). (draft)
- `XXVII/A/724` with: Maßnahmen zur Bekämpfung des Menschenhandels: Measures against human trafficking: with us (area 12). (draft)
- `XXVII/AEA/25` with: illegaler Organhandel in China: Against forced organ harvesting and trafficking in China: with us (area 13). (draft)
- `XXVII/A/927` with: Sicherstellung einer weltanschaulich neutralen Sexualerziehung: ÖVP-FPÖ line that school sex education be ideologically neutral and given by teachers, not outside associations: with us (area 6, parent (draft)
- `XXVII/I/463` against: Kommunikationsplattformen-Gesetz; KommAustria-Gesetz, Änderung: The 'Hass im Netz' platforms law: platforms must take down reported content within 24 hours to 7 days on pain of fines, which is online- (draft)
- `XXVII/BI/31` with: Fakten helfen! Für eine bundesweite anonymisierte Statistik über Schwangerschaftsabbrüche und die anonyme Erforschung de: Pro-life citizens' initiative for anonymous abortion statistics and research i (draft)
- `XXVII/BI/7` with: Abtreibungsverbot in Österreich - Verhandlungsgegenstand gem. § 21 Abs. 1a GOG: A citizens' initiative for an abortion ban: with us (area 1). (draft)
- `XXVII/UEA/496` with: Erstellung einer Statistik über Kinderehen in Österreich: A statistic on child marriages in Austria, to see and end them: with us (area 9). Flag: no signed line on child marriage. (draft)
- `XXVII/A/1600` against: Konversionstherapien stoppen – einstimmigen Entschließungsantrag aus 2019 endlich umsetzen: A conversion-practices ban: against us (area 4; 'Conversion practice bans will harm parental rights and free (draft)
- `XXVII/I/898` against: Konversionstherapien stoppen – einstimmigen Entschließungsantrag aus 2019 endlich umsetzen: A conversion-practices ban: against us (area 4; 'Conversion practice bans will harm parental rights and free (draft)
- `XXVII/UEA/706` against: Angriff auf Meinungsfreiheit und LGTBIQ-Rechte in Polen: Condemns Poland over 'LGBT-free zones' and related measures: against us (areas 5 and 9). FPÖ alone opposed. (draft)
- `XXVII/I/1177` against: Sterbeverfügungsgesetz; Suchtmittelgesetz, Strafgesetzbuch, Änderung: The 2021 law that legalised assisted suicide in Austria: against us (area 2). (draft)
- `XXVII/A/943` against: "Konversionstherapien stoppen" – einstimmige Entschließung von 2019 endlich umsetzen: A conversion-practices ban: against us (area 4; 'Conversion practice bans will harm parental rights and free speec (draft)
- `XXVII/A/2824` with: Schutz ethnischer, kultureller und religiöser Minderheiten vor Verfolgung: Protection of ethnic, cultural and religious minorities from persecution: with us (area 8). (draft)
- `XXVII/UEA/989` with: Auftreten gegen Christenverfolgung: Against the persecution of Christians: with us (area 8). (draft)
- `XXVII/UEA/1023` against: endlich qualitätsvolle sexuelle Bildung garantieren: SPÖ-NEOS call to guarantee 'quality sexual education' (outside sex-ed associations in schools): against us (area 6). (draft)
- `XXVII/UEA/1024` against: Konversionstherapien stoppen: A conversion-practices ban: against us (area 4; 'Conversion practice bans will harm parental rights and free speech', Chris, 20 October 2026). (draft)
- `XXVII/A/1910` with: ORF ohne Genderideologie: FPÖ motion to keep gender ideology out of the ORF: with us (area 5). (draft)
- `XXVII/I/2202` against: Meldegesetz, Personenstandsgesetz u.a., Änderung: Moves civil-status and registration procedures onto the E-ID (ID Austria) framework: against us (area 7, 'against Digital ID', Chris, 20 October 2026) (draft)
- `XXVII/A/3754` against: Abstammungsrechts-Anpassungsgesetz 2023 – AbAG 2023: Parentage law adjusted so a mother's female partner becomes the child's second parent after donor conception: against us (areas 9 and 10). (draft)
- `XXVII/A/3755` with: Einrichtung eines zentralen Registers über Samen- und Eizellspenden: A central register of sperm and egg donations, so donor-conceived children can learn their origins: with us (area 10: it regulates  (draft)
- `XXVII/I/2354` against: Personenstandsgesetz, Änderung: The civil-status change tied to the 2023 parentage law ('removing unequal treatment in parenthood'): against us (areas 9 and 10). (draft)
- `BR/UEA-BR/677` against: Den Digital Services Act in der Praxis zum Leben erwecken: SPÖ call to enforce the Digital Services Act harder against platforms: against us (area 7, online-speech overreach). (draft)
- `XXVII/UEA/1176` against: Den Digital Services Act in der Praxis zum Leben erwecken: SPÖ call to enforce the Digital Services Act harder against platforms: against us (area 7, online-speech overreach). (draft)
- `XXVII/UEA/1219` with: Verbot von Off-Label-Verschreibung von "Pubertätsblockern": Bans off-label puberty blockers: with us (area 3). (draft)
- `XXIV/A/773` with: weltweite Unterstützung von Meinungsfreiheit und Menschenrechtsverteidigern/innen (ÖVP, SPÖ): Support for free speech and human-rights defenders worldwide: with us (area 7). (draft)
- `XXIV/BI/18` with: Verhinderung der Vorratsdatenspeicherung: Citizens' initiative against data retention: with us (area 7, 'in favour of privacy', Chris, 20 October 2026). (draft)
- `XXIV/UEA/501` with: Durchsetzung der Religionsfreiheit als elementares Menschenrecht (SPÖ, ÖVP): Promotes freedom of religion or belief: with us (area 8). (draft)
- `XXIV/A/1261` with: Verfolgung von religiösen Minderheiten in Afghanistan und notwendigen Einsatz der EU für Minderheitenschutz (GRÜNE): Against the persecution of religious minorities in Afghanistan: with us (area 8). (draft)
- `XXIV/UEA/671` with: humanitäre Situation in Syrien, Lage der syrischen Flüchtlinge und Schutz von Mitgliedern religiöser Minderheiten (GRÜNE: Protection of religious minorities in Syria: with us (area 8). (draft)
- `XXIV/A/1421` with: "JA zum Leben" konsequent stärken - Ausweitung der Spendenabsetzbarkeit auf Lebensschutzorganisationen (FPÖ): FPÖ motion to make donations to pro-life organisations tax-deductible: with us (area 1). (draft)
- `XXIV/UEA/736` with: Bereitstellung von Budgetmitteln für eine Studie zum Thema "Zwangsverheiratung" (FPÖ): A study on forced marriage, to fight it: with us (area 12). Flag: no signed line on forced marriage. (draft)
- `XXIV/A/1665` with: besseren Schutz der Opfer von Menschenhandel und effizientere Verfolgung von Menschenhändlern (GRÜNE): Better protection of trafficking victims and prosecution of traffickers: with us (area 12). (draft)
- `XXIV/A/1785` with: Erstellung einer Studie zum Thema Zwangsverheiratung (FPÖ): A study on forced marriage, to fight it: with us (area 12). Flag: no signed line on forced marriage. (draft)
- `XXIV/PET/136` with: Änderung des § 107a StGB zur Wahrung der Meinungsfreiheit: Petition to amend the stalking offence so it cannot be used against free speech: with us (area 7). (draft)
- `XXIV/BI/37` with: Stoppt die Vorratsdatenspeicherung: Citizens' initiative to stop data retention: with us (area 7, privacy). (draft)
- `XXIV/I/2086` with: "Stoppt die Vorratsdatenspeicherung": Citizens' initiative to stop data retention: with us (area 7, privacy). (draft)
- `XXIV/A/1953` with: Erhaltung des Klosters Mor Gabriel und Unterstützung der Rechte der christlichen Minderheit in der Türkei (ÖVP, SPÖ): Supports the Mor Gabriel monastery and the Christian minority in Turkey: with us ( (draft)
- `XXIV/AEA/82` with: Berichte zur Bekämpfung des Menschenhandels und des Kinderhandels (ÖVP, SPÖ): Reports on fighting human and child trafficking: with us (area 12). (draft)
- `XXIV/A/1632` with: Einführung eines Straftatbestandes "Zwangsehe" (FPÖ): A criminal offence of forced marriage: with us (area 12). Flag: no signed line on forced marriage. (draft)
- `XXIV/AEA/88` with: Einhaltung der Presse- und Meinungsfreiheit in China (SPÖ, ÖVP, GRÜNE): Press freedom and free speech in China: with us (area 7). (draft)
- `XXV/I/445` against: Fortpflanzungsmedizinrechts-Änderungsgesetz 2015 (FMedRÄG 2015): The 2015 reproductive-medicine law: opens IVF to lesbian couples and allows egg donation and preimplantation diagnosis: against us (are (draft)
- `XXV/UEA/364` with: Schaffung von Beratungsstellen für ungewollt Schwangere und statistische Erfassung von Schwangerschaftsabbrüchen (STRONA: Counselling centres for women with unplanned pregnancies and abortion statisti (draft)
- `XXV/UEA/448` with: keine Neuauflage der Vorratsdatenspeicherung (NEOS): No return of data retention: with us (area 7, privacy). (draft)
- `XXV/UEA/449` with: Ablehnung der Ermächtigung zur Sammlung von Fingerabdrücken und IP-Adressen im Finanzstrafgesetz sowie der Vorratsdatens: Against fingerprint and IP-address collection in the fiscal penal code and aga (draft)
- `XXV/UEA/747` with: Kopftuchverbot an Schulen, Universitäten und im öffentlichen Dienst (FPÖ): A headscarf ban: religious-symbol bans are with us, veils included (Chris, 12 October 2026). (draft)
- `XXV/PET/73` against: Prüfung der Möglichkeit und Konsequenzen der Entkriminalisierung von assistiertem Suizid: Petition to examine decriminalising assisted suicide: against us (area 2). (draft)
- `XXV/BI/69` with: Fakten helfen! Einführung einer bundesweiten anonymisierten Statistik über Schwangerschaftsabbrüche und Erforschung der : Pro-life citizens' initiative for anonymous abortion statistics and research i (draft)
- `XXV/PET/102` with: anonyme statistische Erfassung von Schwangerschaftsabbrüchen in Österreich: Anonymous abortion statistics and research into motives: with us (area 1). (draft)
- `XXV/I/1586` with: Integrationsgesetz, Anti-Gesichtsverhüllungsgesetz; Niederlassungs- und Aufenthaltsgesetz, Asylgesetz u.a., Änderung: The 2017 face-veil ban (with the integration law): religious-symbol bans are with  (draft)
- `BR/UEA-BR/265` with: Kopftuchverbot in Kindergärten, Schulen, Universitäten, im öffentlichen Dienst und öffentlichen Gebäuden (FPÖ): A headscarf ban: religious-symbol bans are with us, veils included (Chris, 12 October 20 (draft)
- `XXV/UEA/858` with: Kopftuchverbot in Kindergärten, Schulen, Universitäten, im öffentlichen Dienst und öffentlichen Gebäuden (FPÖ): A headscarf ban: religious-symbol bans are with us, veils included (Chris, 12 October 20 (draft)
- `XXV/UEA/891` with: Erhebung anonymisierter statistischer Daten in Zusammenhang mit Schwangerschaftsabbrüchen (FPÖ): Anonymous abortion statistics and research into motives: with us (area 1). (draft)
- `XXV/UEA/910` with: Erstellung einer Statistik über Kinderehen in Österreich (FPÖ): A statistic on child marriages in Austria, to see and end them: with us (area 9). Flag: no signed line on child marriage. (draft)
- `XXVI/BI/10` with: Fakten helfen! Einführung einer bundesweiten anonymisierten Statistik über Schwangerschaftsabbrüche und Erforschung der : Pro-life citizens' initiative for anonymous abortion statistics and research i (draft)
- `XXVI/A/100` with: Verfolgung religiöser Minderheiten wie Christen und Bahá‘í im Jemen und das religiös motivierte Todesurteil gegen Hamid : Against the persecution of Christians and Baha'is in Yemen: with us (area 8). (draft)
- `XXVI/A/403` with: Fortführung des Einsatzes für die Rechte von verfolgten Christen in aller Welt (ÖVP, FPÖ): For persecuted Christians worldwide: with us (area 8). (draft)
- `XXVI/PET/14` against: Prüfung der Möglichkeit und Konsequenzen der Entkriminalisierung von Assistiertem Suizid: Petition to examine decriminalising assisted suicide: against us (area 2). (draft)
- `XXVI/A/605` with: entschlossene Bekämpfung von Schlepperei und Menschenhandel (ÖVP, FPÖ): Fighting people-smuggling and trafficking: with us (area 12). (draft)
- `XXVI/UEA/208` against: Frauen*Volksbegehren 2.0 - Durchführung von Schwangerschaftsabbrüchen in öffentlichen Krankenhäusern (SPÖ): Abortions in public hospitals: against us (area 1). (draft)
- `XXVI/A/708` against: Zeitgemäße Sexualpädagogik im Schulunterricht! (SPÖ): SPÖ call for 'modern sexual pedagogy' in schools: against us (area 6). (draft)
- `XXVI/BI/55` with: Keine Ehe für Alle!: Citizens' initiative against same-sex marriage: with us (area 9). (draft)
- `XXVI/A/558` against: Konversionstherapien stoppen (SPÖ): A conversion-practices ban: against us (area 4; 'Conversion practice bans will harm parental rights and free speech', Chris, 20 October 2026). (draft)
- `XXVI/A/911` with: Sicherstellung einer weltanschaulich neutralen Sexualerziehung (ÖVP, FPÖ): ÖVP-FPÖ line that school sex education be ideologically neutral and given by teachers, not outside associations: with us (are (draft)

