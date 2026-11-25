"""Every ffmpeg (and yt-dlp) call closes stdin (23 November 2026).

ffmpeg reads the keyboard unless told not to. A Mini job started from a
terminal runs as a background process group under tools/timelimit.pl, so
the terminal stops it on that read and even a subprocess timeout never
fires: the 02:07 deploy of 23 November sat stopped in tools/pack_thumbs.py
until its hour ran out. Under launchd there is no terminal, so only manual
runs showed it.
"""
import glob
import os
import re
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CALL = re.compile(r"subprocess\.(?:run|Popen|check_output|check_call)\(")


def calls(text):
    """Each subprocess call's text, up to its matching closing bracket."""
    for m in CALL.finditer(text):
        depth, i = 0, m.end() - 1
        while i < len(text):
            depth += {"(": 1, ")": -1}.get(text[i], 0)
            if depth == 0:
                break
            i += 1
        yield text[m.start():i + 1]


class FfmpegStdinTests(unittest.TestCase):
    def test_media_tool_calls_close_stdin(self):
        files = glob.glob(os.path.join(ROOT, "src", "**", "*.py"), recursive=True) + \
            glob.glob(os.path.join(ROOT, "tools", "*.py"))
        checked, missing = 0, []
        for path in files:
            text = open(path, encoding="utf-8").read()
            if not re.search(r"ffmpeg|yt_dlp|yt-dlp", text):
                continue
            for call in calls(text):
                checked += 1
                if "stdin=subprocess.DEVNULL" not in call:
                    missing.append("{0}: {1}".format(os.path.relpath(path, ROOT), call.splitlines()[0][:90]))
        self.assertGreater(checked, 5)
        self.assertEqual(missing, [], "subprocess calls in media modules without stdin=subprocess.DEVNULL")

    def test_pack_thumbs_passes_nostdin(self):
        text = open(os.path.join(ROOT, "tools", "pack_thumbs.py"), encoding="utf-8").read()
        self.assertIn('"-nostdin"', text)


if __name__ == "__main__":
    unittest.main()
