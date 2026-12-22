"""tools/import_area_scores.py: the wrong-area restore list."""

import json
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src import db, stance  # noqa: E402
from tools import import_area_scores as imp  # noqa: E402


class RestoreTests(unittest.TestCase):
    def setUp(self):
        self.conn = db.init_db(db.connect(":memory:"))
        stance.ensure_table(self.conn)
        self.conn.execute("INSERT INTO mp_events (member_id, date, kind, ref, line, areas) "
                          "VALUES (1, '2026-01-01', 'debate', 'hansard:x', 'Spoke', ?)", (json.dumps([6, 7]),))
        self.conn.execute("INSERT INTO stance (ref, stance, why, model, scored_at) "
                          "VALUES ('hansard:x', -2, 'Backs buffer zones', 'm', '2026-01-01')")

    def plan(self, restore):
        rows = [{"ref": "hansard:x", "area": "6"}, {"ref": "hansard:x", "area": "7"}]
        return {r[1]: r[2] for r in imp.plan_wrong(self.conn, rows, restore)}

    def test_listed_areas_are_zeroed(self):
        self.assertEqual(self.plan(frozenset()), {6: 0, 7: 0})

    def test_a_restored_pair_keeps_the_one_score_and_the_ref_keeps_its_rows(self):
        self.assertEqual(self.plan({("hansard:x", "7")}), {6: 0, 7: -2})


if __name__ == "__main__":
    unittest.main()
