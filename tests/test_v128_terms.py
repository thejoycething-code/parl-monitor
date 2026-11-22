"""English taxonomy v1.28 (19 October 2026): "forced conversion*" vetoed.

Raised by Greg in the Canada round 1 review: Catherine Fife's Ontario
speech on GO Transit fares (9 March 2020) said Metrolinx planned the "forced
conversion of parking spots" and was filed under freedom of religion. The
term now steps aside for parking, "conversion therapy" (Bill C-6's "forced
conversion therapy" is conversion practices, area 4) and "Indian Act" (a
Bill S-6 First Nations governance speech). Measured in docs/keyword-
taxonomy.md (area 8 notes).
"""

import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import filter as filt  # noqa: E402

EN = filt.load_taxonomy(os.path.join(ROOT, "config", "taxonomy.yaml"))
WL = filt.Watchlist(entities=[], bill_titles=[], act_shorts=[])


def hit(text):
    res = filt.filter_item(EN, WL, text, title="")
    return res.issue_areas, set(res.matched_terms)


class ForcedConversion(unittest.TestCase):
    def test_version(self):
        self.assertIn(EN.version, ("1.28", "1.29", "1.30", "1.31", "1.32"))

    def test_the_go_transit_speech_is_not_freedom_of_religion(self):
        areas, terms = hit("You shouldn't be cancelling the double-fare discount for GO riders who also "
                           "take the TTC. The Globe and Mail reported that Metrolinx is planning on "
                           "forced conversion of parking spots to for-profit.")
        self.assertNotIn("forced conversion*", terms)
        self.assertNotIn(8, areas)

    def test_forced_conversion_therapy_is_not_area_8(self):
        _, terms = hit("The bill prohibits forced conversion therapy for minors, as well as the "
                       "advertising and marketing of conversion therapy.")
        self.assertNotIn("forced conversion*", terms)

    def test_the_indian_act_governance_speech_is_not_area_8(self):
        _, terms = hit("To make matters even worse, this forced conversion will apply not only to the "
                       "240 bands that hold Indian Act elections.")
        self.assertNotIn("forced conversion*", terms)

    def test_religious_forced_conversion_still_matches(self):
        for text in ("Coptic women and girls are victims of abductions, forced conversions to Islam "
                     "and forced marriages.",
                     "Maria Shahbaz, a 13-year-old, suffered abduction, forced marriage and forced "
                     "conversion.",
                     "Kashmiri Pandit Hindus were under threat of forced conversion by the Mughal "
                     "emperor Aurangzeb."):
            areas, terms = hit(text)
            self.assertIn("forced conversion*", terms, text)
            self.assertIn(8, areas, text)


if __name__ == "__main__":
    unittest.main()
