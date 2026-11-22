"""The Latam monitor's "Sitting this week" line (src/latam_countdown.sitting_line;
23 October 2026: Chris, "Do whatever else is possible for parity"), from the
sittings sources the store already holds: Chile's Cámara sittings 'Citada'
(src/agendas/cl.py), Colombia's shared agenda, Panama's orders of the day
(pa_agenda) and Honduras's sessions (hn_sessions). In-memory store only."""

import os
import sqlite3
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import agenda  # noqa: E402
from src import latam_countdown as lc  # noqa: E402

TODAY = "2026-10-23"           # a Friday: This week runs Fri 23 to Sun 1 November


def store():
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    agenda.ensure_schema(conn)
    conn.execute("INSERT INTO country_agenda_runs VALUES ('cl','2026-10-23',4,0,'2026-10-28',NULL,"
                 "'4 sitting(s) convened')")
    for i, d in enumerate(("2026-10-26", "2026-10-27", "2026-10-28"), 81):
        conn.execute("INSERT INTO country_agenda (cc, item_id, date, body, kind, title, status, first_seen, "
                     "last_seen) VALUES ('cl',?,?,?,'plenary',?,'Citada','2026-10-23','2026-10-23')",
                     ("cl-sala-{0}".format(i), d, "Sala de la Cámara de Diputados", "Sesión Ordinaria N° {0}".format(i)))
    conn.execute("CREATE TABLE pa_agenda (doc_id INTEGER PRIMARY KEY, date TEXT, name TEXT, url TEXT, "
                 "items INTEGER, first_seen TEXT, last_seen TEXT)")
    conn.execute("INSERT INTO pa_agenda VALUES (1, '2026-10-20', 'ORDEN DEL DÍA MARTES 20', NULL, 3, "
                 "'2026-10-21', '2026-10-21')")
    conn.execute("CREATE TABLE hn_sessions (room_id INTEGER PRIMARY KEY, name TEXT, list_name TEXT, "
                 "schedule TEXT, last_seen TEXT)")
    conn.execute("INSERT INTO hn_sessions VALUES (1, 'SESIÓN', 'Plenaria', '2026-10-28 09:00:00', '2026-10-21')")
    conn.execute("INSERT INTO hn_sessions VALUES (2, 'SESIÓN', 'Comisión de Salud', '2026-10-27 09:00:00', "
                 "'2026-10-21')")
    return conn


class LatamSittingLine(unittest.TestCase):
    def setUp(self):
        self.conn = store()

    def test_each_country_says_only_what_its_source_says(self):
        line, missing = lc.sitting_line(self.conn, TODAY)
        parts = line.split(" · ")
        self.assertIn("Chile, Cámara sitting (plenary Mon 26, Tue 27 and Wed 28 Oct)", parts)
        self.assertIn("Panama, Asamblea: no order of the day posted for this week yet (latest Tue 20 Oct)",
                      parts)
        self.assertIn("Honduras, Congreso sitting (plenary Wed 28 Oct)", parts)
        # Colombia, Peru and the Dominican Republic have agenda modules but no run
        # in this store: left out of the line, named in missing.
        self.assertFalse(any(p.startswith(("Colombia", "Peru", "Dominican")) for p in parts))
        self.assertTrue(any(m.startswith("Peru") for m in missing))
        self.assertTrue(any(m.startswith("Colombia") for m in missing))

    def test_panama_and_honduras_in_a_week_with_their_sittings(self):
        line, _ = lc.sitting_line(self.conn, "2026-10-19", ccs=("pa", "hn"))
        self.assertEqual(line, "Panama, Asamblea sitting (plenary Tue 20 Oct) · Honduras, Congreso: no plenary "
                               "on the published schedule this week, next plenary Wed 28 Oct")

    def test_build_carries_the_line_for_the_edition_and_the_home(self):
        from src import latam_countdown
        got = latam_countdown.sitting_line(self.conn, TODAY, ccs=("cl",))
        self.assertEqual(got, ("Chile, Cámara sitting (plenary Mon 26, Tue 27 and Wed 28 Oct)", []))

    def test_an_empty_store_says_nothing(self):
        conn = sqlite3.connect(":memory:")
        conn.row_factory = sqlite3.Row
        line, missing = lc.sitting_line(conn, TODAY, ccs=("pa", "hn"))
        self.assertIsNone(line)
        self.assertEqual(len(missing), 2)


if __name__ == "__main__":
    unittest.main()
