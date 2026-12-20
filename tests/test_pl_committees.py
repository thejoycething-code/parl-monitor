"""What was said in the Sejm's committees (18 December 2026). No network."""
import os
import sqlite3
import sys
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import pl_chamber as pl  # noqa: E402
from src import db, drain  # noqa: E402
from src.http import FetchError  # noqa: E402

# As the API prints a sitting's record (term 10, ZDR, sitting 95), cut short.
RECORD = (
    '<section class="transcript"><p>Komisja Zdrowia, obradująca pod przewodnictwem poseł '
    '<b>Elżbiety Gelert (KO)</b>, rozpatrzyła:</p>'
    '<p><b>Przewodnicząca poseł Elżbieta Gelert (KO): </b><br>Otwieram posiedzenie. Proszę.</p>'
    '<p><b>Poseł Joanna Mucha (Polska2050-TD): </b><br>Projekt ustawy o ochronie życia '
    'poczętego. (Oklaski) Aborcja nie jest leczeniem.</p><p>Dziękuję.</p>'
    '<p><b>Podsekretarz stanu w Ministerstwie Zdrowia Marek Kos: </b><br>Eutanazja nie jest '
    'przedmiotem projektu.</p>'
    '<p><b>Poseł Jan Nowak (PiS): </b><br>Budżet szpitali powiatowych.</p></section>')


class PartsTests(unittest.TestCase):
    def test_each_bold_heading_opens_a_contribution(self):
        parts = pl.committee_parts(RECORD)
        self.assertEqual([h for h, _t in parts], [
            "Przewodnicząca poseł Elżbieta Gelert (KO)", "Poseł Joanna Mucha (Polska2050-TD)",
            "Podsekretarz stanu w Ministerstwie Zdrowia Marek Kos", "Poseł Jan Nowak (PiS)"])
        self.assertEqual(parts[1][1], "Projekt ustawy o ochronie życia poczętego. Aborcja nie jest "
                                      "leczeniem.\nDziękuję.")       # the House's applause cut

    def test_who_spoke(self):
        self.assertIsNone(pl.committee_speaker("Przewodnicząca poseł Elżbieta Gelert (KO)"))
        self.assertIsNone(pl.committee_speaker("Zastępca przewodniczącego Komisji poseł X (PiS)"))
        self.assertEqual(pl.committee_speaker("Poseł Joanna Mucha (Polska2050-TD)"),
                         ("Joanna Mucha", "Polska2050-TD", "member"))
        self.assertEqual(pl.committee_speaker("Poseł sprawozdawca Anna Kowalska (Lewica)"),
                         ("Anna Kowalska", "Lewica", "member"))
        self.assertEqual(pl.committee_speaker("Poseł Marek Suski (PiS) – spoza składu Komisji"),
                         ("Marek Suski", "PiS", "member"))
        self.assertEqual(pl.committee_speaker("Poseł Marcin Józefaciuk (niez.) - spoza składu Komisji"),
                         ("Marcin Józefaciuk", "niez.", "member"))
        self.assertEqual(pl.first_last("Iwona Ewa Arent"), pl.first_last("Iwona Arent"))
        self.assertEqual(pl.first_last("Arent"), "")
        self.assertEqual(pl.committee_speaker("Poseł Czesław Sobierajski (PiS) spoza składu Komisji"),
                         ("Czesław Sobierajski", "PiS", "member"))
        self.assertEqual(pl.committee_speaker("Poseł Artur Ostrowski (SLD) – spoza składów komisji"),
                         ("Artur Ostrowski", "SLD", "member"))
        self.assertEqual(pl.committee_speaker("Poseł do Parlamentu Europejskiego Marek Jurek"),
                         ("Marek Jurek", None, pl.MEP))
        self.assertEqual(pl.committee_speaker("Poseł do PE Kazimierz Ujazdowski"), ("Kazimierz Ujazdowski", None, pl.MEP))
        office = "Podsekretarz stanu w Ministerstwie Zdrowia Marek Kos"
        self.assertEqual(pl.committee_speaker(office), (office, None, office))


class RematchTests(unittest.TestCase):
    def test_stored_contributions_are_joined(self):
        conn = db.init_db(sqlite3.connect(":memory:"))
        pl.cs.ensure_schema(conn, "pl")
        conn.execute("INSERT INTO pl_members (mp_key, term, mp_id, name, club) VALUES ('7/9', 7, 9, 'Iwona Ewa Arent', 'PiS')")
        conn.execute("INSERT INTO pl_members (mp_key, term, mp_id, name, club) VALUES ('10/5', 10, 5, 'Marek Suski', 'PiS')")
        for sid, doc, who, party in (("a", "komisja/7/SPC/1", "Iwona Arent", "PiS"),
                                     ("b", "komisja/10/ZDR/2", "Marek Suski (PiS) – spoza składu Komisji", None),
                                     ("c", "komisja/10/ZDR/2", "Jan Nikt", "KO"),
                                     ("d", "komisja/7/SPC/1", "do PE Marek Jurek", None)):
            conn.execute("INSERT INTO pl_speeches (speech_id, doc_id, date, speaker, party, role, text) "
                         "VALUES (?, ?, '2025-01-01', ?, ?, 'member', 'x')", (sid, doc, who, party))
        run = pl.cs.Run("pl", conn, mock.Mock(), "2026-12-20", "2011-01-01", drain.Budget(60),
                        {}, log=lambda *a: None)
        pl.committee_rematch(run)
        rows = conn.execute("SELECT speech_id, speaker, person_id, party FROM pl_speeches ORDER BY 1").fetchall()
        self.assertEqual([r[:3] for r in rows], [("a", "Iwona Arent", "7/9"), ("b", "Marek Suski", "10/5"),
                                                ("c", "Jan Nikt", None), ("d", "Marek Jurek", None)])
        self.assertEqual(conn.execute("SELECT role FROM pl_speeches WHERE speech_id='d'").fetchone()[0], pl.MEP)
        self.assertEqual(rows[2][3], "KO")
        self.assertEqual(rows[1][3], "PiS")


class StepTests(unittest.TestCase):
    def setUp(self):
        self.conn = db.init_db(sqlite3.connect(":memory:"))
        pl.cs.ensure_schema(self.conn, "pl")
        self.conn.execute("INSERT INTO pl_members (mp_key, term, mp_id, name, club) "
                          "VALUES ('10/252', 10, 252, 'Joanna Mucha', 'niez.')")
        self.client = mock.Mock()

        def get_json(url, *a, **k):
            if url.endswith("/committees"):
                return [{"code": "ZDR", "name": "Komisja Zdrowia"}, {"code": "ASW", "name": "Komisja X"}]
            if url.endswith("/ZDR/sittings"):
                return [{"num": 95, "date": "2025-09-08", "agenda": "<div>Informacja o rehabilitacji</div>",
                         "closed": False},
                        {"num": 96, "date": "2025-09-09", "agenda": "x", "closed": True},
                        {"num": 1, "date": "2023-11-20", "agenda": "Wybór", "closed": False}]
            raise FetchError(url, "pl-chamber", "x", 500, "Internal Server Error")
        self.client.get_json.side_effect = get_json
        self.client.get_text.return_value = RECORD

    def run_step(self):
        run = pl.cs.Run("pl", self.conn, self.client, "2026-12-18", "2025-01-01",
                        drain.Budget(600), pl.cs.load_taxonomies("pl"), log=lambda *a: None)
        run.term, run.until = "10", None
        pl.committees(run)
        return run

    def test_a_sitting_is_read_once_and_its_deputies_joined(self):
        run = self.run_step()
        # Only the open sitting inside the window was asked for; the other committee's list is a gap.
        self.assertEqual(self.client.get_text.call_count, 1)
        self.assertIn("/term10/committees/ZDR/sittings/95/html", self.client.get_text.call_args[0][0])
        self.assertEqual(run.gaps, 1)
        rows = self.conn.execute("SELECT speech_id, speaker, party, role, person_id, debate FROM pl_speeches "
                                 "ORDER BY speech_id").fetchall()
        self.assertEqual([r[:5] for r in rows], [
            ("komisja/10/ZDR/95#2", "Joanna Mucha", "Polska2050-TD", "member", "10/252"),
            ("komisja/10/ZDR/95#3", "Podsekretarz stanu w Ministerstwie Zdrowia Marek Kos", None,
             "Podsekretarz stanu w Ministerstwie Zdrowia Marek Kos", None)])
        self.assertEqual(rows[0][5], "Komisja Zdrowia, posiedzenie nr 95: Informacja o rehabilitacji")
        self.run_step()
        self.assertEqual(self.client.get_text.call_count, 1)        # read, so never asked again


if __name__ == "__main__":
    unittest.main()
