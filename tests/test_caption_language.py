"""Whisper's language is pinned to the chamber's languages; the EU and UN captions default to English
(Chris, 5 December 2026: "EU and UN subs should default to English", after Whisper heard an English speech in the
European Parliament as Welsh)."""

import unittest

from src import alignclip
from src import file_clips as fc


class FakeModel:
    def __init__(self, probs):
        self.probs = probs

    def detect_language(self, audio=None):
        return self.probs[0][0], self.probs[0][1], self.probs


class Pinned(unittest.TestCase):

    def setUp(self):
        self._audio = alignclip._audio
        alignclip._audio = lambda path: None

    def tearDown(self):
        alignclip._audio = self._audio

    def test_never_a_language_outside_the_chambers(self):
        welsh_first = FakeModel([("cy", 0.6), ("en", 0.3), ("de", 0.1)])
        eu = fc.sources()["eu"]
        self.assertEqual(alignclip.pinned(welsh_first, "x.wav", eu["language"], eu["captions"]), ("en", "transcribe"))
        self.assertEqual(alignclip.pinned(welsh_first, "x.wav", ["cy", "en"]), ("cy", "transcribe"))   # the Senedd

    def test_one_language_is_not_asked_for(self):
        self.assertEqual(alignclip.pinned(None, "x.wav", "es"), ("es", "transcribe"))

    def test_another_language_is_translated_for_english_captions(self):
        german = FakeModel([("de", 0.9), ("en", 0.05)])
        self.assertEqual(alignclip.pinned(german, "x.wav", fc.sources()["un"]["language"] + ["de"], "en"),
                         ("de", "translate"))
        self.assertEqual(alignclip.pinned(german, "x.wav", ["de", "fr", "it"], "fr"), ("de", "transcribe"))

    def test_no_chamber_detects_freely(self):
        for cc, entry in fc.sources().items():
            if isinstance(entry, dict) and ("language" in entry):
                self.assertIsNotNone(entry["language"], cc)


class Asked(unittest.TestCase):

    def test_captions_in(self):
        self.assertEqual(fc.captions_asked("clip McAllister on 24 November, European Parliament, captions in German"),
                         "de")
        self.assertIsNone(fc.captions_asked("clip McAllister on 24 November, European Parliament"))
        req = fc.with_brand({"settings": fc.settings("gb-sct", fc.sources()["gb-sct"])}, "subtitles in French")
        self.assertEqual((req["settings"]["captions"], req["settings"]["whisper_model"]), ("fr", "small"))

    def test_eu_and_un_settings(self):
        for cc in ("eu", "un"):
            got = fc.settings(cc, fc.sources()[cc])
            self.assertEqual(got["captions"], "en")
            self.assertEqual(got["whisper_model"], "small")       # the English-only model can't translate


if __name__ == "__main__":
    unittest.main()
