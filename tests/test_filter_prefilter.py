"""The keyword filter's literal pre-check (src/filter._Term) never changes an answer."""
import glob
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import filter as filt  # noqa: E402

TEXTS = [
    "The Assisted Dying Bill was debated; assisted suicide and euthanasia came up.",
    "Ungeborenen Leben, assistierte Selbsttötung, aborto, eutanásia, CARE and care pathways.",
    "self-ID, MAiD, maid, conversion practices, puberty blockers, Relationships and Sex Education (RSE).",
]


class PrefilterTests(unittest.TestCase):
    def test_every_taxonomy_term_answers_as_its_regex_does(self):
        checked = 0
        for path in sorted(glob.glob(os.path.join(ROOT, "config", "taxonomy*.yaml"))):
            tax = filt.load_taxonomy(path)
            for tiers in tax.terms.values():
                for compiled in tiers.values():
                    for term, pattern, cs, _g, _v in compiled:
                        texts = TEXTS + [str(term), str(term).replace("*", "en"), str(term).lower()]
                        for text in texts:
                            text = text if cs else filt._norm(text)
                            self.assertEqual(bool(pattern.search(text)), bool(pattern.regex.search(text)),
                                             (path, term, text))
                        checked += 1
        self.assertGreater(checked, 100)

    def test_a_term_still_matches_and_misses(self):
        pattern, cs = filt._compile_term("assisted suicide")
        self.assertFalse(cs)
        self.assertTrue(pattern.search("on assisted suicide now"))
        self.assertIsNone(pattern.search("assisted suicides"))
        stem, _ = filt._compile_term("ungeborene* Leben")
        self.assertTrue(stem.search("das ungeborenen leben"))
        self.assertEqual(pattern.pattern, pattern.regex.pattern)


if __name__ == "__main__":
    unittest.main()
