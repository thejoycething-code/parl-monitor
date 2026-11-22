"""Committees in the shared week ahead (20 October 2026, UK-parity package 5):
Croatia's committee sittings and plenary days (src/agendas/hr.py) and the
Camera's committee convocations (src/agendas/it.py). Fixtures saved from the
live pages on 20 October 2026 (tests/fixtures/agenda/)."""
import gzip
import os
import sqlite3
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import agenda, db  # noqa: E402
from src.agendas import hr, it  # noqa: E402
from tests.test_country_agenda import FakeClient  # noqa: E402

FIX = os.path.join(ROOT, "tests", "fixtures", "agenda")


def text(name):
    with gzip.open(os.path.join(FIX, name), "rt", encoding="utf-8") as fh:
        return fh.read()


class CroatiaParsers(unittest.TestCase):
    def test_announcements_keep_committee_sittings_only(self):
        rows = hr.parse_najave(text("hr-najave-2026-10-20.html.gz"))
        self.assertGreater(len(rows), 20)
        cmte = [r for r in rows if hr.is_committee(r[2])]
        self.assertIn(("2026-10-22", "09:00", "36. sjednica Odbora za zaštitu okoliša i prirode",
                       "dvorana Katarine Zrinski, YouTube prijenos",
                       "/hr/press/36-sjednica-odbora-za-zastitu-okolisa-i-prirode-1"), cmte)
        titles = [r[2] for r in cmte]
        self.assertIn("Zajednička tematska sjednica Odbora za turizam i Odbora za pomorstvo, "
                      "promet i infrastrukturu", titles)
        # Receptions and press conferences are not sittings.
        self.assertFalse([t for t in titles if t.startswith(("Konferencija", "Potpredsjednik"))])

    def test_a_sittings_agenda_items_carry_bill_keys(self):
        items = hr.parse_sitting(text("hr-sjednica-zdravstvo-40.html.gz"))
        self.assertEqual([n for n, _t, _d in items], ["1", "2", "3"])     # RAZNO left out
        self.assertIn("ZAKONA O DJELATNOSTIMA U ZDRAVSTVU", items[2][1])
        self.assertEqual(hr.refs_of(items[2][1]), ["11/356"])
        self.assertIn("Hrvatske vode", items[0][2])                      # lines under item 1

    def test_plenary_days_from_the_convening_sentence(self):
        number, days = hr.sitting_days(text("hr-dnevni-red-2026-10-20.html.gz"))
        self.assertEqual(number, "12")
        self.assertEqual(len(days), 24)
        self.assertEqual((days[0], days[-1]), ("2026-09-15", "2026-10-30"))
        self.assertIn("2026-10-01", days)                               # "1., 2. ... listopada"
        pts, nxt = hr.plenary_points(text("hr-dnevni-red-2026-10-20.html.gz"), "2026-10-21",
                                     "2026-12-31")
        self.assertEqual(nxt, "2026-10-21")
        self.assertEqual([p["date"] for p in pts], ["2026-10-21", "2026-10-22", "2026-10-23",
                                                    "2026-10-27", "2026-10-28", "2026-10-29",
                                                    "2026-10-30"])
        self.assertTrue(all(p["kind"] == "plenary" for p in pts))


class CroatiaFetch(unittest.TestCase):
    def test_fetch_and_store(self):
        client = FakeClient({
            "dnevni-red": text("hr-dnevni-red-2026-10-20.html.gz"),
            "najave?page=0": text("hr-najave-2026-10-20.html.gz"),
            "40-sjednica-odbora-za-zdravstvo": text("hr-sjednica-zdravstvo-40.html.gz"),
            "/hr/press/": "<html>no agenda</html>",
        })
        got = hr.fetch(client, "2026-10-20", 63)
        self.assertFalse(got.gaps)
        health = [p for p in got.points if p["body"] ==
                  "40. sjednica Odbora za zdravstvo i socijalnu politiku"]
        self.assertEqual(len(health), 3)
        self.assertEqual(health[2]["refs"], ["11/356"])
        self.assertEqual((health[2]["date"], health[2]["time"], health[2]["kind"]),
                         ("2026-10-20", "13:00", "committee"))
        # A sitting whose page prints no agenda is one point, its own title.
        env = [p for p in got.points if p["title"] ==
               "36. sjednica Odbora za zaštitu okoliša i prirode"]
        self.assertEqual(len(env), 1)
        self.assertEqual(got.next_sitting, "2026-10-20")
        # Page 0 already reaches back past today: page 1 is never asked.
        self.assertFalse([u for u in client.asked if "page=1" in u])
        conn = db.init_db(sqlite3.connect(":memory:"))
        agenda.ensure_schema(conn)
        n, _ours, _gaps = agenda.collect(conn, "hr", client, "2026-10-20", log=lambda *a: None)
        self.assertEqual(n, len(got.points))
        kinds = dict(conn.execute("SELECT kind, COUNT(*) FROM country_agenda WHERE cc='hr' "
                                  "GROUP BY kind").fetchall())
        self.assertGreater(kinds["committee"], 10)
        self.assertEqual(kinds["plenary"], 8)


class ItalyConvocations(unittest.TestCase):
    def test_week_grid_links_each_convocation_from_today(self):
        page = text("it-settimana-2026-10-19.html.gz")
        links = it.week_links(page, "2026-10-21")
        self.assertTrue(links)
        self.assertTrue(all(d >= "2026-10-21" for _u, d, _o in links))
        self.assertIn(("https://www.camera.it/leg19/1099?submit1=invia&slAnnoMese=202610"
                       "&slGiorno=21&shadow_organo_parlamentare=3512", "2026-10-21", "3512"), links)
        self.assertGreater(len(it.week_links(page, "2026-10-19")), len(links))
        self.assertEqual(it.organ_names(page)["3512"], "XII Affari sociali")

    def test_convocation_points_by_slot(self):
        pts = it.parse_convocation(text("it-convocazione-3512-2026-10-21.html.gz"), "u", "3512")
        self.assertGreater(len(pts), 4)
        first = pts[0]
        self.assertEqual((first["date"], first["time"], first["kind"]),
                         ("2026-10-21", "09:00", "committee"))
        self.assertEqual(first["status"], "Sede referente")
        self.assertEqual(first["refs"], ["19/C.2576"])
        self.assertEqual(first["body"], "Camera, XII Commissione (Affari Sociali)")
        self.assertIn("piscine", first["title"])
        nove = pts[1]
        self.assertEqual((nove["time"], nove["status"], nove["refs"]),
                         ("09:15", "Comitato dei nove", ["19/C.2700-A"]))
        # "Al termine": no clock time, the slot's sede still carried.
        later = [p for p in pts if p["time"] is None]
        self.assertTrue(later)
        self.assertEqual(len({p["item_id"] for p in pts}), len(pts))

    def test_fetch_reads_calendar_and_convocations(self):
        client = FakeClient({
            "slGiorno": text("it-convocazione-3512-2026-10-21.html.gz"),
            "active_tab_3806=3811": text("it-settimana-2026-10-19.html.gz"),
            "/leg19/76": text("it-index.html.gz"),
            "calendari_assemblea": text("it-calendario.html.gz"),
        })
        got = it.fetch(client, "2026-10-21", 14)
        self.assertFalse(got.gaps)
        cmte = [p for p in got.points if p["kind"] == "committee"]
        self.assertTrue(cmte)
        self.assertIn("committee business item(s) convened", got.note)


if __name__ == "__main__":
    unittest.main()
