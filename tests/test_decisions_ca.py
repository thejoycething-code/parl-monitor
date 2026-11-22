"""Canada's decisions log (config/decisions-ca.yaml), its schema and where it renders.

Chris, 22 October 2026: "draft the decisions log". Germany's log
(config/decisions-de.yaml) is the model: the same schema read by
src/decisions.py, rendered as "Decisions needed" in the edition
(tools/ca_monitor.py, as tools/de_monitor.py) and on the country staff home
(src/country_home.decisions_section). No network: stores built in memory.
"""

import datetime
import importlib.util
import json
import os
import re
import sqlite3
import sys
import tempfile
import unittest

import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import country_home as ch  # noqa: E402
from src import db, decisions, home_page  # noqa: E402

CA_LOG = os.path.join(ROOT, "config", "decisions-ca.yaml")
DE_LOG = os.path.join(ROOT, "config", "decisions-de.yaml")
# The schema as config/decisions-de.yaml's header documents it.
KEYS = {"id", "decision", "about", "owner", "decide_by", "opened", "status", "decided_on", "outcome"}
TODAY = "2026-10-26"


def _load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(ROOT, "tools", name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


cam = _load("ca_monitor")


def _date(v):
    return v if isinstance(v, datetime.date) else datetime.date.fromisoformat(str(v))


def _blocks(text):
    """The raw text of each entry, keyed by id, comments included."""
    parts = re.split(r"\n  - id: ", text)
    return {p.split("\n", 1)[0].strip(): p for p in parts[1:]}


class SchemaTests(unittest.TestCase):
    """The same schema as Germany's, and every entry traceable to the record."""

    @classmethod
    def setUpClass(cls):
        with open(CA_LOG, encoding="utf-8") as h:
            cls.text = h.read()
        cls.log = decisions.load(CA_LOG)

    def test_it_is_marked_confirmed_by_chris(self):
        self.assertTrue(self.text.startswith("# CONFIRMED by Chris 22 October 2026"))

    def test_it_loads_through_the_shared_module(self):
        self.assertGreater(len(self.log), 0)

    def test_keys_are_the_german_logs(self):
        with open(DE_LOG, encoding="utf-8") as h:
            de = yaml.safe_load(h)["decisions"]
        de_keys = set().union(*(set(d) for d in de))
        # Germany's log carries draft entries for review (23 October 2026),
        # which may add the review keys (src/decisions.DRAFT_KEYS).
        self.assertTrue(de_keys <= KEYS | set(decisions.DRAFT_KEYS), de_keys - KEYS)
        for d in self.log:
            self.assertTrue(set(d) <= KEYS, (d["id"], set(d) - KEYS))
            for k in ("id", "decision", "about", "owner", "decide_by", "opened", "status"):
                self.assertIn(k, d, (d["id"], k))

    def test_ids_are_unique(self):
        ids = [d["id"] for d in self.log]
        self.assertEqual(len(ids), len(set(ids)))

    def test_status_and_dates(self):
        for d in self.log:
            self.assertIn(d["status"], ("open", "decided"), d["id"])
            _date(d["opened"])
            if d["decide_by"] is not None:
                _date(d["decide_by"])
            if d["status"] == "decided":
                self.assertTrue(d.get("outcome"), d["id"])
                self.assertGreaterEqual(_date(d["decided_on"]), _date(d["opened"]), d["id"])
                self.assertEqual(d["owner"], "Christopher", d["id"])
            else:
                self.assertNotIn("decided_on", d, d["id"])
                self.assertNotIn("outcome", d, d["id"])

    def test_nothing_is_dated_after_the_draft(self):
        cut = datetime.date(2026, 10, 28)   # Chris answered the open ones on 28 October
        for d in self.log:
            for k in ("opened", "decided_on", "decide_by"):
                if d.get(k) is not None and k != "decide_by":
                    self.assertLessEqual(_date(d[k]), cut, (d["id"], k))

    def test_every_entry_cites_its_source(self):
        """Never a decision the record does not show: each entry names it."""
        blocks = _blocks(self.text)
        self.assertEqual(set(blocks), {d["id"] for d in self.log})
        for i, block in blocks.items():
            self.assertRegex(block, r"Source:|# AWAITING CHRIS\. Source:|# Answered 28 October 2026\. Source:", i)

    def test_open_entries_say_who_they_await(self):
        blocks = _blocks(self.text)
        for d in self.log:
            if d["status"] != "open":
                continue
            if d["owner"] == "Christopher":
                self.assertIn("AWAITING CHRIS", blocks[d["id"]], d["id"])
            else:
                self.assertIsNone(d["owner"], d["id"])
                self.assertIn("UNASSIGNED", blocks[d["id"]], d["id"])

    def test_no_invented_deadline(self):
        """The record sets no decide-by date for any Canadian question."""
        for d in self.log:
            self.assertIsNone(d["decide_by"], d["id"])

    def test_no_reading_value_reaches_the_edition(self):
        """The edition never states a direction (tools/ca_monitor.py, NO
        VERDICTS): the rendered words carry no stance value; the stance files
        hold those."""
        value = re.compile(r"(?<![\w-])[+-][12](?![\w-])|\+\+|(?<![\w-])--(?![\w-])")
        for d in self.log:
            for k in ("decision", "outcome"):
                self.assertIsNone(value.search(d.get(k) or ""), (d["id"], k))

    def test_abouts_are_distinct(self):
        abouts = [d["about"].lower() for d in self.log]
        self.assertEqual(len(abouts), len(set(abouts)))
        self.assertTrue(all(len(a) >= 4 for a in abouts))


def _store():
    conn = db.init_db(sqlite3.connect(":memory:"))
    conn.row_factory = sqlite3.Row
    conn.execute("INSERT INTO ca_bills (bill_key, parliament, session, number, long_title, status, "
                 "areas, introduced_at) VALUES ('45-1/C-218', 45, 1, 'C-218', "
                 "'An Act to amend the Criminal Code (medical assistance in dying)', 'Bill defeated', "
                 "'[2]', '2025-06-20')")
    return conn


def _petition(conn, pid, prayer, why):
    conn.execute("INSERT INTO ca_petitions (petition_id, presented_number, kind, presented, prayer, "
                 "mp_person_id, mp_name, signatures, areas, tier, triage_score, why_it_matters) "
                 "VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                 (pid, pid, "Paper petition", "2026-10-21", prayer, "1", "A Member", 30,
                  json.dumps([2]), 1, 3, why))


class EditionTests(unittest.TestCase):
    """As the German edition: Decisions needed closes the countdown's blocks,
    just before Reference, from Canada's OWN log."""

    def test_it_uses_its_own_log(self):
        self.assertTrue(cam.DECISIONS.endswith("decisions-ca.yaml"))

    def test_the_block_renders_before_reference(self):
        text = cam.render_edition(_store(), TODAY)
        self.assertIn("## Decisions needed", text)
        self.assertLess(text.index("## Decisions needed"), text.index("## Reference"))
        self.assertLess(text.index("## Reference"), text.index("### Top lines"))
        self.assertEqual(text.count("## Decisions needed"), 1)
        self.assertIn("Is CitizenGO's line against a residential-school", text)
        self.assertIn("so the RIDR report vote on C-9 can be scored (Chris, decisions page", text)

    def test_the_classic_edition_puts_it_under_top_lines(self):
        text = cam.render_classic(_store(), TODAY)
        self.assertLess(text.index("## Top lines"), text.index("## Decisions needed"))
        self.assertLess(text.index("## Decisions needed"), text.index("## Dates that matter"))

    def test_a_recent_decision_shows_and_an_old_one_does_not(self):
        text = cam.render_edition(_store(), TODAY)
        self.assertIn("raise MAiD to tier 1", text)                   # 20 October: shown
        self.assertNotIn("No CanLII key for now", text)               # 2 October: gone

    def test_an_unlogged_open_decision_is_listed(self):
        conn = _store()
        _petition(conn, "451-09001", "We call on the Government to fund palliative care",
                  "Whether to back this drive is still an open decision.")
        _petition(conn, "451-09002", "We call on the Government to amend Bill S-228",
                  "Whether S-228 is ours is still an open decision.")
        text = cam.render_edition(conn, TODAY)
        self.assertIn("not yet logged in config/decisions.yaml", text)
        self.assertIn("- We call on the Government to fund palliative care", text)
        self.assertNotIn("- We call on the Government to amend Bill S-228", text)   # logged: watchlist-review

    def test_a_broken_log_says_so_rather_than_rendering_nothing(self):
        old = cam.DECISIONS
        with tempfile.TemporaryDirectory() as tmp:
            cam.DECISIONS = os.path.join(tmp, "decisions-ca.yaml")
            try:
                with open(cam.DECISIONS, "w", encoding="utf-8") as fh:
                    fh.write("decisions:\n  - id: x\n")          # no `decision:`
                self.assertIn("could not be read", cam.decisions_block(TODAY, []) or "")
                with open(cam.DECISIONS, "w", encoding="utf-8") as fh:
                    fh.write("decisions: [\n")                    # not YAML
                self.assertIn("could not be read", cam.decisions_block(TODAY, []) or "")
            finally:
                cam.DECISIONS = old


class StaffEditionPageTests(unittest.TestCase):
    """The staff site shows the block where it shows Germany's: on the
    country's edition page (country_site.edition_page), which renders the
    edition's Markdown. The home page carries no Decisions card for any
    edition (Christopher, 20 October 2026: "Decisions needed comes off the
    home page"; src/home_page.SKIP)."""

    def test_the_edition_page_carries_the_block(self):
        from src import country_site
        markdown = cam.render_edition(_store(), TODAY)
        page = country_site.edition_page("ca", markdown, TODAY)
        self.assertIn("Decisions needed", page)
        self.assertIn("residential-school", page)
        self.assertIn("decisions needed", home_page.SKIP)


class StaffHomeTests(unittest.TestCase):
    """The Canada staff home's section, from the shipped log (built for the
    home's report like every country's; the home itself skips it)."""

    def test_the_card(self):
        sec, note = ch.decisions_section("ca", datetime.date.fromisoformat(TODAY), [])
        self.assertIsNone(note)
        page = home_page._decisions(sec)
        self.assertIn("From config/decisions-ca.yaml: who decides, and by when", page)
        self.assertNotIn("no decide-by date set", page)     # every entry answered, 28 October
        self.assertIn("Decided 20 Oct", page)
        self.assertIn("Decided 28 Oct", page)
        self.assertNotIn("no date set; no date set", page)

    def test_a_dated_entry_still_counts_down(self):
        with tempfile.TemporaryDirectory() as tmp:
            with open(os.path.join(tmp, "decisions-ca.yaml"), "w", encoding="utf-8") as h:
                h.write("decisions:\n  - id: a\n    decision: Who reads it?\n    owner: Christopher\n"
                        "    decide_by: 2026-10-31\n    status: open\n")
            sec, _ = ch.decisions_section("ca", datetime.date.fromisoformat(TODAY), [], tmp)
        self.assertIn("Who reads it? Owner: Christopher; decide by 31 Oct; 5 days left.",
                      home_page._decisions(sec))


if __name__ == "__main__":
    unittest.main()
