"""config/watchlist-de.yaml, seeded 28 October 2026 for the German team to
prune: every entry is keyed, never matched as a word in German text."""

import os
import re
import sys
import unittest

import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import filter as filt  # noqa: E402
from src import latam  # noqa: E402

PATH = os.path.join(ROOT, "config", "watchlist-de.yaml")


class SeedTests(unittest.TestCase):
    def setUp(self):
        with open(PATH, encoding="utf-8") as fh:
            self.raw = yaml.safe_load(fh)

    def test_nothing_in_it_is_matched_as_a_word(self):
        wl = filt.load_watchlist(PATH)
        self.assertEqual(wl.entities, [])

    def test_every_entry_is_a_dip_or_poll_id_with_areas_and_a_reason(self):
        for section, pattern in (("vorgaenge", r"\d{6}"), ("votes", r"\d{4}")):
            for key, entry in self.raw[section].items():
                self.assertRegex(str(key), "^" + pattern + "$")
                self.assertTrue(entry["why"].strip(), key)
                self.assertTrue(entry["areas"], key)
                self.assertTrue(set(entry["areas"]) <= set(range(1, 14)), key)

    def test_no_entry_forces_a_hidden_area_into_an_edition(self):
        for section in ("vorgaenge", "votes"):
            for key, entry in self.raw[section].items():
                self.assertFalse(set(entry["areas"]) & set(latam.HIDDEN_AREAS), key)

    def test_vorgang_and_poll_ids_never_collide_once_merged(self):
        self.assertFalse(set(map(str, self.raw["vorgaenge"])) & set(map(str, self.raw["votes"])))
        self.assertEqual(len(latam.watchlist("de")),
                         len(self.raw["vorgaenge"]) + len(self.raw["votes"]))


if __name__ == "__main__":
    unittest.main()
