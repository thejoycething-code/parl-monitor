"""The project-wide robots.txt switch (Chris, 7 December 2026, 10:14:
"Ignore all robots.txt for this project"). config/robots.yaml obey: false is
the default; PARL_OBEY_ROBOTS=1 turns compliance back on. robots.txt is still
read for its Crawl-delay, and an owner's written scope still refuses."""

import os
import tempfile
import unittest

from src import prov_fetch, robots_guard
from src.http import RobotsRefused

ROBOTS = "User-agent: *\nDisallow: /\nCrawl-delay: 7\n"


class FakeClient:
    user_agent = "CitizenGO-ParlMonitor/1.0"
    throttle = 0.0

    def __init__(self):
        self.asked, self.delays = [], {}

    def get_text(self, url, feed, slug, *a, **k):
        self.asked.append(url)
        if url.endswith("/robots.txt"):
            return ROBOTS
        return "page"

    def set_host_throttle(self, host, seconds):
        self.delays[host] = seconds

    def add_redirect_guard(self, guard):
        pass


class Switch(unittest.TestCase):
    def setUp(self):
        self.cache = tempfile.mkdtemp()

    def guard(self, client):
        return robots_guard.GuardedClient(client, "test", log=lambda *a, **k: None,
                                          permissions=(), scopes=None,
                                          robots_cache_dir=None)

    def test_config_default_is_ignore(self):
        os.environ.pop("PARL_OBEY_ROBOTS", None)
        self.assertFalse(prov_fetch.obey_robots())

    def test_env_turns_it_back_on(self):
        os.environ["PARL_OBEY_ROBOTS"] = "1"
        self.assertTrue(prov_fetch.obey_robots())
        os.environ["PARL_OBEY_ROBOTS"] = "0"
        self.assertFalse(prov_fetch.obey_robots())

    def test_config_file_obey_true(self):
        os.environ.pop("PARL_OBEY_ROBOTS", None)
        path = os.path.join(self.cache, "robots.yaml")
        with open(path, "w") as fh:
            fh.write("obey: true\n")
        self.assertTrue(prov_fetch.obey_robots(path))

    def test_ignored_fetches_but_keeps_crawl_delay(self):
        os.environ["PARL_OBEY_ROBOTS"] = "0"
        c = FakeClient()
        g = self.guard(c)
        self.assertEqual(g.get_text("https://example.org/page", "test", "p"), "page")
        self.assertIn("https://example.org/robots.txt", c.asked)
        self.assertGreaterEqual(c.delays.get("example.org", 0), 7)
        self.assertEqual(g.disallows_for_us("https://example.org/page"), [])

    def test_obeyed_refuses(self):
        os.environ["PARL_OBEY_ROBOTS"] = "1"
        g = self.guard(FakeClient())
        with self.assertRaises(RobotsRefused):
            g.get_text("https://example.org/page", "test", "p")

    def test_owner_scope_still_refuses(self):
        os.environ["PARL_OBEY_ROBOTS"] = "0"
        g = self.guard(FakeClient())
        with self.assertRaises(RobotsRefused):
            g.get_text("https://www.nrsr.sk/web/Default.aspx", "test", "p")


if __name__ == "__main__":
    unittest.main()
