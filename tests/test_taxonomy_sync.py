"""The yaml config must be exactly what the markdown master generates.

This is what makes "never hand-edit config/taxonomy.yaml" (handoff section 11)
enforceable: edit docs/keyword-taxonomy.md, regenerate, or fail here.
"""

import os
import re
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import generate_taxonomy


class AreaCountTests(unittest.TestCase):
    """Nothing may hardcode how many issue areas there are.

    Adding area 12 on 2026-09-04 broke two tests and would have silently
    skipped the new area's 5CA sheet, because run_monday.py looped over
    `range(1, 12)`. Every consumer must derive the set from the taxonomy,
    which is the only file that knows.
    """

    def test_no_module_hardcodes_the_area_range(self):
        import glob
        bad = []
        for path in (glob.glob(os.path.join(ROOT, "tools", "*.py"))
                     + glob.glob(os.path.join(ROOT, "src", "*.py"))
                     + [os.path.join(ROOT, "run_monday.py")]):
            src = open(path, encoding="utf-8").read()
            for m in re.finditer(r"range\(1,\s*1[0-9]\)", src):
                line_start = src.rfind("\n", 0, m.start()) + 1
                line = src[line_start:src.find("\n", m.start())]
                if line.lstrip().startswith("#"):
                    continue          # a comment recording the old bug
                bad.append("{0}: {1}".format(os.path.basename(path),
                                             line.strip()[:70]))
        self.assertEqual(bad, [], "these hardcode the area range: {0}".format(bad))

    def test_the_area_names_map_covers_every_area(self):
        """src/digest.py names areas by hand; a missing entry prints a
        bare number in the edition."""
        import yaml
        from src import digest
        tax = yaml.safe_load(open(os.path.join(ROOT, "config", "taxonomy.yaml"),
                                  encoding="utf-8"))
        keys = {int(k.split("_", 1)[0]) for k in tax["areas"]}
        self.assertEqual(sorted(keys - set(digest.AREA_NAMES)), [],
                         "areas with no display name")


class TaxonomySyncTests(unittest.TestCase):
    def test_yaml_matches_generated_output(self):
        with open(generate_taxonomy.CONFIG, "r", encoding="utf-8") as handle:
            on_disk = handle.read()
        self.assertEqual(
            on_disk, generate_taxonomy.generate(),
            "config/taxonomy.yaml is out of sync with docs/keyword-taxonomy.md; "
            "run: python3 tools/generate_taxonomy.py")

    def test_master_parses_every_area(self):
        with open(generate_taxonomy.MASTER, "r", encoding="utf-8") as handle:
            version, areas, exclusions = generate_taxonomy.parse_master(handle.read())
        # v1.9 (26 September 2026): area 13, organ donation and transplant
        # ethics -- its own area because area 2 feeds member stance.
        # v1.10 (29 September 2026): "Marriage (Same Sex Couples)" in area 9.
        # v1.11 (the same day): the broader same-sex marriage phrases.
        # v1.12 (2 October 2026): two Welsh parental-rights Bills in area 6.
        # v1.13 (3 October 2026): the named person and the Scottish smacking ban.
        # v1.14 (the same day): the Children and Young People (Scotland) Bill.
        # v1.15 (the same day): "gender expression", and Quebec's laicity terms.
        # v1.16 (2 October 2026): "right to withdraw" guarded, and the
        # [without:] veto for organ-donor leave in labour codes.
        # v1.17 (9 October 2026): American vocabulary, merged into the areas.
        # v1.18 (the same day): "human trafficking" vetoed by border-enforcement
        # company, and the Federal Register's pollutant/pesticide/livestock noise.
        # v1.19 (the same day): the NDAA amendment wording phase 1b left
        # unmatched (gender-related medical care, male participation in
        # female sports, the gender-identity survey).
        # v1.20 (the same day): the state, Irish and Australian candidates
        # ("abortions" plural, born alive infant, reproductive freedom,
        # gender transition for minors, sex-based rights, child abuse
        # material, online safety, blasphemy, sex for rent, and the rest).
        # v1.21 (the same day): the three Senate amendment purposes that
        # matched nothing (home educators, the federal tax-credit scholarships,
        # overseas family planning), with home school, school choice and
        # reproductive health services.
        # v1.22 (12 October 2026): baby loss, pregnancy loss and miscarriage
        # in area 1, miscarriage vetoed by "miscarriage(s) of justice".
        # v1.23 (13 October 2026): the regional terms round (terminally ill
        # guarded, end of life choices, the guarded BDM Registration and
        # Equal Opportunity Amendment names, religious exceptions, the
        # pornograph* stem); tests/test_v123_terms.py.
        # v1.24 (13 October 2026): the puberty blocker vote audit (two US
        # bill names, the Welsh prescribing regulations, the GnRH analogues
        # order); tests/test_v124_terms.py.
        # v1.25 (13 October 2026): the unhyphenated "single sex" forms and
        # "single-sex facilit*" in area 5 (Health Bill NC143, division
        # 2422); tests/test_v125_terms.py.
        # v1.26 (16 October 2026): "gender identity" guarded at tier 2 in
        # areas 3 and 5, boilerplate vetoed; tests/test_v126_terms.py.
        # v1.27 (16 October 2026): Canada's 2SLGBTQI+ family as guarded,
        # vetoed tier-2 stems in areas 3 and 5; tests/test_v127_terms.py.
        # v1.28 (19 October 2026): "forced conversion*" vetoed by parking,
        # "conversion therapy" and "Indian Act"; tests/test_v128_terms.py.
        # v1.29 (20 October 2026): "medical assistance in dying" and MAiD
        # move to tier 1 in area 2; tests/test_v129_terms.py.
        # v1.30 (20 October 2026): "stillbirth*" vetoed by the civil
        # registers' list, "parental rights" by the custody formula, and the
        # Irish agency readers' two noise rows; tests/test_v130_terms.py.
        # v1.31 (20 October 2026): "Down syndrome" and "Down's syndrome" to tier 2.
        # v1.32 (28 October 2026): "foster care", "child protection" and
        # "human trafficking" guarded for the US states alone.
        self.assertEqual(version, "1.32")
        self.assertEqual(len(areas), 13)
        # v1.7 (17 Sept 2026): ePrivacy at tier 1. The Parliament's second
        # reading on the chat-control derogation ran to 28 roll calls on
        # 9 July -- two proposals to reject the Council position, and the
        # amendment excluding end-to-end encrypted communications -- and the
        # monitor collected none of them, because the item is labelled
        # "Temporary derogation from the ePrivacy directive ***II" and
        # nothing in the taxonomy said ePrivacy.
        self.assertIn("ePrivacy", areas["7_free_speech_online_safety"]["tier1"])
        # v1.8: "social media" GUARDED in area 6. The EP resolution of 17 Sept
        # on social media and young people matched nothing, because adopted
        # texts are filtered on title alone and EP titles are generic. Bare, the
        # phrase matches 107 corpus rows; guarded it keeps 14.
        self.assertTrue(any("social media" in t for t in areas["6_parental_rights_education"]["tier2"]),
                        "the guarded social media term is missing from area 6")
        self.assertNotIn('"social media"', areas["6_parental_rights_education"]["tier2"],
                         "it must stay GUARDED: bare, it admits press-office traffic")
        # v1.6: prostitution and sexual exploitation, the Nordic-model
        # ground that no area covered.
        self.assertIn("\"commercial sexual exploitation\"",
                      areas["12_prostitution"]["tier1"])
        self.assertEqual(len(exclusions), 8)
        self.assertIn("EOTAS", areas["6_parental_rights_education"]["tier1"])
        self.assertIn("\"small boats\"", areas["11_migration"]["tier1"])
        # v0.5: NI vocabulary, measured against the NIA corpus 2026-08-18.
        self.assertIn("\"relationships and sexuality education\"",
                      areas["6_parental_rights_education"]["tier1"])
        self.assertIn("\"Knowing Our Identity\"",
                      areas["3_gender_medicine_children"]["tier1"])
        # v1.18: vetoed in livestock company (the Livestock Indemnity Program).
        self.assertIn("unborn [without: livestock]", areas["1_abortion"]["tier2"])
        # v0.6: area 7 widened to civil liberties, Christopher 2026-08-20.
        seven = areas["7_free_speech_online_safety"]
        self.assertIn("\"pandemic treaty\"", seven["tier1"])
        self.assertIn("\"digital ID\"", seven["tier1"])
        self.assertIn("IHR", seven["tier1"])
        # Bare WHO is guarded as well as case-sensitive; the guard must survive
        # the round trip through the generator.
        guard = ' [with: pandemic, treaty, "health regulations", accord]'
        self.assertIn("WHO" + guard, seven["tier2"])
        # v0.8: the name SPELLED OUT is guarded too. Unguarded it filed the NI
        # motion "Addressing the Mental Health Crisis" under area 7 for citing
        # WHO research on mental health.
        self.assertIn('"World Health Organisation"' + guard, seven["tier2"])
        self.assertIn('"World Health Organization"' + guard, seven["tier2"])
        # The display-label override. Only area 7 declares one: make_5ca.py
        # builds CSV filenames from the label, so relabelling an area renames
        # its sheets and the other ten must keep the key-derived label.
        self.assertEqual(seven["name"],
                         "Free speech, privacy and civil liberties")
        named = sorted(k for k, v in areas.items() if v.get("name"))
        # Area 12 declares one too, from v1.6: its heading (prostitution,
        # trafficking and sexual exploitation) is wider than the key it
        # must keep, and it had never had a 5CA sheet to rename. Any
        # FURTHER label must be a deliberate decision for the same reason
        # -- an existing area's sheets are named from its label.
        # Area 13 (v1.9, 26 September 2026) is the same case as 12: new, no
        # sheets yet to rename, and a heading ("Organ donation and transplant
        # ethics") wider than its key.
        self.assertEqual(named, ["12_prostitution", "13_organ_donation",
                                 "7_free_speech_online_safety"])
        # v0.7: child sexual exploitation belongs to area 6, child protection
        # (Christopher 2026-08-20). CSE is all-caps so it matches
        # case-sensitively and cannot fire inside "case" or a lowercase word.
        six = areas["6_parental_rights_education"]
        for term in ('"child sexual exploitation"', '"rape gang*"', "CSE"):
            self.assertIn(term, six["tier2"])


class WithdrawGuardAndOrganLeaveVetoTests(unittest.TestCase):
    """v1.16 / qc v0.3 (Christopher, 2 October 2026): "guard both taxonomy
    terms". The texts are the measured cases from the store and the two
    provincial Bills, quoted from their official pages."""

    def _areas(self, text, yaml_name="taxonomy.yaml"):
        from src import filter as filt
        tax = filt.load_taxonomy(os.path.join(ROOT, "config", yaml_name))
        wl = filt.load_watchlist(os.path.join(ROOT, "config", "watchlist.yaml"))
        return filt.filter_item(tax, wl, text, "", "").issue_areas

    def test_quebec_opt_out_is_not_parental_rights(self):
        self.assertNotIn(6, self._areas(
            "When the federal proposal clearly includes the right to withdraw "
            "with full financial compensation, we will vote in favour."))

    def test_strikes_are_not_parental_rights(self):
        self.assertNotIn(6, self._areas(
            "the legislation undermines the fundamental rights of workers, most "
            "notably their right to withdraw their labour"))

    def test_withdrawal_from_religious_observance_still_matches(self):
        self.assertIn(6, self._areas(
            "Any regulations for a pupil's right to withdraw from religious "
            "observance would require significant consultation"))

    def test_parents_right_to_withdraw_still_matches(self):
        self.assertIn(6, self._areas(
            "the Member is wrong to say that I'm denying parents the right to withdraw"))

    def test_manitoba_organ_donation_leave_is_employment_law(self):
        self.assertNotIn(13, self._areas(
            "for a leave under section 59.2 (compassionate care leave); "
            "section 59.6 (unpaid leave for organ donation); section 59.8 "
            "(leave related to critical illness)"))

    def test_newfoundland_organ_donation_leave_is_employment_law(self):
        self.assertNotIn(13, self._areas(
            "PART VII.9 LEAVE RELATED TO LONG-TERM ILLNESS, LONG-TERM INJURY AND "
            "ORGAN DONATION. 43.42 In this Part, \"organ donation\" includes organ "
            "or tissue removal from an individual for transplant."))

    def test_deemed_consent_still_matches(self):
        self.assertIn(13, self._areas(
            "Organ Donation (Deemed Consent) Bill: opt-out organ donation in England"))

    def test_quebec_labour_standards_absence_is_vetoed(self):
        self.assertNotIn(13, self._areas(
            "Loi sur les normes du travail : un salarié peut s'absenter du travail "
            "pour un don d'organes ou de tissus", "taxonomy-qc.yaml"))

    def test_quebec_presumed_consent_still_matches(self):
        self.assertIn(13, self._areas(
            "Loi instaurant une présomption de consentement au don d'organes ou "
            "de tissus après le décès", "taxonomy-qc.yaml"))


class WithoutBracketGeneratorTests(unittest.TestCase):
    def test_without_alone(self):
        self.assertEqual(generate_taxonomy._split_guarded('"organ donor*" [without: "organ donor leave", "Labour Code"]'),
                         ('"organ donor*"', [], ['"organ donor leave"', '"Labour Code"']))

    def test_both_brackets(self):
        self.assertEqual(generate_taxonomy._split_guarded('x [with: a, b] [without: c]'),
                         ("x", ["a", "b"], ["c"]))
        self.assertEqual(generate_taxonomy._yaml_term('x [with: a] [without: c]'),
                         "{term: x, with: [a], without: [c]}")

    def test_with_alone_is_unchanged(self):
        self.assertEqual(generate_taxonomy._yaml_term('"buffer zone*" [with: clinic*, abortion]'),
                         '{term: "buffer zone*", with: ["clinic*", abortion]}')

    def test_a_bracket_given_twice_is_refused(self):
        with self.assertRaises(SystemExit):
            generate_taxonomy._split_guarded("x [without: a] [without: b]")


if __name__ == "__main__":
    unittest.main()


class GermanTaxonomyTests(unittest.TestCase):
    """The German master generates its own yaml, and the two taxonomies stay
    the same twelve areas. Added 22 September 2026 with the German first draft.
    """

    def test_yaml_matches_its_own_master(self):
        master, config = generate_taxonomy.MASTERS["de"]
        with open(config, "r", encoding="utf-8") as handle:
            on_disk = handle.read()
        self.assertEqual(
            on_disk, generate_taxonomy.generate(master, "de"),
            "config/taxonomy-de.yaml is out of sync with its master; run: "
            "python3 tools/generate_taxonomy.py --lang de")

    def test_the_header_names_its_own_master_and_command(self):
        """A generated file's header is the only instruction most people read.
        The first German yaml told the reader to edit the ENGLISH master and
        run a command that would have overwritten the English yaml."""
        _master, config = generate_taxonomy.MASTERS["de"]
        with open(config, "r", encoding="utf-8") as handle:
            head = "".join(handle.readlines()[:3])
        self.assertIn("docs/keyword-taxonomy-de.md", head)
        self.assertIn("--lang de", head)
        self.assertNotIn("docs/keyword-taxonomy.md\n", head)

    def test_both_languages_carry_the_same_areas(self):
        """Area keys are CitizenGO's positions, not a country's vocabulary.
        src/intel.area_names() reads the English file for every surface, so a
        German-only key would render as a bare number."""
        import yaml
        loaded = {}
        for lang, (_m, config) in generate_taxonomy.MASTERS.items():
            with open(config, "r", encoding="utf-8") as handle:
                loaded[lang] = set((yaml.safe_load(handle).get("areas") or {}))
        # Every language, not only German (10 October 2026: the country
        # editions' languages carry the same thirteen keys). A language may
        # ADD a country-only area (Brazil's gambling and drug
        # decriminalisation, BR3/BR4), which the next test holds to its
        # terms being tagged; it may never drop or rename a shared one.
        for lang, keys in loaded.items():
            self.assertEqual(keys & loaded["en"], loaded["en"],
                             "taxonomy-%s must describe the same areas as English" % lang)
            extra = keys - loaded["en"]
            self.assertTrue(extra <= COUNTRY_ONLY_AREAS.get(lang, set()),
                            "taxonomy-%s adds undeclared areas %s" % (lang, sorted(extra)))

    def test_a_country_only_area_matches_for_its_country_alone(self):
        """BR3/BR4 (10 October 2026): areas 14 and 15 are Brazil's alone.
        Every term in them carries [only: br], so Portugal, which shares the
        file, loads both areas empty and matches what it matched before."""
        import yaml
        from src import digest, filter as filt
        for lang, keys in COUNTRY_ONLY_AREAS.items():
            config = generate_taxonomy.MASTERS[lang][1]
            with open(config, "r", encoding="utf-8") as handle:
                areas = yaml.safe_load(handle)["areas"]
            for key in keys:
                terms = areas[key]["tier1"] + areas[key]["tier2"]
                self.assertTrue(terms, key)
                for t in terms:
                    self.assertTrue(isinstance(t, dict) and t.get("only"),
                                    "%s: %r is not country-tagged" % (key, t))
                num = int(key.split("_", 1)[0])
                self.assertIn(num, digest.AREA_NAMES, "%s has no display name" % key)
        path = generate_taxonomy.MASTERS["pt"][1]
        br, pt = filt.load_taxonomy(path, country="br"), filt.load_taxonomy(path, country="pt")
        self.assertEqual(pt.terms[14], {1: [], 2: []})
        self.assertEqual(pt.terms[15], {1: [], 2: []})
        wl = filt.Watchlist(entities=[], bill_titles=[], act_shorts=[])
        for text, area in (
                ("Dispõe sobre a modalidade lotérica denominada apostas de quota fixa", 14),
                ("Dispõe sobre a exploração de jogos e apostas; jogo do bicho, cassinos e bingos", 14),
                ("Altera o art. 5º da Constituição Federal (PEC 45/2023), porte de drogas", 15),
                ("Altera a Lei 11.343 para viabilizar medicamentos de cannabis", 15)):
            self.assertIn(area, filt.filter_item(br, wl, text).issue_areas, text)
            self.assertNotIn(area, filt.filter_item(pt, wl, text).issue_areas, text)


# Areas a shared language list may carry beyond English's, with every term in
# them tagged [only: ...]. Brazil's BR3 and BR4 (10 October 2026).
COUNTRY_ONLY_AREAS = {"pt": {"14_gambling", "15_drug_decriminalisation"}}


class QuebecTaxonomyTests(unittest.TestCase):
    """The Quebec French master generates its own yaml (2 October 2026, for
    src/ingest/prov_qc.py), with the same areas as English. The behaviour of
    the terms on real Quebec titles and passages is locked down in
    tests/test_prov_qc.py (FrenchClassificationTests)."""

    def test_yaml_matches_its_own_master(self):
        master, config = generate_taxonomy.MASTERS["qc"]
        with open(config, "r", encoding="utf-8") as handle:
            on_disk = handle.read()
        self.assertEqual(
            on_disk, generate_taxonomy.generate(master, "qc"),
            "config/taxonomy-qc.yaml is out of sync with its master; run: "
            "python3 tools/generate_taxonomy.py --lang qc")

    def test_the_header_names_its_own_master_and_command(self):
        _master, config = generate_taxonomy.MASTERS["qc"]
        with open(config, "r", encoding="utf-8") as handle:
            head = "".join(handle.readlines()[:3])
        self.assertIn("docs/keyword-taxonomy-qc.md", head)
        self.assertIn("--lang qc", head)

    def test_it_carries_the_same_areas_as_english(self):
        import yaml
        loaded = {}
        for lang in ("en", "qc"):
            with open(generate_taxonomy.MASTERS[lang][1], "r", encoding="utf-8") as handle:
                loaded[lang] = set((yaml.safe_load(handle).get("areas") or {}))
        self.assertEqual(loaded["qc"], loaded["en"])

    def test_every_area_says_how_it_was_measured(self):
        """A term added without a measurement is a guess: every area's Notes
        line names the titles or texts its terms were measured on."""
        master, _config = generate_taxonomy.MASTERS["qc"]
        with open(master, "r", encoding="utf-8") as handle:
            _v, areas, _x = generate_taxonomy.parse_master(handle.read())
        for key, spec in areas.items():
            self.assertTrue(spec["tier1"], key)
            note = spec.get("note") or ""
            self.assertTrue("Measured" in note or "Collated" in note,
                            "{0} has no measurement note".format(key))


class GermanRegressionTests(unittest.TestCase):
    """The votes the German draft was validated against, locked down.

    Every one was probed live against the real Bundestag on 22 September 2026
    (abgeordnetenwatch polls, legislatures 132 and 161) before the draft was
    committed. If a later edit to the German master stops one of these
    matching, the edit has broken something that was working.
    """

    CASES = [
        ("Änderung des Schwangerschaftskonfliktgesetzes", {1}),
        # The LABEL alone is area 5, the self-ID law. Area 3 came from the
        # vote's intro text in the live probe, where the repealed
        # Transsexuellengesetz and the clinical vocabulary appear -- which
        # is the body-beats-title lesson in German.
        ("Selbstbestimmungsgesetz", {5}),
        ("Selbstbestimmungsgesetz: Änderung des Transsexuellengesetzes "
         "und der Geschlechtsdysphorie-Behandlung Minderjähriger", {3, 5}),
        ("Suizidhilfegesetz", {2}),
        ("Förderung der geschäftsmäßigen Sterbehilfe grundsätzlich", {2}),
        ("Suizidprävention stärken", {2}),
        ("Änderung des Bundeszentralregistergesetzes: Volksverhetzung", {7}),
        ("Streichung des Straftatbestandes der Politikerbeleidigung "
         "zum Schutz der Meinungsfreiheit", {7}),
        ("Aussetzung des Familiennachzugs für subsidiär Schutzberechtigte", {11}),
    ]

    def _filter(self):
        from src import filter as filt
        _master, config = generate_taxonomy.MASTERS["de"]
        return filt, filt.load_taxonomy(config), filt.load_watchlist(
            os.path.join(ROOT, "config", "watchlist.yaml"))

    def test_the_validated_votes_still_match(self):
        filt, tax, wl = self._filter()
        for label, expected in self.CASES:
            got = set(filt.filter_item(tax, wl, label).issue_areas or [])
            self.assertTrue(expected <= got,
                            "{0!r} lost area(s) {1}; got {2}".format(
                                label, sorted(expected - got), sorted(got)))

    def test_ordinary_german_business_is_not_swept_up(self):
        """The counterweight: these are real Bundestag vote labels with
        nothing of ours in them. If the draft starts matching them, a term has
        become too broad -- which in German usually means a bare short word."""
        filt, tax, wl = self._filter()
        for label in ("Sportfördergesetz",
                      "Gebäudemodernisierungsgesetz",
                      "Einführung eines allgemeinen Tempolimits",
                      "Etat des Bundesministeriums für Verkehr",
                      "Vierter Entschließungsantrag der Linken zur GKV-Reform"):
            got = filt.filter_item(tax, wl, label).issue_areas or []
            self.assertEqual(got, [], "{0!r} should match nothing".format(label))


class GermanV05RegressionTests(unittest.TestCase):
    """v0.5 (26 September 2026): additions found by scanning the Bundestag's
    OWN subject descriptors and measured against DIP across all time. Each
    fixture is a real Vorgang title from that scan, so every addition stays
    pinned to the evidence that justified it."""

    CASES = (
        ("Lage der christlichen Minderheit im Jemen im Kontext des langjährigen Bürgerkriegs", 8),
        ("Bindung von Wiederaufbauhilfen für Syrien an den Schutz religiöser Minderheiten", 8),
        ("Versorgung von transgeschlechtlichen und nichtbinären Menschen sicherstellen", 5),
        ("Relevanz von Studienergebnissen aus Großbritannien zur Täterschaft von Transpersonen", 5),
        ("Aufnahme der Formulierung seiner sexuellen Identität in Artikel 3 des Grundgesetzes", 5),
        ("Medienpaket zur Sexualerziehung für Kinder im Vorschulalter", 6),
        ("Position der Bundesregierung zur Zeitgemäßheit der Schulpflicht", 6),
        ("Kassenzulassung des nicht-invasiven Pränataltests - Monitoring der Konsequenzen", 1),
        ("Gesetz zum Ausbau der Hilfen für Schwangere und zur Regelung der vertraulichen Geburt", 1),
        ("Babyklappen in Deutschland", 1),
        ("Verhinderung von Zwangsverheiratungen und Kinderehen in Deutschland", 12),
        ("Gesetz zur Bekämpfung der Mehrehe", 9),
        ("Gesetz zum Schutz Minderjähriger bei Auslandsehen", 9),
        ("Mögliche Einstellung der Förderung von HateAid", 7),
        ("Erhebung der Anzahl unter 14-jähriger Schülerinnen mit Kopftuch an öffentlichen Schulen", 8),
    )

    def _load(self):
        from src import filter as filt
        return (filt, filt.load_taxonomy(os.path.join(ROOT, "config", "taxonomy-de.yaml")),
                filt.load_watchlist(os.path.join(ROOT, "config", "watchlist-de.yaml")))

    def test_each_addition_matches_the_title_that_justified_it(self):
        filt, tax, wl = self._load()
        for title, area in self.CASES:
            self.assertIn(area, filt.filter_item(tax, wl, title, "", "").issue_areas, title)

    def test_the_revived_trans_term_does_not_take_benefit_transfers(self):
        """Fixing inner wildcards made `Trans* bei Kindern` live and it
        matched child benefit, transport and transparency at tier 1."""
        filt, tax, wl = self._load()
        for title in ("Transferleistungen bei Kindern", "Transport bei Kindern",
                      "Transparenz bei Kindern"):
            self.assertNotIn(3, filt.filter_item(tax, wl, title, "", "").issue_areas, title)
        self.assertIn(3, filt.filter_item(tax, wl, "Transition bei Kindern", "", "").issue_areas)

    def test_konversion_alone_is_never_a_term(self):
        """In German politics `Konversion` is overwhelmingly the civil reuse of
        former military sites, which DIP's own search returned for area 4."""
        filt, tax, wl = self._load()
        r = filt.filter_item(tax, wl,
                             "Aussetzung der Umwandlung von ehemaligen Militärliegenschaften - Konversion", "", "")
        self.assertNotIn(4, r.issue_areas)

    def test_kopftuch_outside_school_is_left_alone(self):
        filt, tax, wl = self._load()
        r = filt.filter_item(tax, wl, "Kopftuch im öffentlichen Dienst und Arbeitsrecht", "", "")
        self.assertNotIn(8, r.issue_areas)


class GermanOrganDonationTests(unittest.TestCase):
    """Christopher, 26 September 2026: "check we are covering Organspendern
    and Organspende". Until then no area claimed organ donation, and 154 of
    the 156 organ-donation Vorgänge in DIP were missed -- including the
    opt-out Transplantationsgesetz debated on 24 September."""

    def _areas(self, text):
        from src import filter as filt
        tax = filt.load_taxonomy(os.path.join(ROOT, "config", "taxonomy-de.yaml"))
        wl = filt.load_watchlist(os.path.join(ROOT, "config", "watchlist-de.yaml"))
        return filt.filter_item(tax, wl, text, "", "").issue_areas

    def test_the_two_words_asked_about(self):
        self.assertIn(13, self._areas("Freiwilligkeit der Organspende sichern"))
        self.assertIn(13, self._areas("Informationen für Organspendern"))
        self.assertIn(13, self._areas("Organspender werden"))

    def test_compounds_that_put_a_word_in_front(self):
        """The matcher anchors at word start, so a stem cannot reach these."""
        self.assertIn(13, self._areas("Novellierung der Regelungen zur Lebendorganspende"))
        self.assertIn(13, self._areas("Warteliste für Organtransplantationen"))

    def test_the_laws_and_the_definition_of_death(self):
        self.assertIn(13, self._areas("Viertes Gesetz zur Änderung des Transplantationsgesetzes"))
        self.assertIn(13, self._areas("Prüfung der Richtlinien der Bundesärztekammer zum Hirntod"))
        self.assertIn(13, self._areas("Einführung der Widerspruchslösung bei Organspenden"))

    def test_organ_trafficking_is_organ_ethics(self):
        """Moved from area 12 when area 13 was created, as the UK filed it."""
        self.assertEqual(self._areas("Illegaler Organhandel und Organtourismus"), [13])

    def test_it_is_no_longer_filed_under_assisted_dying(self):
        """Area 2 feeds member stance: an organ-donation speech there is
        scored as a position on assisted dying."""
        self.assertNotIn(2, self._areas("Freiwilligkeit der Organspende sichern"))

    def test_the_patient_record_opt_out_is_not_organ_donation(self):
        """The same word is the opt-out for the electronic patient record."""
        self.assertEqual(self._areas("Widerspruchslösung bei der elektronischen Patientenakte"), [])

    def test_organisation_is_not_an_organ(self):
        """Why the guard is not `Organ*`."""
        self.assertEqual(self._areas("Organisation der Pflege"), [])


class TaxonomyAndJudgeAgreeTests(unittest.TestCase):
    """An area must be in BOTH layers. v0.5 put organ donation in the German
    taxonomy, and the German judge -- whose prompt did not name it -- scored
    all fourteen speeches of the 24 September debate 0 or 1, "outside
    CitizenGO's campaign scope". Tagged and invisible is not covered."""

    def test_the_german_judge_knows_organ_donation_is_in_scope(self):
        from src import triage
        self.assertIn("organ donation", triage.SYSTEM_PROMPT_DE)

    def test_every_judge_names_it_exactly_once(self):
        """In the shared base prompt since the UK gained area 13, so the UK,
        EU and German judges all see it -- once, not twice."""
        from src import triage
        for name in ("SYSTEM_PROMPT", "SYSTEM_PROMPT_EU", "SYSTEM_PROMPT_DE"):
            self.assertEqual(getattr(triage, name).count("organ donation"), 1, name)

    def test_stance_scores_the_area_against_its_stated_position(self):
        """Christopher, 26 September 2026: "Organ donation is fine but forced
        organ donation and assumed consent is not." Confirmed the same
        evening. Every prompt that places or reports a member carries it."""
        from src import stance, debatereport
        self.assertNotIn(13, stance.NO_POSITION_AREAS)
        self.assertEqual(stance.positioned([2, 13]), [2, 13])
        for prompt in (stance.SYSTEM_PROMPT, stance.SYSTEM_PROMPT_DE,
                       debatereport.SYSTEM_PROMPT):
            low = " ".join(prompt.lower().split())
            self.assertIn("supports freely given donation", low)
            self.assertIn("deemed-consent", low)
            self.assertIn("forced organ harvesting", low)

    def test_supporting_donation_is_not_a_stance_signal(self):
        """Donation itself is supported, so an awareness motion would
        otherwise read as +1 and fill timelines with members agreeing with a
        position nobody contests."""
        from src import stance
        low = " ".join(stance.SYSTEM_PROMPT.lower().split())
        self.assertIn("promoting freely given donation", low)
        self.assertIn("scores 0", low)

    def test_the_judge_knows_the_position_not_only_the_ground(self):
        from src import triage
        for name in ("SYSTEM_PROMPT", "SYSTEM_PROMPT_EU", "SYSTEM_PROMPT_DE"):
            low = " ".join(getattr(triage, name).lower().split())
            self.assertIn("opposed to opt-out and deemed consent", low, name)


class EnglishOrganDonationTests(unittest.TestCase):
    """Christopher, 26 September 2026: "cover organ donation in the UK edition
    too". Each fixture is the shape of a real written-question heading from
    the measurement in docs/keyword-taxonomy.md."""

    def _areas(self, text):
        from src import filter as filt
        tax = filt.load_taxonomy(os.path.join(ROOT, "config", "taxonomy.yaml"))
        wl = filt.load_watchlist(os.path.join(ROOT, "config", "watchlist.yaml"))
        return filt.filter_item(tax, wl, text, "", "").issue_areas

    def test_the_core_vocabulary(self):
        for text in ("Organs: Donors -- organ donation rates in England",
                     "Whether the organ donor register will be reviewed",
                     "Kidneys: organ transplant waiting lists",
                     "Operation of the Organ Donation (Deemed Consent) Act 2019",
                     "China: Falun Gong -- reports of forced organ harvesting",
                     "Human Trafficking: Organs -- organ trafficking prosecutions"):
            self.assertIn(13, self._areas(text), text)

    def test_deemed_consent_needs_organs_nearby(self):
        """It is also advertisement and planning law: one genuine match in
        the measurement was headed "Flags: Palestine"."""
        self.assertNotIn(13, self._areas("Flags: deemed consent for advertisements"))
        self.assertIn(13, self._areas("deemed consent for organ donation"))

    def test_the_guard_is_not_organisation(self):
        self.assertNotIn(13, self._areas("deemed consent for the organisation"))

    def test_not_under_assisted_dying(self):
        self.assertNotIn(2, self._areas("Whether the organ donor register will be reviewed"))

    def test_a_clinical_transplant_is_not_organ_ethics(self):
        """Bare transplant* was dropped from tier 2 after the retag dry run:
        11 of the 20 Holyrood rows it would have tagged matched on it alone,
        all clinical. These are their own wordings."""
        for text in ("recovery following a stem cell transplant for leukaemia",
                     "requiring kidney replacement therapy, including dialysis or transplantation",
                     "advances in transplant therapies"):
            self.assertNotIn(13, self._areas(text), text)
        # the German stem cannot make this mistake: it anchors at word start
        from src import filter as filt
        tax = filt.load_taxonomy(os.path.join(ROOT, "config", "taxonomy-de.yaml"))
        wl = filt.load_watchlist(os.path.join(ROOT, "config", "watchlist-de.yaml"))
        self.assertNotIn(13, filt.filter_item(
            tax, wl, "nach einer Stammzelltransplantation", "", "").issue_areas)



class OrganDonationHasNoSheetTests(unittest.TestCase):
    """"Wire it in with no 5CA sheet" (Christopher, 26 September 2026). The
    exclusion is config, not code, because every 5CA builder -- Westminster,
    devolved, EU, Canada -- already reads excluded_from_5ca."""

    def test_area_13_is_excluded_from_every_5ca(self):
        from src import stance
        cfg = stance.load_overrides(os.path.join(ROOT, "config", "stance_overrides.yaml"))
        self.assertIn(13, cfg["excluded_from_5ca"])
        self.assertIn(11, cfg["excluded_from_5ca"], "migration stays excluded")

    def test_the_monday_publish_skips_areas_without_a_position(self):
        """Empty today, kept for the next new area."""
        src = open(os.path.join(ROOT, "run_monday.py"), encoding="utf-8").read()
        self.assertIn("excluded |= set(_stance.NO_POSITION_AREAS)", src)


class SameSexMarriageBillTests(unittest.TestCase):
    """v1.10: the 2013 Bill's own divisions were untaggable by title -- area 9
    held no same-sex marriage term at all. Found by the pre-2016 Hansard
    division backfill, 29 September 2026."""

    def test_the_bill_title_reaches_marriage_and_family(self):
        from src import filter as filt
        tax = filt.load_taxonomy(os.path.join(ROOT, "config", "taxonomy.yaml"))
        wl = filt.load_watchlist(os.path.join(ROOT, "config", "watchlist.yaml"))
        r = filt.filter_item(tax, wl, "Marriage (Same Sex Couples) Bill", "", "")
        self.assertEqual(r.tier, 1)
        self.assertIn(9, r.issue_areas)


class MarriagePhrasesTests(unittest.TestCase):
    """v1.11 (Christopher, 29 September 2026: "add the marriage phrases").
    "Marriage Equality" is the NI Assembly's own title for its 2012-15
    motions, which matched nothing before."""

    def _areas(self, text):
        from src import filter as filt
        tax = filt.load_taxonomy(os.path.join(ROOT, "config", "taxonomy.yaml"))
        wl = filt.load_watchlist(os.path.join(ROOT, "config", "watchlist.yaml"))
        return filt.filter_item(tax, wl, text, "", "").issue_areas

    def test_the_phrases_reach_marriage_and_family(self):
        for text in ("Marriage Equality  [Ms C Ruane]", "Marriage Equality (Revised Wording) [Mr S Agnew]",
                     "the case for same-sex marriage", "same sex marriage in Northern Ireland",
                     "equal marriage legislation"):
            self.assertIn(9, self._areas(text), text)

    def test_marriage_alone_is_still_not_enough(self):
        self.assertNotIn(9, self._areas("marriage of convenience and immigration rules"))


class WelshParentalRightsBillsTests(unittest.TestCase):
    """v1.12 (Christopher, 2 October 2026: "do the taxonomy changes"). The
    Welsh smacking ban never says "smacking", and the Curriculum Act that made
    RSE mandatory was untagged; both surfaced in the Fifth Senedd backfill."""

    def _areas(self, text):
        from src import filter as filt
        tax = filt.load_taxonomy(os.path.join(ROOT, "config", "taxonomy.yaml"))
        wl = filt.load_watchlist(os.path.join(ROOT, "config", "watchlist.yaml"))
        return filt.filter_item(tax, wl, text, "", "").issue_areas

    def test_the_senedd_titles_reach_parental_rights(self):
        for text in ("NDM7130 The General Principles of the Children (Abolition of "
                     "Defence of Reasonable Punishment) (Wales) Bill",
                     "Item 16 - Debate: Stage 4 of the Curriculum and Assessment (Wales) Bill"):
            self.assertIn(6, self._areas(text), text)

    def test_englands_curriculum_review_is_not_caught(self):
        self.assertNotIn(6, self._areas("Curriculum and Assessment Review: final report"))


class ScottishParentalRightsTests(unittest.TestCase):
    """v1.13: five signed Holyrood verdicts sat on untagged divisions."""

    def _areas(self, text):
        from src import filter as filt
        tax = filt.load_taxonomy(os.path.join(ROOT, "config", "taxonomy.yaml"))
        wl = filt.load_watchlist(os.path.join(ROOT, "config", "watchlist.yaml"))
        return filt.filter_item(tax, wl, text, "", "").issue_areas

    def test_the_holyrood_titles_reach_parental_rights(self):
        for text in ("Named Persons", "the named persons scheme",
                     "Children (Equal Protection from Assault) (Scotland) Bill",
                     "Children and Young People (Scotland) Bill"):
            self.assertIn(6, self._areas(text), text)

    def test_named_personality_is_not_caught(self):
        self.assertNotIn(6, self._areas("Jamie O'Rourke Named Personality of the Year 2024"))


class GenderExpressionEverywhereTests(unittest.TestCase):
    """v1.15 / de v0.6 / qc v0.2 (Christopher, 3 October 2026): "Add 'gender
    expression' to the taxonomy, for all parliaments"."""

    def _areas(self, yaml_name, text):
        from src import filter as filt
        tax = filt.load_taxonomy(os.path.join(ROOT, "config", yaml_name))
        wl = filt.load_watchlist(os.path.join(ROOT, "config", "watchlist.yaml"))
        return filt.filter_item(tax, wl, text, "", "").issue_areas

    def test_english(self):
        self.assertIn(5, self._areas("taxonomy.yaml",
                      "An Act to amend the Human Rights Code (gender identity and gender expression)"))

    def test_german(self):
        self.assertIn(5, self._areas("taxonomy-de.yaml", "Schutz des Geschlechtsausdrucks im Grundgesetz"))

    def test_quebec_french(self):
        self.assertIn(5, self._areas("taxonomy-qc.yaml",
                      "Loi visant à protéger l'identité ou l'expression de genre"))

    def test_quebec_laicity_in_english(self):
        self.assertIn(8, self._areas("taxonomy.yaml", "An Act respecting the laicity of the State"))



class EveryLanguageInSyncTests(unittest.TestCase):
    """Every language master present on disk generates exactly its yaml
    (10 October 2026: the country editions' languages joined en/de/qc)."""

    def test_every_master_in_sync(self):
        for lang, (master, config) in sorted(generate_taxonomy.MASTERS.items()):
            if not os.path.exists(master):
                continue
            with self.subTest(lang=lang):
                with open(config, "r", encoding="utf-8") as handle:
                    self.assertEqual(handle.read(), generate_taxonomy.generate(master, lang),
                                     "regenerate: python3 tools/generate_taxonomy.py --lang " + lang)


class CountryTagAndAddendumTests(unittest.TestCase):
    def test_only_tag_round_trips(self):
        self.assertEqual(generate_taxonomy._yaml_term('"Ley 4/2023" [only: ES, ar]'),
                         '{term: "Ley 4/2023", only: [es, ar]}')
        self.assertEqual(generate_taxonomy._yaml_term('registo* [with: civil] [only: pt]'),
                         '{term: "registo*", with: [civil], only: [pt]}')

    def test_addendum_appends_without_touching_the_base(self):
        base = ("0.3", {"1_abortion": {"name": None, "note": "b", "tier1": ["avortement*"], "tier2": []},
                        "2_assisted_dying": {"name": None, "note": None, "tier1": ["euthanasie"], "tier2": []}},
                ["genre"])
        add = ("0.1", {"1_abortion": {"name": None, "note": "fr", "tier1": ["avortement*", "\"délit d'entrave\""],
                                      "tier2": []}}, ["sexe"])
        version, areas, excl = generate_taxonomy._merge_addendum(base, add)
        self.assertEqual(version, "0.1")
        self.assertEqual(areas["1_abortion"]["tier1"], ["avortement*", "\"délit d'entrave\""])
        self.assertEqual(areas["2_assisted_dying"]["tier1"], ["euthanasie"])
        self.assertEqual(excl, ["genre", "sexe"])
        self.assertEqual(base[1]["1_abortion"]["tier1"], ["avortement*"])

    def test_an_addendum_area_may_replace_a_base_term(self):
        # 11 October 2026: Switzerland's guard on Quebec's bare "IVG".
        base = ("0.3", {"1_abortion": {"name": None, "note": None, "tier1": ["avortement*", "IVG"],
                                       "tier2": ["IVG [with: x]"]}}, ["genre"])
        add = ("0.1", {"1_abortion": {"name": None, "note": None, "replaces": ["IVG"],
                                      "tier1": ["IVG [only: fr, be]", "IVG [with: grossesse*] [only: ch]"],
                                      "tier2": []}}, ["sexe"])
        _v, areas, _e = generate_taxonomy._merge_addendum(base, add)
        self.assertEqual(areas["1_abortion"]["tier1"],
                         ["avortement*", "IVG [only: fr, be]", "IVG [with: grossesse*] [only: ch]"])
        self.assertEqual(areas["1_abortion"]["tier2"], [])
        self.assertEqual(base[1]["1_abortion"]["tier1"], ["avortement*", "IVG"])

    def test_replacing_a_term_the_base_lacks_is_refused(self):
        base = ("0.3", {"1_abortion": {"name": None, "note": None, "tier1": ["avortement*"],
                                       "tier2": []}}, ["genre"])
        add = ("0.1", {"1_abortion": {"name": None, "note": None, "replaces": ["IVG"],
                                      "tier1": [], "tier2": []}}, [])
        with self.assertRaises(SystemExit):
            generate_taxonomy._merge_addendum(base, add)

    def test_replaces_is_parsed_from_the_master(self):
        text = ("**Version 0.1 | x**\n\n### 1. Abortion {#1_abortion}\n\n- **Replaces:** IVG; FIV\n"
                "- **Tier 1:** IVG [only: fr]\n\n## Global exclusions\n\n- **Terms:** vida\n")
        _v, areas, _e = generate_taxonomy.parse_master(text)
        self.assertEqual(areas["1_abortion"]["replaces"], ["IVG", "FIV"])
