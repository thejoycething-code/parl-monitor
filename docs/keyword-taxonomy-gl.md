# Parliamentary Monitor: Galician keyword taxonomy

**Version 0.1 | 13 December 2026 | Owner: Christopher | Status: MEASURED DRAFT, SWITCHED ON BY CHRIS 14 DEC 2026, NOT YET READ BY A NATIVE READER**

## Purpose

A Galician list for the Parlamento de Galicia, whose Diarios de Sesións and question bulletins are written largely in Galician (`tools/esr_chamber.py` and `tools/esr_questions.py`, region `ga`). Today those are classified with the Spanish list only, which catches the forms Galician shares with Spanish (aborto, eutanasia, prostitución) and misses the rest (xestación subrogada, identidade de xénero, liberdade relixiosa). The areas are identical to the English taxonomy and carry the same keys.

**This file is the master.** `config/taxonomy-gl.yaml` is generated from it:
edit here, then run `python3 tools/generate_taxonomy.py --lang gl`. The suite
fails if the two drift (`tests/test_taxonomy_sync.py`).

**Live since 14 December 2026** (Chris: "switch on and keep going"): `tools/esr_chamber.py` `taxes_for` adds this list beside the Spanish one, for speeches and questions; transcripts and bulletins read before that day are read once more (`REREAD`, `esr_questions.LIST_SINCE`). A native reader should still check it.

## How it was made

A term-for-term mirror of the Catalan/Valencian list (`docs/keyword-taxonomy-ca.md`, Chris approved 12 October 2026), which itself mirrors the Spanish list: the same areas, tiers and guards, in the Galician normative forms (RAG). Nothing is added that the Catalan or Spanish lists do not already carry, so the list does not widen what counts as our ground; it only lets Galician text reach the same terms.

**Measured on 14 December 2026** over the plenary Diarios we hold of the XII legislature (7,620 turns): 494 speeches on our ground with the Spanish list, 542 with this one beside it. `liberdade de expresión` brought 17, `familias numerosas` 16, `lei trans` 6, `identidade de xénero` 4; no false pattern seen in the matches read. No native reader has checked the list yet. Accents fold for matching (X3); bare words that occur everywhere in ordinary Galician legislative text are never terms on their own (Global exclusions).

Calls made while drafting:

- Bare `familia` appears only in phrases and once GUARDED at tier 2, as in the Catalan list.
- `"ensino concertado"` is added beside `"escola concertada"`: Galician administration calls the sector "ensino concertado"; it is the same term, not a new subject.
- `cativ*` and `nen*` are the Galician words for children in guards; `nen*` stays inside guards only.
- Galician `"instrucións previas"` is the legal name of the advance directive (Lei 3/2001), so it sits beside "vontades anticipadas" at tier 2.

## Issue areas

### 1. Abortion {#1_abortion}

- **Tier 1:** aborto*; "interrupción voluntaria do embarazo"; "interrupción do embarazo"; "pílula abortiva"; "non nacido*"; nasciturus; "do concibido"; "dereito á vida" [with: concibido, nacer, embarazo, aborto, xestación, concepción]; "obxección de conciencia" [with: aborto*, embarazo, sanitari*]
- **Tier 2:** "saúde sexual e reprodutiva"; "dereitos sexuais e reprodutivos"; anticoncepci*; anticonceptiv*; "pílula do día despois"; "anticoncepción de emerxencia"; "mulleres embarazadas" [with: apoio, axuda, vulnerab*]; "diagnóstico prenatal"; "loito xestacional"; "loito perinatal"; "morte perinatal"
- **Notes:** Galician v0.1 (13 December 2026, unmeasured draft, awaiting Chris): mirror of the Catalan area 1. Bare "concibido" is not a term (it also means "designed").

### 2. Assisted dying and end of life {#2_assisted_dying}

- **Tier 1:** eutanasi*; "morte digna"; "suicidio asistido"; "axuda para morrer"; "prestación de axuda para morrer"
- **Tier 2:** "coidados paliativos"; "sedación paliativa"; "vontades anticipadas"; "instrucións previas"; "testamento vital"
- **Notes:** Galician v0.1 (13 December 2026, unmeasured draft, awaiting Chris): mirror of the Catalan area 2; "prestación de axuda para morrer" is the Galician name of the LORE's act.

### 3. Gender medicine and children {#3_gender_medicine_children}

- **Tier 1:** "bloqueador* da puberdade"; "disforia de xénero"; "reasignación de sexo"; "menores trans"; "infancia trans"; detransici*
- **Tier 2:** "identidade de xénero" [with: menor*, nen*, infancia, adolescent*, escola*, cativ*]; "tratamento* hormona*" [with: menor*, nen*, infancia, adolescent*]
- **Notes:** Galician v0.1 (13 December 2026, unmeasured draft, awaiting Chris): mirror of the Catalan area 3.

### 4. Conversion practices {#4_conversion_practices}

- **Tier 1:** "terapia* de conversión"; "terapia* de aversión"
- **Tier 2:** "acompañamento espiritual" [with: conversión, orientación, identidade]
- **Notes:** Galician v0.1 (13 December 2026, unmeasured draft, awaiting Chris): mirror of the Catalan area 4.

### 5. Sex-based rights and single-sex spaces {#5_sex_based_rights}

- **Tier 1:** LGTBI*; LGBTI*; "identidade de xénero"; "autodeterminación de xénero"; "ideoloxía de xénero"; "lei trans"; "persoas trans"; transexual*; "non binari*"
- **Tier 2:** "expresión de xénero"; "orientación sexual"; "perspectiva de xénero" [with: educación, escola*, menores, currículo, infancia]; "violencia de xénero"; "violencia machista"; "linguaxe inclusiva"
- **Notes:** Galician v0.1 (13 December 2026, unmeasured draft, awaiting Chris): mirror of the Catalan area 5; gender-violence terms at tier 2 (X11).

### 6. Parental rights and education {#6_parental_rights_education}

- **Tier 1:** "escola concertada"; "escolas concertadas"; "educación concertada"; "ensino concertado"; "pin parental"; "dereito dos pais"; "dereitos dos pais"; "liberdade de ensino"; "educación diferenciada"
- **Tier 2:** "educación sexual"; "educación afectivo-sexual"; "educación afectivosexual"; "consentimento parental"; "patria potestade"; "redes sociais" [with: menores, nenos, nenas, adolescentes]
- **Notes:** Galician v0.1 (13 December 2026, unmeasured draft, awaiting Chris): mirror of the Catalan area 6.

### 7. Free speech, privacy and civil liberties {#7_free_speech_online_safety}

- **Name:** Free speech, privacy and civil liberties
- **Tier 1:** "liberdade de expresión"; "discurso de odio"; "discursos de odio"; "delito* de odio"; "incitación ao odio"
- **Tier 2:** desinformaci*; "liberdade de prensa"; "liberdade de información"; "verificación de idade"; pornografi*
- **Notes:** Galician v0.1 (13 December 2026, unmeasured draft, awaiting Chris): mirror of the Catalan area 7; bare "odio" is never a term.

### 8. Freedom of religion or belief {#8_freedom_of_religion}

- **Tier 1:** "liberdade relixiosa"; "liberdade de conciencia"; "persecución dos cristiáns"; "persecución relixiosa"; "Santa Sé"
- **Tier 2:** "Igrexa católica"; "confesións relixiosas"; "lugares de culto"; "ensino da relixión"; "obxección de conciencia"
- **Notes:** Galician v0.1 (13 December 2026, unmeasured draft, awaiting Chris): mirror of the Catalan area 8; bare igrexa is never a term.

### 9. Marriage and family {#9_marriage_family}

- **Tier 1:** "matrimonio entre persoas do mesmo sexo"; "matrimonio homosexual"; "protección da familia"; "política familiar"; "familia numerosa"; "familias numerosas"
- **Tier 2:** "apoio á familia"; "apoio ás familias"; familia [with: natalidade, numeros*, monoparental*, conciliación]; natalidade; "familias monoparentais"; "custodia compartida"; "permiso de maternidade"; "permiso de paternidade"; "permiso por nacemento"; "conciliación da vida familiar"; adopción [with: menores, nenos, nenas, famili*]
- **Notes:** Galician v0.1 (13 December 2026, unmeasured draft, awaiting Chris): mirror of the Catalan area 9; bare familia only guarded.

### 10. Surrogacy and embryology {#10_surrogacy_embryology}

- **Tier 1:** "xestación subrogada"; "xestación por substitución"; "maternidade subrogada"; "ventre* de aluguer"
- **Tier 2:** "reprodución asistida"; "reprodución humana asistida"; embrión*; "fecundación in vitro"
- **Notes:** Galician v0.1 (13 December 2026, unmeasured draft, awaiting Chris): mirror of the Catalan area 10.

### 11. Migration {#11_migration}

- **Tier 1:** inmigración; inmigrante*
- **Tier 2:** migrante*; migratori*; "persoas migrantes"
- **Notes:** Galician v0.1 (13 December 2026, unmeasured draft, awaiting Chris): collated, never campaigned, hidden on every surface, as in the Spanish list for Spain.

### 12. Prostitution, trafficking and sexual exploitation {#12_prostitution}

- **Name:** Prostitution, trafficking and sexual exploitation
- **Tier 1:** prostitución; proxenetismo; proxeneta*; "trata de seres humanos"
- **Tier 2:** "trata de persoas"; "explotación sexual"; "traballo sexual"; "traballadoras sexuais"
- **Notes:** Galician v0.1 (13 December 2026, unmeasured draft, awaiting Chris): mirror of the Catalan area 12; bare "trata" is never a term.

### 13. Organ donation and transplant ethics {#13_organ_donation}

- **Name:** Organ donation and transplant ethics
- **Tier 1:** "doazón de órganos"; "transplante* de órganos"; "tráfico de órganos"
- **Tier 2:** "doador* de órganos"; "morte encefálica"
- **Notes:** Galician v0.1 (13 December 2026, unmeasured draft, awaiting Chris): mirror of the Catalan area 13.

## Global exclusions

The bare words that must never be promoted to a term on their own (advisory prose, not a filter input).

- **Terms:** familia; vida; xénero; sexo; menores; matrimonio; liberdade; relixión; educación; odio; muller; igualdade; trans; trata; igrexa; concibido

## Maintenance

Corrections from a native reader come in here, then `python3 tools/generate_taxonomy.py --lang gl`. A new term needs a measurement, written in the area's Notes; the first measured round replaces "unmeasured draft" in the header.
