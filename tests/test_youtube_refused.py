"""YouTube refusing captions (429, 6-7 December 2026): any YouTube chamber's sitting is heard on the Mini
instead, so by-name requests still succeed (src/es_youtube.py)."""

import datetime
import subprocess
import tempfile
import unittest

from src import es_youtube as yt


def done(stderr="", rc=0):
    return subprocess.CompletedProcess([], rc, "", stderr)


class CaptionsTests(unittest.TestCase):

    def test_429_is_refused_not_empty(self):
        with tempfile.TemporaryDirectory() as d, self.assertRaises(yt.CaptionsRefused):
            yt.captions("abc", "fr", d, run=lambda args: done(
                "WARNING: [youtube] abc: Unable to download video subtitles for 'fr': HTTP Error 429: Too Many Requests"))

    def test_no_captions_is_empty(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual([], yt.captions("abc", "fr", d, run=lambda args: done("")))


class FallbackTests(unittest.TestCase):
    WORDS = [(n * 0.5, w) for n, w in enumerate(
        ("la parole est à monsieur dupont merci madame la présidente " + "nous voulons protéger la famille " * 30
         + "la parole est à madame durant").split())]

    def run_speeches(self, hear):
        def refused(video, lang, folder):
            raise yt.CaptionsRefused("429")
        return yt.speeches("be-wal", datetime.date(2026, 12, 2), "Jean Dupont",
                           list_fn=lambda ch: [("v1", "Séance plénière du 02/12/2026 à 14:00")],
                           captions_fn=refused, hear=hear)

    def test_heard_when_refused(self):
        asked = []
        got = self.run_speeches(lambda video, title: asked.append(video) or self.WORDS)
        self.assertEqual(["v1"], asked)
        self.assertTrue(got and got[0]["video"] == "v1")

    def test_refusal_raised_without_a_hearer(self):
        with self.assertRaises(yt.CaptionsRefused):
            self.run_speeches(None)


if __name__ == "__main__":
    unittest.main()
