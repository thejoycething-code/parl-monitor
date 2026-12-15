"""Reviewed federal speaker names (config/ca_speaker_names.yaml)."""

import os
import sqlite3
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src import ca_speaker_names as names, ca_store, db  # noqa: E402


class SpeakerNames(unittest.TestCase):
    def setUp(self):
        conn = sqlite3.connect(":memory:")
        conn.row_factory = sqlite3.Row
        db.init_db(conn)
        self.conn = ca_store.ensure_schema(conn)
        for pid in ("88605", "25508", "88835"):
            conn.execute("INSERT INTO ca_members (person_id, name, first_seen, last_seen) VALUES (?, 'x', '', '')", (pid,))
        for pid in ("senator-3561", "senator-231958"):
            conn.execute("INSERT INTO ca_senators (person_id, name, first_seen, last_seen) VALUES (?, 'x', '', '')", (pid,))

    def who(self, speaker, date, chamber=None, person=None):
        self.conn.execute("DELETE FROM ca_speeches")
        self.conn.execute("INSERT INTO ca_speeches (speech_id, sitting_key, date, speaker, chamber, person_id, text, areas, "
                          "matched_terms, first_seen) VALUES ('s', 'k', ?, ?, ?, ?, '', '[]', '[]', '')",
                          (date, speaker, chamber, person))
        names.apply(self.conn, log=lambda *_: None)
        return self.conn.execute("SELECT person_id FROM ca_speeches").fetchone()[0]

    def test_a_name_printed_another_way(self):
        self.assertEqual(self.who("Mr. Rhéal Fortin (Rivière-du-Nord, BQ)", "2020-11-24", "commons"), "88605")
        self.assertEqual(self.who("Mr. Rhéal Fortin", "2020-11-24"), "88605")
        self.assertIsNone(self.who("Mr. Jean-François Fortin", "2013-11-24", "commons"))

    def test_a_minister_in_the_senate_on_that_day_only(self):
        self.assertEqual(self.who("Mr. Holland", "2024-02-14", "senate"), "25508")
        self.assertIsNone(self.who("Mr. Holland", "2024-02-15", "senate"))
        self.assertIsNone(self.who("Mr. Holland", "2024-02-14", "commons"))

    def test_senator_white_before_the_second_was_appointed(self):
        self.assertEqual(self.who("Senator White", "2022-04-06", "senate"), "senator-3561")
        self.assertIsNone(self.who("Senator White", "2024-04-06", "senate"))

    def test_nothing_attributed_is_touched_and_no_unknown_id_is_written(self):
        self.assertEqual(self.who("Mr. Rhéal Fortin", "2020-11-24", "commons", "1"), "1")
        self.assertIsNone(self.who("Mr. Lametti", "2023-03-08", "senate"), "88501 is not in this roster")


if __name__ == "__main__":
    unittest.main()
