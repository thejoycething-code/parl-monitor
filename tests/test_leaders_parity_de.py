"""Parity for the leaders, Germany (23 October 2026: Chris, parity for the
leaders): every Rechtsverordnung in DIP read and classified, its Bundesrat
and Bundestag steps from its positions (src/secondary_leg_sources/de.py);
the edition's UK-style block (tools/de_monitor.py); and the questions page
joining a Bundestag question to the Federal Government's answer
(src/country_home.question_rows)."""

import datetime
import json
import os
import sys
import unittest
import urllib.parse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import country_home as ch, db, dip, secondary_leg as SL  # noqa: E402
from src.secondary_leg_sources import de as sl_de  # noqa: E402

TODAY = "2026-10-23"
QUIET = lambda *a: None  # noqa: E731

LISTED = [
    {"id": "500", "vorgangstyp": "Rechtsverordnung", "titel": "Verordnung zur Änderung der "
     "Schwangerschaftskonfliktberatungsverordnung", "datum": "2026-10-16",
     "initiative": ["Bundesministerium für Bildung, Familie, Senioren, Frauen und Jugend"],
     "verkuendung": [{"ausfertigungsdatum": "2026-10-16", "verkuendungsdatum": "2026-10-21",
                      "fundstelle": "BGBl I 2026, 312", "pdf_url": "https://www.recht.bund.de/eli/bund/BGBl_1/2026/312"}]},
    {"id": "501", "vorgangstyp": "Rechtsverordnung", "titel": "Siebte Verordnung über die Freigabe von Vorräten "
     "des Erdölbevorratungsverbandes", "datum": "2026-10-16", "initiative": ["BMWE"]},
]
POSITIONS = [
    {"vorgang_id": "500", "vorgangsposition": "Verordnung", "zuordnung": "BR", "datum": "2026-09-03",
     "fundstelle": {"dokumentnummer": "504/26", "pdf_url": "https://dserver.bundestag.de/brd/2026/0504-26.pdf"},
     "urheber": [{"titel": "Bundesministerium für Gesundheit"}],
     "ueberweisung": [{"ausschuss": "Ausschuss für Kulturfragen", "federfuehrung": False},
                      {"ausschuss": "Gesundheitsausschuss", "federfuehrung": True}]},
    {"vorgang_id": "500", "vorgangsposition": "Empfehlungen der Ausschüsse", "zuordnung": "BR",
     "datum": "2026-10-02", "fundstelle": {"dokumentnummer": "504/1/26"}},
    {"vorgang_id": "500", "vorgangsposition": "Plenarantrag", "zuordnung": "BR", "datum": "2026-10-13",
     "fundstelle": {"dokumentnummer": "504/2/26"}, "urheber": [{"titel": "Berlin"}]},
    {"vorgang_id": "500", "vorgangsposition": "BR-Sitzung", "zuordnung": "BR", "datum": "2026-10-16",
     "fundstelle": {"dokumentnummer": "1069"},
     "beschlussfassung": [{"beschlusstenor": "Zustimmung/Änderungen; Entschließung"}]},
    {"vorgang_id": "500", "vorgangsposition": "Beschlussdrucksache", "zuordnung": "BR", "datum": "2026-10-16"},
]


class FakeDip:
    def __init__(self):
        self.urls = []

    def get_json(self, url, feed, slug, timeout=None, archive=True):
        self.urls.append(url)
        q = dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(url).query))
        if "/vorgangsposition" in url:
            return {"documents": [p for p in POSITIONS if p["vorgang_id"] == q["f.vorgang"]], "cursor": "c"}
        assert q["f.vorgangstyp"] == "Rechtsverordnung" and q["f.datum.start"] == "2025-10-23"
        return {"documents": LISTED if not q.get("cursor") else [], "cursor": "c1"}


def store():
    conn = db.init_db(db.connect(":memory:"))
    conn.execute("CREATE TABLE IF NOT EXISTS de_vorgaenge (vorgang_id TEXT PRIMARY KEY, wahlperiode TEXT, "
                 "titel TEXT, vorgangstyp TEXT, sachgebiet TEXT, initiative TEXT, datum TEXT, stand TEXT, "
                 "prev_stand TEXT, moved_date TEXT, areas TEXT, matched_terms TEXT, tier INTEGER, "
                 "first_seen TEXT, last_seen TEXT, triage_score INTEGER, why_it_matters TEXT)")
    return conn


class DipVerordnungenTests(unittest.TestCase):
    def setUp(self):
        dip._CACHE["key"] = "k"
        self.addCleanup(dip.forget_key)

    def test_position_steps_in_dips_words(self):
        steps = sl_de.position_steps(POSITIONS, "500")
        self.assertEqual([(s["step"], s["date"], s["house"]) for s in steps],
                         [("laid", "2026-09-03", "Bundesrat"), ("committee", "2026-10-02", "Bundesrat"),
                          ("motion", "2026-10-13", "Bundesrat"), ("approved", "2026-10-16", "Bundesrat")])
        self.assertEqual(steps[0]["detail"], "BR-Drucksache 504/26; Bundesministerium für Gesundheit; überwiesen "
                                             "an Gesundheitsausschuss (federführend), Ausschuss für Kulturfragen")
        self.assertEqual(steps[3]["detail"], "BR-Sitzung: Zustimmung/Änderungen; Entschließung")

    def test_a_refusal_is_disallowed(self):
        p = dict(POSITIONS[3], beschlussfassung=[{"beschlusstenor": "Versagung der Zustimmung"}])
        self.assertEqual(sl_de.position_steps([p], "500")[0]["step"], "disallowed")

    def test_promulgation_is_made_and_registered(self):
        steps = sl_de.verkuendung_steps(LISTED[0])
        self.assertEqual([(s["step"], s["date"]) for s in steps],
                         [("made", "2026-10-16"), ("registered", "2026-10-21"), ("final", "2026-10-21")])
        self.assertEqual(steps[1]["detail"], "verkündet: BGBl I 2026, 312")

    def test_every_verordnung_is_read_and_only_ours_kept(self):
        conn, fake = store(), FakeDip()
        got = sl_de.read_dip(conn, fake, TODAY, QUIET)
        self.assertEqual(got.listed, 2)
        self.assertEqual([i["inst_id"] for i in got.instruments], ["dip:500"])
        inst = got.instruments[0]
        self.assertTrue(SL.on_ground(inst))
        self.assertEqual({s["step"] for s in inst["steps"]},
                         {"laid", "committee", "motion", "approved", "made", "registered", "final"})
        self.assertFalse(any("f.vorgang=501" in u for u in fake.urls))        # off our ground: no positions read
        _stage, _d, deadline, _k, status = SL.stage_of(inst["steps"], TODAY, "de")
        self.assertIsNone(deadline)                                          # none printed, none invented
        self.assertTrue(status.startswith("Final instrument published 2026-10-21"), status)

    def test_the_mirror_stands_when_dip_fails(self):
        conn = store()
        conn.execute("INSERT INTO de_vorgaenge (vorgang_id, titel, vorgangstyp, initiative, datum, areas, "
                     "matched_terms, tier, first_seen, last_seen) VALUES ('9', 'Verordnung X', 'Rechtsverordnung', 'BMG', "
                     "'2026-10-01', '[1]', '[]', 1, '2026-10-01', '2026-10-01')")

        class Broken:
            def get_json(self, *a, **k):
                raise RuntimeError("503")
        got = sl_de.read_dip(conn, Broken(), TODAY, QUIET)
        self.assertEqual([i["inst_id"] for i in got.instruments], ["dip:9"])
        self.assertTrue(got.gaps and "503" in got.gaps[0])

    def test_the_coverage_line_counts_what_was_read(self):
        conn = store()
        mod = type("M", (), {"SOURCES": (SL.Source(code="dip", name="DIP", read=lambda c, cl, t, l: SL.got(
            [], note="DIP: 110 read", listed=110)),)})
        SL.collect(conn, "de", None, TODAY, log=QUIET, mod=mod)
        self.assertIn("read 2026-10-23, 110 in the window, 0 on our ground", SL.coverage_lines(conn, "de")[0])


class QuestionsPageJoinTests(unittest.TestCase):
    def test_a_bundestag_question_carries_its_answer_once(self):
        conn = store()
        conn.execute("INSERT INTO de_vorgaenge (vorgang_id, titel, vorgangstyp, initiative, datum, stand, areas, "
                     "tier, first_seen, last_seen) VALUES ('77', 'Schwangerschaftsabbrüche in Deutschland', 'Kleine Anfrage', "
                     "'AfD', '2026-09-01', 'Beantwortet', '[1]', 1, '2026-09-01', '2026-09-01')")
        conn.execute("INSERT INTO pq_answers (cc, question_key, status, question_text, answer_text, answered, "
                     "ministry, asker, url, key_line, areas, fetched_at) VALUES ('de', '77', 'answered', 'Wie viele?', "
                     "'Die Bundesregierung hat keine Kenntnis.', '2026-10-01', 'Bundesministerium für Gesundheit', "
                     "'Fraktion der AfD', 'https://dip.bundestag.de/vorgang/77', "
                     "'Die Bundesregierung hat keine Kenntnis.', '[1]', '2026-10-02')")
        rows = ch.question_rows(conn, "de", datetime.date(2026, 10, 23), days=183)
        self.assertEqual(len(rows), 1)
        self.assertTrue(rows[0]["answered"])
        self.assertEqual(rows[0]["dept"], "Bundesministerium für Gesundheit")
        self.assertEqual(rows[0]["who"], "Fraktion der AfD")
        self.assertEqual(rows[0]["answer"], "Die Bundesregierung hat keine Kenntnis.")


if __name__ == "__main__":
    unittest.main()
