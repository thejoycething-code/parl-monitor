"""Canada from Zenodo record 21502545: the survey (tools/ca_zenodo.py). No network."""

import io
import json
import os
import sys
import tarfile
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src import zenodo  # noqa: E402
import ca_zenodo  # noqa: E402


def archive(path, members):
    with tarfile.open(path, "w:gz") as tar:
        for name, body in members:
            info = tarfile.TarInfo(name)
            info.size = len(body)
            tar.addfile(info, io.BytesIO(body))


class SurveyTests(unittest.TestCase):
    def test_lists_counts_and_samples_per_parliament(self):
        with tempfile.TemporaryDirectory() as tmp:
            tar = os.path.join(tmp, "a.tar.gz")
            archive(tar, [("parliament_data/votes/35-1-001.txt", b"vote one"),
                          ("parliament_data/votes/35-1-002.txt", b"vote two"),
                          ("parliament_data/votes/35-1-002.pdf", b"%PDF"),
                          ("parliament_data/votes/40-2-010.txt", b"later"),
                          ("parliament_data/order-papers/36-1-5.txt", b"Q-1"),
                          ("parliament_data/debates/1994-01-17-1.txt", b"not wanted"),
                          ("parliament_data/votes/../../evil.txt", b"no")])
            out = os.path.join(tmp, "out")
            m = ca_zenodo.survey(tar, out=out, samples=1, log=lambda *a: None)
            self.assertEqual(m["votes"]["count"], 4)
            self.assertEqual(m["votes"]["sessions"], {"35-1": 3, "40-2": 1})
            self.assertEqual(m["order-papers"]["count"], 1)
            self.assertEqual(sorted(os.listdir(os.path.join(out, "samples", "votes"))),
                             ["35-1-001.txt", "40-2-010.txt"])
            self.assertFalse(os.path.exists(os.path.join(tmp, "evil.txt")))
            with open(os.path.join(out, "manifest.json")) as fh:
                self.assertIn(["35-1-002.pdf", 4], json.load(fh)["votes"]["files"])

    def test_member_names_are_never_paths(self):
        self.assertEqual(ca_zenodo.folder_of("x/votes/38-1-1.txt"), ("votes", "38-1-1.txt"))
        self.assertEqual(ca_zenodo.folder_of("votes/../x.txt"), (None, None))
        self.assertEqual(ca_zenodo.folder_of("bills/37-1-C-10.txt"), (None, None))

    def test_licence(self):
        rec = zenodo.Record("21502545", "t", None, None, "d", [], ["ogl-canada-2.0"])
        self.assertTrue(ca_zenodo.licence_ok(rec))
        rec.licences = ["cc-by-nc-4.0"]
        self.assertFalse(ca_zenodo.licence_ok(rec))


if __name__ == "__main__":
    unittest.main()
