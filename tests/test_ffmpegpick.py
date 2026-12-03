"""Pick an ffmpeg with libass (22 Nov 2026: Homebrew's 9.0.2 has none)."""

import os
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src import ffmpegpick  # noqa: E402

FILTERS_WITH = " ... ass               V->V       Render ASS subtitles onto input video using the libass library.\n TS overlay  VV->V  Overlay"
FILTERS_WITHOUT = " TS overlay           VV->V      Overlay a video source on top of the input.\n ... scale  V->V  Scale"


class PickTests(unittest.TestCase):
    def test_the_bundle_wins_when_path_has_no_libass(self):
        with mock.patch.object(ffmpegpick, "candidates", return_value=["/opt/homebrew/bin/ffmpeg", "/bundle/ffmpeg"]):
            got = ffmpegpick.find_ffmpeg(check=lambda ff: ff == "/bundle/ffmpeg")
        self.assertEqual(got, "/bundle/ffmpeg")

    def test_path_wins_when_it_has_libass(self):
        with mock.patch.object(ffmpegpick, "candidates", return_value=["/usr/local/bin/ffmpeg", "/bundle/ffmpeg"]):
            self.assertEqual(ffmpegpick.find_ffmpeg(check=lambda ff: True), "/usr/local/bin/ffmpeg")

    def test_none_with_libass_falls_back_to_the_first(self):
        with mock.patch.object(ffmpegpick, "candidates", return_value=["/a", "/b"]):
            self.assertEqual(ffmpegpick.find_ffmpeg(check=lambda ff: False), "/a")
        with mock.patch.object(ffmpegpick, "candidates", return_value=[]):
            self.assertIsNone(ffmpegpick.find_ffmpeg())

    def test_the_filter_list_is_read_for_the_ass_filter_only(self):
        run = lambda out: mock.patch.object(ffmpegpick.subprocess, "run", return_value=mock.Mock(stdout=out))
        with run(FILTERS_WITH):
            self.assertTrue(ffmpegpick._has_libass("/x"))
        with run(FILTERS_WITHOUT):
            self.assertFalse(ffmpegpick._has_libass("/x"))


    def test_builds_outside_the_running_python_are_candidates(self):
        found = {"/Library/Frameworks/Python.framework/Versions/*/lib/python*/site-packages/imageio_ffmpeg/binaries/ffmpeg-*":
                 ["/Library/Frameworks/Python.framework/Versions/3.14/lib/python3.14/site-packages/imageio_ffmpeg/"
                  "binaries/ffmpeg-macos-aarch64-v7.1"]}
        with mock.patch.object(ffmpegpick.shutil, "which", return_value="/opt/homebrew/bin/ffmpeg"), \
                mock.patch.dict("sys.modules", {"imageio_ffmpeg": None}), \
                mock.patch.object(ffmpegpick.glob, "glob", side_effect=lambda p: found.get(p, [])), \
                mock.patch.object(ffmpegpick.os, "access", return_value=True):
            got = ffmpegpick.candidates()
        self.assertEqual(got[0], "/opt/homebrew/bin/ffmpeg")
        self.assertIn(found[list(found)[0]][0], got)


if __name__ == "__main__":
    unittest.main()
