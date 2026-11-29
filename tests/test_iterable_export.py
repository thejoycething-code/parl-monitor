"""The monthly Iterable snapshot (tools/iterable_export.py): the exports Chris
drops on the Mini are stood in for, and so is the postcode lookup."""
import os
import sys
import tempfile
import time
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))

import iterable_export as ie  # noqa: E402
import pressure_map as pm  # noqa: E402

COUNTS = {"Hull East": 150000, "Leeds Central": 180000}


def _counter(seen=None, marketable=None):
    def counter(paths, col, log, mark_paths=None):
        if seen is not None:
            seen.append(([os.path.basename(p) for p in paths], [os.path.basename(m) for m in mark_paths or []]))
        return COUNTS, 12, marketable
    return counter


class DropTests(unittest.TestCase):
    def setUp(self):
        self.drop = tempfile.mkdtemp()
        self.out = os.path.join(tempfile.mkdtemp(), "seats.csv")
        self.sent = []

    def put(self, name, text, age_days=0):
        path = os.path.join(self.drop, name)
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(text)
        if age_days:
            t = time.time() - age_days * 86400 - 60
            os.utime(path, (t, t))
        return path

    def run_it(self, **kw):
        kw.setdefault("counter", _counter())
        return ie.run("2026-12-05", send=self.sent.append, out=self.out, log=lambda *_: None, folder=self.drop, **kw)

    def test_exports_are_told_apart_by_their_columns(self):
        uk = self.put("list -- 12-05-26.csv", "email,geolocations\na@x.org,{}\n")
        mk = self.put("list -- 12-05-26 (1).csv", "userId,email\n,a@x.org\n")
        self.put("list -- 12-01-26.csv", "name,phone\nx,1\n")            # another list: left alone
        self.put("supporters.csv", "email,geolocations\na@x.org,{}\n")   # not Iterable's name: left alone
        self.assertEqual(ie.find_drop(self.drop), {"uk": uk, "marketable": mk})

    def test_the_newest_of_each_is_used(self):
        self.put("list -- 11-01-26.csv", "email,geolocations\n", age_days=30)
        new = self.put("list -- 12-05-26.csv", "email,geolocations\n")
        self.assertEqual(ie.find_drop(self.drop)["uk"], new)

    def test_nothing_dropped_does_nothing(self):
        self.assertEqual(self.run_it(), 0)
        self.assertFalse(os.path.exists(self.out))
        self.assertEqual(self.sent, [])

    def test_a_good_run_writes_counts_dms_and_deletes_both_exports(self):
        seen = []
        self.put("list -- 12-05-26.csv", "email,geolocations\na@x.org,{}\n")
        self.put("list -- 12-05-26 (1).csv", "email\na@x.org\n")
        rc = self.run_it(counter=_counter(seen, {"Hull East": 100000, "Leeds Central": 120000}))
        self.assertEqual(rc, 0)
        self.assertEqual(seen, [(["list -- 12-05-26.csv"], ["list -- 12-05-26 (1).csv"])])
        self.assertEqual(os.listdir(self.drop), [])
        self.assertEqual(sum(pm.supporters(self.out).values()), 330000)
        self.assertEqual(pm.split(self.out)[pm.norm_seat("Hull East")], (150000, 100000, 50000, False))
        self.assertIn("330,000 supporters in 2 seats", self.sent[0])
        self.assertIn("220,000 of them marketable", self.sent[0])

    def test_one_export_alone_waits_and_nudges_once_on_the_second_day(self):
        self.put("list -- 12-05-26.csv", "email,geolocations\na@x.org,{}\n")
        self.assertEqual(self.run_it(), 0)
        self.assertEqual(self.sent, [])
        self.assertEqual(len(os.listdir(self.drop)), 1)                 # kept for the other one
        self.assertEqual(self.run_it(now=time.time() + 2 * 86400), 0)
        self.assertIn("UK marketable", self.sent[0])
        self.assertEqual(self.run_it(now=time.time() + 3 * 86400), 0)
        self.assertEqual(len(self.sent), 1)

    def test_a_big_drop_keeps_the_last_snapshot_and_still_deletes_the_exports(self):
        pm.store({"Hull East": 600000}, "old", "2026-11-28", self.out)
        self.put("list -- 12-05-26.csv", "email,geolocations\na@x.org,{}\n")
        self.put("list -- 12-05-26 (1).csv", "email\na@x.org\n")
        self.assertEqual(self.run_it(), 1)
        self.assertEqual(sum(pm.supporters(self.out).values()), 600000)
        self.assertIn("not refreshed", self.sent[0])
        self.assertEqual(os.listdir(self.drop), [])

    def test_a_failed_count_still_deletes_the_exports(self):
        self.put("list -- 12-05-26.csv", "email,geolocations\na@x.org,{}\n")
        self.put("list -- 12-05-26 (1).csv", "email\na@x.org\n")

        def broken(*a, **k):
            raise RuntimeError("postcodes.io down")
        with self.assertRaises(RuntimeError):
            self.run_it(counter=broken)
        self.assertEqual(os.listdir(self.drop), [])
        self.assertFalse(os.path.exists(self.out))

    def test_the_guard(self):
        self.assertIsNone(ie.guard(300000, 0))
        self.assertIsNone(ie.guard(330000, 300000))
        self.assertIn("moved", ie.guard(200000, 300000))
        self.assertIsNone(ie.guard(200000, 300000, force=True))
        self.assertIn("incomplete", ie.guard(5000, 0, force=True))

    def test_no_browser_and_no_password(self):
        src = open(os.path.join(ROOT, "tools", "iterable_export.py"), encoding="utf-8").read().lower()
        for word in ("playwright", "pass-cli", "password=", ".fill(", "keychain", "session.json"):
            self.assertNotIn(word, src)


class JobTests(unittest.TestCase):
    def test_the_job_looks_every_day(self):
        with open(os.path.join(ROOT, "ops", "launchd", "net.citizengo.parlmonitor.pressure-map.plist")) as fh:
            plist = fh.read()
        self.assertIn("<dict><key>Hour</key><integer>8</integer><key>Minute</key><integer>10</integer></dict>", plist)
        self.assertNotIn("Weekday", plist)


if __name__ == "__main__":
    unittest.main()
