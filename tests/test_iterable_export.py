"""The weekly Iterable export (tools/iterable_export.py): no browser here, the
export and the postcode lookup are stood in for."""
import json
import os
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))

import iterable_export as ie  # noqa: E402
import pressure_map as pm  # noqa: E402


def _fake_export(rows="email,geolocations\na@x.org,{}\n", seen=None, asked=None):
    def exporter(folder, list_id, headless, fields=ie.FIELDS, name="export.csv"):
        if asked is not None:
            asked.append((list_id, fields))
        if seen is not None:
            seen.append(folder)
        path = os.path.join(folder, name)
        with open(path, "w") as fh:
            fh.write(rows if name == "export.csv" else "email\na@x.org\n")
        return path
    return exporter


class IterableExportTests(unittest.TestCase):
    def setUp(self):
        os.environ["ITERABLE_LIST_ID"] = "123"
        self.out = os.path.join(tempfile.mkdtemp(), "seats.csv")
        self.sent = []

    def test_sign_in_pages_are_recognised(self):
        self.assertFalse(ie.signed_out("https://app.eu.iterable.com/segmentation?emailListId=1"))
        self.assertTrue(ie.signed_out("https://app.eu.iterable.com/login?next=%2Fsegmentation"))
        self.assertTrue(ie.signed_out("https://accounts.google.com/o/oauth2"))

    def test_an_export_without_geolocations_is_refused(self):
        path = os.path.join(tempfile.mkdtemp(), "e.csv")
        with open(path, "w") as fh:
            fh.write("userId,email\n,a@x.org\n")
        with self.assertRaises(ValueError):
            ie.check_header(path)

    def test_the_guard(self):
        self.assertIsNone(ie.guard(300000, 0))
        self.assertIsNone(ie.guard(330000, 300000))
        self.assertIn("moved", ie.guard(200000, 300000))
        self.assertIsNone(ie.guard(200000, 300000, force=True))
        self.assertIn("incomplete", ie.guard(5000, 0, force=True))

    def test_a_good_run_writes_counts_dms_and_deletes_the_export(self):
        folders = []
        rc = ie.run("2026-11-28", send=self.sent.append, exporter=_fake_export(seen=folders),
                    counter=lambda paths, col, log, mark_paths=None: ({"Hull East": 150000, "Leeds Central": 180000}, 12),
                    out=self.out, log=lambda *_: None)
        self.assertEqual(rc, 0)
        self.assertEqual(sum(pm.supporters(self.out).values()), 330000)
        self.assertFalse(os.path.exists(folders[0]))
        self.assertIn("330,000 supporters in 2 seats", self.sent[0])

    def test_the_marketable_list_is_exported_as_emails_only_and_counted(self):
        os.environ["ITERABLE_MARKETABLE_LIST_ID"] = "456"
        asked, marks = [], []

        def counter(paths, col, log, mark_paths=None):
            marks.append([os.path.basename(m) for m in mark_paths])
            return {"Hull East": 150000, "Leeds Central": 180000}, 0, {"Hull East": 100000, "Leeds Central": 120000}
        try:
            rc = ie.run("2026-11-28", send=self.sent.append, exporter=_fake_export(asked=asked), counter=counter,
                        out=self.out, log=lambda *_: None)
        finally:
            del os.environ["ITERABLE_MARKETABLE_LIST_ID"]
        self.assertEqual(rc, 0)
        self.assertEqual(asked, [("123", ("email", "geolocations")), ("456", ("email",))])
        self.assertEqual(marks, [["marketable.csv"]])
        self.assertEqual(pm.split(self.out)[pm.norm_seat("Hull East")], (150000, 100000, 50000, False))
        self.assertIn("220,000 of them marketable", self.sent[0])

    def test_without_a_marketable_list_marketable_stays_unknown(self):
        os.environ.pop("ITERABLE_MARKETABLE_LIST_ID", None)
        asked = []
        rc = ie.run("2026-11-28", send=self.sent.append, exporter=_fake_export(asked=asked),
                    counter=lambda paths, col, log, mark_paths=None: ({"Hull East": 150000}, 0, None),
                    out=self.out, log=lambda *_: None)
        self.assertEqual(rc, 0)
        self.assertEqual(len(asked), 1)
        self.assertEqual(pm.split(self.out)[pm.norm_seat("Hull East")], (150000, None, None, False))

    def test_a_big_drop_keeps_last_weeks_map(self):
        pm.store({"Hull East": 330000}, "old", "2026-11-21", self.out)
        rc = ie.run("2026-11-28", send=self.sent.append, exporter=_fake_export(),
                    counter=lambda paths, col, log, mark_paths=None: ({"Hull East": 150000}, 0), out=self.out, log=lambda *_: None)
        self.assertEqual(rc, 1)
        self.assertEqual(sum(pm.supporters(self.out).values()), 330000)
        self.assertIn("not refreshed", self.sent[0])

    def test_signed_out_is_a_gap_that_changes_nothing(self):
        folders = []

        def exporter(folder, list_id, headless):
            folders.append(folder)
            raise ie.SignedOut("https://app.eu.iterable.com/login")
        rc = ie.run("2026-11-28", send=self.sent.append, exporter=exporter, out=self.out, log=lambda *_: None)
        self.assertEqual(rc, 3)
        self.assertFalse(os.path.exists(self.out))
        self.assertFalse(os.path.exists(folders[0]))
        self.assertIn("--sign-in", self.sent[0])

    def test_the_session_is_saved_owner_only_and_put_back(self):
        path = os.path.join(tempfile.mkdtemp(), "session.json")

        class Ctx:
            added = []

            def storage_state(self, path):
                with open(path, "w") as fh:
                    json.dump({"cookies": [{"name": "s", "value": "v", "domain": "app.eu.iterable.com",
                                            "path": "/"}], "origins": []}, fh)

            def add_cookies(self, cookies):
                self.added += cookies
        ie.save_state(Ctx(), path)
        self.assertEqual(os.stat(path).st_mode & 0o777, 0o600)
        ctx = Ctx()
        self.assertTrue(ie.load_state(ctx, path))
        self.assertEqual(ctx.added[0]["domain"], "app.eu.iterable.com")
        self.assertFalse(ie.load_state(Ctx(), path + ".missing"))

    def test_no_password_is_ever_handled(self):
        src = open(os.path.join(ROOT, "tools", "iterable_export.py"), encoding="utf-8").read().lower()
        for word in ("pass-cli", "password=", ".fill(", "keychain"):
            self.assertNotIn(word, src)


class JobTests(unittest.TestCase):
    def test_the_job_reads_the_list_ids_from_the_runner_env(self):
        """mini_run sources ~/runner/env without exporting it and runs the job
        as a child (the 23 November 2026 run failed: ITERABLE_LIST_ID not set)."""
        import subprocess
        d = tempfile.mkdtemp()
        for sub in ("jobs", "tools", "runner"):
            os.makedirs(os.path.join(d, sub))
        with open(os.path.join(ROOT, "jobs", "pressure-map.sh")) as fh:
            job = fh.read()
        with open(os.path.join(d, "jobs", "pressure-map.sh"), "w") as fh:
            fh.write(job)
        with open(os.path.join(d, "tools", "iterable_export.py"), "w") as fh:
            fh.write("import os\nprint(os.environ.get('ITERABLE_LIST_ID'), os.environ.get('ITERABLE_MARKETABLE_LIST_ID'))\n")
        with open(os.path.join(d, "runner", "env"), "w") as fh:
            fh.write("# comment\nITERABLE_LIST_ID=11\nITERABLE_MARKETABLE_LIST_ID=22\n")
        env = {k: v for k, v in os.environ.items() if not k.startswith("ITERABLE_")}
        env["RUNNER"] = os.path.join(d, "runner")
        run = lambda e: subprocess.run(["bash", "jobs/pressure-map.sh"], cwd=d, env=e, capture_output=True, text=True).stdout.strip()
        self.assertEqual(run(env), "11 22")
        self.assertEqual(run(dict(env, ITERABLE_LIST_ID="9")), "9 22")         # a set value wins


if __name__ == "__main__":
    unittest.main()
