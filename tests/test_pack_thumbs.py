"""tools/pack_thumbs.py tries earlier frames when the chosen one fails
(the 17 November Lords Health Bill pack). No network, no ffmpeg."""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from tools import pack_thumbs  # noqa: E402


class Frames(unittest.TestCase):
    def test_the_moment_then_earlier_ones(self):
        self.assertEqual(pack_thumbs.frames(8348), [8348, 600, 60])
        self.assertEqual(pack_thumbs.frames(300), [300, 60])
        self.assertEqual(pack_thumbs.frames(60), [60])

    def _run(self, fail_at):
        top = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, top, True)
        folder = os.path.join(top, "2026-11-17-health-bill")
        os.makedirs(folder)
        with open(os.path.join(folder, "pack.json"), "w", encoding="utf-8") as h:
            json.dump({"manifest": "https://example.invalid/index.m3u8"}, h)
        seen = []

        def fake(cmd, **kw):
            at = int(cmd[cmd.index("-ss") + 1])
            seen.append(at)
            if at in fail_at:
                raise subprocess.CalledProcessError(1, cmd)
            with open(cmd[-1], "wb") as h:
                h.write(b"jpg")

        with mock.patch.object(pack_thumbs.dp, "PACKS", top), \
                mock.patch.object(pack_thumbs, "ffmpeg", return_value="ffmpeg"), \
                mock.patch.object(pack_thumbs, "moment", return_value=8348), \
                mock.patch.object(pack_thumbs.subprocess, "run", side_effect=fake):
            pack_thumbs.main([])
        return seen, os.path.exists(os.path.join(folder, "thumb.jpg"))

    def test_a_failed_frame_falls_back_to_an_earlier_one(self):
        self.assertEqual(self._run({8348}), ([8348, 600], True))

    def test_all_failing_leaves_no_file(self):
        self.assertEqual(self._run({8348, 600, 60}), ([8348, 600, 60], False))

    def test_the_first_frame_that_works_is_the_only_try(self):
        self.assertEqual(self._run(set()), ([8348], True))


if __name__ == "__main__":
    unittest.main()
