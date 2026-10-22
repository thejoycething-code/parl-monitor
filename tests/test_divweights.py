"""Division weights: a signed division counts 2 or 1, set by a person (2026-10-22)."""

import os
import sqlite3
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src import divweights as dw, stance, trackerledger as tl  # noqa: E402

CFG = {"divisions": [
    {"id": 1022, "issue": "abortion-ni", "signed_off": True, "our_side": "no",
     "meaning_aye": "Voted for the regulations.", "meaning_no": "Voted against."},
    {"id": 2428, "issue": "assisted-suicide-2026", "signed_off": True, "our_side": "no", "stage": "Second Reading"},
]}


def store():
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    conn.execute("CREATE TABLE mp_events (member_id INTEGER, date TEXT, kind TEXT, ref TEXT, "
                 "line TEXT, areas TEXT, excerpt TEXT)")
    for ref, line in (("div:c1022:aye", "Voted Aye: Abortion (Northern Ireland) Regulations 2021"),
                      ("div:c1022:no", "Voted No: Abortion (Northern Ireland) Regulations 2021")):
        conn.execute("INSERT INTO mp_events VALUES (1, '2021-04-27', 'vote', ?, ?, '[1]', NULL)", (ref, line))
    return conn


class WeightTests(unittest.TestCase):

    def test_unsigned_or_malformed_weights_count_two(self):
        self.assertEqual(dw.weight({}, "c", 1022), 2)
        self.assertEqual(dw.weight({"c1022": {"weight": 1}}, "c", 1022), 2)            # no signer
        self.assertEqual(dw.weight({"c1022": {"weight": 3, "signed_by": "Chris"}}, "c", 1022), 2)
        self.assertEqual(dw.weight({"c1022": {"weight": 1, "signed_by": "Chris"}}, "c", 1022), 1)
        self.assertEqual(dw.weight({"c1022": {"weight": 1, "signed_by": "Chris"}}, "h", 1022), 2)  # other id space

    def test_signed_weight_scales_the_lobby_stances(self):
        conn = store()
        weights = {"c1022": {"weight": 1, "signed_by": "Chris", "signed_on": "2026-08-05"}}
        tl.apply_signed_stances(conn, CFG, log=lambda *_a: None, weights=weights)
        got = {r[0]: r[1] for r in conn.execute("SELECT ref, stance FROM stance")}
        self.assertEqual((got["div:c1022:no"], got["div:c1022:aye"]), (1, -1))
        self.assertEqual((got["div:c2428:no"], got["div:c2428:aye"]), (2, -2))
        # Signing a new weight rewrites the rows; the same weight again writes nothing.
        weights["c1022"]["weight"] = 2
        self.assertEqual(tl.apply_signed_stances(conn, CFG, log=lambda *_a: None, weights=weights), 2)
        self.assertEqual(tl.apply_signed_stances(conn, CFG, log=lambda *_a: None, weights=weights), 0)

    def test_a_title_override_never_rewrites_a_signed_division(self):
        """The Sunday override wrote -1 on the signed NI lobbies and Monday's sign-off
        wrote -2 back, every week. The sign-off now holds."""
        conn = store()
        tl.apply_signed_stances(conn, CFG, log=lambda *_a: None, weights={})
        cfg = {"overrides": [{"match": "Abortion (Northern Ireland)", "aye": -1, "why_aye": "x"}]}
        self.assertEqual(stance.apply_overrides(conn, cfg, "2026-10-22"), 0)
        row = conn.execute("SELECT stance, model FROM stance WHERE ref = 'div:c1022:aye'").fetchone()
        self.assertEqual(tuple(row), (-2, tl.SIGNED_MODEL))

    def test_drafts(self):
        self.assertEqual(dw.propose({"stage": "Second Reading"})[0], 2)
        self.assertEqual(dw.propose({"stage": "Approval motion", "stage_group": "Third Reading"})[0], 1)
        self.assertEqual(dw.propose({"stage": "Division"}, "Opposition day: Children not in school")[0], 2)
        self.assertEqual(dw.propose({"stage": "Report Stage", "landmark": True})[0], 2)
        self.assertEqual(dw.propose({"stage": "Report Stage"})[0], 1)

    def test_signing_round_trip(self):
        import division_readings as dr
        weights = {}
        items = dr.rows(CFG, weights, {"div:c1022": "Abortion (Northern Ireland) Regulations 2021"},
                        {"div:c1022": 122})
        doc = dr.render(items, today="2026-10-22")
        self.assertIn("- [ ] **c1022** weight 1 · places 122", doc)
        self.assertEqual(dw.parse_doc(doc), [])
        doc = doc.replace("- [ ] **c1022** weight 1", "- [x] **c1022** weight 1")
        doc = doc.replace("- [ ] **c2428** weight 2", "- [x] **c2428** weight 1")       # the signer changed it
        with self.assertRaises(ValueError):
            dw.sign(weights, dw.parse_doc(doc), "")
        changed = dw.sign(weights, dw.parse_doc(doc), "Chris", on="2026-10-22")
        self.assertEqual(sorted(changed), [("c1022", None, 1), ("c2428", None, 1)])
        self.assertEqual(dw.sign(weights, dw.parse_doc(doc), "Chris"), [])            # idempotent
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "w.yaml")
            dw.save(weights, path)
            self.assertEqual(dw.load(path), weights)


class ConfigTests(unittest.TestCase):

    def test_weights_file_is_well_formed_and_names_tracker_divisions(self):
        import make_vote_tracker
        cfg = make_vote_tracker.load_config()
        known = {dw.key(tl.prefix_for(tl.division_key(d)), d["id"])
                 for d in cfg.get("divisions") or [] if d.get("id") and d.get("signed_off")}
        for k, row in dw.load().items():
            self.assertIn(k, known, "%s is not a signed tracker division" % k)
            self.assertIn(row.get("weight"), (1, 2), k)
            self.assertTrue(row.get("signed_by") and row.get("signed_on"), k)

    def test_overrides_agree_in_sign_with_signed_divisions(self):
        """A title rule that matches a signed division must point the same way as its
        signed side, or the stance file and the tracker disagree about our side."""
        import yaml
        import make_vote_tracker
        cfg = make_vote_tracker.load_config()
        rules = (yaml.safe_load(open(os.path.join(ROOT, "config", "stance_overrides.yaml"),
                                     encoding="utf-8")) or {}).get("overrides") or []
        for d in cfg.get("divisions") or []:
            side = str(d.get("our_side") or "").lower()
            title = " ".join(str(d.get(k) or "") for k in ("bill", "context"))
            if not d.get("signed_off") or side not in ("aye", "no"):
                continue
            for rule in rules:
                if (rule.get("match") or "").lower() not in title.lower():
                    continue
                for lobby in ("aye", "no"):
                    if rule.get(lobby):
                        want = 1 if lobby == side else -1
                        self.assertEqual(want * rule[lobby] > 0, True,
                                         "%s: rule %r scores %s %+d against our side %s"
                                         % (d["id"], rule["match"], lobby, rule[lobby], side))


if __name__ == "__main__":
    unittest.main()
