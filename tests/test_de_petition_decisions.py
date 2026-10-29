"""The Petitionsausschuss's Sammelübersichten (src/de_petition_decisions.py,
tools/de_petition_decisions.py, the decided block of the DE petitions page).

The fixture is the text of Drucksache 21/8591 (Sammelübersicht 351) as DIP's
/drucksache-text served it on 29 October 2026, with every petitioner's place
replaced by '10115 Musterort'. No live call."""

import gzip
import json
import os
import sqlite3
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src import country_pages, db, filter as filt  # noqa: E402
from src import de_petition_decisions as dpd  # noqa: E402
import de_petition_decisions as tool  # noqa: E402
from src.http import FetchError  # noqa: E402

FIXTURE = os.path.join(ROOT, "tests", "fixtures", "de_sammeluebersicht_21_8591.txt.gz")


def fixture():
    with gzip.open(FIXTURE, "rt", encoding="utf-8") as h:
        return h.read()


OURS = """Deutscher Bundestag Drucksache 21/9000
S a m m e l ü b e r s i c h t  352
– Beschlüsse vom 21. Oktober 2026 (Protokoll Nr. 21/42) –
Beschlussempfehlung 1
Die Petition der Bundesregierung – dem Bundesministerium für Gesundheit – zur Berücksichtigung
zu überweisen
Inhalt der Eingabe
Schwangerschaftsabbruch
Lfd.
Nr.
Aktenzeichen der
Eingabe
Wohnsitz des
Einsenders
1 Pet 2-21-15-2120-
000111
10115 Musterort
2 Pet 2-21-15-2120-
000112
10115 Musterort
Beschlussempfehlung 2
Die Petitionsverfahren abzuschließen
Lfd.
Nr.
Aktenzeichen der
Eingabe
Wohnsitz des Einsenders Inhalt der Eingabe
3 Pet 4-21-07-483-
000113
10115 Musterort Erbrecht
"""


class Parse(unittest.TestCase):
    def test_fixture(self):
        text = fixture()
        self.assertEqual(dpd.head(text), {"number": 351, "decided": "2026-10-14", "protocol": "21/41"})
        rows = dpd.parse(text)
        self.assertEqual(len(rows), 55)
        self.assertEqual([r["lfd"] for r in rows], list(range(1, 56)))
        first = rows[0]
        self.assertEqual((first["pet_number"], first["subject_code"], first["subject"], first["recommendation_no"]),
                         ("Pet 4-20-11-8006-014257", "8006", "Arbeitslohn", 1))
        self.assertEqual(first["outcome"], ["Material"])
        by = {r["lfd"]: r for r in rows}
        # Two recommendations in one: as material, insofar as..., otherwise closed.
        self.assertEqual(by[9]["outcome"], ["Material", "Abschluss"])
        self.assertEqual(by[9]["subject"], "Neuer Wehrdienst")
        self.assertEqual(by[27]["outcome"], ["Kenntnis"])
        self.assertEqual(by[26]["outcome"], ["Überweisung"])
        # 'noch Beschlussempfehlung 6' keeps 6's recommendation; each heading its rows.
        self.assertEqual((by[31]["recommendation_no"], by[31]["subject"]), (6, "Besonderer Teil des Strafgesetzbuches"))
        self.assertEqual(by[33]["subject"], "Einkommensteuer")
        self.assertEqual(by[27]["pet_number"], "Pet 3-20-08-61-030534a")
        # A subject printed beside the place is not cut from it by layout...
        self.assertIsNone(by[8]["subject"])
        # ...but by the subject code, or a known subject the row ends with.
        self.assertEqual(dpd.parse(text, {"483": "Erbrecht"})[7]["subject"], "Erbrecht")
        self.assertEqual(dpd.parse(text, {"9999": "Kinder- und Jugendhilfe"})[25]["subject"], "Kinder- und Jugendhilfe")
        # No petitioner's place reaches any field.
        self.assertNotIn("Musterort", json.dumps(dpd.parse(text, {"483": "Erbrecht"}), ensure_ascii=False))

    def test_outcomes(self):
        self.assertEqual(dpd.outcome("der Bundesregierung zur Berücksichtigung zu überweisen"), ["Berücksichtigung"])
        self.assertEqual(dpd.outcome("der Bundesregierung zur Erwägung zu überweisen, im Übrigen abzuschließen"),
                         ["Erwägung", "Abschluss"])
        self.assertEqual(dpd.outcome("dem Europäischen Parlament zuzuleiten"), ["Zuleitung"])
        self.assertEqual(dpd.outcome(""), [])
        self.assertIn("closed", dpd.gloss(["Abschluss"]))


class FakeDip:
    """DIP as the collector asks it: the list, the texts, the plenary positions."""

    def __init__(self, texts, fail=()):
        self.texts, self.fail, self.calls = texts, set(fail), []

    def get_json(self, url, feed, slug, *a, **k):
        self.calls.append(url)
        path = url.split("/api/v1/")[1].split("?")[0]
        if "cursor=" in url:
            return {"cursor": "end", "documents": []}     # DIP's last page
        if path == "drucksache":
            return {"cursor": "c1", "documents": [
                {"id": did, "titel": "- Sammelübersicht zu Petitionen -", "dokumentnummer": num, "wahlperiode": 21,
                 "datum": day, "aktualisiert": day + "T10:00:00+02:00", "urheber": [{"bezeichnung": "PetA"}],
                 "fundstelle": {"pdf_url": "https://dserver.bundestag.de/btd/" + did + ".pdf"},
                 "vorgangsbezug": [{"id": "v" + did}]}
                for did, num, day in (("100", "21/8591", "2026-10-14"), ("101", "21/9000", "2026-10-21"))]}
        if path.startswith("drucksache-text/"):
            did = path.rsplit("/", 1)[1]
            if did in self.fail:
                raise FetchError(url, feed, slug, 3, "HTTP 503")
            return {"text": self.texts[did]}
        if path == "vorgangsposition":
            return {"cursor": "p1", "documents": [
                {"dokumentart": "Plenarprotokoll", "datum": "2026-10-23",
                 "fundstelle": {"dokumentnummer": "21/50", "pdf_url": "https://dserver.bundestag.de/btp/21/21050.pdf"},
                 "beschlussfassung": [{"beschlusstenor": "Annahme der Vorlage", "abstimm_ergebnis_bemerkung": "einstimmig",
                                       "dokumentnummer": "21/9000"}]}]}
        raise AssertionError(url)


def store():
    return dpd.ensure_schema(db.init_db(sqlite3.connect(":memory:")))


def taxes():
    return (filt.load_taxonomy(os.path.join(ROOT, "config", "taxonomy-de.yaml")),
            filt.load_watchlist(os.path.join(ROOT, "config", "watchlist-de.yaml")))


class Collector(unittest.TestCase):
    def test_backfill_then_incremental(self):
        conn, (tax, wl) = store(), taxes()
        client = FakeDip({"100": fixture(), "101": OURS})
        s = tool.run(conn, client, "2026-10-29", tax=tax, wl=wl, key="SECRETKEY", log=lambda *a: None)
        self.assertEqual((s["listed"], s["read"], s["entries"], s["gaps"]), (2, 2, 58, 0))
        # Erbrecht is printed beside the place in both: no heading names code 483 yet, so it stays empty.
        self.assertIsNone(conn.execute("SELECT subject FROM de_petition_decisions WHERE drucksache_id='101' "
                                       "AND lfd=3").fetchone()[0])
        got = dict(conn.execute("SELECT lfd, subject FROM de_petition_decisions WHERE drucksache_id='101'"))
        self.assertEqual(got[1], "Schwangerschaftsabbruch")
        ours = conn.execute("SELECT COUNT(*) FROM de_petition_decisions WHERE areas != '[]'").fetchone()[0]
        self.assertEqual(ours, 2)
        lst = conn.execute("SELECT number, decided, plenary_date, plenary_tenor, plenary_result, plenary_protocol "
                           "FROM de_petition_lists WHERE drucksache_id='101'").fetchone()
        self.assertEqual(tuple(lst), (352, "2026-10-21", "2026-10-23", "Annahme der Vorlage", "einstimmig",
                                      "BT-Plenarprotokoll 21/50"))
        self.assertIsNone(conn.execute("SELECT plenary_date FROM de_petition_lists WHERE drucksache_id='100'").fetchone()[0])
        # The week after: nothing changed, no text fetched.
        client.calls.clear()
        s = tool.run(conn, client, "2026-11-05", tax=tax, wl=wl, key="SECRETKEY", log=lambda *a: None)
        self.assertEqual(s["read"], 0)
        self.assertFalse([u for u in client.calls if "drucksache-text" in u])
        self.assertEqual(s["joined"], 0)      # e-petitions carry no Aktenzeichen

    def test_code_learnt_from_a_heading_fills_an_inline_subject(self):
        conn, (tax, wl) = store(), taxes()
        headed = OURS.replace("Wohnsitz des Einsenders Inhalt der Eingabe", "Wohnsitz des\nEinsenders").replace(
            "Die Petitionsverfahren abzuschließen\n", "Die Petitionsverfahren abzuschließen\nInhalt der Eingabe\nErbrecht\n")
        tool.run(conn, FakeDip({"100": fixture(), "101": headed}), "2026-10-29", tax=tax, wl=wl, key="K",
                 log=lambda *a: None)
        row8 = conn.execute("SELECT subject FROM de_petition_decisions WHERE drucksache_id='100' AND lfd=8").fetchone()
        self.assertEqual(row8[0], "Erbrecht")

    def test_unreadable_text_is_a_gap_without_the_key(self):
        conn, (tax, wl) = store(), taxes()
        s = tool.run(conn, FakeDip({"100": fixture(), "101": OURS}, fail={"100"}), "2026-10-29", tax=tax, wl=wl,
                     key="K", log=lambda *a: None)
        self.assertEqual((s["read"], s["gaps"]), (1, 1))
        self.assertEqual(tool.why(FetchError("https://x/api/v1/d?apikey=SECRET&format=json", "f", "s", 1, "503")).count(
            "SECRET"), 0)


class Page(unittest.TestCase):
    def test_decided_block_on_the_petitions_page(self):
        conn, (tax, wl) = store(), taxes()
        tool.run(conn, FakeDip({"100": fixture(), "101": OURS}), "2026-10-29", tax=tax, wl=wl, key="K",
                 log=lambda *a: None)
        rows = dpd.decided_rows(conn)
        self.assertEqual(len(rows), 1)
        self.assertEqual((rows[0]["subject"], len(rows[0]["pets"]), rows[0]["outcome"]),
                         ("Schwangerschaftsabbruch", 2, ["Berücksichtigung"]))
        md = country_pages.petitions_page("de", [], {1: "Abortion"}, decided=rows)
        self.assertIn("## Decided by the Bundestag (1)", md)
        self.assertIn("Pet 2-21-15-2120-000111", md)
        self.assertIn("Annahme der Vorlage 2026-10-23 (einstimmig)", md)
        self.assertIn("for action (zur Berücksichtigung)", md)
        self.assertNotIn("Musterort", md)
        self.assertIsNone(country_pages.petitions_page("de", [], {}, decided=[]))


if __name__ == "__main__":
    unittest.main()
