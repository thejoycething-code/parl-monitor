"""The allies' connector: what it may read and how its text is cleaned (src/ally_policy.py),
and the ca_* to cgo_* campaign table rename (src/db.py)."""

import sqlite3
import unittest

from src import ally_policy as ap
from src import db


class AllowedTables(unittest.TestCase):
    def test_money_and_campaign_tables_denied(self):
        for name in ("campaign_performance", "fundraising_series", "cgo_campaigns", "cgo_member_state",
                     "ca_campaigns", "ca_predictions", "brief_narratives", "target_asks",
                     "response_drafts", "judge_verdicts", "publish_log", "source_runs", "_profiles",
                     "_tables", "looker_campaigns", "api_spend"):
            self.assertFalse(ap.allowed(name, ["x"]), name)

    def test_parliament_tables_allowed(self):
        for name, cols in (("members", ["id", "name"]), ("ca_divisions", ["division_key", "yeas"]),
                           ("ca_bills", ["bill_key", "title"]), ("us_votes", ["person_id", "position"]),
                           ("de_judgments", ["rapporteur"]), ("at_items", ["eurovoc"]),
                           ("stance", ["ref", "stance"]), ("mp_events", ["member_id", "line"])):
            self.assertTrue(ap.allowed(name, cols), name)

    def test_a_money_column_denies_a_table_nobody_listed(self):
        self.assertFalse(ap.allowed("new_thing", ["id", "raised_eur"]))
        self.assertFalse(ap.allowed("seat_map", ["seat", "supporters"]))
        self.assertFalse(ap.allowed("x_report", ["donations_monthly"]))

    def test_public_money_about_politicians_kept(self):
        self.assertTrue(ap.allowed("mp_ads", ["spend_lower", "spend_upper"]))

    def test_public_counts_and_donations_kept(self):
        self.assertTrue(ap.allowed("eu_ecis", ["reg_num", "supporters", "prev_supporters"]))
        self.assertTrue(ap.allowed("ec_donations", ["donor", "value"]))

    def test_staff_owner_columns_hidden(self):
        self.assertTrue(ap.allowed("items", ["id", "title", "owner", "action_status"]))
        self.assertEqual(ap.hidden_columns(["id", "title", "owner", "action_status"]), ["owner", "action_status"])
        self.assertEqual(ap.hidden_columns(["id", "title"]), [])

    def test_no_canada_table_is_caught_by_the_campaign_names(self):
        for suffix in ("bills", "divisions", "members", "votes", "petitions", "speeches", "senators"):
            self.assertTrue(ap.allowed("ca_" + suffix, ["x"]), suffix)


class CleanText(unittest.TestCase):
    BRIEF = "\n".join([
        "# Jane Doe MP",
        "Labour; Commons, Somewhere.",
        "CitizenGO supporters in their seat: 443.",
        "Votes with us: 3.",
    ])
    TARGETS = "\n".join([
        "Ranked by the weight of their openings on these issues, then by our supporters in their seat. "
        "Record: votes with us / against us on them. Supporters per seat: not loaded yet (tools/pressure_map.py).",
        "",
        "| # | Member | Party | Seat | Our supporters | Record | On this bill | Why | Ask |",
        "|---|---|---|---|---|---|---|---|---|",
        "| 1 | Lord A | Con | Life peer | 1,204 | 3 / 4 |  | Mixed record. | drafted |",
    ])
    EDITION = "\n".join([
        "## Top lines",
        "- **[NOTE]** Recess.",
        "- **[ACT]** [Inquiry](https://example.org) (Deadline: 2026-09-07; Owner: Christopher)",
        "- **[WATCH]** A bill.",
    ])

    def test_brief_loses_supporter_counts(self):
        out = ap.clean_text(self.BRIEF)
        self.assertNotIn("supporters", out)
        self.assertIn("Votes with us: 3.", out)

    def test_targets_lose_supporter_and_ask_columns(self):
        out = ap.clean_text(self.TARGETS)
        self.assertNotIn("supporters", out.lower())
        self.assertNotIn("1,204", out)
        self.assertNotIn("drafted", out)
        self.assertIn("| # | Member | Party | Seat | Record | On this bill | Why |", out)
        self.assertIn("| 1 | Lord A | Con | Life peer | 3 / 4 |  | Mixed record. |", out)
        self.assertIn("Ranked by the weight of their openings on these issues.", out)

    def test_edition_loses_action_items_and_owners(self):
        out = ap.clean_text(self.EDITION)
        self.assertNotIn("[ACT]", out)
        self.assertNotIn("Owner", out)
        self.assertIn("[NOTE]", out)
        self.assertIn("[WATCH]", out)

    def test_profile_sets(self):
        self.assertFalse(ap.profile_allowed("uk-asks", "uk-asks/bill-1.md"))
        self.assertFalse(ap.profile_allowed("uk-responses", "uk-responses/index.md"))
        self.assertFalse(ap.profile_allowed("uk-targets", "uk-targets/outcomes.md"))
        self.assertTrue(ap.profile_allowed("uk-targets", "uk-targets/bill-4083.md"))
        self.assertTrue(ap.profile_allowed("uk-brief", "uk-brief/mps-1171.md"))
        self.assertTrue(ap.profile_allowed("de", "de/someone.md"))


class CampaignRename(unittest.TestCase):
    def _store(self):
        conn = sqlite3.connect(":memory:")
        conn.execute("CREATE TABLE ca_campaigns (slug TEXT PRIMARY KEY, area INTEGER, label TEXT, opened TEXT, note TEXT)")
        conn.execute("INSERT INTO ca_campaigns VALUES ('a', 1, 'A', '2026-01-01', NULL)")
        conn.execute("CREATE TABLE ca_divisions (division_key TEXT PRIMARY KEY)")   # Canada: untouched
        return conn

    def names(self, conn):
        return {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}

    def test_renames_and_leaves_canada_alone(self):
        conn = self._store()
        db._migrate_campaign_names(conn)
        self.assertIn("cgo_campaigns", self.names(conn))
        self.assertNotIn("ca_campaigns", self.names(conn))
        self.assertIn("ca_divisions", self.names(conn))
        self.assertEqual(conn.execute("SELECT slug FROM cgo_campaigns").fetchall(), [("a",)])

    def test_both_names_merge_without_overwriting(self):
        conn = self._store()
        conn.execute("CREATE TABLE cgo_campaigns (slug TEXT PRIMARY KEY, area INTEGER, label TEXT, opened TEXT, note TEXT)")
        conn.execute("INSERT INTO cgo_campaigns VALUES ('a', 1, 'newer', '2026-02-01', NULL)")
        conn.execute("INSERT INTO ca_campaigns VALUES ('b', 2, 'B', '2026-01-02', NULL)")
        db._migrate_campaign_names(conn)
        self.assertNotIn("ca_campaigns", self.names(conn))
        self.assertEqual(dict(conn.execute("SELECT slug, label FROM cgo_campaigns").fetchall()),
                         {"a": "newer", "b": "B"})

    def test_idempotent(self):
        conn = self._store()
        db._migrate_campaign_names(conn)
        db._migrate_campaign_names(conn)
        self.assertIn("cgo_campaigns", self.names(conn))


if __name__ == "__main__":
    unittest.main()
