"""Taxonomy v1.30 (20 October 2026, Chris: "fix narrowly"), two vetoes
measured in the master's Notes:

  * "stillbirth*" is vetoed by "births, stillbirths", the civil registers'
    list: the Dail's Non-Binary and Intersex Recognition Bill 2026 amends the
    Civil Registration Act to allow an X "on Registers for Births,
    Stillbirths, Adoptions, and Death" and was filed under abortion.
  * "parental rights" is vetoed by "of all parental rights", the custody
    formula: Canada's C-299 (kidnapping of a young person) report stage
    Motion No. 2 excepted "a parent who has been deprived of all parental
    rights", and the amendment-text reader filed the vote under area 6.
"""

import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import amendtext, ca_store, filter as filt  # noqa: E402

EN = filt.load_taxonomy(os.path.join(ROOT, "config", "taxonomy.yaml"))
WL = filt.Watchlist(entities=[], bill_titles=[], act_shorts=[])


def areas(text):
    return filt.filter_item(EN, WL, text, title="").issue_areas or []


class StillbirthRegisters(unittest.TestCase):
    def test_the_irish_bill_is_not_abortion(self):
        text = ("Non-Binary and Intersex Recognition Bill 2026. Bill entitled an Act to provide for the "
                "recognition of a non-binary gender and for those born intersex; to amend the Gender "
                "Recognition Act 2015 to recognise a non-binary gender; to amend the Civil Registration "
                "Act 2004 to allow qualified informants to record an X on Registers for Births, "
                "Stillbirths, Adoptions, and Death")
        self.assertEqual(areas(text), [5])

    def test_registrar_appointments_are_not_abortion(self):
        self.assertEqual(areas("a registrar of births, stillbirths, deaths and marriages, under "
                               "section 17(1)(b) of the Civil Registration Act 2004"), [])

    def test_stillbirth_subjects_still_match(self):
        self.assertEqual(areas("Registration of Stillbirths (England and Wales) Bill"), [1])
        self.assertEqual(areas("how many cases of (a) pre-term births, (b) stillbirths and (c) "
                               "maternal deaths"), [1])


class ParentalRightsCustody(unittest.TestCase):
    C299 = ("That Bill C-299 , in Clause 1, be amended by replacing line 14 on page 1 with the "
            "following: “paragraph, other than a parent who has been deprived of all parental "
            "rights in respect of the person referred to in that paragraph pursuant to a court order, "
            "to a minimum punishment of”")

    def test_the_kidnapping_amendment_places_no_area(self):
        self.assertEqual(areas(self.C299), [])
        lk = amendtext.Lookup("ok", refs=["41-1", "479"], texts=[amendtext.entry(
            "Commons division 479 (41-1)", "amendment", "commons-41-1-479", "https://example.org",
            self.C299, self.C299, purpose_chars=amendtext.OPERATIVE_CHARS)])
        res, labels = amendtext.match(lk, EN, WL)
        self.assertIsNone(amendtext.gated(lk, labels, EN, WL, result=res))

    def test_speech_wording_is_vetoed_too(self):
        self.assertEqual(areas("The second amendment would exclude from the exemption anyone "
                               "deprived by a court of all parental rights."), [])

    def test_parental_rights_still_match(self):
        self.assertEqual(areas("A bill to protect parental rights in education"), [6])
        # Norway's child-welfare removals stay ours (UPR, 2026).
        self.assertEqual(areas("Use drastic steps such as out-of-home child placements and "
                               "deprivation of parental rights only as a last resort"), [6])

    def test_the_stored_division_is_corrected(self):
        self.assertEqual(ca_store.removed_areas(41, 1, "C-299"), {6})


class IrishAgencyNoise(unittest.TestCase):
    """The Irish agency readers' two noise rows (PR #279)."""

    def test_breastfeeding_week_is_not_abortion(self):
        self.assertEqual(areas("The week-long programme will also feature online talks covering "
                               "breastfeeding confidence, breastfeeding a child with Down syndrome, "
                               "and guidance on pumping and bottle introduction."), [])

    def test_down_syndrome_still_matches(self):
        self.assertEqual(areas("prenatal screening for Down syndrome"), [1])
        self.assertEqual(areas("Down's syndrome and termination"), [1])

    def test_art_awards_are_not_home_education(self):
        self.assertEqual(areas("The competition is open to all primary school, special school, and "
                               "home-schooled pupils in Ireland"), [])
        self.assertEqual(areas("fourth-grade students (of any age) and home school learners who are "
                               "10 years old"), [])

    def test_home_education_still_matches(self):
        self.assertEqual(areas("what requirements must be met for home-schooled pupils to be eligible "
                               "to sit SQA exams"), [6])
        self.assertEqual(areas("Provide Government funding, resource grant & guidance for "
                               "home-schooled children"), [6])


class Version(unittest.TestCase):
    def test_version(self):
        self.assertIn(EN.version, ("1.30", "1.31", "1.32"))


class DownSyndromeTierTwo(unittest.TestCase):
    """v1.31 (Christopher, 20 October 2026): "Move Down syndrome to tier 2"."""

    def test_down_syndrome_is_tier_two(self):
        res = filt.filter_item(EN, WL, "Funding for Down syndrome support services", title="")
        self.assertIn(1, res.issue_areas)
        self.assertEqual(res.tier, 2)

    def test_disability_selective_abortion_still_tier_one(self):
        res = filt.filter_item(EN, WL, "Abortion on the ground of Down's syndrome up to birth", title="")
        self.assertEqual(res.tier, 1)
