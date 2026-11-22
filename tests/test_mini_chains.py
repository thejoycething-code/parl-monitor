"""Chained Mini jobs (13 November 2026, Chris: "Build all"): jobs/evening-chain.sh
and jobs/overnight-watch.sh run several jobs under one lock and publish once."""

import glob
import os
import plistlib
import re
import subprocess
import tempfile
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CHAINS = ("evening-chain", "overnight-watch")


def chain_members(job):
    src = open(os.path.join(ROOT, "jobs", job + ".sh"), encoding="utf-8").read()
    m = re.search(r"^# mini_run: chain (.+)$", src, re.M)
    return m.group(1).split() if m else []


def slots(job):
    path = os.path.join(ROOT, "ops", "launchd", "net.citizengo.parlmonitor.{0}.plist".format(job))
    if not os.path.exists(path):
        return set()
    with open(path, "rb") as fh:
        got = plistlib.load(fh).get("StartCalendarInterval") or []
    got = [got] if isinstance(got, dict) else got
    return {(s.get("Weekday"), s.get("Hour"), s.get("Minute")) for s in got}


class ChainTests(unittest.TestCase):
    def test_every_member_is_a_job_the_chain_runs(self):
        for chain in CHAINS:
            src = open(os.path.join(ROOT, "jobs", chain + ".sh"), encoding="utf-8").read()
            members = chain_members(chain)
            self.assertTrue(members, chain)
            for name in members:
                self.assertTrue(os.path.exists(os.path.join(ROOT, "jobs", name + ".sh")), name)
                self.assertRegex(src, r"member {0}\b".format(re.escape(name)))
            self.assertIn("MINI_CHAIN_DEFER=1", src)
            self.assertIn("env -u GITHUB_WORKFLOW", src)   # each member stamps its own name
            self.assertIn("python3 tools/raw_state.py --push", src)
            self.assertTrue(slots(chain), chain)

    def test_the_evening_chain_publishes_raw_then_store(self):
        src = open(os.path.join(ROOT, "jobs", "evening-chain.sh"), encoding="utf-8").read()
        self.assertLess(src.rindex("tools/raw_state.py --push"), src.rindex("tools/db_state.py --push"))
        self.assertNotIn("# mini_run: no-store", src)       # the day sweep needs the store

    def test_merged_slots_left_their_old_plists(self):
        self.assertFalse(any(h == 21 and m == 40 for _d, h, m in slots("vote-briefs-daily")))
        for job in ("day-sweep", "division-watch", "ie-division-watch"):
            self.assertFalse(any(h == 22 for _d, h, _m in slots(job)), job)
        for job in ("us-division-watch", "au-division-watch"):
            self.assertEqual(slots(job), set(), job)
        # and no chain slot collides with another Mini job
        for chain in CHAINS:
            mine = slots(chain)
            for path in glob.glob(os.path.join(ROOT, "ops", "launchd", "*.plist")):
                job = os.path.basename(path)[len("net.citizengo.parlmonitor."):-len(".plist")]
                if job != chain:
                    self.assertFalse(mine & slots(job), (chain, job))

    def test_a_failed_member_does_not_stop_the_rest(self):
        d = tempfile.mkdtemp()
        os.makedirs(os.path.join(d, "jobs"))
        os.makedirs(os.path.join(d, "tools"))
        src = open(os.path.join(ROOT, "jobs", "overnight-watch.sh"), encoding="utf-8").read()
        with open(os.path.join(d, "jobs", "overnight-watch.sh"), "w") as h:
            h.write(src.replace("python3 tools/raw_state.py --push", "echo PUBLISH"))
        with open(os.path.join(d, "jobs", "au-division-watch.sh"), "w") as h:
            h.write('echo "au defer=$MINI_CHAIN_DEFER wf=${GITHUB_WORKFLOW:-none}"; exit 2\n')
        with open(os.path.join(d, "jobs", "us-division-watch.sh"), "w") as h:
            h.write('echo "us ran"\n')
        out = subprocess.run(["bash", os.path.join(d, "jobs", "overnight-watch.sh")],
                             env={**os.environ, "CHAIN_WEEKDAY": "3", "GITHUB_WORKFLOW": "x"},
                             capture_output=True, text=True)
        self.assertEqual(out.returncode, 1)
        self.assertIn("au defer=1 wf=none", out.stdout)
        self.assertIn("us ran", out.stdout)
        self.assertIn("PUBLISH", out.stdout)
        self.assertIn("failed: au-division-watch", out.stdout)
        sat = subprocess.run(["bash", os.path.join(d, "jobs", "overnight-watch.sh")],
                             env={**os.environ, "CHAIN_WEEKDAY": "6"}, capture_output=True, text=True)
        self.assertNotIn("au defer", sat.stdout)             # no Australian watch on Saturdays
        self.assertEqual(sat.returncode, 0)


class DeferTests(unittest.TestCase):
    def test_raw_push_defers(self):
        import importlib.util
        spec = importlib.util.spec_from_file_location("rs_defer", os.path.join(ROOT, "tools", "raw_state.py"))
        rs = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(rs)
        lines = []
        with mock.patch.dict(os.environ, {"MINI_CHAIN_DEFER": "1"}), \
             mock.patch.object(rs, "local_folders", side_effect=AssertionError("read the folders")):
            self.assertEqual(rs.push(log=lines.append), 0)
        self.assertIn("deferred", lines[0])

    def test_store_push_stamps_and_defers(self):
        import importlib.util
        spec = importlib.util.spec_from_file_location("ds_defer", os.path.join(ROOT, "tools", "db_state.py"))
        ds = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(ds)
        stamped = []
        db = os.path.join(tempfile.mkdtemp(), "x.db")
        open(db, "w").close()
        with mock.patch.dict(os.environ, {"MINI_CHAIN_DEFER": "1", "GITHUB_WORKFLOW": "Day sweep"}), \
             mock.patch.multiple(ds, DB=db, stamp_heartbeat=lambda: stamped.append(1),
                                 check_lineage=mock.Mock(side_effect=AssertionError("published"))), \
             mock.patch("builtins.print"):
            self.assertEqual(ds.push(), 0)
        self.assertEqual(stamped, [1])


if __name__ == "__main__":
    unittest.main()
