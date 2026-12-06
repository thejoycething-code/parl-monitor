# Switzerland 5CA: readings to sign

Drafted by `tools/country_5ca.py` (src/country5ca.py) from the store's watched and tier-1 votes, by rules, never by a model. **Nothing here places anyone until it is confirmed**: automatically on Chris's delegation when every check passes (11 October 2026, `--auto-confirm`), otherwise by a named person.

**To amend any reading** (a signer for ch in `config/stance_signers.yaml`): `python3 tools/country_5ca.py --cc ch --amend KEY --yea N --nay N --by NAME --why "..."`, or `--take-out` instead of the values to put it out of play. An amended reading is never touched by the automation again.

**How to sign.** Tick `[x]` on each reading you accept as drafted, then run `python3 tools/country_5ca.py --cc ch --sign-from-doc --by NAME` (it sets `status: confirmed` with `confirmed_by` and `confirmed_on` in `config/ch_stance.yaml`). To change a value, edit the stance file first. A reading that needs reading has no box: write `yea:`/`nay:` in the stance file, set `status: draft`, then confirm it.

Counts: 0 proposed, 0 procedural (evidence only), 82 need reading, 69 confirmed (14 automatically). 65 more are collated only (an area excluded from the 5CA, e.g. migration): they place nobody and need no one.

## Needs reading (no box: write the values first)

- `nr-38765` 2026-09-22 Proposition de la majorité et du CF (Adopter la motion) [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 25.4557: CitizenGO's position on 'Klare Integrationspflichten gegen häusliche Gewalt im Asyl-, Ausländer- und Bürgerrecht' needs a human
  - Meaning: **Ja** = voting Yes backed adopting the motion on clear integration duties against domestic violence in asylum, foreigners' and citizenship law; **Nein** = voting No backed rejecting that motion on clear integration duties against domestic violence in asylum, foreigners' and citizenship law. _(read by the free session judge)_
- `nr-36346` 2026-06-11 Proposition de la majorité (adopter la motion) [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 25.4039: CitizenGO's position on 'Kein Familiennachzug bei Stellvertreterehen' needs a human reading. Add a `bill_directions` line or wr
  - Meaning: **Ja** = voting Yes meant adopting the motion "No family reunification for proxy marriages"; **Nein** = voting No meant rejecting the motion "No family reunification for proxy marriages". _(read by the free session judge)_
- `nr-36318` 2026-06-09 Proposition de la majorité (donner suite à l'initiative) [other]: The kind of vote could not be read from its wording ('Proposition de la majorité (donner suite à l'initiative)'): read the question put, then write yea/nay.
  - Meaning: **Ja** = voting Yes backed the committee majority's proposal to proceed with the initiative on a transitional rule extending the storage period for frozen eggs; **Nein** = voting No backed the minority's proposal not to proceed with the initiative on extending the storage period for frozen eggs. _(read by the free session judge)_
- `nr-35936` 2026-03-20 Proposition de la commission (ne pas donner suite) [amendment]: An amendment, an article or one point ('Proposition de la commission (ne pas donner suite)'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Ja** = voting Yes backed the committee's proposal not to take further action on the Vontobel proposal concerning Nagorno-Karabakh's annexation and Azerbaijan's political prisoners; **Nein** = voting No backed Vontobel's proposal to take the matter forward, concerning Nagorno-Karabakh's annexation and the release of Azerbaijan's political prisoners. _(read by the free session judge)_
- `nr-34997` 2025-09-24 Art. 35 (gilt auch für Ziff. II 1. IVG Art. 37 Abs. 1bis und Übergangsbestimmung, Ziff. III Abs. 5) [amendment]: An amendment, an article or one point ('Art. 35 (gilt auch für Ziff. II 1. IVG Art. 37 Abs. 1bis und Übergangsbestimmung, Ziff. III Abs. 5)'): which side is ours depends on its text, which the store does not hold. Read i
  - **Read, side unclear:** Detail of survivors' pension reform under the AHV (widows and widowers, benefits for children); a family-policy question, but direction pulls both ways and text not read, so no safe call.
  - Meaning: **Ja** = for the committee majority's proposal on the text “Änderung des Bundesgesetzes über die Alters- und Hinterlassenenversicherung (Anpassung…”; **Nein** = for the Federal Council's proposal. _(by rule, from the vote's wording and the bill)_
- `nr-34996` 2025-09-24 Art. 35 (gilt auch für Ziff. II 1. IVG Art. 37 Abs. 1bis und Übergangsbestimmung, Ziff. III Abs. 5) [amendment]: An amendment, an article or one point ('Art. 35 (gilt auch für Ziff. II 1. IVG Art. 37 Abs. 1bis und Übergangsbestimmung, Ziff. III Abs. 5)'): which side is ours depends on its text, which the store does not hold. Read i
  - **Read, side unclear:** Detail of survivors' pension reform under the AHV (widows and widowers, benefits for children); a family-policy question, but direction pulls both ways and text not read, so no safe call.
  - Meaning: **Ja** = for the committee majority's proposal on the text “Änderung des Bundesgesetzes über die Alters- und Hinterlassenenversicherung (Anpassung…”; **Nein** = for the committee minority's proposal (I Hässig Patrick). _(by rule, from the vote's wording and the bill)_
- `nr-34995` 2025-09-24 Art. 35 (gilt auch für Ziff. II 1. IVG Art. 37 Abs. 1bis und Übergangsbestimmung, Ziff. III Abs. 5) [amendment]: An amendment, an article or one point ('Art. 35 (gilt auch für Ziff. II 1. IVG Art. 37 Abs. 1bis und Übergangsbestimmung, Ziff. III Abs. 5)'): which side is ours depends on its text, which the store does not hold. Read i
  - **Read, side unclear:** Detail of survivors' pension reform under the AHV (widows and widowers, benefits for children); a family-policy question, but direction pulls both ways and text not read, so no safe call.
  - Meaning: **Ja** = for the committee majority's proposal on the text “Änderung des Bundesgesetzes über die Alters- und Hinterlassenenversicherung (Anpassung…”; **Nein** = for the committee minority's proposal (II Marti Samira). _(by rule, from the vote's wording and the bill)_
- `nr-34993` 2025-09-24 Art. 22ter (gilt auch für Art. 33bis Abs. 5, Art. 35ter, Art. 37bis, Art. 40 Abs. 3, Art. 41 Abs. 1, Art. 43 A [amendment]: An amendment, an article or one point ('Art. 22ter (gilt auch für Art. 33bis Abs. 5, Art. 35ter, Art. 37bis, Art. 40 Abs. 3, Art. 41 Abs. 1, Art. 43 Abs. 3, Zif'): which side is ours depends on its text, which the store 
  - **Read, side unclear:** Detail of survivors' pension reform under the AHV (widows and widowers, benefits for children); a family-policy question, but direction pulls both ways and text not read, so no safe call.
  - Meaning: **Ja** = for the committee majority's proposal on the text “Änderung des Bundesgesetzes über die Alters- und Hinterlassenenversicherung (Anpassung…”; **Nein** = for the committee minority's proposal (Piller Carrard). _(by rule, from the vote's wording and the bill)_
- `sr-7179` 2024-12-18 Abstimmung über die pa. Iv. 21.513, 21.514, 21.515, 21.516, 21.522 und 21.527 [other]: The kind of vote could not be read from its wording ('Abstimmung über die pa. Iv. 21.513, 21.514, 21.515, 21.516, 21.522 und 21.527'): read the question put, then write yea/nay.
  - Meaning: **Ja** = a Yes vote backed the committee majority's proposal to decline to proceed with the initiatives making calls for gender-based hatred and violence punishable; **Nein** = a No vote backed the minority proposal from Crevoisier Crelier to proceed with the initiatives making calls for gender-based hatred and violence punishable. _(read by the free session judge)_
- `nr-33335` 2024-09-24 Antrag der Mehrheit (Abschreibung) [other]: The kind of vote could not be read from its wording ('Antrag der Mehrheit (Abschreibung)'): read the question put, then write yea/nay.
  - Meaning: **Ja** = a Yes vote backed the committee majority's proposal to write off the motion on covering medical costs of abortions before week 13, dropping it without further action; **Nein** = a No vote backed the minority's proposal, led by Piller Carrard, to keep the motion on covering medical costs of abortions before week 13 open rather than writing it off. _(read by the free session judge)_
- `sr-6450` 2024-05-27 Art. 8 Ziff. 47quinquies [amendment]: An amendment, an article or one point ('Art. 8 Ziff. 47quinquies'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Ja** = voting Yes adopted the committee majority's wording for article 8, point 47quinquies of the 2023-2027 legislative planning, which lists the government's planned bills; **Nein** = voting No backed the minority proposal put forward by Binder for article 8, point 47quinquies of the 2023-2027 legislative planning. _(read by the free session judge)_
- `nr-32372` 2024-04-16 Art. 8 Ziff. 47quater [amendment]: An amendment, an article or one point ('Art. 8 Ziff. 47quater'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Ja** = voting Yes backed the committee majority's wording for article 8, point 47quater of the 2023-2027 legislative planning; **Nein** = voting No backed the minority proposal put forward by Wettstein for article 8, point 47quater of the 2023-2027 legislative planning. _(read by the free session judge)_
- `nr-32369` 2024-04-16 Art. 8 Ziff. 45bis [amendment]: An amendment, an article or one point ('Art. 8 Ziff. 45bis'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Ja** = voting Yes backed the committee majority's wording for article 8, point 45bis of the 2023-2027 legislative planning; **Nein** = voting No backed the minority proposal put forward by Mettler for article 8, point 45bis of the 2023-2027 legislative planning. _(read by the free session judge)_
- `sr-6406` 2024-03-13 Abstimmung über Punkt 1 der Motion [other]: The kind of vote could not be read from its wording ('Abstimmung über Punkt 1 der Motion'): read the question put, then write yea/nay.
  - Meaning: **Ja** = a Yes vote backed the committee majority, rejecting point 1 of the motion on stopping irregular secondary migration and tackling its causes; **Nein** = a No vote backed the committee minority, so point 1 of the motion would be adopted. _(read by the free session judge)_
- `nr-32003` 2024-03-05 (gilt auch für 22.311 Kt. Iv. BS) [other]: The kind of vote could not be read from its wording ('(gilt auch für 22.311 Kt. Iv. BS)'): read the question put, then write yea/nay.
  - Meaning: **Ja** = a Yes vote backed the committee majority in agreeing to take forward a ban on conversion therapies, including the Basel-Stadt cantonal initiative; **Nein** = a No vote backed the Addor minority proposal not to take forward a ban on conversion therapies. _(read by the free session judge)_
- `sr-6341` 2024-02-28 Eintreten [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 21.504: CitizenGO's position on 'Bei häuslicher Gewalt die Härtefallpraxis nach Artikel 50 AIG garantieren' needs a human reading. Add a
  - Meaning: **Ja** = a Yes vote backed debating a bill to guarantee hardship residence under Article 50 of the Foreigners Act for victims of domestic violence; **Nein** = a No vote backed the Friedli minority proposal not to enter into debate, so the bill would not be taken up. _(read by the free session judge)_
- `nr-31644` 2023-12-19 Eintreten [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 21.504: CitizenGO's position on 'Bei häuslicher Gewalt die Härtefallpraxis nach Artikel 50 AIG garantieren' needs a human reading. Add a
  - Meaning: **Ja** = voting Yes supported taking up the bill, which would guarantee hardship residence rules under Article 50 of the foreign nationals law for people facing domestic violence; **Nein** = voting No supported rejecting the bill at the outset, so it would not be considered further. _(read by the free session judge)_
- `nr-31475` 2023-12-06 Gilt auch für: 21.514, 21.515, 21.516, 21.522, 21.527 [other]: The kind of vote could not be read from its wording ('Gilt auch für: 21.514, 21.515, 21.516, 21.522, 21.527'): read the question put, then write yea/nay.
  - Meaning: **Ja** = voting Yes supported following up the initiatives so that calls for hatred and violence based on gender would become a criminal offence; **Nein** = voting No opposed following up the initiatives, so no law would be drafted to make such calls punishable. _(read by the free session judge)_
- `sr-6075` 2023-09-27 Abstimmung über die Motion [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 23.3950: CitizenGO's position on 'Paradigmenwechsel in der Asylpolitik. Unterbinden von Migrationsrouten, Bekämpfung von Schlepperwesen 
  - Meaning: **Ja** = voting Yes supported accepting the motion calling for a paradigm shift in asylum policy to stop migration routes and combat smuggling and crime; **Nein** = voting No backed the Federal Council's recommendation to reject that motion on a paradigm shift in asylum policy. _(read by the free session judge)_
- `nr-28996` 2022-06-16 Antrag der Mehrheit (keine Folge geben) [other]: The kind of vote could not be read from its wording ('Antrag der Mehrheit (keine Folge geben)'): read the question put, then write yea/nay.
  - Meaning: **Ja** = a Ja vote backed the committee majority's proposal not to proceed with the initiative on compensation for victims of human trafficking (Art. 182 StGB); **Nein** = a Nein vote backed the committee minority's Funiciello proposal to proceed with that initiative on compensation for trafficking victims. _(read by the free session judge)_
- `nr-28987` 2022-06-16 Antrag der Mehrheit und des Bundesrates (Anahme der Motion) [other]: The kind of vote could not be read from its wording ('Antrag der Mehrheit und des Bundesrates (Anahme der Motion)'): read the question put, then write yea/nay.
  - Meaning: **Ja** = a Ja vote backed the committee majority and Federal Council proposal to adopt the motion on prevention campaigns against violence; **Nein** = a Nein vote backed the committee minority's Steinemann proposal to reject that motion on prevention campaigns against violence. _(read by the free session judge)_
- `sr-4146` 2020-12-18 Schlussabstimmung [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 13.468: CitizenGO's position on 'Ehe für alle' needs a human reading. Add a `bill_directions` line or write yea/nay here.
  - Meaning: **Ja** = a yes vote passed the federal act as a whole, opening civil marriage to same-sex couples with the same legal status as opposite-sex marriage; **Nein** = a no vote rejected the federal act as a whole, keeping civil marriage limited to opposite-sex couples as the law stood. _(read by the free session judge)_
- `nr-25923` 2020-12-18 Schlussabstimmung [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 13.468: CitizenGO's position on 'Ehe für alle' needs a human reading. Add a `bill_directions` line or write yea/nay here.
  - Meaning: **Ja** = a yes vote passed the marriage for all bill as a whole, opening civil marriage to same-sex couples with the same legal status as opposite-sex marriage; **Nein** = a no vote rejected the marriage for all bill as a whole, keeping civil marriage limited to opposite-sex couples as the law stood. _(read by the free session judge)_
- `nr-25709` 2020-12-09 Art. 252 Abs. 2 (gilt auch für Gliederungstitel vor Art. 255, Art. 255 Randtitel, Art. 255a, Art. 256 Randtite [amendment]: An amendment, an article or one point ('Art. 252 Abs. 2 (gilt auch für Gliederungstitel vor Art. 255, Art. 255 Randtitel, Art. 255a, Art. 256 Randtitel und Art.'): which side is ours depends on its text, which the store 
  - Meaning: **Ja** = a yes vote backed the committee majority's wording of these provisions in the marriage for all bill, matching the Council of States' decision; **Nein** = a no vote backed minority proposal II by Bregy, which would strike out these provisions instead of the Council of States' version. _(read by the free session judge)_
- `nr-25708` 2020-12-09 Art. 252 Abs. 2 (gilt auch für Art. 255 Randtitel I, Art. 255a, Art. 256 Randtitel und Art. 24 Abs. 3 FMedG) [amendment]: An amendment, an article or one point ('Art. 252 Abs. 2 (gilt auch für Art. 255 Randtitel I, Art. 255a, Art. 256 Randtitel und Art. 24 Abs. 3 FMedG)'): which side is ours depends on its text, which the store does not hol
  - Meaning: **Ja** = a yes vote backed the committee majority's wording of this article in the marriage for all bill, matching the Council of States' decision; **Nein** = a no vote backed minority proposal I by Vogt on the same article, which differed from the version the Council of States had chosen. _(read by the free session judge)_
- `sr-3992` 2020-12-01 Gesamtabstimmung [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 13.468: CitizenGO's position on 'Ehe für alle' needs a human reading. Add a `bill_directions` line or write yea/nay here.
  - Meaning: **Ja** = voting yes approved the federal law allowing marriage for everyone, including same-sex couples, passing the bill as a whole; **Nein** = voting no rejected the federal law allowing marriage for everyone, including same-sex couples, as a whole. _(read by the free session judge)_
- `sr-3635` 2020-06-19 Schlussabstimmung [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 19.023: CitizenGO's position on 'Ja zum Verhüllungsverbot. Volksinitiative und indirekter Gegenvorschlag' needs a human reading. Add a `
  - Meaning: **Ja** = voting Yes adopted the federal act on the face-covering ban popular initiative and its indirect counter-proposal; **Nein** = voting No rejected that federal act on the face-covering ban popular initiative and its indirect counter-proposal. _(read by the free session judge)_
- `sr-3634` 2020-06-19 Schlussabstimmung [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 19.023: CitizenGO's position on 'Ja zum Verhüllungsverbot. Volksinitiative und indirekter Gegenvorschlag' needs a human reading. Add a `
  - Meaning: **Ja** = voting Yes adopted the federal decree on the face-covering ban popular initiative and its indirect counter-proposal; **Nein** = voting No rejected that federal decree on the face-covering ban popular initiative and its indirect counter-proposal. _(read by the free session judge)_
- `nr-24487` 2020-06-19 Vote final [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 19.023: CitizenGO's position on 'Ja zum Verhüllungsverbot. Volksinitiative und indirekter Gegenvorschlag' needs a human reading. Add a `
  - Meaning: **Ja** = a Yes vote was to adopt the bill banning face coverings in public, the indirect counter-proposal to the popular initiative; **Nein** = a No vote was to reject the bill banning face coverings in public, the indirect counter-proposal to the popular initiative. _(read by the free session judge)_
- `nr-24486` 2020-06-19 Vote final [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 19.023: CitizenGO's position on 'Ja zum Verhüllungsverbot. Volksinitiative und indirekter Gegenvorschlag' needs a human reading. Add a `
  - Meaning: **Ja** = a Yes vote was to adopt the bill banning face coverings in public, the indirect counter-proposal to the popular initiative; **Nein** = a No vote was to reject the bill banning face coverings in public, the indirect counter-proposal to the popular initiative. _(read by the free session judge)_
- `nr-24416` 2020-06-17 Art. 2 [amendment]: An amendment, an article or one point ('Art. 2'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Ja** = voting Yes backed the committee majority's proposal, recommending rejection of the face-covering ban popular initiative, on Article 2; **Nein** = voting No backed the committee minority's proposal, recommending acceptance of the face-covering ban popular initiative, on Article 2. _(read by the free session judge)_
- `nr-24348` 2020-06-11 Vote sur l'ensemble [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 13.468: CitizenGO's position on 'Ehe für alle' needs a human reading. Add a `bill_directions` line or write yea/nay here.
  - Meaning: **Ja** = voting Yes approved the marriage-for-all bill as a whole, backing the committee majority's proposal; **Nein** = voting No rejected the marriage-for-all bill as a whole, backing the committee minority's proposal. _(read by the free session judge)_
- `nr-24347` 2020-06-11 Art. 252, al. 2 (vaut aussi pour le titre précédent l'art. 255 et pour l'art. 259a [amendment]: An amendment, an article or one point ('Art. 252, al. 2 (vaut aussi pour le titre précédent l'art. 255 et pour l'art. 259a'): which side is ours depends on its text, which the store does not hold. Read it, then write yea
  - Meaning: **Ja** = voting Yes backed the committee majority's proposal to keep the current law on Article 252, paragraph 2, in the marriage-for-all bill; **Nein** = voting No backed Flach's minority proposal for Article 252, paragraph 2, in place of keeping the current law. _(read by the free session judge)_
- `nr-24346` 2020-06-11 Art. 92 (vaut aussi pour art. 96 et 97, 98, al. 1, art. 102, al. 2, art. 105, ch. 1, art 160, al. 2 et 3, art. [amendment]: An amendment, an article or one point ('Art. 92 (vaut aussi pour art. 96 et 97, 98, al. 1, art. 102, al. 2, art. 105, ch. 1, art 160, al. 2 et 3, art. 163, al. '): which side is ours depends on its text, which the store 
  - Meaning: **Ja** = voting Yes backed the committee majority's wording for a list of Civil Code and related-law articles in the marriage-for-all bill; **Nein** = voting No backed Nidegger's minority proposal to keep the current law for those articles instead. _(read by the free session judge)_
- `nr-24345` 2020-06-11 Proposition de la majorité (entrer en matière) [other]: The kind of vote could not be read from its wording ('Proposition de la majorité (entrer en matière)'): read the question put, then write yea/nay.
  - Meaning: **Ja** = voting Yes backed the committee majority's proposal to begin debate on the marriage-for-all bill; **Nein** = voting No backed Nidegger's minority proposal to refuse to consider the marriage-for-all bill at all. _(read by the free session judge)_
- `nr-23561` 2019-12-12 Vote sur l'ensemble [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 19.023: CitizenGO's position on 'Ja zum Verhüllungsverbot. Volksinitiative und indirekter Gegenvorschlag' needs a human reading. Add a `
  - Meaning: **Ja** = voting Yes adopted the face-covering ban bill, which answers the people's initiative with an indirect counter-proposal; **Nein** = voting No rejected the face-covering ban bill, which answers the people's initiative with an indirect counter-proposal. _(read by the free session judge)_
- `nr-23560` 2019-12-12 Art. 3a. 3. Loi fédérale sur la coopération au développement et l'aide humanitaire internationales: art. 5, al [amendment]: An amendment, an article or one point ('Art. 3a. 3. Loi fédérale sur la coopération au développement et l'aide humanitaire internationales: art. 5, al. 2, let. '): which side is ours depends on its text, which the store 
  - Meaning: **Ja** = voting Yes kept the committee majority's wording of a provision in the development cooperation law, within the face-covering ban package; **Nein** = voting No backed Jauslin's minority proposal to delete that provision of the development cooperation law from the package. _(read by the free session judge)_
- `nr-23559` 2019-12-12 Art. 3a. 2. Loi sur l'égalité: art. 14, al. 2, let. e [amendment]: An amendment, an article or one point ('Art. 3a. 2. Loi sur l'égalité: art. 14, al. 2, let. e'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Ja** = voting Yes kept the committee majority's wording of a provision in the Gender Equality Act, within the face-covering ban package; **Nein** = voting No backed Glarner's minority proposal to delete that provision of the Gender Equality Act from the package. _(read by the free session judge)_
- `nr-23558` 2019-12-12 Art. 3a. 1. Loi fédérale sur les étrangers et l'intégration: art. 58, al. 3 [amendment]: An amendment, an article or one point ('Art. 3a. 1. Loi fédérale sur les étrangers et l'intégration: art. 58, al. 3'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Ja** = voting Yes kept the committee majority's wording of a provision in the Foreigners and Integration Act, within the face-covering ban package; **Nein** = voting No backed Glarner's minority proposal to delete that provision of the Foreigners and Integration Act from the package. _(read by the free session judge)_
- `nr-23557` 2019-12-12 Entrer en matière [other]: The kind of vote could not be read from its wording ('Entrer en matière'): read the question put, then write yea/nay.
  - Meaning: **Ja** = voting Yes backed the committee majority's proposal not to enter into debate on the face-covering ban initiative and its counter-proposal; **Nein** = voting No backed the committee minority's proposal to enter into debate on the face-covering ban initiative and its counter-proposal. _(read by the free session judge)_
- `sr-3173` 2019-09-26 Vote sur l'ensemble [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 19.023: CitizenGO's position on 'Ja zum Verhüllungsverbot. Volksinitiative und indirekter Gegenvorschlag' needs a human reading. Add a `
  - Meaning: **Ja** = voting Ja meant adopting the federal decree on a ban on face coverings, which covers the popular initiative and its indirect counter-proposal; **Nein** = voting Nein meant rejecting the federal decree on a ban on face coverings, with the popular initiative and its counter-proposal, as a whole. _(read by the free session judge)_
- `nr-21367` 2018-09-25 Art. 261bis (le vote vaut également pour l'art. 171c Code pénal militaire) [amendment]: An amendment, an article or one point ('Art. 261bis (le vote vaut également pour l'art. 171c Code pénal militaire)'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Ja** = voting yes backed the committee majority's proposal for Article 261bis in the bill against discrimination on grounds of sexual orientation; **Nein** = voting no backed the minority proposal by Bauer for Article 261bis, instead of the committee majority's version. _(read by the free session judge)_
- `sr-916` 2015-06-19 Vote final [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 13.085: CitizenGO's position on 'Für Ehe und Familie - gegen die Heiratsstrafe. Volksinitiative' needs a human reading. Add a `bill_dire
  - Meaning: **Ja** = a Yes voted to adopt the federal decree on the "For marriage and family" popular initiative; **Nein** = a No voted to reject the federal decree on the "For marriage and family" popular initiative. _(read by the free session judge)_
- `nr-15942` 2015-06-19 Vote final [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 13.085: CitizenGO's position on 'Für Ehe und Familie - gegen die Heiratsstrafe. Volksinitiative' needs a human reading. Add a `bill_dire
  - Meaning: **Ja** = a Yes voted to adopt the federal decree recommending rejection of the "For marriage and family" popular initiative; **Nein** = a No voted to reject the federal decree recommending rejection of that initiative, so the decree is not adopted. _(read by the free session judge)_
- `nr-15791` 2015-06-11 Proposition de la Conférence de conciliation [other]: The kind of vote could not be read from its wording ('Proposition de la Conférence de conciliation'): read the question put, then write yea/nay.
  - Meaning: **Ja** = a Yes voted to adopt the conciliation conference's proposal, which recommends rejecting the "For marriage and family" initiative; **Nein** = a No voted to reject the conciliation proposal, which would shelve the federal decree with no voting recommendation. _(read by the free session judge)_
- `sr-723` 2015-03-18 Vote final [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 13.085: CitizenGO's position on 'Für Ehe und Familie - gegen die Heiratsstrafe. Volksinitiative' needs a human reading. Add a `bill_dire
  - Meaning: **Ja** = a Yes vote adopted the draft federal decree on the popular initiative against the marriage penalty, in the Council of States' final vote; **Nein** = a No vote rejected the draft federal decree on the popular initiative against the marriage penalty, in the Council of States' final vote. _(read by the free session judge)_
- `sr-721` 2015-03-18 Vote final [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 13.085: CitizenGO's position on 'Für Ehe und Familie - gegen die Heiratsstrafe. Volksinitiative' needs a human reading. Add a `bill_dire
  - Meaning: **Ja** = a Yes vote adopted the draft federal decree on the popular initiative against the marriage penalty, in the Council of States' final vote; **Nein** = a No vote rejected the draft federal decree on the popular initiative against the marriage penalty, in the Council of States' final vote. _(read by the free session judge)_
- `nr-15383` 2015-03-18 Vote final [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 13.085: CitizenGO's position on 'Für Ehe und Familie - gegen die Heiratsstrafe. Volksinitiative' needs a human reading. Add a `bill_dire
  - Meaning: **Ja** = a Yes vote adopted the draft federal decree on the popular initiative against the marriage penalty, in the National Council's final vote; **Nein** = a No vote rejected the draft federal decree on the popular initiative against the marriage penalty, in the National Council's final vote. _(read by the free session judge)_
- `sr-645` 2015-03-04 Vote sur l'ensemble [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 13.085: CitizenGO's position on 'Für Ehe und Familie - gegen die Heiratsstrafe. Volksinitiative' needs a human reading. Add a `bill_dire
  - Meaning: **Ja** = for “Adopter l'arrêté fédérale” on the text “Für Ehe und Familie - gegen die Heiratsstrafe. Volksinitiative” (the Council's own words); **Nein** = for “Rejet”. _(by rule, from the vote's wording and the bill)_
- `sr-618` 2014-12-12 Vote final [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 13.051: CitizenGO's position on 'Präimplantationsdiagnostik. Änderung der Bundesverfassung und des Fortpflanzungsmedizingesetzes' needs 
  - Meaning: **Ja** = a Yes vote adopted the federal act amending the Reproductive Medicine Act to allow preimplantation genetic diagnosis; **Nein** = a No vote rejected that federal act. _(read by the free session judge)_
- `sr-617` 2014-12-12 Vote final [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 13.051: CitizenGO's position on 'Präimplantationsdiagnostik. Änderung der Bundesverfassung und des Fortpflanzungsmedizingesetzes' needs 
  - Meaning: **Ja** = a Yes vote adopted the federal decree amending the constitution to allow preimplantation genetic diagnosis; **Nein** = a No vote rejected that federal decree. _(read by the free session judge)_
- `nr-15051` 2014-12-12 Vote final [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 13.051: CitizenGO's position on 'Präimplantationsdiagnostik. Änderung der Bundesverfassung und des Fortpflanzungsmedizingesetzes' needs 
  - Meaning: **Ja** = a Yes vote adopted the bill amending the constitution and the Reproductive Medicine Act to allow preimplantation genetic diagnosis; **Nein** = a No vote rejected the bill amending the constitution and the Reproductive Medicine Act on preimplantation genetic diagnosis. _(read by the free session judge)_
- `nr-15050` 2014-12-12 Vote final [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 13.051: CitizenGO's position on 'Präimplantationsdiagnostik. Änderung der Bundesverfassung und des Fortpflanzungsmedizingesetzes' needs 
  - Meaning: **Ja** = a Yes vote adopted the bill amending the constitution and the Reproductive Medicine Act to allow preimplantation genetic diagnosis; **Nein** = a No vote rejected the bill amending the constitution and the Reproductive Medicine Act on preimplantation genetic diagnosis. _(read by the free session judge)_
- `nr-14056` 2014-06-03 Gesamtabstimmung [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 13.051: CitizenGO's position on 'Präimplantationsdiagnostik. Änderung der Bundesverfassung und des Fortpflanzungsmedizingesetzes' needs 
  - Meaning: **Ja** = yes approved the bill as a whole, a federal law on preimplantation genetic diagnosis; **Nein** = no rejected the bill as a whole, a federal law on preimplantation genetic diagnosis. _(read by the free session judge)_
- `nr-14055` 2014-06-03 Art. 17 Abs. 1 [amendment]: An amendment, an article or one point ('Art. 17 Abs. 1'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Ja** = yes backed the committee majority's proposal on article 17(1) of the preimplantation diagnosis bill; **Nein** = no backed the committee minority's proposal on article 17(1), put forward by Graf Maya. _(read by the free session judge)_
- `nr-14054` 2014-06-03 Art. 17 Abs. 1 Bst. b [amendment]: An amendment, an article or one point ('Art. 17 Abs. 1 Bst. b'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Ja** = yes backed the first majority proposal, put forward by Graf Maya, on article 17(1)(b) of the bill; **Nein** = no backed the second majority proposal, also put forward by Graf Maya, on article 17(1)(b) of the bill. _(read by the free session judge)_
- `nr-14053` 2014-06-03 Art. 5a Abs. 1 und 3 (sowie für die in Klammern aufgeführten Bestimmungen) [amendment]: An amendment, an article or one point ('Art. 5a Abs. 1 und 3 (sowie für die in Klammern aufgeführten Bestimmungen)'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Ja** = yes backed the committee majority's proposal on article 5a(1) and (3) of the preimplantation diagnosis bill; **Nein** = no backed the committee minority's proposal on those paragraphs, put forward by Graf Maya. _(read by the free session judge)_
- `nr-14052` 2014-06-03 Art. 5a Abs. 3 (sowie für die in Klammern aufgeführten Bestimmungen) [amendment]: An amendment, an article or one point ('Art. 5a Abs. 3 (sowie für die in Klammern aufgeführten Bestimmungen)'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Ja** = yes backed the committee majority's proposal on article 5a(3) and the provisions it cross-refers to in the preimplantation diagnosis bill; **Nein** = no backed Mahrer's individual proposal on that same article instead. _(read by the free session judge)_
- `nr-14051` 2014-06-03 Art. 3 Abs. 4 und Art. 37 Bst. b [amendment]: An amendment, an article or one point ('Art. 3 Abs. 4 und Art. 37 Bst. b'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Ja** = yes backed the committee's proposal on articles 3(4) and 37(b) of the preimplantation diagnosis bill; **Nein** = no backed Munz's individual proposal on those same articles instead. _(read by the free session judge)_
- `nr-14050` 2014-06-03 Gesamtabstimmung [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 13.051: CitizenGO's position on 'Präimplantationsdiagnostik. Änderung der Bundesverfassung und des Fortpflanzungsmedizingesetzes' needs 
  - Meaning: **Ja** = yes approved the federal decree as a whole, which changes the constitution to allow preimplantation genetic diagnosis; **Nein** = no rejected the federal decree as a whole, which changes the constitution on preimplantation genetic diagnosis. _(read by the free session judge)_
- `nr-14049` 2014-06-03 Art. 119 Abs. 2 Bst. c (gilt auch für Art. 5 Bst. c, Art. 5a bis, Art. 14a Abs. 2 Bst. a und Art. 33 des Fortp [amendment]: An amendment, an article or one point ('Art. 119 Abs. 2 Bst. c (gilt auch für Art. 5 Bst. c, Art. 5a bis, Art. 14a Abs. 2 Bst. a und Art. 33 des Fortpflanzungsm'): which side is ours depends on its text, which the store 
  - Meaning: **Ja** = yes backed the committee majority's proposal on a constitutional article in the bill changing rules on preimplantation genetic diagnosis; **Nein** = no backed the committee minority's alternative wording for that constitutional article, proposed by Lohr. _(read by the free session judge)_
- `sr-75` 2014-03-11 Gesamtabstimmung [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 13.051: CitizenGO's position on 'Präimplantationsdiagnostik. Änderung der Bundesverfassung und des Fortpflanzungsmedizingesetzes' needs 
  - Meaning: **Ja** = a Yes vote adopted the federal act amending the Reproductive Medicine Act on preimplantation genetic diagnosis; **Nein** = a No vote rejected the whole federal act amending the Reproductive Medicine Act on preimplantation genetic diagnosis. _(read by the free session judge)_
- `sr-70` 2014-03-11 Gesamtabstimmung [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 13.051: CitizenGO's position on 'Präimplantationsdiagnostik. Änderung der Bundesverfassung und des Fortpflanzungsmedizingesetzes' needs 
  - Meaning: **Ja** = a Yes vote adopted the federal decree amending the constitution and the Reproductive Medicine Act on preimplantation genetic diagnosis; **Nein** = a No vote rejected the whole federal decree amending the constitution and the Reproductive Medicine Act on preimplantation genetic diagnosis. _(read by the free session judge)_
- `nr-13322` 2013-09-27 Schlussabstimmung [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 12.052: CitizenGO's position on 'Abtreibungsfinanzierung ist Privatsache - Entlastung der Krankenversicherung durch Streichung der Koste
  - Meaning: **Ja** = ja voted to accept the proposal, which recommends rejecting the initiative to take abortion costs out of compulsory basic health insurance; **Nein** = nein voted to reject the proposal, which recommends rejecting the initiative to take abortion costs out of compulsory basic health insurance. _(read by the free session judge)_
- `nr-12594` 2013-04-17 Art. 2 [amendment]: An amendment, an article or one point ('Art. 2'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Ja** = a Yes vote backed the committee majority, recommending rejection of the popular initiative to remove abortion costs from compulsory basic health insurance; **Nein** = a No vote backed the minority proposal by Bortoluzzi, recommending acceptance of that initiative to remove abortion costs from basic health insurance. _(read by the free session judge)_
- `nr-11425` 2012-06-15 Schlussabstimmung [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 11.018: CitizenGO's position on 'Massnahmen gegen Zwangsheiraten. Bundesgesetz' needs a human reading. Add a `bill_directions` line or w
  - Meaning: **Ja** = yes approved, in the final vote, the federal act on measures against forced marriage; **Nein** = no rejected, in the final vote, the federal act on measures against forced marriage. _(read by the free session judge)_
- `nr-11418` 2012-06-15 Schlussabstimmung [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 07.419: CitizenGO's position on 'Verfassungsbasis für eine umfassende Familienpolitik' needs a human reading. Add a `bill_directions` li
  - Meaning: **Ja** = yes approved, in the final vote, the text creating a constitutional basis for comprehensive family policy; **Nein** = no rejected, in the final vote, the text creating a constitutional basis for comprehensive family policy. _(read by the free session judge)_
- `nr-10778` 2012-03-07 Gesamtabstimmung [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 07.419: CitizenGO's position on 'Verfassungsbasis für eine umfassende Familienpolitik' needs a human reading. Add a `bill_directions` li
  - Meaning: **Ja** = voting yes approved the bill creating a constitutional basis for comprehensive family policy as a whole; **Nein** = voting no rejected the bill creating a constitutional basis for comprehensive family policy as a whole. _(read by the free session judge)_
- `nr-10777` 2012-03-07 Art. 115a Abs. 4 [amendment]: An amendment, an article or one point ('Art. 115a Abs. 4'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Ja** = voting yes backed the committee majority's wording for this paragraph of the constitutional basis for comprehensive family policy; **Nein** = voting no backed the minority wording by Fehr Jacqueline for this paragraph of the constitutional family policy basis. _(read by the free session judge)_
- `nr-10776` 2012-03-07 Art. 115a Abs. 2bis [amendment]: An amendment, an article or one point ('Art. 115a Abs. 2bis'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Ja** = voting yes backed adopting Bortoluzzi's proposal for this paragraph of the constitutional basis for comprehensive family policy; **Nein** = voting no backed rejecting Bortoluzzi's proposal for this paragraph of the constitutional family policy basis. _(read by the free session judge)_
- `nr-10775` 2012-03-07 Eintreten [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 07.419: CitizenGO's position on 'Verfassungsbasis für eine umfassende Familienpolitik' needs a human reading. Add a `bill_directions` li
  - Meaning: **Ja** = voting yes backed the committee majority's proposal to take up the bill creating a constitutional basis for comprehensive family policy; **Nein** = voting no backed the minority's proposal not to take up that bill, so it would not be debated. _(read by the free session judge)_
- `nr-10632` 2012-02-28 Zivilgesetzbuch Art. 105 [amendment]: An amendment, an article or one point ('Zivilgesetzbuch Art. 105'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Ja** = voting yes backed the committee majority's wording of Article 105 of the Civil Code in the forced-marriage bill; **Nein** = voting no backed the minority wording by Geissbühler for Article 105 of the Civil Code in the forced-marriage bill. _(read by the free session judge)_
- `nr-10624` 2012-02-28 Gesamtabstimmung [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 11.018: CitizenGO's position on 'Massnahmen gegen Zwangsheiraten. Bundesgesetz' needs a human reading. Add a `bill_directions` line or w
  - Meaning: **Ja** = voting yes approved the bill on measures against forced marriage as a whole; **Nein** = voting no rejected the bill on measures against forced marriage as a whole. _(read by the free session judge)_
- `nr-10623` 2012-02-28 Strafgesetzbuch Art. 181a [amendment]: An amendment, an article or one point ('Strafgesetzbuch Art. 181a'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Ja** = voting yes backed the committee majority's wording of Article 181a of the Criminal Code in the forced-marriage bill; **Nein** = voting no backed the minority wording by Lustenberger for Article 181a of the Criminal Code in the forced-marriage bill. _(read by the free session judge)_
- `nr-10622` 2012-02-28 Bundesgesetz über das internationale Privatrecht Art. 45a Abs. 5 [amendment]: An amendment, an article or one point ('Bundesgesetz über das internationale Privatrecht Art. 45a Abs. 5'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Ja** = voting yes backed the committee majority's wording of paragraph 5 of Article 45a of the Federal Act on Private International Law in the forced-marriage bill; **Nein** = voting no backed the minority wording by Geissbühler for paragraph 5 of Article 45a of the Federal Act on Private International Law in the forced-marriage bill. _(read by the free session judge)_
- `nr-10619` 2012-02-28 Ausländergesetz Art. 61 Abs. 3 [amendment]: An amendment, an article or one point ('Ausländergesetz Art. 61 Abs. 3'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Ja** = voting yes backed the committee majority's wording of paragraph 3 of Article 61 of the Aliens Act in the forced-marriage bill; **Nein** = voting no backed the minority wording by Tschümperlin for paragraph 3 of Article 61 of the Aliens Act in the forced-marriage bill. _(read by the free session judge)_
- `nr-10618` 2012-02-28 Ausländergesetz Art. 45a (gilt auch für Art. 50 abs. 2 und 85 abs. 8 Ausländergesetz, sowie Art. 51 Abs. 1bis  [amendment]: An amendment, an article or one point ('Ausländergesetz Art. 45a (gilt auch für Art. 50 abs. 2 und 85 abs. 8 Ausländergesetz, sowie Art. 51 Abs. 1bis und Art. 7'): which side is ours depends on its text, which the store 
  - Meaning: **Ja** = voting yes backed the committee majority's wording of Article 45a of the Aliens Act and its linked provisions in the forced-marriage bill; **Nein** = voting no backed the minority wording by Streiff for Article 45a of the Aliens Act and its linked provisions in the forced-marriage bill. _(read by the free session judge)_
- `nr-10617` 2012-02-28 Ausländergesetz Art. 45 [amendment]: An amendment, an article or one point ('Ausländergesetz Art. 45'): which side is ours depends on its text, which the store does not hold. Read it, then write yea/nay.
  - Meaning: **Ja** = voting yes backed the committee majority's wording of Article 45 of the Aliens Act in the forced-marriage bill; **Nein** = voting no backed the minority wording by Geissbühler for Article 45 of the Aliens Act in the forced-marriage bill. _(read by the free session judge)_
- `nr-10551` 2011-12-23 Schlussabstimmung [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 10.097: CitizenGO's position on 'Übereinkommen über die Bekämpfung des Menschenhandels und Bundesgesetz über den ausserprozessualen Zeug
  - Meaning: **Ja** = yes voted to approve, in the final vote, the international agreement against human trafficking and the federal law on out-of-court witness protection; **Nein** = a No vote meant rejecting the final text of the trafficking agreement and the out-of-court witness protection law. _(read by the free session judge)_
- `nr-10413` 2011-12-15 Eintreten [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 10.097: CitizenGO's position on 'Übereinkommen über die Bekämpfung des Menschenhandels und Bundesgesetz über den ausserprozessualen Zeug
  - Meaning: **Ja** = yes voted for the committee majority's proposal to take up the trafficking agreement and witness protection bill for detailed debate; **Nein** = a No vote backed the minority's proposal to refuse consideration of the bill, so it would go no further. _(read by the free session judge)_
- `nr-10412` 2011-12-15 Gesamtabstimmung [final]: A vote on the whole text or the motion itself, but no bill direction is on file for 10.097: CitizenGO's position on 'Übereinkommen über die Bekämpfung des Menschenhandels und Bundesgesetz über den ausserprozessualen Zeug
  - Meaning: **Ja** = yes voted to approve the bill as a whole, covering the trafficking agreement and the out-of-court witness protection law; **Nein** = a No vote meant rejecting the bill as a whole. _(read by the free session judge)_
- `nr-4216` 2008-03-20 (no wording stored) [other]: The kind of vote could not be read from its wording (''): read the question put, then write yea/nay.

## Confirmed

### [x] `nr-36076` Adopter le postulat

- Ja +2 / Nein -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Ja** = for adopting 25.4892 (Po. 25.4892 binding age verification against online pornography for minors); **Nein** = for rejecting it. _(by rule, from the vote's wording and the bill)_

### [x] `sr-8204` Schlussabstimmung

- out of play: No CitizenGO stake (Chris, 12 Oct 2026): marriage-law tweak with no clear CitizenGO stake; confirmed by Christopher Joyce on 2026-10-12
- Meaning: **Ja** = passing the final law that lets married people combine both surnames into a double-barrelled name; **Nein** = rejecting the final law that lets married people use a double-barrelled surname. _(read by the free session judge)_

### [x] `nr-35942` Vote final

- out of play: No CitizenGO stake (Chris, 12 Oct 2026): marriage-law tweak with no clear CitizenGO stake; confirmed by Christopher Joyce on 2026-10-12
- Meaning: **Ja** = passes the bill allowing couples to use double-barrelled surnames when they marry, in the final vote; **Nein** = rejects the bill allowing couples to use double-barrelled surnames when they marry, in the final vote. _(read by the free session judge)_

### [x] `sr-8156` Abstimmung über alle noch offenen Bestimmungen

- out of play: Not scored (amendment reading, 2026-10-12): Procedural or detail vote on the double-surname law for spouses and children; naming rules have no CitizenGO stake.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Ja** = backing the committee majority's wording, matching the National Council, for the remaining provisions of the double-surname marriage law; **Nein** = backing the alternative wording proposed by the Sommaruga minority for the remaining provisions of the double-surname marriage law. _(read by the free session judge)_

### [x] `nr-35734` Art. 30a, Art. 119, Art. 160 Titre, al. 2, 2bis et 3, Art. 160 Titre, al. 2, 2bis et 3, Art. 160b, Art. 270, al. 1-3, Art. 270a, al. 1 à 5, Tit. fin. art. 8a, T

- out of play: Not scored (amendment reading, 2026-10-12): Procedural or detail vote on the double-surname law for spouses and children; naming rules have no CitizenGO stake.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Ja** = backing the committee's proposed wording for the articles of the law allowing double surnames at marriage; **Nein** = backing the Swiss People's Party group's alternative wording for the articles of the law allowing double surnames at marriage. _(read by the free session judge)_

### [x] `sr-8082` Art. 30a

- out of play: Not scored (amendment reading, 2026-10-12): Procedural or detail vote on the double-surname law for spouses and children; naming rules have no CitizenGO stake.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Ja** = backing the committee majority's wording of article 30a of the double-surname marriage law; **Nein** = backing the alternative wording of article 30a put forward by the second committee minority, led by Michel. _(read by the free session judge)_

### [x] `sr-8081` Art. 30a

- out of play: Not scored (amendment reading, 2026-10-12): Procedural or detail vote on the double-surname law for spouses and children; naming rules have no CitizenGO stake.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Ja** = backing the committee majority's wording of article 30a of the double-surname marriage law; **Nein** = backing the alternative wording of article 30a put forward by the first committee minority. _(read by the free session judge)_

### [x] `nr-35377` Proposition de la commission (maintenir)

- out of play: Not scored (amendment reading, 2026-10-12): Procedural or detail vote on the double-surname law for spouses and children; naming rules have no CitizenGO stake.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Ja** = to keep the committee's version of the bill allowing double surnames at marriage, as the National Council had decided earlier; **Nein** = to take the SVP/UDC proposal instead, which matches the Council of States' version of the double-surnames bill. _(read by the free session judge)_

### [x] `sr-7917` Abstimmung über die Motion

- out of play: No CitizenGO stake (Chris, 12 Oct 2026): migration: out of 5CA scope; confirmed by Christopher Joyce on 2026-10-12
- Meaning: **Ja** = to accept a motion asking that family reunification be refused where the marriage was a proxy marriage, as its author proposed; **Nein** = to reject that motion, as the Federal Council recommended. _(read by the free session judge)_

### [x] `nr-35087` Antrag der Mehrheit und des Bundesrates (Ablehnung der Motion)

- Ja -2 / Nein +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Ja** = for the committee majority's and the Federal Council's proposal (to reject) on 25.3945 (Mo. 25.3945 monitoring of assisted suicide; same two misses as 25.3944); **Nein** = for the committee minority's proposal (to accept). _(by rule, from the vote's wording and the bill)_

### [x] `sr-7709` Gesamtabstimmung

- out of play: No CitizenGO stake (Chris, 12 Oct 2026): marriage-law tweak with no clear CitizenGO stake; confirmed by Christopher Joyce on 2026-10-12
- Meaning: **Ja** = to adopt, in the overall vote, the federal law allowing double surnames at marriage; **Nein** = to reject that federal law in the overall vote. _(read by the free session judge)_

### [x] `sr-7708` Art. 160 (gilt auch für die Bestimmungen in der Klammer)

- out of play: Not scored (amendment reading, 2026-10-12): Procedural or detail vote on the double-surname law for spouses and children; naming rules have no CitizenGO stake.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Ja** = for the wording of article 160 proposed by committee minority I (Rieder) in the double-surnames marriage bill; **Nein** = for the alternative wording of article 160 proposed by committee minority III (Schwander). _(read by the free session judge)_

### [x] `sr-7707` Art. 160 (gilt auch für die Bestimmungen in der Klammer)

- out of play: Not scored (amendment reading, 2026-10-12): Procedural or detail vote on the double-surname law for spouses and children; naming rules have no CitizenGO stake.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Ja** = for the wording of article 160 proposed by committee minority I (Rieder) in the double-surnames marriage bill; **Nein** = for the alternative wording of article 160 put forward by Michel as an individual proposal. _(read by the free session judge)_

### [x] `sr-7706` Art. 160 (gilt auch für die Bestimmungen in der Klammer)

- out of play: Not scored (amendment reading, 2026-10-12): Procedural or detail vote on the double-surname law for spouses and children; naming rules have no CitizenGO stake.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Ja** = for the committee majority's wording of article 160 in the double-surnames marriage bill; **Nein** = for the alternative wording of article 160 proposed by committee minority I (Rieder). _(read by the free session judge)_

### [x] `sr-7705` Abstimmung über das Eintreten

- out of play: No CitizenGO stake (Chris, 12 Oct 2026): marriage-law tweak with no clear CitizenGO stake; confirmed by Christopher Joyce on 2026-10-12
- Meaning: **Ja** = to go ahead and debate the bill allowing double surnames at marriage, as the committee majority proposed; **Nein** = not to take up the double-surnames bill for debate, as the committee minority led by Schwander proposed. _(read by the free session judge)_

### [x] `sr-7646` Abstimmung über die Motion

- Ja +2 / Nein -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Ja** = for the committee's proposal (to accept) on 25.3945 (Mo. 25.3945 monitoring of assisted suicide; same two misses as 25.3944); **Nein** = for a member's proposal (to reject). _(by rule, from the vote's wording and the bill)_

### [x] `sr-7645` Abstimmung über die Motion

- Ja +2 / Nein -2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Ja** = for the committee's proposal (to accept) on 25.3944 (Mo. 25.3944 Rahmenregulierung im Bereich des assistierten Suizids); **Nein** = for a member's proposal (to reject). _(by rule, from the vote's wording and the bill)_

### [x] `sr-7555` Schlussabstimmung

- Ja -2 / Nein +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Ja** = for adopting 24.026 (BRG 24.026, the federal message on the popular initiative for marital-status-independent individual taxation…); **Nein** = for rejecting it. _(by rule, from the vote's wording and the bill)_

### [x] `sr-7554` Schlussabstimmung

- Ja -2 / Nein +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Ja** = for adopting 24.026 (BRG 24.026, the federal message on the popular initiative for marital-status-independent individual taxation…); **Nein** = for rejecting it. _(by rule, from the vote's wording and the bill)_

### [x] `nr-34677` Schlussabstimmung

- Ja -2 / Nein +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Ja** = for adopting 24.026 (BRG 24.026, the federal message on the popular initiative for marital-status-independent individual taxation…); **Nein** = for rejecting it. _(by rule, from the vote's wording and the bill)_

### [x] `nr-34676` Schlussabstimmung

- Ja -2 / Nein +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Ja** = for adopting it (to accept) on 24.026 (BRG 24.026, the federal message on the popular initiative for marital-status-independent individual taxation…); **Nein** = for rejecting it. _(by rule, from the vote's wording and the bill)_

### [x] `sr-7406` Art. 2

- Ja -2 / Nein +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Ja** = for the committee majority's proposal (as the National Council decided) on 24.026 (BRG 24.026, the federal message on the popular initiative for marital-status-independent individual taxation…); **Nein** = for the committee minority's proposal (gem. BR). _(by rule, from the vote's wording and the bill)_

### [x] `sr-7405` Art. 110 Abs. 2 und 3 DGB (gilt auch für Art. 114 Abs. 1, 132a, 140a, 147 Abs. 1 Einleitungssatz, Bst. d, Abs. 2 zweiter Satz, 151 Abs. 3 DBG sowie Art. 39 Abs.

- Ja +2 / Nein -2; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Ja** = for the committee's proposal (to hold to it) on 24.026 (BRG 24.026, the federal message on the popular initiative for marital-status-independent individual taxation…); **Nein** = for a member's proposal (as the National Council decided). _(by rule, from the vote's wording and the bill)_

### [x] `sr-7404` Art. 36 Abs. 1 DBG (ebenso Art. 205g Abs. 3)

- Ja -2 / Nein +2; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Ja** = for the committee majority's proposal on 24.026 (BRG 24.026, the federal message on the popular initiative for marital-status-independent individual taxation…); **Nein** = for the committee minority's proposal (gem. BR). _(by rule, from the vote's wording and the bill)_

### [x] `sr-7403` Art. 33b DBG (ebenso Art. 35 Abs. 1 Bst. a und b, Abs. 4, Art. 36 Abs. 2bis DBG sowie Art. 9a StHG)

- Ja +2 / Nein -2; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Ja** = for the committee majority's proposal (to hold to it) on 24.026 (BRG 24.026, the federal message on the popular initiative for marital-status-independent individual taxation…); **Nein** = for the committee minority's proposal (as the National Council decided). _(by rule, from the vote's wording and the bill)_

### [x] `nr-34363` Art. 2

- Ja -2 / Nein +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Ja** = for the committee majority's proposal (to accept) on 24.026 (BRG 24.026, the federal message on the popular initiative for marital-status-independent individual taxation…); **Nein** = for the committee minority's proposal (to reject). _(by rule, from the vote's wording and the bill)_

### [x] `nr-34361` Art. 36 Abs. 1 (gilt auch für Art. 205g Abs. 3)

- Ja -2 / Nein +2; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Ja** = for the committee majority's proposal (streichen) on 24.026 (BRG 24.026, the federal message on the popular initiative for marital-status-independent individual taxation…); **Nein** = for the committee minority's proposal (to hold to it). _(by rule, from the vote's wording and the bill)_

### [x] `nr-34360` Art. 110 Abs. 2 und 3 (gilt auch für Art. 114 Abs. 1, Art. 132a, Art. 140a, Art. 147 Abs 1 Einleitungssatz, Bst. d, Abs. 2 und Art. 151 Abs. 3 DBG sowie Art. 39

- out of play: Not placeable: the vote cut across the bill's camps (156 of 184 members voted here as they did on the bill as a whole), so neither side is the bill's.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Ja** = for the committee majority's proposal (to hold to it) on 24.026 (BRG 24.026, the federal message on the popular initiative for marital-status-independent individual taxation…); **Nein** = for the committee minority's proposal (II Pamini). _(by rule, from the vote's wording and the bill)_

### [x] `nr-34359` Art. 33b (gilt auch für 35 Abs. 1 Bst. a und b, Art. 36 Abs. 2bis DBG sowie Art. 9a StHG

- out of play: Not placeable: the vote cut across the bill's camps (156 of 184 members voted here as they did on the bill as a whole), so neither side is the bill's.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Ja** = for the committee majority's proposal on 24.026 (BRG 24.026, the federal message on the popular initiative for marital-status-independent individual taxation…); **Nein** = for the committee minority's proposal (I Pamini). _(by rule, from the vote's wording and the bill)_

### [x] `sr-7374` Schlussabstimmung

- out of play: No CitizenGO stake (Chris, 12 Oct 2026): taxonomy misfile: area 1 tagged on a disability-insurance bill; confirmed by Christopher Joyce on 2026-10-12
- Meaning: **Ja** = for adopting the text “Bundesgesetz über die Invalidenversicherung IVG (Intensive Frühintervention bei…”; **Nein** = for rejecting it. _(by rule, from the vote's wording and the bill)_

### [x] `nr-34216` Schlussabstimmung

- out of play: No CitizenGO stake (Chris, 12 Oct 2026): taxonomy misfile: area 1 tagged on a disability-insurance bill; confirmed by Christopher Joyce on 2026-10-12
- Meaning: **Ja** = for adopting the text “Bundesgesetz über die Invalidenversicherung IVG (Intensive Frühintervention bei…”; **Nein** = for rejecting it. _(by rule, from the vote's wording and the bill)_

### [x] `sr-7302` Abstimmung über die Motion

- out of play: No CitizenGO stake (Chris, 12 Oct 2026): migration: out of 5CA scope; confirmed by Christopher Joyce on 2026-10-12
- Meaning: **Ja** = voted to accept the motion, as its author proposed, to align family reunification rules with Swiss interests, learning from Denmark and Sweden; **Nein** = voted with the Federal Council to reject the motion on aligning family reunification rules with Swiss interests. _(read by the free session judge)_

### [x] `sr-7283` Gesamtabstimmung

- Ja -2 / Nein +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Ja** = for adopting 24.026 (BRG 24.026, the federal message on the popular initiative for marital-status-independent individual taxation…); **Nein** = for rejecting it. _(by rule, from the vote's wording and the bill)_

### [x] `sr-7282` Art. 124 Abs. 1bis DBG

- out of play: Not placeable: the vote cut across the bill's camps (27 of 44 members voted here as they did on the bill as a whole), so neither side is the bill's.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Ja** = for the committee majority's proposal on 24.026 (BRG 24.026, the federal message on the popular initiative for marital-status-independent individual taxation…); **Nein** = for the committee minority's proposal (Herzog III). _(by rule, from the vote's wording and the bill)_

### [x] `sr-7281` Konzeptantrag Würth. DBG: Art. 110 Abs. 2, Art. 114 Abs. 1, Art. 132a (neu), Art. 140a (neu), Art. 147 Abs. 1 Bst. d (neu), Art. 151 Abs. 3 (neu). StHG: Art. 39

- out of play: Not placeable: the vote cut across the bill's camps (11 of 44 members voted here as they did on the bill as a whole), so neither side is the bill's.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Ja** = for agreeing to 24.026 (BRG 24.026, the federal message on the popular initiative for marital-status-independent individual taxation…); **Nein** = for rejecting it. _(by rule, from the vote's wording and the bill)_

### [x] `sr-7280` Art. 36 Abs. 1 DBG

- out of play: Not placeable: the vote cut across the bill's camps (26 of 43 members voted here as they did on the bill as a whole), so neither side is the bill's.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Ja** = for a member's proposal on 24.026 (BRG 24.026, the federal message on the popular initiative for marital-status-independent individual taxation…); **Nein** = for the committee minority's proposal (Herzog II). _(by rule, from the vote's wording and the bill)_

### [x] `sr-7279` Art. 36 Abs. 1 DBG

- Ja +2 / Nein -2; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Ja** = for the committee majority's proposal (gemäss BR) on 24.026 (BRG 24.026, the federal message on the popular initiative for marital-status-independent individual taxation…); **Nein** = for a member's proposal. _(by rule, from the vote's wording and the bill)_

### [x] `sr-7255` Art. 33b Abs. 1 + 2 DBG

- out of play: Not placeable: the vote cut across the bill's camps (10 of 44 members voted here as they did on the bill as a whole), so neither side is the bill's.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Ja** = for the committee majority's proposal on 24.026 (BRG 24.026, the federal message on the popular initiative for marital-status-independent individual taxation…); **Nein** = for the committee minority's proposal (Herzog I). _(by rule, from the vote's wording and the bill)_

### [x] `sr-7254` Art. 33 Abs. 3bis DBG

- Ja -2 / Nein +2; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Ja** = for the committee majority's proposal on 24.026 (BRG 24.026, the federal message on the popular initiative for marital-status-independent individual taxation…); **Nein** = for the committee minority's proposal (Hegglin). _(by rule, from the vote's wording and the bill)_

### [x] `sr-7253` Abstimmung über das Eintreten

- Ja -2 / Nein +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Ja** = for the committee majority's proposal (Eintreten) on 24.026 (BRG 24.026, the federal message on the popular initiative for marital-status-independent individual taxation…); **Nein** = for the committee minority's proposal (Nichteintreten). _(by rule, from the vote's wording and the bill)_

### [x] `sr-7252` Gesamtabstimmung

- out of play: No CitizenGO stake (Chris, 12 Oct 2026): taxonomy misfile: area 1 tagged on a disability-insurance bill; confirmed by Christopher Joyce on 2026-10-12
- Meaning: **Ja** = for adopting the text “Bundesgesetz über die Invalidenversicherung IVG (Intensive Frühintervention bei…”; **Nein** = for rejecting it. _(by rule, from the vote's wording and the bill)_

### [x] `nr-33655` Gesamtabstimmung

- out of play: No CitizenGO stake (Chris, 12 Oct 2026): taxonomy misfile: area 1 tagged on a disability-insurance bill; confirmed by Christopher Joyce on 2026-10-12
- Meaning: **Ja** = for adopting the text “Bundesgesetz über die Invalidenversicherung IVG (Intensive Frühintervention bei…”; **Nein** = for rejecting it. _(by rule, from the vote's wording and the bill)_

### [x] `nr-33654` Art. 13a Abs. 3

- out of play: Not scored (amendment reading, 2026-10-12): Early intervention for autism under the disability insurance law; unrelated to CitizenGO's areas (the abortion label looks mistaken).; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Ja** = for the committee majority's proposal on the text “Bundesgesetz über die Invalidenversicherung IVG (Intensive Frühintervention bei…”; **Nein** = for the committee minority's proposal (gemäss Bundesrat). _(by rule, from the vote's wording and the bill)_

### [x] `nr-33653` Art. 52e (gilt auch für Ziff. II 1. IVG Art. 14septies, Art. 4octies, Übergangsbestimmung Abs. 2-3 Ziff. III Abs. 5bis und 5ter und Entwurf 2)

- out of play: Not scored (amendment reading, 2026-10-12): Pharmaceutical price-model provisions in the health-insurance cost-containment package; the abortion tag looks spurious and there is no CitizenGO stake.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Ja** = for the committee majority's proposal on the text “KVG. Änderung (Massnahmen zur Kostendämpfung - Paket 2)”; **Nein** = for the committee minority's proposal (Aeschi Thomas). _(by rule, from the vote's wording and the bill)_

### [x] `nr-33652` Art. 52d Abs. 2bis (gilt auch für Ziff. II 1. IVG Art. 14ter Abs. 3 Bst. bbis, Art. 14sexies Abs. 2bis )

- out of play: Not scored (amendment reading, 2026-10-12): Pharmaceutical price-model provisions in the health-insurance cost-containment package; the abortion tag looks spurious and there is no CitizenGO stake.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Ja** = for the committee majority's proposal on the text “KVG. Änderung (Massnahmen zur Kostendämpfung - Paket 2)”; **Nein** = for the committee minority's proposal (streichen). _(by rule, from the vote's wording and the bill)_

### [x] `nr-33651` Art. 52d Abs. 1 (gilt auch für Ziffer II 1. IVG Art. 14sexies Abs. 1)

- out of play: Not scored (amendment reading, 2026-10-12): Pharmaceutical price-model provisions in the health-insurance cost-containment package; the abortion tag looks spurious and there is no CitizenGO stake.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Ja** = for the committee minority's proposal (I Silberschmidt) on the text “KVG. Änderung (Massnahmen zur Kostendämpfung - Paket 2)”; **Nein** = for the committee minority's proposal (II Amaudruz). _(by rule, from the vote's wording and the bill)_

### [x] `nr-33650` Art. 52d Abs. 1 (gilt auch für Ziffer II 1. IVG Art. 14sexies Abs. 1)

- out of play: Not scored (amendment reading, 2026-10-12): Pharmaceutical price-model provisions in the health-insurance cost-containment package; the abortion tag looks spurious and there is no CitizenGO stake.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Ja** = for the committee majority's proposal on the text “KVG. Änderung (Massnahmen zur Kostendämpfung - Paket 2)”; **Nein** = for the committee minority's proposal (I Silberschmidt). _(by rule, from the vote's wording and the bill)_

### [x] `nr-33649` Art. 52c (gilt auch für Ziff. II 1. IVG Art. 14quinquies Abs. 2-4, Übergangsbestimmung Abs. 1; Ziff. III Abs. 5)

- out of play: Not scored (amendment reading, 2026-10-12): Pharmaceutical price-model provisions in the health-insurance cost-containment package; the abortion tag looks spurious and there is no CitizenGO stake.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Ja** = for the committee majority's proposal on the text “KVG. Änderung (Massnahmen zur Kostendämpfung - Paket 2)”; **Nein** = for the committee minority's proposal (as the Council of States decided). _(by rule, from the vote's wording and the bill)_

### [x] `nr-33383` Gesamtabstimmung

- Ja -2 / Nein +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Ja** = for adopting 24.026 (BRG 24.026, the federal message on the popular initiative for marital-status-independent individual taxation…); **Nein** = for rejecting it. _(by rule, from the vote's wording and the bill)_

### [x] `nr-33382` Ziffer römisch II Abs. 1 bis 3

- out of play: Not scored (amendment reading, 2026-10-12): Concerns the entry-into-force and transitional paragraphs of the individual taxation bill; a drafting and timing matter with no direct CitizenGO stake.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Ja** = for the committee majority's proposal on 24.026 (BRG 24.026, the federal message on the popular initiative for marital-status-independent individual taxation…); **Nein** = for the committee minority's proposal (gemäss BR). _(by rule, from the vote's wording and the bill)_

### [x] `nr-33381` Art. 36 (gilt für alle auf der Fahne aufgeführten Artikel)

- Ja -2 / Nein +2; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Ja** = for the committee majority's proposal on 24.026 (BRG 24.026, the federal message on the popular initiative for marital-status-independent individual taxation…); **Nein** = for the committee minority's proposal (IV Pamini). _(by rule, from the vote's wording and the bill)_

### [x] `nr-33380` Art. 36 (gilt für alle auf der Fahne aufgeführten Artikel)

- out of play: Not placeable: the vote cut across the bill's camps (82 of 191 members voted here as they did on the bill as a whole), so neither side is the bill's.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Ja** = for the committee minority's proposal (IV Pamini) on 24.026 (BRG 24.026, the federal message on the popular initiative for marital-status-independent individual taxation…); **Nein** = for the committee minority's proposal (V Aeschi Thomas). _(by rule, from the vote's wording and the bill)_

### [x] `nr-33379` Art. 36 (gilt für alle auf der Fahne aufgeführten Artikel)

- out of play: Not placeable: the vote cut across the bill's camps (28 of 190 members voted here as they did on the bill as a whole), so neither side is the bill's.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Ja** = for the committee majority's proposal on 24.026 (BRG 24.026, the federal message on the popular initiative for marital-status-independent individual taxation…); **Nein** = for the committee minority's proposal (II Bertschy). _(by rule, from the vote's wording and the bill)_

### [x] `nr-33378` Art. 36 (gilt für alle auf der Fahne aufgeführten Artikel)

- out of play: Not placeable: the vote cut across the bill's camps (59 of 191 members voted here as they did on the bill as a whole), so neither side is the bill's.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Ja** = for the committee minority's proposal (II Bertschy) on 24.026 (BRG 24.026, the federal message on the popular initiative for marital-status-independent individual taxation…); **Nein** = for the committee minority's proposal (III Wermuth). _(by rule, from the vote's wording and the bill)_

### [x] `nr-33377` Art. 36 (gilt für alle auf der Fahne aufgeführten Artikel)

- out of play: Not placeable: the vote cut across the bill's camps (144 of 190 members voted here as they did on the bill as a whole), so neither side is the bill's.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Ja** = for the committee minority's proposal (I Ryser) on 24.026 (BRG 24.026, the federal message on the popular initiative for marital-status-independent individual taxation…); **Nein** = for the committee minority's proposal (II Bertschy). _(by rule, from the vote's wording and the bill)_

### [x] `nr-33375` Eintreten

- Ja -2 / Nein +2; confirmed by auto-check on delegation (Chris Joyce, 11 Oct 2026) on 2026-10-18 (auto-checks v1 (2026-10-11))
- Meaning: **Ja** = for the committee majority's proposal (Eintreten) on 24.026 (BRG 24.026, the federal message on the popular initiative for marital-status-independent individual taxation…); **Nein** = for the committee minority's proposal (Nichteintreten). _(by rule, from the vote's wording and the bill)_

### [x] `nr-32789` Gesamtabstimmung

- out of play: No CitizenGO stake (Chris, 12 Oct 2026): marriage-law tweak with no clear CitizenGO stake; confirmed by Christopher Joyce on 2026-10-12
- Meaning: **Ja** = to pass the bill allowing double surnames at marriage as a whole; **Nein** = to reject the bill allowing double surnames at marriage as a whole. _(read by the free session judge)_

### [x] `nr-32788` Art. 270a Abs. 5

- out of play: Not scored (amendment reading, 2026-10-12): Procedural or detail vote on the double-surname law for spouses and children; naming rules have no CitizenGO stake.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Ja** = to word Article 270a paragraph 5 of the double surnames bill as the committee majority proposed; **Nein** = to word Article 270a paragraph 5 of the double surnames bill as the Tuena committee minority proposed. _(read by the free session judge)_

### [x] `nr-32787` Art. 270 Abs. 2 (gilt auch für Art. 270a Abs. 2)

- out of play: Not scored (amendment reading, 2026-10-12): Procedural or detail vote on the double-surname law for spouses and children; naming rules have no CitizenGO stake.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Ja** = to keep Article 270 paragraph 2 of the double surnames bill as the committee majority worded it; **Nein** = to delete Article 270 paragraph 2 from the double surnames bill, as the Addor minority proposed. _(read by the free session judge)_

### [x] `nr-32786` Art. 160a (gilt auch für Art. 270, 270a, 271 Abs. 1 und 2 SchlT Art. 13d sowie Art. 13e und n37c PartG)

- out of play: Not scored (amendment reading, 2026-10-12): Procedural or detail vote on the double-surname law for spouses and children; naming rules have no CitizenGO stake.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Ja** = to word Article 160a of the double surnames bill as the committee majority proposed; **Nein** = to word Article 160a of the double surnames bill as the Brenzikofer committee minority proposed. _(read by the free session judge)_

### [x] `nr-32785` Art. 160 Abs. 4 (gilt auch für Art. 8abis Abs. 1 SchlT ZGB, Art. 37b Abs. 3 PartG und Art. 2 Abs. 4 AwG)

- out of play: Not scored (amendment reading, 2026-10-12): Keeps the committee text rather than deleting a double-surname provision in art. 160; marriage naming rules, no CitizenGO stake.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Ja** = to keep Article 160 paragraph 4 of the double surnames bill as the committee majority worded it; **Nein** = to delete Article 160 paragraph 4 from the double surnames bill, as the Tuena minority proposed. _(read by the free session judge)_

### [x] `nr-32784` Rückweisungsantrag

- out of play: Not scored (amendment reading, 2026-10-12): Vote on whether to send the double-surname bill back to committee; naming rules have no CitizenGO stake.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Ja** = not to send the bill allowing double surnames at marriage back to committee, so debate on it continues; **Nein** = to send the bill allowing double surnames at marriage back to committee for rework (Addor's proposal). _(read by the free session judge)_

### [x] `nr-32783` Rückweisungsantrag

- out of play: Not scored (amendment reading, 2026-10-12): Vote on whether to send the double-surname bill back to committee; naming rules have no CitizenGO stake.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Ja** = not to send the bill allowing double surnames at marriage back to committee, so debate on it continues; **Nein** = to send the bill allowing double surnames at marriage back to committee, to be reworked as a smaller solution (Addor's proposal). _(read by the free session judge)_

### [x] `nr-32243` Rückweisungsantrag

- out of play: Not scored (amendment reading, 2026-10-12): Motion to send the double-surname bill back to committee; naming rules for spouses have no CitizenGO stake.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Ja** = to agree to Thomas Aeschi's motion 3 to send the bill allowing double surnames at marriage back to committee; **Nein** = to reject Thomas Aeschi's motion 3, so the bill allowing double surnames at marriage is not sent back on that basis. _(read by the free session judge)_

### [x] `nr-32242` Rückweisungsantrag

- out of play: Not scored (amendment reading, 2026-10-12): Motion to send the double-surname bill back to committee; naming rules for spouses have no CitizenGO stake.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Ja** = to agree to Thomas Aeschi's motion 2 to send the bill allowing double surnames at marriage back to committee; **Nein** = to reject Thomas Aeschi's motion 2, so the bill allowing double surnames at marriage is not sent back on that basis. _(read by the free session judge)_

### [x] `nr-32241` Rückweisungsantrag

- out of play: Not scored (amendment reading, 2026-10-12): Motion to send the double-surname bill back to committee; naming rules for spouses have no CitizenGO stake.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Ja** = to send the bill allowing double surnames at marriage back to committee, as the Addor minority proposed; **Nein** = to reject the Addor motion, so the bill allowing double surnames at marriage is not sent back to committee. _(read by the free session judge)_

### [x] `nr-32240` Rückweisungsantrag

- out of play: Not scored (amendment reading, 2026-10-12): Motion to send the double-surname bill back to committee; naming rules for spouses have no CitizenGO stake.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Ja** = to back the Addor minority's motion to send the double surnames bill back to committee, in a choice against Thomas Aeschi's motion 4; **Nein** = to back Thomas Aeschi's motion 4 on referring the double surnames bill back, in a choice against the Addor minority's motion. _(read by the free session judge)_

### [x] `nr-32239` Rückweisungsantrag

- out of play: Not scored (amendment reading, 2026-10-12): Motion to send the double-surname bill back to committee; naming rules for spouses have no CitizenGO stake.; confirmed by Christopher Joyce on 2026-10-28
- Meaning: **Ja** = to back the Addor minority's motion to send the double surnames bill back to committee, in a choice against Thomas Aeschi's motion 1; **Nein** = to back Thomas Aeschi's motion 1 on referring the double surnames bill back, in a choice against the Addor minority's motion. _(read by the free session judge)_

### [x] `nr-32238` Eintreten

- out of play: No CitizenGO stake (Chris, 12 Oct 2026): marriage-law tweak with no clear CitizenGO stake; confirmed by Christopher Joyce on 2026-10-12
- Meaning: **Ja** = to take up the bill allowing double surnames at marriage and move on to debating its detail; **Nein** = to decline to take up the bill allowing double surnames at marriage, so it goes no further. _(read by the free session judge)_

## Collated only (an area excluded from the 5CA; places nobody, needs no one)

- `nr-38908` 2026-10-01 Point 6
- `nr-38907` 2026-10-01 Point 5
- `nr-38906` 2026-10-01 Point 4
- `nr-38905` 2026-10-01 Point 3
- `nr-38904` 2026-10-01 Point 2
- `nr-38901` 2026-10-01 Point 1
- `sr-8132` 2026-03-10 Abstimmung über die Motion
- `nr-35019` 2025-09-25 Antrag der Mehrheit (Annahme der Motion)
- `nr-35018` 2025-09-25 Antrag der Mehrheit (Annahme der Motion)
- `nr-35016` 2025-09-25 Antrag der Mehrheit (Annahme der Motion)
- `sr-7488` 2025-06-16 Abstimmung über die Motion
- `sr-7487` 2025-06-16 Abstimmung über die Motion
- `nr-34122` 2025-03-17 Eintreten
- `sr-7305` 2025-03-13 Abstimmung über die Motion
- `sr-7304` 2025-03-13 Abstimmung über die Motion
- `sr-7166` 2024-12-18 Abstimmung über die Motion
- `sr-7165` 2024-12-18 Abstimmung über die Motion
- `sr-6893` 2024-09-25 Abstimmung über die Motion
- `sr-6685` 2024-09-10 Abstimmung über das Eintreten
- `nr-32805` 2024-06-10 Gesamtabstimmung
- `nr-32804` 2024-06-10 Art. 42 Abs. 2 (gilt auch für Art. 58b Abs. 4)
- `nr-32803` 2024-06-10 Art. 42 Abs. 1
- `nr-32802` 2024-06-10 Art. 42 Abs. 1
- `nr-32801` 2024-06-10 Eintreten
- `nr-32537` 2024-05-27 Buchstabe c
- `nr-32536` 2024-05-27 Buchstabe a
- `sr-6131` 2023-09-29 Schlussabstimmung
- `nr-31413` 2023-09-29 Schlussabstimmung
- `nr-31028` 2023-09-13 Gesamtabstimmung
- `nr-31027` 2023-09-13 Art. 9 Abs. 1
- `sr-5862` 2023-06-08 Gesamtabstimmung
- `sr-4717` 2021-10-01 Schlussabstimmung
- `sr-4716` 2021-10-01 Schlussabstimmung
- `nr-27606` 2021-10-01 Schlussabstimmung
- `nr-27605` 2021-10-01 Schlussabstimmung
- `sr-4615` 2021-09-20 Gesamtabstimmung
- `nr-26640` 2021-05-05 Art. 2
- `nr-26635` 2021-05-05 Gesamtabstimmung
- `nr-26633` 2021-05-05 Art. 18 Abs. 1 Bst. d
- `nr-26632` 2021-05-05 Art. 10a Abs. 7
- `nr-26631` 2021-05-05 Art. 10a Abs. 6
- `nr-26628` 2021-05-05 Art. 10 Abs. 1
- `nr-26627` 2021-05-05 Art. 8b Sachüberschrift
- `nr-26626` 2021-05-05 Art. 8 Abs. 5
- `nr-26625` 2021-05-05 Art. 8 Abs. 3
- `nr-26624` 2021-05-05 Art. 8 Abs. 3
- `nr-26623` 2021-05-05 Art. 8 Abs. 2 (gilt auch für Art. 8abis, Art. 8b Abs. 1, 3 und 4, Art. 10a Abs. 1 2. Teilsatz und Art. 61 Abs.
- `nr-26621` 2021-05-05 Art. 7a (gilt auch für Art. 10a Abs. 5 Bst. c)
- `nr-26620` 2021-05-05 Eintreten
- `nr-26087` 2021-03-03 Eintreten
- `nr-25223` 2020-09-24 Entrer en matière
- `nr-24491` 2020-06-19 Vote final
- `nr-23544` 2019-12-10 Vote sur l'ensemble
- `nr-23541` 2019-12-10 Art. 1
- `sr-913` 2015-06-19 Vote final
- `nr-15939` 2015-06-19 Vote final
- `nr-15165` 2015-03-05 Vote sur l'ensemble
- `nr-15164` 2015-03-05 Art. 69, al. 3
- `nr-15163` 2015-03-05 Art. 56, al. 4
- `nr-15162` 2015-03-05 Art. 10, al. 1bis et 6
- `nr-15161` 2015-03-05 Art. 8 (vaut également pour 'art. 5, al. 1, l'art. 8a, l'art. 61, al. 2. let. a deuxième partie et l'art. 69, 
- `nr-9052` 2011-03-18 Vote final
- `nr-8611` 2010-12-14 Vote sur l'ensemble
- `nr-6340` 2009-06-12 Vote final
- `nr-5468` 2009-03-03 Vote sur l'ensemble

## Bill directions on file (inputs to the drafts; they place nobody)

- `23.4408` with: Mo. 23.4408 Stopp der Gender-Ideologie: protect minors from hasty sex-change procedures. 'Geschlechtsumwandlung' is not a term in taxonomy-de. (draft)
- `25.4892` with: Po. 25.4892 binding age verification against online pornography for minors. Neither 'Pornografie' nor 'Altersverifikation' is a German term; the French list has 'vérification de l'âge' but the French  (draft)
- `26.3310` with: Mo. 26.3310 Situation verfolgter Christen berücksichtigen. The German list has 'Verfolgung von Christen' and 'Christenverfolgung', not the participle. (draft)
- `24.026` against: Replaces joint taxation of married couples with individual taxation, which family groups say penalises single-earner families and removes marriage as the tax unit; passing it is against CitizenGO. (confirmed)
- `25.3944` with: Motion asking for a federal framework on assisted suicide with conditions, a procedure and oversight, aimed at curbing its growth; passing it restrains assisted suicide. (confirmed)
- `25.3945` with: Motion to record the number and circumstances of assisted suicides, including foreigners and organisations, to check problematic trends; passing it supports scrutiny of assisted suicide. (confirmed)

