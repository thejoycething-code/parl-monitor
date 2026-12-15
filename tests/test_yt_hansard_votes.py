"""Yukon's recorded votes read from Hansard (tools/yt_hansard_votes.py, 15
December 2026). The poll is the one of 16 November 2026 on Bill No. 11, cut
down; the members are the real ones of the 36th Legislature."""

import argparse
import gzip
import importlib.util
import os
import re
import sys
import tempfile
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db, prov_store as ps  # noqa: E402
from src.ingest import prov_yt_hansard as yh  # noqa: E402

spec = importlib.util.spec_from_file_location("yt_hansard_votes", os.path.join(ROOT, "tools", "yt_hansard_votes.py"))
yv = importlib.util.module_from_spec(spec)
spec.loader.exec_module(yv)

DAY = """Bill No. 11 — Yukon Firearms Act — Third Reading
Hon. Scott Kent: Bill No. 11 does not prevent it — it simply does not.
Bill No. 11 — Yukon Firearms Act — continued
Speaker: Division has been called.
Bells
Speaker: Clerk, please poll the House.
Hon. Currie Dixon: Agree.
Hon. Scott Kent: Agree.
1806 HANSARD Monday, November 16, 2026
Kate White: Disagree.
Justin Ziegler: Désaccord.
Debra-Leigh Reti: Agree.
Acting Deputy Clerk: Madam Speaker, the results are three yea, two nay.
Speaker: The yeas have it. I declare the motion carried.
Motion for Third Reading of Bill No. 11 agreed to
Motion No. 198 — Substance Use Health Emergency
Strategy recommendations
Clerk: Motion No. 198, standing in the name of Kate White.
Speaker: Clerk, please poll the House.
Hon. Currie Dixon: Disagree.
Kate White: Agree.
Justin Ziegler: Accord.
Clerk: Madam Speaker, the results are two yea, 1 nay.
Speaker: I declare the amendment carried.
Amendment to Motion No. 198 agreed to
"""
MEMBERS = (("currie-dixon", "Currie", "Dixon"), ("scott-kent", "Scott", "Kent"), ("kate-white", "Kate", "White"),
           ("justin-ziegler", "Justin", "Ziegler"), ("debra-leigh-reti", "Debra-Leigh", "Reti"))


class TheJob(unittest.TestCase):
    def test_every_one_off_the_backfill_runs_is_one_it_accepts(self):
        with open(os.path.join(ROOT, "jobs", "prov-backfill.sh"), encoding="utf-8") as handle:
            script = handle.read()
        accepted = set(re.search(r'case "\$\{ONE_OFF:-\}" in\s*([^)]*)\)', script).group(1).replace('""', "").split("|"))
        run = set(re.findall(r'"\$\{ONE_OFF:-\}" = "([a-z0-9-]+)"', script))
        self.assertIn("yt-hansard-votes", run)
        self.assertEqual(run - accepted, set())


class Polls(unittest.TestCase):
    def test_the_poll_the_count_and_the_question(self):
        bill, motion = yh.parse_polls(DAY)
        self.assertEqual((bill["yeas"], bill["nays"], bill["seq"], bill["bill_number"], bill["stage"], bill["result"]),
                         (3, 2, 1, "11", "Third Reading", "agreed to"))
        self.assertEqual(bill["yea_labels"], ["Hon. Currie Dixon", "Hon. Scott Kent", "Debra-Leigh Reti"])
        self.assertEqual(bill["nay_labels"], ["Kate White", "Justin Ziegler"])
        self.assertEqual(bill["question"], "Bill No. 11 — Yukon Firearms Act. Motion for Third Reading of Bill No. 11 agreed to")
        self.assertEqual((motion["yeas"], motion["nays"], motion["vote_on"], motion["bill_number"]), (2, 1, "amendment", None))
        self.assertEqual(motion["yea_labels"], ["Kate White", "Justin Ziegler"])
        self.assertTrue(motion["question"].startswith("Motion No. 198 — Substance Use Health Emergency Strategy rec"))

    def test_only_a_day_with_no_vote_record_is_stored(self):
        conn = db.init_db(db.connect(":memory:"))
        for key, given, sur in MEMBERS:
            conn.execute("INSERT INTO prov_members (prov, member_key, name, given, surname) VALUES ('yt',?,?,?,?)",
                         (key, given + " " + sur, given, sur))
            conn.execute("INSERT INTO prov_member_terms (prov, member_key, legislature, party, source) "
                         "VALUES ('yt',?,36,'Yukon Party','roster')", (key,))
        resolver = yh.resolver(argparse.Namespace(conn=conn))
        self.assertEqual(resolver.resolve("Debra-Leigh Reti", "2026-11-16", 36)[0], "debra-leigh-reti")
        with tempfile.TemporaryDirectory() as raw:
            folder = os.path.join(raw, "2026-11-25")
            os.makedirs(folder)
            for d in ("2026-11-05", "2026-11-16", "2026-11-17"):
                with gzip.open(os.path.join(folder, "prov-yt_hansard-yt-yt-36-1-%s.json.gz" % d), "wb") as h:
                    h.write(b"%PDF")
            ps.store_sitting(conn, "yt", "yt-36-1-2026-11-05", "2026-11-05", "vp.pdf#No.56", divisions=0)
            conn.execute("INSERT INTO prov_speech_sittings (sitting_key, prov, date, record_url) "
                         "VALUES ('yt-36-1-2026-11-16','yt','2026-11-16','h59.pdf'), "
                         "('yt-36-1-2026-11-05','yt','2026-11-05','h56.pdf')")
            with mock.patch.object(yv, "pdf_text", return_value=DAY):
                self.assertEqual(yv.run(conn, raw, log=lambda *_: None), (1, 2, 0))     # the 17th has no Hansard read
                self.assertEqual(yv.run(conn, raw, log=lambda *_: None), (0, 0, 0))
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM prov_votes WHERE member_key IS NULL").fetchone()[0], 0)
        self.assertEqual([tuple(r) for r in conn.execute("SELECT date, positions_ok, source_url FROM prov_divisions")],
                         [("2026-11-16", 1, "h59.pdf")] * 2)


if __name__ == "__main__":
    unittest.main()
