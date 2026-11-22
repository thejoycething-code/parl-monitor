"""Issue pages: built 7 Sep 2026, removed 23 Oct 2026 (Christopher)."""

import datetime
import os
import sqlite3
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db, issuepages  # noqa: E402

TODAY = datetime.date(2026, 9, 7)


class RemovedTests(unittest.TestCase):
    """Christopher, 23 October 2026: the issue pages are removed from the UK
    and every country edition, and their old addresses go to the home."""

    def test_nothing_builds_or_links_them(self):
        src = open(os.path.join(ROOT, "run_monday.py"), encoding="utf-8").read()
        self.assertNotIn("_issuepages.build(", src)
        self.assertNotIn('href="/issues.html"', open(os.path.join(ROOT, "src", "partner.py"), encoding="utf-8").read())
        self.assertFalse(hasattr(issuepages, "build"))
        from src import home_page
        self.assertNotIn("/issues.html", [t[2] for t in home_page.TOOLS])

    def test_old_addresses_go_home(self):
        from src import partner
        got = dict(partner.ISSUE_REDIRECTS)
        self.assertEqual(got["/issues.html"], "/")
        self.assertEqual(got["/issue-:area.html"], "/")
        self.assertEqual(got["/:code/issue-:area.html"], "/:code/")
        self.assertEqual(got["/de-issue-:area.html"], "/de/")
        with open(os.path.join(ROOT, "partner_site", "vercel.json"), encoding="utf-8") as handle:
            self.assertEqual(handle.read(), partner.vercel_json())


class AreaParsingTests(unittest.TestCase):
    def test_both_shapes_the_store_uses(self):
        self.assertEqual(issuepages._areas("[2, 6]"), [2, 6])
        self.assertEqual(issuepages._areas("2,6"), [2, 6])
        self.assertEqual(issuepages._areas("2"), [2])
        self.assertEqual(issuepages._areas(None), [])
        self.assertEqual(issuepages._areas("[]"), [])


class MondayCommitsTheWholeSiteTests(unittest.TestCase):
    """2 Oct 2026. Monday built and deployed the front page, the archive and
    the devolved vote pages but committed only four named pages, so every
    Deploy tracker run (which ships the committed tree) restored the 17
    August front page. The commit must cover what the deploy ships."""

    def test_the_monday_commit_adds_all_of_partner_site(self):
        wf = open(os.path.join(ROOT, ".github", "workflows", "monday-publish.yml"),
                  encoding="utf-8").read()
        adds = [ln for ln in wf.splitlines() if ln.strip().startswith("git add ")
                and "editions/" in ln]
        self.assertTrue(adds)
        self.assertIn(" partner_site/", adds[0] + " ")
        self.assertRegex(adds[0], r"partner_site/(\s|$)")

    def test_the_monday_commit_no_longer_adds_the_old_public_tracker(self):
        """7 Oct 2026: make_vote_tracker wrote docs/mp-votes.html beside the
        partner copy, and the Monday commit added it. 23 October 2026: Chris, "Remove the partner vote trackers": the page and
        its builder are gone, so no job builds or commits it."""
        wf = open(os.path.join(ROOT, ".github", "workflows", "monday-publish.yml"),
                  encoding="utf-8").read()
        adds = [ln for ln in wf.splitlines() if ln.strip().startswith("git add ")
                and "editions/" in ln]
        self.assertNotIn("mp-votes.html", adds[0])

    def test_secrets_stay_out_of_the_commit(self):
        ignored = open(os.path.join(ROOT, ".gitignore"), encoding="utf-8").read()
        self.assertIn("partner_site/.vercel/", ignored)
        self.assertIn("partner_site/.env.local", ignored)


if __name__ == "__main__":
    unittest.main()
