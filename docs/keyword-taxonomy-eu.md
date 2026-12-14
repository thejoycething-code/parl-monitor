# Parliamentary Monitor: Basque keyword taxonomy

**Version 0.1 | 13 December 2026 | Owner: Christopher | Status: MEASURED DRAFT, SWITCHED ON BY CHRIS 14 DEC 2026, NOT YET READ BY A NATIVE READER**

## Purpose

A Basque (euskara) list for the Eusko Legebiltzarra (region `pv`) and the Basque-language parts of the Parlamento de Navarra (region `nc`). Their Diarios and bulletins are bilingual; today only the Spanish halves are classified, with the Spanish list. The areas are identical to the English taxonomy and carry the same keys.

**This file is the master.** `config/taxonomy-eu.yaml` is generated from it:
edit here, then run `python3 tools/generate_taxonomy.py --lang eu`. The suite
fails if the two drift (`tests/test_taxonomy_sync.py`).

**Live since 14 December 2026** (Chris: "switch on and keep going"): `tools/esr_chamber.py` `taxes_for` adds this list beside the Spanish one, for speeches and questions; transcripts and bulletins read before that day are read once more (`REREAD`, `esr_questions.LIST_SINCE`). A native reader should still check it.

## How it was made

A mirror of the Catalan/Valencian list (`docs/keyword-taxonomy-ca.md`, Chris approved 12 October 2026), which itself mirrors the Spanish list: the same areas, tiers and guards, in standard Basque (Euskaltzaindia). Nothing is added that the Catalan or Spanish lists do not already carry.

**Lower confidence than the Galician list.** Basque is agglutinative: a noun takes its case ending at the end of the whole phrase ("abortuaren", "genero-identitatearen"), so most terms end in `*`, and compounds are written both hyphenated and open ("genero-identitate" and "genero identitate"); both forms are listed where they matter. A native reader must check every term before this goes live.

**Measured on 14 December 2026** over the 114 plenary transcripts of the XIII legislature (5,211 turns): 570 speeches on our ground with the Spanish list, 595 with this one beside it. `itunpeko ikastetxe*` brought 8, `familia ugari*` 4, immigration 4. One false pattern: `etorkin*` also caught Etorkintza, an organisation's name, so the word is now listed by its endings. No native reader has checked the list yet.

## Issue areas

### 1. Abortion {#1_abortion}

- **Tier 1:** abortu*; "haurdunaldiaren borondatezko eten*"; "haurdunaldiaren eten*"; "abortu-pilula*"; "jaio gabe*"; nasciturus; "bizitzarako eskubide*" [with: haurdunaldi*, abortu*, sorkuntza*, jaio*]; "kontzientzia-eragozpen*" [with: abortu*, haurdunaldi*, osasun*]
- **Tier 2:** "ugalketa-osasun*"; "sexu- eta ugalketa-eskubide*"; antisorgailu*; antikontzeptibo*; "biharamuneko pilula*"; "larrialdiko antisorgailu*"; "haurdun dauden emakume*" [with: laguntz*, babes*, zaurgarri*]; "diagnostiko prenatal*"; "dolu perinatal*"; "heriotza perinatal*"
- **Notes:** Basque v0.1 (13 December 2026, unmeasured draft, awaiting Chris and a native reader): mirror of the Catalan area 1.

### 2. Assisted dying and end of life {#2_assisted_dying}

- **Tier 1:** eutanasi*; "heriotza duin*"; "suizidio asistitu*"; "hiltzen laguntz*"; "hiltzeko laguntza*"
- **Tier 2:** "zainketa aringarri*"; "sedazio aringarri*"; "aurretiazko borondate*"; "bizi-testamentu*"
- **Notes:** Basque v0.1 (13 December 2026, unmeasured draft, awaiting Chris and a native reader): mirror of the Catalan area 2; "hiltzen laguntzeko prestazioa" is the Basque name of the LORE's act.

### 3. Gender medicine and children {#3_gender_medicine_children}

- **Tier 1:** "pubertate-blokeatzaile*"; "genero-disforia*"; "genero disforia*"; "sexu-esleipen*"; "adingabe trans*"; "haur trans*"; detransizi*
- **Tier 2:** "genero-identitate*" [with: adingabe*, haur*, nerabe*, eskola*, ikastetxe*]; "hormona-tratamendu*" [with: adingabe*, haur*, nerabe*]
- **Notes:** Basque v0.1 (13 December 2026, unmeasured draft, awaiting Chris and a native reader): mirror of the Catalan area 3.

### 4. Conversion practices {#4_conversion_practices}

- **Tier 1:** "konbertsio-terapi*"; "konbertsio terapi*"; "aversio-terapi*"
- **Tier 2:** "laguntza espiritual*" [with: konbertsio*, orientazio*, identitate*]
- **Notes:** Basque v0.1 (13 December 2026, unmeasured draft, awaiting Chris and a native reader): mirror of the Catalan area 4.

### 5. Sex-based rights and single-sex spaces {#5_sex_based_rights}

- **Tier 1:** LGTBI*; LGBTI*; "genero-identitate*"; "genero identitate*"; "genero-autodeterminazio*"; "genero-ideologia*"; "trans lege*"; "pertsona trans*"; transexual*; "ez-bitar*"
- **Tier 2:** "genero-adierazpen*"; "sexu-orientazio*"; "genero-ikuspegi*" [with: hezkuntza*, eskola*, adingabe*, curriculum*, haur*]; "genero-indarkeria*"; "indarkeria matxista*"; "hizkera inklusibo*"
- **Notes:** Basque v0.1 (13 December 2026, unmeasured draft, awaiting Chris and a native reader): mirror of the Catalan area 5; gender-violence terms at tier 2 (X11).

### 6. Parental rights and education {#6_parental_rights_education}

- **Tier 1:** "itunpeko ikastetxe*"; "itunpeko eskola*"; "itunpeko hezkuntza*"; "pin parental"; "gurasoen eskubide*"; "irakaskuntza-askatasun*"; "hezkuntza bereizi*"
- **Tier 2:** "sexu-hezkuntza*"; "afektibo-sexual*"; "gurasoen baimen*"; "guraso-ahal*"; "sare sozial*" [with: adingabe*, haur*, nerabe*]
- **Notes:** Basque v0.1 (13 December 2026, unmeasured draft, awaiting Chris and a native reader): mirror of the Catalan area 6; "itunpeko" is the Basque for "concertada".

### 7. Free speech, privacy and civil liberties {#7_free_speech_online_safety}

- **Name:** Free speech, privacy and civil liberties
- **Tier 1:** "adierazpen-askatasun*"; "gorroto-diskurtso*"; "gorrotozko diskurtso*"; "gorroto-delitu*"
- **Tier 2:** desinformazio*; "prentsa-askatasun*"; "informazio-askatasun*"; "adin-egiaztapen*"; pornografi*
- **Notes:** Basque v0.1 (13 December 2026, unmeasured draft, awaiting Chris and a native reader): mirror of the Catalan area 7; bare "gorroto" is never a term.

### 8. Freedom of religion or belief {#8_freedom_of_religion}

- **Tier 1:** "erlijio-askatasun*"; "kontzientzia-askatasun*"; "kristauen jazarpen*"; "erlijio-jazarpen*"; "Egoitza Santu*"
- **Tier 2:** "Eliza katoliko*"; "erlijio-konfesio*"; "gurtza-leku*"; "erlijio-irakaskuntza*"; "kontzientzia-eragozpen*"
- **Notes:** Basque v0.1 (13 December 2026, unmeasured draft, awaiting Chris and a native reader): mirror of the Catalan area 8; bare eliza is never a term.

### 9. Marriage and family {#9_marriage_family}

- **Tier 1:** "sexu bereko pertsonen arteko ezkontza*"; "ezkontza homosexual*"; "familiaren babes*"; "familia-politika*"; "familia ugari*"
- **Tier 2:** "familiei laguntz*"; "familiari laguntz*"; familia [with: jaiotza-tasa*, ugari*, gurasobakar*, kontziliazio*]; jaiotza-tasa*; "familia gurasobakar*"; "zaintza partekatu*"; "amatasun-baimen*"; "aitatasun-baimen*"; "jaiotzagatiko baimen*"; "familia-bizitza eta lan-bizitza bateratze*"; adopzio* [with: adingabe*, haur*, famili*]
- **Notes:** Basque v0.1 (13 December 2026, unmeasured draft, awaiting Chris and a native reader): mirror of the Catalan area 9; bare familia only guarded.

### 10. Surrogacy and embryology {#10_surrogacy_embryology}

- **Tier 1:** "subrogazio bidezko haurdunaldi*"; "ordezko haurdunaldi*"; "ordezko amatasun*"; "alokairuko sabel*"
- **Tier 2:** "giza ugalketa lagundu*"; "ugalketa lagundu*"; enbrioi*; "in vitro ernalketa*"
- **Notes:** Basque v0.1 (13 December 2026, unmeasured draft, awaiting Chris and a native reader): mirror of the Catalan area 10.

### 11. Migration {#11_migration}

- **Tier 1:** immigrazio*; etorkin; etorkina*; etorkine*; etorkini*
- **Tier 2:** migratzaile*; migrazio*
- **Notes:** Basque v0.1 (13 December 2026, unmeasured draft, awaiting Chris and a native reader): collated, never campaigned, hidden on every surface, as in the Spanish list for Spain.

### 12. Prostitution, trafficking and sexual exploitation {#12_prostitution}

- **Name:** Prostitution, trafficking and sexual exploitation
- **Tier 1:** prostituzio*; proxenetismo*; proxeneta*; "gizakien salerosketa*"
- **Tier 2:** "pertsonen salerosketa*"; "esplotazio sexual*"; "sexu-esplotazio*"; "sexu-langile*"
- **Notes:** Basque v0.1 (13 December 2026, unmeasured draft, awaiting Chris and a native reader): mirror of the Catalan area 12; bare "salerosketa" is never a term.

### 13. Organ donation and transplant ethics {#13_organ_donation}

- **Name:** Organ donation and transplant ethics
- **Tier 1:** "organo-emate*"; "organo-transplante*"; "organoen trafiko*"
- **Tier 2:** "organo-emaile*"; "garun-heriotza*"
- **Notes:** Basque v0.1 (13 December 2026, unmeasured draft, awaiting Chris and a native reader): mirror of the Catalan area 13.

## Global exclusions

The bare words that must never be promoted to a term on their own (advisory prose, not a filter input).

- **Terms:** familia; bizitza; genero; sexu; adingabe; ezkontza; askatasun; erlijio; hezkuntza; gorroto; emakume; berdintasun; trans; salerosketa; eliza

## Maintenance

Corrections from a native reader come in here, then `python3 tools/generate_taxonomy.py --lang eu`. A new term needs a measurement, written in the area's Notes; the first measured round replaces "unmeasured draft" in the header.
