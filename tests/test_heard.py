"""Sittings heard on request (src/heard.py): queued once, answered at once, heard beside the clip lane, the
waiting tags handed back to James Bot's inbox, the words kept 30 days."""

import os
import shutil
import tempfile
import unittest
from unittest import mock

from src import heard


class Queue(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.started = []

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def ask(self, key="nb-2026-12-04", ts="1.1", seconds=7 * 3600):
        tag = {"channel": "C1", "ts": ts, "thread_ts": ts, "text": "clip Jill Green in the New Brunswick Legislature"}
        with self.assertRaises(heard.Queued) as e:
            heard.ask(key, {"url": "https://video.isilive.ca/x.mp4", "lang": "en"}, "the sitting of 4 December",
                      tag=tag, seconds=seconds, folder=self.tmp, start=lambda: self.started.append(1))
        return str(e.exception)

    def test_queued_once_and_answered_at_once(self):
        said = self.ask()
        self.assertIn("Queued: the sitting of 4 December has no captions", said)
        self.assertIn("minutes", said)
        self.ask(ts="2.2")
        jobs = heard.waiting(self.tmp)
        self.assertEqual(1, len(jobs))
        self.assertEqual(["1.1", "2.2"], [t["ts"] for t in jobs[0]["tags"]])
        self.assertEqual(2, len(self.started))

    def test_heard_then_handed_back(self):
        self.ask()
        dropped = []
        n = heard.run("ffmpeg", folder=self.tmp, hear_fn=lambda job: [(1.0, "Hello")], drop=dropped.append,
                      log=lambda *_a: None)
        self.assertEqual(1, n)
        self.assertEqual([(1.0, "Hello")], heard.words("nb-2026-12-04", self.tmp))
        self.assertEqual(["1.1"], [t["ts"] for t in dropped])
        self.assertEqual([], heard.waiting(self.tmp))

    def test_a_job_withdrawn_while_heard_does_not_stop_the_rest(self):
        self.ask()
        self.ask(key="nb-2026-12-05", ts="3.3")

        def hear(job):          # 22 December 2026: a scratch test removed its own job file while it was heard
            os.remove(os.path.join(self.tmp, "queue", "%s.json" % job["key"]))
            return [(1.0, "Hi")]
        n = heard.run("ffmpeg", folder=self.tmp, hear_fn=hear, drop=lambda t: None, log=lambda *_a: None)
        self.assertEqual(2, n)
        self.assertEqual([], heard.waiting(self.tmp))

    def test_a_failure_is_said_not_queued_again(self):
        self.ask()

        def refuse(job):
            raise OSError("refused")
        dropped = []
        heard.run("ffmpeg", folder=self.tmp, hear_fn=refuse, drop=dropped.append, log=lambda *_a: None)
        self.assertEqual(1, len(dropped))                  # the asker hears why, from the lane
        with self.assertRaises(ValueError) as e:
            heard.ask("nb-2026-12-04", {"url": "u"}, "the sitting of 4 December", folder=self.tmp,
                      start=lambda: None)
        self.assertNotIsInstance(e.exception, heard.Queued)
        self.assertIn("couldn't transcribe", str(e.exception))

    def test_kept_thirty_days(self):
        self.ask()
        heard.run("ffmpeg", folder=self.tmp, hear_fn=lambda job: [(1.0, "Hi")], drop=lambda t: None,
                  log=lambda *_a: None)
        p = heard.path_of("nb-2026-12-04", self.tmp)
        old = os.path.getmtime(p) - 31 * 86400
        os.utime(p, (old, old))
        self.assertEqual(1, heard.prune(self.tmp))
        self.assertIsNone(heard.words("nb-2026-12-04", self.tmp))


if __name__ == "__main__":
    unittest.main()


class YouTubeSound(unittest.TestCase):
    def test_yt_dlp_fetches_the_sound_and_ffmpeg_reads_the_file(self):
        """8 December 2026: the -g address answered ffmpeg 403, so yt-dlp downloads the sound itself."""
        import tempfile
        from unittest import mock
        from src import es_youtube as yt
        calls = []

        def run(args, timeout=300, lang=None):
            calls.append(args)
            out = args[args.index("-o") + 1].replace("%(ext)s", "webm")
            open(out, "w").close()
            return ""

        with tempfile.TemporaryDirectory() as d, mock.patch.object(yt, "_run", run), \
                mock.patch("subprocess.run") as sp:
            heard._audio({"youtube": "abcdefghijk"}, os.path.join(d, "sitting.wav"), "ffmpeg")
            self.assertNotIn("-g", calls[0])
            self.assertNotIn("-user_agent", sp.call_args[0][0])      # ffmpeg refuses it for a local file
            self.assertEqual(os.path.join(d, "source.webm"), sp.call_args[0][0][sp.call_args[0][0].index("-i") + 1])


class YouTubeRefusedOnce(unittest.TestCase):
    """22 December 2026: a whole download answered 403 went through minutes later."""

    def run_with(self, errors):
        calls = []

        def run(args, timeout=None):
            calls.append(args)
            if errors:
                raise OSError(errors.pop(0))
            open(args[3].replace("%(ext)s", "webm"), "w").close()

        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(heard, "RETRY_403", 0), \
                mock.patch("src.es_youtube._run", run), mock.patch.object(heard.subprocess, "run", lambda *a, **k: None):
            heard._audio({"youtube": "abc"}, os.path.join(tmp, "sitting.wav"), "ffmpeg")
        return calls

    def test_a_403_is_tried_once_more(self):
        self.assertEqual(2, len(self.run_with(["ERROR: unable to download video data: HTTP Error 403: Forbidden"])))

    def test_twice_refused_is_a_failure(self):
        with self.assertRaises(OSError):
            self.run_with(["ERROR: unable to download video data: HTTP Error 403: Forbidden"] * 2)

    def test_a_bot_check_is_never_retried(self):
        with self.assertRaises(OSError):
            self.run_with(["ERROR: [youtube] x: Sign in to confirm you're not a bot. HTTP Error 403"])


class SaysWhy(unittest.TestCase):          # 20 December 2026: Durango's sittings have captions, heard all the same
    def test_the_reason_given(self):
        import tempfile
        d = tempfile.mkdtemp()
        with self.assertRaises(heard.Queued) as got:
            heard.ask("yt-x", {"youtube": "x", "lang": "es"}, "the sitting", folder=d, start=lambda: None,
                      reason="has captions that miss the chair's handovers")
        self.assertIn("the sitting has captions that miss the chair's handovers, so", str(got.exception))
        with self.assertRaises(heard.Queued) as got:
            heard.ask("yt-y", {"youtube": "y", "lang": "es"}, "the sitting", folder=d, start=lambda: None)
        self.assertIn("the sitting has no captions, so", str(got.exception))
