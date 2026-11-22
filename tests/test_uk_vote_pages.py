"""The partner vote trackers are gone; every edition keeps a vote page.

23 October 2026: Chris, "Remove the partner vote trackers. The old pages
should fall away." The old mp-votes.html, msp-votes.html, ms-votes.html,
mla-votes.html and the old eu-votes.html (signed verdicts only) are not built,
committed or redirected; Westminster, Holyrood, the Senedd and the Assembly
have pages on the shared template (src/uk_vote_pages.py), the EU's
eu-votes.html is the shared template's, and automatic verdicts are the
fallback, labelled.
"""

import glob
import json
import os
import re
import sqlite3
import sys
import tempfile
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import country_site  # noqa: E402
from src import country_votes as cv  # noqa: E402
from src import db  # noqa: E402
from src import home_page  # noqa: E402
from src import partner  # noqa: E402
from src import uk_vote_pages as uvp  # noqa: E402

SITE = os.path.join(ROOT, "partner_site")
REMOVED_PAGES = ("mp-votes.html", "msp-votes.html", "ms-votes.html", "mla-votes.html")
REMOVED_TOOLS = ("make_vote_tracker.py", "make_msp_votes.py", "make_devolved_votes.py",
                 "make_eu_tracker.py")
AUTO = {"side": "no", "automatic": True, "basis": "rules", "confidence": "high",
        "reason": "Our settled position on assisted dying."}


def store():
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    db.init_db(conn)
    return conn


def _code_lines(path):
    """A job's or workflow's lines that are not comments."""
    with open(path, encoding="utf-8") as handle:
        return [ln for ln in handle if not ln.lstrip().startswith("#")]


class WestminsterTests(unittest.TestCase):
    def setUp(self):
        self.conn = store()
        self.conn.executemany("INSERT INTO members (id, name, party, seat, house, current_mp, current_peer) "
                              "VALUES (?,?,?,?,?,?,?)", [
                                  (1, "Ann Ally", "Labour", "Seatown", "Commons", 1, 0),
                                  (2, "Bob Other", "Conservative", "Elsewhere", "Commons", 1, 0),
                                  (3, "Lord Peer", "Crossbench", "Life peer", "Lords", 0, 1)])
        self.conn.execute("INSERT INTO member_party VALUES (2, 'Reform UK', '2025-01-01', NULL)")
        rows = [(1, "2026-09-11", "vote", "div:c100:no", "Voted No: A Bill: Second Reading", "[2]"),
                (2, "2026-09-11", "vote", "div:c100:aye", "Voted Aye: A Bill: Second Reading", "[2]"),
                (3, "2026-09-12", "vote", "div:l50:aye", "Voted Content: A Bill: Lords", "[2]"),
                (1, "2026-09-13", "vote", "div:c101:aye", "Voted Aye: Migration motion", "[11]")]
        self.conn.executemany("INSERT INTO mp_events (member_id, date, kind, ref, line, areas) "
                              "VALUES (?,?,?,?,?,?)", rows)
        self.conn.commit()
        self.cfg = tempfile.mkdtemp()
        with open(os.path.join(self.cfg, "vote_tracker.yaml"), "w") as h:
            h.write("divisions:\n  - id: 100\n    signed_off: false\n    meaning_aye: Backed the Bill.\n"
                    "    meaning_no: Voted to stop it.\n")

    def build(self):
        with mock.patch.object(uvp, "_verdicts", return_value={"c100": AUTO}):
            return uvp.build(self.conn, "uk", "2026-10-23", config_dir=self.cfg)

    def test_divisions_on_our_ground_newest_first_migration_hidden(self):
        data = self.build()
        self.assertEqual([d["k"] for d in data["divisions"]], ["l50", "c100"])
        self.assertEqual(data["chambers"], ["House of Commons", "House of Lords"])
        lords = data["divisions"][0]
        self.assertEqual(data["words"][lords["p"][0][1]], "Content")
        self.assertEqual(lords["u"], "https://votes.parliament.uk/Votes/Lords/Division/50")

    def test_an_unsigned_vote_carries_the_automatic_verdict_labelled(self):
        d = self.build()["divisions"][1]
        self.assertEqual(d["reading"], {"state": cv.AWAITING})
        self.assertTrue(d["v"]["auto"])
        self.assertEqual(d["v"]["s"], "no")
        names = {i: m[0] for i, m in enumerate(self.build()["members"])}
        self.assertEqual([names[i] for i in d["wu"]], ["Ann Ally"])
        self.assertEqual([names[i] for i in d["wa"]], ["Bob Other"])
        self.assertEqual(d["tk"], "Aye: Backed the Bill. No: Voted to stop it.")
        page = cv.render_page(self.build())
        self.assertIn("AUTOMATIC VERDICT, NOT SIGNED OFF", page)
        self.assertIn('<a href="/">Tracker</a>', page)         # the UK edition is the site's root

    def test_party_on_the_day_from_the_dated_spells(self):
        data = self.build()
        d = data["divisions"][1]
        bob = next(p for p in d["p"] if data["members"][p[0]][0] == "Bob Other")
        self.assertEqual(data["groups"][bob[2]], "Reform UK")
        self.assertTrue(data["bases"][bob[3]].startswith("on the day"))


class UkReadingTests(unittest.TestCase):

    def test_an_unscored_signed_division_is_evidence_only(self):
        # Chris, 28 October 2026: phones in schools are followed but not scored.
        self.assertEqual(uvp._uk_reading({"signed_off": True, "our_side": "unscored"})["state"],
                         cv.EVIDENCE_ONLY)
        self.assertEqual(uvp._uk_reading({"signed_off": True, "our_side": "aye"})["yea"], 2)


class DevolvedTests(unittest.TestCase):
    def test_the_senedd_page_drops_a_struck_division_and_keeps_the_rest(self):
        conn = store()
        conn.executemany("INSERT INTO sd_members (person_id, name, party, captured_at) VALUES (?,?,?,?)",
                         [("p1", "Mair Member", "Plaid Cymru", "2026-01-01")])
        conn.executemany("INSERT INTO sd_divisions (key, dated, title, total_for, total_against, areas, "
                         "first_seen, last_seen) VALUES (?,?,?,?,?,?,?,?)", [
                             ("D1", "2026-09-01", "Assisted dying LCM", 30, 20, "[2]", "x", "x"),
                             ("D2", "2026-09-02", "Struck motion", 30, 20, "[2]", "x", "x"),
                             ("D3", "2026-09-03", "Rugby", 30, 20, "[]", "x", "x")])
        conn.executemany("INSERT INTO sd_votes VALUES (?,?,?,?)",
                         [("D1", "99", "Mair Member", "For"), ("D2", "99", "Mair Member", "Against")])
        conn.commit()
        cfg = tempfile.mkdtemp()
        with open(os.path.join(cfg, "senedd_votes.yaml"), "w") as h:
            h.write("divisions:\n  - key: D2\n    not_ours: true\n")
        data = uvp.build(conn, "sd", "2026-10-23", config_dir=cfg)
        self.assertEqual([d["k"] for d in data["divisions"]], ["D1"])
        self.assertEqual(data["divisions"][0]["y"], 30)
        self.assertEqual(data["members"][0][:2], ["Mair Member", "Plaid Cymru"])
        self.assertEqual(data["labels"], ["For", "Against"])


class RemovedTrackersTests(unittest.TestCase):
    """No job builds or commits the removed pages; nothing redirects them."""

    def test_the_old_tools_templates_and_pages_are_gone(self):
        for name in REMOVED_TOOLS:
            self.assertFalse(os.path.exists(os.path.join(ROOT, "tools", name)), name)
        for name in ("vote-tracker.html", "msp-votes.html", "devolved-votes.html", "eu-votes.html"):
            self.assertFalse(os.path.exists(os.path.join(ROOT, "templates", name)), name)
        for name in REMOVED_PAGES + ("eu-votes.html",):
            self.assertFalse(os.path.exists(os.path.join(ROOT, "docs", name)), name)
        for name in REMOVED_PAGES:
            self.assertFalse(os.path.exists(os.path.join(SITE, name)), name)

    def test_no_job_or_workflow_builds_or_commits_them(self):
        paths = (glob.glob(os.path.join(ROOT, "jobs", "*.sh"))
                 + glob.glob(os.path.join(ROOT, ".github", "workflows", "*.yml"))
                 + [os.path.join(ROOT, "run_monday.py"), os.path.join(ROOT, "run_weekly.py")])
        for path in paths:
            code = "".join(_code_lines(path))
            for name in REMOVED_PAGES + REMOVED_TOOLS + ("docs/eu-votes.html",):
                self.assertNotIn(name, code, "{0} names {1}".format(os.path.basename(path), name))
            with open(path, encoding="utf-8") as handle:
                for line in handle:
                    if line.startswith("# mini_run: commit"):
                        for name in REMOVED_PAGES:
                            self.assertNotIn(name, line, path)

    def test_the_new_pages_are_built_and_committed(self):
        with open(os.path.join(ROOT, "run_monday.py"), encoding="utf-8") as h:
            self.assertIn('"--country", "uk"', h.read())
        for job, page in (("sp-weekly", "sp-votes.html"), ("sd-weekly", "sd-votes.html"),
                          ("ni-weekly", "ni-votes.html")):
            with open(os.path.join(ROOT, "jobs", job + ".sh"), encoding="utf-8") as h:
                src = h.read()
            self.assertIn("# mini_run: commit partner_site/" + page, src)
            self.assertIn("tools/make_country_votes.py --country " + page[:2], src)
            with open(os.path.join(ROOT, ".github", "workflows", job + ".yml"), encoding="utf-8") as h:
                self.assertIn("partner_site/" + page, h.read())

    def test_vercel_json_has_no_redirect_for_a_removed_page(self):
        # Chris: "The old pages should fall away" -- every removed address 404s.
        conf = json.loads(partner.vercel_json())
        sources = [r["source"] for r in conf["redirects"]]
        for name in REMOVED_PAGES + ("eu-votes.html",):
            self.assertNotIn("/" + name, sources)
        with open(os.path.join(SITE, "vercel.json"), encoding="utf-8") as h:
            self.assertNotIn("votes.html", h.read())

    def test_no_page_source_links_a_removed_page(self):
        # A link is a quoted or slash-led address; prose about the removal is not.
        pattern = re.compile(r"[\"'/=](mp|msp|ms|mla)-votes\.html")
        for sub in ("src", "tools", "templates"):
            for path in glob.glob(os.path.join(ROOT, sub, "**", "*.*"), recursive=True):
                if not path.endswith((".py", ".html", ".js")):
                    continue
                with open(path, encoding="utf-8") as h:
                    for n, line in enumerate(h, 1):
                        code = line.split("#", 1)[0] if path.endswith(".py") else line
                        if pattern.search(code):
                            self.fail("{0}:{1} links a removed page".format(path, n))


class EveryEditionHasAVotePageTests(unittest.TestCase):
    """Every edition's sidebar "How did they vote?" opens a page the site has."""

    def test_the_uk_sidebar(self):
        # Politician Profiles took the link's place (23 October 2026); the UK's
        # vote pages stay, each linked from the profiles.
        tool = home_page.TOOLS[0]
        self.assertEqual(tool[1:3], ("Politician Profiles", "/politicians.html"))
        for code in uvp.CODES:
            self.assertTrue(os.path.exists(os.path.join(SITE, uvp.page_name(code))), code)

    def test_every_country_edition(self):
        for code in country_site.codes():
            href = next(t[2] for t in country_site.edition(code)["tools"] if t[1] == "How did they vote?")
            name = href.lstrip("/")
            self.assertTrue(os.path.exists(os.path.join(SITE, name)), (code, href))
            m = re.match(r"^([a-z]+)-votes\.html$", name)
            if m:   # rebuilt every week by make_country_votes, or by the edition's own tool
                self.assertIn(m.group(1), cv.TIMELINE_COUNTRIES, code)

    def test_the_eu_page_is_the_shared_template(self):
        self.assertIn("eu", cv.COUNTRIES)
        self.assertNotIn("eu", cv.ADAPTED)       # OWN_TOOL until 23 October 2026
        with open(os.path.join(SITE, "eu-votes.html"), encoding="utf-8") as h:
            self.assertIn("const DATA = {", h.read())

    def test_the_partner_index_links_the_new_pages(self):
        site = tempfile.mkdtemp()
        for name in ("sp-votes.html", "sd-votes.html", "ni-votes.html", "eu-votes.html"):
            open(os.path.join(site, name), "w").close()
        nav = partner.vote_pages_nav(site)
        for name in ("sp-votes.html", "sd-votes.html", "ni-votes.html", "eu-votes.html"):
            self.assertIn('href="/{0}"'.format(name), nav)
        for name in REMOVED_PAGES:
            self.assertNotIn(name, nav)


if __name__ == "__main__":
    unittest.main()
