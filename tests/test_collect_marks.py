"""Which jobs collect outside the writers' lock (tools/mini_run.sh step 0c).

A job marked `# mini_run: collect-outside-lock` collects in a lane on a copy
of the store and publishes only through its save. That is wrong for a job
that needs the published store to be the one it writes (14 November 2026):
- a GitHub half (tools/github_half.sh, `gh run`/`gh workflow`): GitHub
  publishes the store while the Mini "holds the lock", which a lane does not;
- a mid-job store pull (db_state --pull): it would replace the captured copy;
- the publishers of the edition, the chains, judges, own-lane, read-only and
  no-store jobs, and the table rebuilders.
"""

import glob
import os
import re
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MARK = "# mini_run: collect-outside-lock"
NEVER = {"monday-publish", "edition-publish", "sunday-pull", "store-compact",
         "votes-intern", "retag-backfill", "evening-chain", "overnight-watch",
         "division-watch", "vote-briefs-daily", "day-sweep", "ie-division-watch",
         "us-division-watch", "un-weekday"}
CLASHING = ("no-store", "chain", "score-outside-lock", "own-lane", "read-only", "build-only")


def marked():
    for path in sorted(glob.glob(os.path.join(ROOT, "jobs", "*.sh"))):
        with open(path, encoding="utf-8") as h:
            text = h.read()
        if re.search("^" + re.escape(MARK) + "$", text, re.M):
            yield os.path.basename(path)[:-3], text


class CollectMarksTests(unittest.TestCase):
    def test_the_first_two_and_the_weeklies_are_marked(self):
        names = {name for name, _ in marked()}
        for job in ("history-backfill", "ni-weekly", "fr-weekly", "prov-backfill"):
            self.assertIn(job, names)

    def test_no_marked_job_needs_the_published_store_to_be_its_own(self):
        for name, text in marked():
            with self.subTest(job=name):
                self.assertNotIn(name, NEVER)
                code = "\n".join(l for l in text.splitlines() if not l.lstrip().startswith("#"))
                self.assertNotIn("github_half", code)
                self.assertIsNone(re.search(r"\bgh (run|workflow)\b", code))
                self.assertIsNone(re.search(r"db_state\.py (--)?pull", code))
                for other in CLASHING:
                    self.assertIsNone(re.search(r"^# mini_run: {0}\b".format(other), text, re.M),
                                      other)


if __name__ == "__main__":
    unittest.main()
