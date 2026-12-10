"""Peru's plenary speeches from the Diario de los Debates (tools/pe_chamber.py,
10 December 2026). Fixtures: three rows of the sittings' list and a passage of
the sitting of 14 June 2016, as the Congress serves them. No network."""
import json
import os
import sys
import unittest
from types import SimpleNamespace

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src import chamber_store as cs, db, pe_store  # noqa: E402
import pe_chamber as pc  # noqa: E402
import pe_congress_roster as roster  # noqa: E402


def fix(name):
    with open(os.path.join(ROOT, "tests", "fixtures", "pe_chamber", name), encoding="utf-8") as fh:
        return fh.read()


class ParseTests(unittest.TestCase):
    def test_the_list(self):
        rows = pc.sittings(fix("list.html"))
        self.assertGreaterEqual(len(rows), 2)
        date, unid, title, url = rows[0]
        self.assertRegex(date, r"^20\d\d-\d\d-\d\d$")
        self.assertIn("Sesión", title)
        self.assertTrue(url.endswith(unid + "?OpenDocument"))

    def test_the_turns(self):
        t = pc.turns(fix("transcript.html"))
        by = {x["label"]: x for x in t}
        self.assertEqual(by["LEÓN RIVERA"]["bracket"], "PP")
        self.assertEqual(by["TAIT VILLACORTA"]["bracket"], "")
        self.assertTrue(by["BRUCE MONTES DE OCA"]["text"].startswith("Presidente, hace un par de días"))
        self.assertIn("minuto de silencio", by["BRUCE MONTES DE OCA"]["text"])
        # the record's own note is nobody's words
        self.assertFalse([x for x in t if "Representación Nacional, puesta de pie" in x["text"]])
        self.assertEqual(by["PRESIDENTE"]["role"], "chair")

    def test_roles(self):
        self.assertEqual(pc.role_of("PRESIDENTA"), "chair")
        self.assertEqual(pc.role_of("RELATOR"), "chair")
        self.assertEqual(pc.role_of("PRESIDENTE DEL CONSEJO DE MINISTROS"), "minister")
        self.assertEqual(pc.role_of("MINISTRA DE SALUD"), "minister")
        self.assertEqual(pc.role_of("LEÓN RIVERA"), "member")


class RunTests(unittest.TestCase):
    def setUp(self):
        self.conn = db.init_db(db.connect(":memory:"))
        pe_store.ensure_schema(self.conn)
        roster.store_roster(self.conn, 2011, {"BRUCE MONTES DE OCA, CARLOS RICARDO": 1,
                                              "LEÓN RIVERA, JOSÉ RAGUBERTO": 1}, "2026-12-10")

    def test_a_speech_is_stored_with_its_member_and_never_guessed(self):
        run = cs.Run("pe", self.conn, None, "2026-12-10", "2011-07-27", None,
                     cs.load_taxonomies("pe"), log=lambda *_: None)
        said = [{"label": "BRUCE MONTES DE OCA", "bracket": "GPCP", "role": "member",
                 "text": "Debemos rechazar la despenalización del aborto."},
                {"label": "NADIE VISTO", "bracket": "", "role": "member",
                 "text": "El aborto es un crimen."},
                {"label": "PRESIDENTE", "bracket": "X", "role": "chair", "text": "El aborto."}]
        pc.process(run, "diario/a", "2016-06-14", "13.ª Sesión", "https://x", said, pc.rosters(self.conn))
        rows = self.conn.execute("SELECT speaker, party, person_id, areas FROM pe_speeches "
                                 "ORDER BY speech_id").fetchall()
        self.assertEqual(rows[0][:3], ("Carlos Ricardo Bruce Montes De Oca", "GPCP",
                                       "congreso/2011-2016/bruce-montes-de-oca-carlos-ricardo"))
        self.assertEqual(rows[1][:3], ("NADIE VISTO", None, None))
        self.assertTrue(json.loads(rows[0][3]))
        self.assertEqual(len(rows), 2)
        self.assertFalse(pc.due(self.conn, "diario/a"))

    def test_a_page_with_no_transcript_is_a_permanent_gap(self):
        run = cs.Run("pe", self.conn, None, "2026-12-10", "2011-07-27", None, [], log=lambda *_: None)
        pc.process(run, "diario/b", "2016-06-14", "13.ª Sesión", "https://x", [], {})
        self.assertTrue(run.only_permanent_gaps())

    def test_the_run_keeps_to_its_window(self):
        asked = []

        class Client:
            def get_bytes(self, url, *a, **k):
                asked.append(url)
                return fix("list.html").encode() if "ExpandView" in url else b"<p>nada"
        run = cs.Run("pe", self.conn, Client(), "2026-12-10", "1990-01-01",
                     SimpleNamespace(exhausted=lambda: False), [], log=lambda *_: None)
        run.until = "1990-12-31"
        pc.speeches(run)
        self.assertEqual(len(asked), 1)


if __name__ == "__main__":
    unittest.main()
