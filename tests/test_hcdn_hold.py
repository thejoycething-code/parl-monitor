"""The HCDN hold (src/hcdn_hold.py, 25 November 2026): while every hcdn.gob.ar
host answers with a bot challenge, the Argentina weekly and the day sweep ask
none of them, and the hold lapses by itself."""

import io
import os
import sqlite3
import sys
import tempfile
import unittest
import urllib.error
from contextlib import redirect_stdout

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src import hcdn_hold as H  # noqa: E402

PAGE = "<!DOCTYPE html><html><head><title>Just a moment...</title></head></html>"


class Opener:
    def __init__(self, exc=None):
        self.exc, self.asked = exc, []

    def open(self, req, timeout=None):
        self.asked.append(req.full_url)
        raise self.exc


class HoldTests(unittest.TestCase):
    def setUp(self):
        self.path = os.path.join(tempfile.mkdtemp(), "hold.json")

    def test_a_cloudflare_page_is_a_challenge_and_a_plain_403_is_not(self):
        self.assertTrue(H.is_challenge(403, PAGE))
        self.assertTrue(H.is_challenge(403, "", {"cf-mitigated": "challenge"}))
        self.assertFalse(H.is_challenge(403, "Forbidden"))
        self.assertFalse(H.is_challenge(200, PAGE))

    def test_a_challenge_holds_and_lapses_after_hold_days(self):
        exc = urllib.error.HTTPError(H.CHECK_URL, 403, "Forbidden", {}, io.BytesIO(PAGE.encode()))
        opener = Opener(exc)
        self.assertEqual(H.check("2026-11-28", opener, self.path), (403, True))
        self.assertEqual(opener.asked, [H.CHECK_URL])
        self.assertTrue(H.held("2026-11-28", self.path))
        self.assertTrue(H.held("2026-12-05", self.path))
        self.assertFalse(H.held("2026-12-08", self.path))

    def test_a_plain_refusal_holds_too_and_the_home_page_is_asked(self):
        exc = urllib.error.HTTPError(H.CHECK_URL, 403, "Forbidden", {}, io.BytesIO(b"Forbidden"))
        self.assertEqual(H.check("2026-12-05", Opener(exc), self.path), (403, True))
        self.assertTrue(H.held("2026-12-05", self.path))
        self.assertFalse(H.CHECK_URL.endswith("robots.txt"))

    def test_an_answer_without_a_challenge_lifts_it(self):
        H.record(403, True, "2026-11-28", self.path)
        H.record(200, False, "2026-12-05", self.path)
        self.assertFalse(H.held("2026-12-05", self.path))

    def test_silence_leaves_the_file_alone(self):
        self.assertEqual(H.check("2026-11-28", Opener(OSError("timed out")), self.path), (0, False))
        self.assertFalse(os.path.exists(self.path))
        self.assertFalse(H.held("2026-11-28", self.path))


class StepsTests(unittest.TestCase):
    def test_no_hcdn_asks_wikipedia_only_when_the_roster_is_due(self):
        import ar_rollcalls as arr
        from unittest import mock
        conn = sqlite3.connect(":memory:")
        with mock.patch.object(arr, "roster_due", return_value=None), \
                mock.patch.object(arr, "pull_diputados_fallback") as wiki, redirect_stdout(io.StringIO()):
            self.assertEqual(arr.skip_hcdn(conn, object(), "2026-11-28"), 0)
            wiki.assert_not_called()
        with mock.patch.object(arr, "roster_due", return_value="stale"), \
                mock.patch.object(arr, "pull_diputados_fallback") as wiki, redirect_stdout(io.StringIO()):
            self.assertEqual(arr.skip_hcdn(conn, object(), "2026-11-28"), 0)
            wiki.assert_called_once()

    def test_the_day_sweep_asks_nothing_while_held(self):
        from unittest import mock
        from src import day_sweep_sources as D

        class NoClient:
            def __getattr__(self, name):
                raise AssertionError("asked " + name)
        with mock.patch.object(H, "held", return_value=True):
            self.assertEqual(D.AR.collect(None, NoClient(), "2026-11-27", "2026-11-28", log=lambda *_: None), 0)

    def test_the_weekly_holds_every_hcdn_step(self):
        job = open(os.path.join(ROOT, "jobs", "ar-weekly.sh"), encoding="utf-8").read()
        self.assertEqual(job.count("python3 -m src.hcdn_hold"), 2)
        self.assertIn('hold=(--no-hcdn)', job)
        self.assertIn("ar-hcdn-actas: held", job)
        # the JGM step reads the Jefatura's list (not hcdn) and never falls back
        # to the Chamber's index while held (15 December 2026)
        self.assertIn('if [ "${HCDN_HELD:-}" = "true" ] || [ "${HCDN_ON_GITHUB:-}" = "true" ]; then jgm_args+=(--no-hcdn); fi', job)
        self.assertIn("NEED_REGISTER=false", job)


if __name__ == "__main__":
    unittest.main()
