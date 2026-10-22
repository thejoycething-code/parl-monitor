"""Canada through the shared country tools (22 October 2026): src/ca_country_source.py
and campaign targets and outcomes (src/country_campaign.py) for "ca". No network."""

import os
import sys
import tempfile
import unittest

import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tests"))

from src import ca_country_source as cas  # noqa: E402
from src import country5ca  # noqa: E402
from src import country_campaign as camp  # noqa: E402
from test_ca_5ca import ENTRIES, store  # noqa: E402


def config_with(entries=ENTRIES):
    d = tempfile.mkdtemp()
    with open(os.path.join(d, "ca_stance.yaml"), "w", encoding="utf-8") as h:
        yaml.safe_dump({"divisions": list(entries.values()),
                        "bills": []}, h)
    return d


class SourceTests(unittest.TestCase):
    def setUp(self):
        self.conn = store()
        self.cfg = config_with()

    def test_canada_is_not_in_the_drafting_registry(self):
        # country5ca drafts and rewrites <cc>_stance.yaml every Sunday; Canada's is signed by hand.
        self.assertNotIn("ca", country5ca.SPECS)

    def test_load_gives_each_entry_its_chamber_and_the_stores_areas(self):
        divs, bills, _ = cas.load(self.cfg, self.conn)
        e = divs["commons-44-1-423"]
        self.assertEqual(e["chamber"], "commons")
        self.assertEqual(e["areas"], [2])
        self.assertEqual(bills, {})

    def test_positions_and_sides(self):
        ps = {p["member_id"]: p for p in cas.positions(self.conn, "commons-44-1-900")}
        self.assertEqual(ps["1"]["name"], "Ally Member")
        self.assertEqual((cas.side("Yea"), cas.side("Nay"), cas.side("Abstention"), cas.side("Paired")),
                         ("yea", "nay", "abstain", None))

    def test_roster_has_both_chambers_shape(self):
        rows = {r["member_id"]: r for r in cas.roster_rows(self.conn)}
        self.assertEqual(rows["2"]["chamber"], "commons")


class CampaignTests(unittest.TestCase):
    def setUp(self):
        self.conn = store()
        self.cfg = config_with()
        self.base = tempfile.mkdtemp()

    def test_canada_is_a_campaign_country(self):
        self.assertIn("ca", camp.COUNTRIES)
        self.assertEqual(camp.spec_of("ca").name, "Canada")

    def test_open_targets_outcome_and_score(self):
        c = camp.open_campaign(self.conn, "ca", 2, "ca-maid-test", config_dir=self.cfg,
                               base=self.base, today="2026-10-22")
        self.assertEqual((c["chamber"], c["state"]), ("commons", "placed"))
        self.assertEqual(c["readings"]["unconfirmed"], 0)
        cols = {r["member_id"]: r["column"] for r in c["snapshot"]}
        self.assertEqual(cols["1"], "++")
        self.assertEqual(cols["2"], "--")
        out = camp.record_outcome(c, self.conn, "commons-44-1-900", "yes", by="Test",
                                  config_dir=self.cfg, today="2026-10-22", base=self.base)
        self.assertEqual(out["basis"], "matches the confirmed reading")
        self.assertEqual(out["reading"], "CONFIRMED (signed in the stance file)")
        with self.assertRaises(ValueError):          # the signed reading says Yea is our side
            camp.record_outcome(c, self.conn, "commons-44-1-900", "no", by="Test",
                                config_dir=self.cfg, base=self.base)
        result = camp.score(c, self.conn)
        by_id = {r["member_id"]: r for r in result["rows"]}
        self.assertIn("1", by_id)
        self.assertIn("2", by_id)

    def test_a_signed_procedural_entry_is_not_waiting(self):
        entries = dict(ENTRIES)
        entries["commons-44-1-646"] = {"key": "commons-44-1-646", "placeable": False,
                                       "reason": "Procedure, not substance."}
        cfg = config_with(entries)
        ready = camp.readiness(camp.area_entries("ca", "commons", 2, cfg, self.conn))
        self.assertEqual(ready["unconfirmed"], 0)
        self.assertEqual(camp.reading_status(entries["commons-44-1-646"]), "procedural (confirmed)")


if __name__ == "__main__":
    unittest.main()
