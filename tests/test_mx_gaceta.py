"""Mexico's GitHub half widened (tools/mx_gaceta.py, src/agendas/mx.py; 23
October 2026: Chris, 'Try everything here now'). No network.

Fixtures (tests/fixtures/mx_gaceta/): day issues of the Gaceta Parlamentaria
from the raw archive of the 21 October 2026 runner run (day-*.html, as
fetched, ISO-8859-1), and Wayback copies of an orden del día (20251202-O),
an Anexo III index (20251202-III), a group's proposiciones (20250423-III-2)
and a SITL curricula (curricula-102, e-mail, telephone and birth date
removed)."""

import datetime
import os
import sqlite3
import sys
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import mx_gaceta as g  # noqa: E402
from src import agenda, chamber_store as cs, mx_store  # noqa: E402
from src.agendas import mx  # noqa: E402
from src.http import FetchError  # noqa: E402

FIX = os.path.join(ROOT, "tests", "fixtures", "mx_gaceta")


def page(name):
    with open(os.path.join(FIX, name), "rb") as f:
        return mx.decode(f.read())


def raw(name):
    with open(os.path.join(FIX, name), "rb") as f:
        return f.read()


class AgendaParsers(unittest.TestCase):
    def test_day_issue_anexos(self):
        got = mx.anexos(page("day-2026-10-13.html"))
        codes = [c for c, _h, _t in got]
        self.assertIn("O", codes)
        self.assertIn("OV", codes)
        self.assertIn("III", codes)
        o = [x for x in got if x[0] == "O"][0]
        self.assertEqual(o[1], "/Gaceta/66/2026/oct/20261013-O.html")
        self.assertIn("martes 13 de octubre de 2026", o[2])

    def test_convocatorias_are_dated_committee_points(self):
        pts = mx.convocatorias(page("day-2026-10-13.html"), "2026-10-13", "U")
        self.assertTrue(pts)
        first = pts[0]
        self.assertEqual(first["kind"], "committee")
        self.assertEqual(first["date"], "2026-10-13")
        self.assertEqual(first["time"], "10:00")
        self.assertEqual(first["body"], "Comisión de Medio Ambiente y Recursos Naturales")
        self.assertIn("Orden del Día", first["text"])
        self.assertTrue(first["url"].endswith("#Convocatoria1"))
        self.assertTrue(any(p["date"] == "2026-10-14" for p in pts))

    def test_spanish_dates(self):
        self.assertEqual(mx.spanish_date("el martes 13 de octubre", "2026-10-09"), "2026-10-13")
        self.assertEqual(mx.spanish_date("el lunes 5 de enero", "2026-12-28"), "2027-01-05")
        self.assertEqual(mx.spanish_date("martes 2 de diciembre de 2025"), "2025-12-02")
        self.assertIsNone(mx.spanish_date("sin fecha"))

    def test_orden_del_dia(self):
        sitting, pts = mx.orden(page("20251202-O.html"), "U")
        self.assertEqual(sitting, "2025-12-02")
        kinds = {p["detail"] for p in pts}
        self.assertIn("Minutas", kinds)
        self.assertIn("Declaratoria de publicidad de dictámenes", kinds)
        self.assertEqual(sum(1 for p in pts if p["detail"] == "Iniciativas"), 383)
        self.assertNotIn("Actas de las sesiones anteriores", kinds)
        mins = [p for p in pts if p["detail"] == "Minutas"]
        self.assertTrue(mins[0]["title"].startswith("Con Proyecto de Decreto"))
        self.assertNotIn("Turno a Comisión", mins[0]["title"])
        self.assertEqual(mins[0]["status"], "Turno a Comisión")
        # Numbers and the Gaceta date mark are not part of the words.
        ini = [p for p in pts if p["detail"] == "Iniciativas"][0]
        self.assertTrue(ini["title"].startswith("Que "), ini["title"][:40])
        self.assertEqual(len({p["item_id"] for p in pts}), len(pts))

    def test_fetch_walks_issues_and_keeps_them(self):
        pages = {mx.day_url("2026-10-13"): raw("day-2026-10-13.html"),
                 mx.BASE + "/Gaceta/66/2026/oct/20261013-O.html": raw("20251202-O.html")}

        def get_bytes(url, feed, slug, **_):
            if url in pages:
                return pages[url]
            if url.endswith("-OV.html"):
                raise FetchError(url, feed, slug, 1, "HTTP Error 500")
            raise FetchError(url, feed, slug, 1, "HTTP Error 404: Not Found")
        client = mock.Mock(get_bytes=get_bytes)
        got = mx.fetch(client, "2026-10-13", 63, log=lambda *a: None)
        self.assertIn("2026-10-13", mx.ISSUES)
        self.assertEqual(len(mx.ISSUES), 1)
        self.assertTrue(any(p["kind"] == "committee" for p in got.points))
        self.assertTrue(any(p["kind"] == "plenary" for p in got.points))
        self.assertEqual(len(got.gaps), 1)                 # the OV that answered 500
        self.assertIn("OV", got.gaps[0])

    def test_points_store_in_the_shared_table(self):
        conn = sqlite3.connect(":memory:")
        agenda.ensure_schema(conn)
        pts = mx.convocatorias(page("day-2026-10-13.html"), "2026-10-13", "U")
        got = agenda.classify(conn, mx, pts, agenda.taxonomies(
            agenda.adapter_or_latam("mx")), agenda._empty_watchlist())
        agenda.store(conn, "mx", got, "2026-10-13")
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM country_agenda WHERE cc='mx'")
                         .fetchone()[0], len(pts))


class Proposiciones(unittest.TestCase):
    def test_group_page(self):
        got = g.proposiciones(page("20250423-III-2.html"), "2025-04-23", "U")
        self.assertEqual(len(got), 1)
        p = got[0]
        self.assertEqual(p["asker"], "Ma. Lorena García Jimeno Alcocer")
        self.assertEqual(p["party"], "PAN")
        self.assertTrue(p["title"].startswith("Con punto de acuerdo, por el que se exhorta"))
        self.assertIn("Consideraciones", p["text"])
        self.assertEqual(p["url"], "U#Proposicion1")

    def test_index_lists_group_pages(self):
        got = g.sub_pages(page("20251202-III.html"))
        self.assertEqual([c for c, _h, _t in got], ["III-1", "III-2", "III-5", "III-6"])

    def test_stored_on_ground_as_proposicion(self):
        conn = sqlite3.connect(":memory:")
        cs.ensure_schema(conn, ("mx",))
        issue = page("day-2026-10-13.html")
        pages = {mx.BASE + "/Gaceta/66/2026/oct/20261013-III.html": raw("20251202-III.html")}
        body = raw("20250423-III-2.html").replace(
            b"derechos de ni", b"derechos de las personas por nacer y contra el aborto de ni", 1)

        def get_bytes(url, feed, slug, **_):
            if url in pages:
                return pages[url]
            if url.endswith("-III-2.html"):
                return body
            return raw("20250423-III-2.html").replace(b"Proposicion1", b"Nada1")
        run = cs.Run("mx", conn, mock.Mock(), "2026-10-13", "2026-10-13",
                     mock.Mock(exhausted=lambda: False), cs.load_taxonomies("mx"),
                     log=lambda *a: None)
        g.read_proposiciones(run, mock.Mock(get_bytes=get_bytes),
                             {"2026-10-13": (mx.day_url("2026-10-13"), issue)})
        rows = conn.execute("SELECT question_id, kind, asker, party, answered FROM mx_questions"
                            ).fetchall()
        self.assertEqual(len(rows), 1, rows)
        self.assertEqual(rows[0][1:], ("proposicion", "Ma. Lorena García Jimeno Alcocer", "PAN",
                                       "untracked"))
        self.assertTrue(rows[0][0].startswith("66/prop/20251202-III-2#"))
        reads = conn.execute("SELECT doc_id, feed, segments, matched FROM mx_record_reads"
                             ).fetchall()
        self.assertEqual(reads, [("prop/2026-10-13", "questions", 1, 1)])


class AnexoDates(unittest.TestCase):
    # 14 December 2026: a proposición takes its anexo's date, not the linking issue's.
    def test_anexo_date(self):
        u = "https://gaceta.diputados.gob.mx/Gaceta/62/2014/ene/20140115-III.html#Proposicion3"
        self.assertEqual(g.anexo_date(u, "2014-01-14"), "2014-01-15")
        self.assertEqual(g.anexo_date("https://x/Gaceta/66/2026/nov/20261109-III-2.html", "2026-01-06"), "2026-11-09")
        self.assertEqual(g.anexo_date("https://x/PDF/64/2020/mar/20200331-IV.pdf", "2020-03-31"), "2020-03-31")

    def test_fix_dates(self):
        conn = sqlite3.connect(":memory:")
        cs.ensure_schema(conn, ("mx",))
        conn.execute("INSERT INTO mx_questions (question_id, kind, date, title, url) VALUES "
                     "('62/prop/20140115-III#1', 'proposicion', '2014-01-14', 't', "
                     "'https://x/Gaceta/62/2014/ene/20140115-III.html#Proposicion1')")
        conn.execute("INSERT INTO mx_questions (question_id, kind, date, title, url) VALUES "
                     "('62/prop/20140116-III#1', 'proposicion', '2014-01-16', 't', "
                     "'https://x/Gaceta/62/2014/ene/20140116-III.html#Proposicion1')")
        self.assertEqual(g.fix_dates(conn), 1)
        self.assertEqual([r[0] for r in conn.execute("SELECT date FROM mx_questions ORDER BY question_id")],
                         ["2014-01-15", "2014-01-16"])
        self.assertEqual(g.fix_dates(conn), 0)


class PdfAnnex(unittest.TestCase):
    """A PDF Anexo III (25 November 2026, mx-annex-probe): read when it is not
    the proposiciones, a gap when it is."""

    def run_day(self, title, pdf=None):
        conn = sqlite3.connect(":memory:")
        cs.ensure_schema(conn, ("mx",))
        issue = ('<a class="Anexo" href="/PDF/66/2026/jul/20260722-III.pdf">Anexo III</a> '
                 + title)
        run = cs.Run("mx", conn, mock.Mock(), "2026-11-25", "2026-11-25",
                     mock.Mock(exhausted=lambda: False), cs.load_taxonomies("mx"),
                     log=lambda *a: None)
        client = mock.Mock(get_bytes=mock.Mock(return_value=b"%PDF"))
        with mock.patch.object(g.mxa, "anexos",
                               return_value=[("III", "/PDF/66/2026/jul/20260722-III.pdf", title)]), \
                mock.patch.object(g, "pdf_text", return_value=pdf or ""):
            g.read_proposiciones(run, client, {"2026-07-22": ("U", issue)})
        return conn, run

    def test_other_contents_are_read_not_a_gap(self):
        conn, run = self.run_day("Iniciativas recibidas en la sesión de la Comisión Permanente")
        self.assertEqual(run.gaps, 0)
        reads = conn.execute("SELECT doc_id, version, segments FROM mx_record_reads").fetchall()
        self.assertEqual(reads, [("prop/2026-07-22", "Anexo III is not proposiciones", 0)])

    def test_pdf_proposiciones_unrecognised_stay_a_gap(self):
        conn, run = self.run_day("Proposiciones con punto de acuerdo de los diputados")
        self.assertEqual(run.gaps, 1)
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM mx_record_reads").fetchone()[0], 0)

    def test_pdf_proposiciones_are_read(self):
        # 10 December 2026: the PDF-only anexos read through pypdf.
        conn, run = self.run_day("Proposiciones con punto de acuerdo de los diputados",
                                 pdf=PdfAnexo.TEXT)
        self.assertEqual(run.gaps, 0)
        reads = conn.execute("SELECT doc_id, version, segments FROM mx_record_reads").fetchall()
        self.assertEqual(reads, [("prop/2026-07-22", "Anexo III (PDF)", 2)])


    def test_pdf_without_proposiciones_is_read(self):
        conn, run = self.run_day("Proposiciones con punto de acuerdo de los diputados",
                                 pdf=PdfAnexo.NONE)
        self.assertEqual(run.gaps, 0)
        reads = conn.execute("SELECT doc_id, version, segments FROM mx_record_reads").fetchall()
        self.assertEqual(reads, [("prop/2026-07-22", "Anexo III (PDF): no proposiciones", 0)])


class CommentedLinks(unittest.TestCase):
    def test_links_in_comments_are_not_anexos(self):
        page = ('<p><a href="/Gaceta/65/2023/sep/20230919-III-1.html">Anexo III-1</a> Morena</p>'
                '<!-- <p><a href="/Gaceta/65/2023/sep/20230919-III-3.html">Anexo III-3</a> PRI</p> -->')
        self.assertEqual([c for c, _h, _t in g.mxa.anexos(page)], ["III-1"])


class MissingGroupPage(unittest.TestCase):
    """10 December 2026: a group page that will not download leaves the day
    owed; 2023-09-19, marked read before this, is asked once more."""

    def run_(self, conn):
        return cs.Run("mx", conn, mock.Mock(), "2026-12-10", "2026-12-10",
                      mock.Mock(exhausted=lambda: False), cs.load_taxonomies("mx"),
                      log=lambda *a: None)

    def client(self, fail):
        def get(url, feed, slug):
            if fail and slug.endswith("III-3"):
                raise g.FetchError(url, feed, slug, 3, "timeout")
            return b"<html></html>"
        return mock.Mock(get_bytes=mock.Mock(side_effect=get))

    def read_day(self, conn, fail):
        run = self.run_(conn)
        issue = '<a href="/Gaceta/65/2023/sep/20230919-III.html">Anexo III</a> Proposiciones'
        with mock.patch.object(g, "proposiciones_anexo",
                               return_value=("III", "/Gaceta/65/2023/sep/20230919-III.html", "Proposiciones")), \
                mock.patch.object(g, "sub_pages", return_value=[
                    ("III-1", "/Gaceta/65/2023/sep/20230919-III-1.html", "a"),
                    ("III-3", "/Gaceta/65/2023/sep/20230919-III-3.html", "b")]):
            g.read_proposiciones(run, self.client(fail), {"2023-09-19": ("U", issue)})
        return run

    def test_missing_page_is_partial(self):
        conn = sqlite3.connect(":memory:")
        cs.ensure_schema(conn, ("mx",))
        run = self.read_day(conn, fail=True)
        self.assertEqual(run.gaps, 1)
        self.assertEqual(cs.read_state(conn, "mx", "prop/2023-09-19"), (g.ALL_PAGES, "partial"))
        self.read_day(conn, fail=False)
        self.assertEqual(cs.read_state(conn, "mx", "prop/2023-09-19"), (g.ALL_PAGES, "read"))

    def test_old_read_of_the_listed_day_is_read_again(self):
        # 10 December 2026, run 48666646234: read_proposiciones skipped it too.
        conn = sqlite3.connect(":memory:")
        cs.ensure_schema(conn, ("mx",))
        self.run_(conn).read("prop/2023-09-19", "questions", "2023-09-19", "Anexo III", 10, 0, 0)
        self.read_day(conn, fail=False)
        self.assertEqual(cs.read_state(conn, "mx", "prop/2023-09-19"), (g.ALL_PAGES, "read"))

    def test_old_read_of_the_listed_day_is_asked_again(self):
        conn = sqlite3.connect(":memory:")
        cs.ensure_schema(conn, ("mx",))
        run = self.run_(conn)
        run.read("prop/2023-09-19", "questions", "2023-09-19", "Anexo III", 10, 0, 0)
        run.read("prop/2023-09-18", "questions", "2023-09-18", "Anexo III", 3, 0, 0)
        asked = []
        with mock.patch.object(g.mxa, "LOOKBACK_DAYS", 0), \
                mock.patch.object(g, "read_proposiciones",
                                  side_effect=lambda r, c, d: asked.extend(d)), \
                mock.patch.object(g, "proposiciones_anexo", return_value=("III", "h", "t")):
            g.read_backlog(run, mock.Mock(get_bytes=mock.Mock(return_value=b"<html></html>")),
                           mock.Mock(exhausted=lambda: False), floor="2023-09-18")
        self.assertIn("2023-09-19", asked)
        self.assertNotIn("2023-09-18", asked)


class Backlog(unittest.TestCase):
    """The older issues' proposiciones (13 November 2026): newest first, each
    day once, a day with no issue remembered, stopped by its own clock."""

    def run_for(self, conn, today, exhausted=lambda: False):
        return cs.Run("mx", conn, mock.Mock(), today, today, mock.Mock(exhausted=lambda: False),
                      cs.load_taxonomies("mx"), log=lambda *a: None)

    def test_reads_back_to_the_floor_once(self):
        conn = sqlite3.connect(":memory:")
        cs.ensure_schema(conn, ("mx",))
        today = "2026-10-30"
        first = (datetime.date(2026, 10, 30) - datetime.timedelta(days=mx.LOOKBACK_DAYS + 1))
        issue_day = (first - datetime.timedelta(days=1)).isoformat()
        floor = (first - datetime.timedelta(days=3)).isoformat()
        issue = raw("day-2026-10-13.html")
        pages = {mx.day_url(issue_day): issue}
        asked = []

        def get_bytes(url, feed, slug, **_):
            asked.append(url)
            if url in pages:
                return pages[url]
            if "-III" in url:
                return raw("20251202-III.html") if url.endswith("-III.html") else raw(
                    "20250423-III-2.html")
            raise FetchError(url, feed, slug, 1, "HTTP Error 404: Not Found")
        client = mock.Mock(get_bytes=get_bytes)
        run = self.run_for(conn, today)
        n = g.read_backlog(run, client, mock.Mock(exhausted=lambda: False), floor=floor)
        self.assertEqual(n, 4)                                  # floor..first, inclusive
        days = [u for u in asked if "-III" not in u]
        self.assertEqual(days, [mx.day_url((first - datetime.timedelta(days=i)).isoformat())
                                for i in range(4)])
        reads = dict(conn.execute("SELECT doc_id, version FROM mx_record_reads").fetchall())
        self.assertEqual(reads["prop/" + first.isoformat()], "no issue")
        self.assertIn("prop/" + issue_day, reads)
        # The next run asks nothing: every day is remembered.
        asked.clear()
        self.assertEqual(g.read_backlog(self.run_for(conn, today), client,
                                        mock.Mock(exhausted=lambda: False), floor=floor), 0)
        self.assertEqual(asked, [])

    def test_shards_split_the_days_once_each(self):
        # The history backfill side by side (10 December 2026).
        today = "2026-10-30"
        first = datetime.date(2026, 10, 30) - datetime.timedelta(days=mx.LOOKBACK_DAYS + 1)
        floor = (first - datetime.timedelta(days=7)).isoformat()
        seen = []
        for k in range(3):
            conn = sqlite3.connect(":memory:")
            cs.ensure_schema(conn, ("mx",))

            def get_bytes(url, feed, slug, **_):
                seen.append(url)
                raise FetchError(url, feed, slug, 1, "HTTP Error 404: Not Found")
            g.read_backlog(self.run_for(conn, today), mock.Mock(get_bytes=get_bytes),
                           mock.Mock(exhausted=lambda: False), floor=floor, shard=(k, 3))
        self.assertEqual(sorted(seen), sorted(mx.day_url((first - datetime.timedelta(days=i)).isoformat())
                                              for i in range(8)))

    def test_stops_on_its_own_clock_and_restores_the_runs(self):
        conn = sqlite3.connect(":memory:")
        cs.ensure_schema(conn, ("mx",))
        run = self.run_for(conn, "2026-10-30")
        main_budget = run.budget
        client = mock.Mock(get_bytes=mock.Mock(side_effect=AssertionError("no fetch")))
        self.assertEqual(g.read_backlog(run, client, mock.Mock(exhausted=lambda: True)), 0)
        self.assertIs(run.budget, main_budget)
        self.assertTrue(run.stopped)


class SeatChanges(unittest.TestCase):
    def test_oaths(self):
        ev = g.seat_events(page("day-2026-04-08.html"), "U")
        oaths = [(e["name"], e["effective"], e["seat"]) for e in ev if e["event"] == "protesta"]
        self.assertIn(("Severiano Roberto Hernández Ríos", "2026-04-07",
                       "primer distrito electoral del estado de Chihuahua"), oaths)
        self.assertIn(("Alfonso Armando Vidales Vargas Ochoa", "2026-04-07",
                       "quinta circunscripción plurinominal"), oaths)

    def test_leave_and_return_with_spelled_out_days(self):
        ev = g.seat_events(page("day-2025-12-03.html"), "U")
        leave = [e for e in ev if e["event"] == "licencia"][0]
        self.assertEqual((leave["name"], leave["effective"], leave["sitting"]),
                         ("María Josefina Gamboa Torales", "2025-12-30", "2025-12-02"))
        self.assertEqual(leave["seat"], "cuarto distrito electoral del estado de Veracruz")
        listed = g.seat_events(page("day-2026-04-15.html"), "U")
        back = {(e["name"], e["effective"]) for e in listed if e["event"] == "reincorporacion"}
        self.assertEqual(back, {("Daniel Murguía Lardizábal", "2026-04-10"),
                                ("David Alejandro Cortés Mendoza", "2026-04-10")})

    def test_names_match_sitl_surnames_first(self):
        self.assertEqual(g.name_key("Hernández Ríos Severiano Roberto"),
                         g.name_key("Severiano Roberto Hernández Ríos"))
        self.assertEqual(g.spoken_date("quince de septiembre del año en curso", "2026"),
                         "2026-09-15")
        self.assertEqual(g.spoken_date("25 de febrero", "2026"), "2026-02-25")

    def test_stored_and_dated_for_length_of_service(self):
        from src import member_service as ms
        conn = sqlite3.connect(":memory:")
        mx_store.ensure_schema(conn)
        conn.execute("INSERT INTO mx_members (member_key, legislature, dipt, name, party, last_seen) "
                     "VALUES ('66/501', 66, 501, 'Hernández Ríos Severiano Roberto', 'MORENA', "
                     "'2026-10-21'), ('66/12', 66, 12, 'Acosta Islas Anabel', 'MORENA', '2026-10-21')")
        ev = g.seat_events(page("day-2026-04-08.html"), "U")
        g.store_seat_events(conn, ev, g.members_by_name(conn), "2026-10-23")
        got = conn.execute("SELECT member_key, effective FROM mx_seat_events WHERE event='protesta' "
                           "AND member_key IS NOT NULL").fetchall()
        self.assertEqual(got, [("66/501", "2026-04-07")])
        periods = ms.from_mx_store(conn, None, "2026-10-23", log=lambda *a: None)["mx-sitl"][0]
        by = {p["member_key"]: p for p in periods}
        self.assertEqual((by["66/501"]["start"], by["66/501"]["precision"]), ("2026-04-07", "day"))
        self.assertEqual(by["66/12"]["precision"], "term")


class Profiles(unittest.TestCase):
    def test_curricula(self):
        got = g.curricula(raw("curricula-102.html").decode("utf-8", "replace"))
        self.assertEqual(got["principio"], "Mayoría Relativa")
        self.assertEqual((got["entidad"], got["distrito"], got["curul"]), ("Hidalgo", "5", "K-407"))
        self.assertEqual(got["suplente"], "Isamar Chávez Pérez")
        self.assertEqual(got["commissions"][0], {"name": "Justicia", "role": "Secretaría",
                                                 "comt": 32})
        self.assertEqual(len(got["commissions"]), 3)

    def test_read_profiles_stops_on_a_changed_layout(self):
        conn = sqlite3.connect(":memory:")
        mx_store.ensure_schema(conn)
        for d in (1, 2, 3, 4):
            conn.execute("INSERT INTO mx_members (member_key, legislature, dipt, name, last_seen) "
                         "VALUES (?, 66, ?, 'X', '2026-10-21')", ("66/{0}".format(d), d))
        client = mock.Mock(get_bytes=lambda *a, **k: b"<html>nothing</html>")
        read, listed, gaps = g.read_profiles(conn, client, "2026-10-23",
                                             mock.Mock(exhausted=lambda: False))
        self.assertEqual((read, listed, len(gaps)), (0, 4, 3))

    def test_profiles_due_every_28_days(self):
        conn = sqlite3.connect(":memory:")
        mx_store.ensure_schema(conn)
        self.assertTrue(g.profiles_due(conn, "2026-10-23"))
        conn.execute("INSERT INTO mx_profiles (member_key, read_on) VALUES ('66/1', '2026-10-10')")
        self.assertFalse(g.profiles_due(conn, "2026-10-23"))
        self.assertTrue(g.profiles_due(conn, "2026-11-07"))


class Wiring(unittest.TestCase):
    def test_collect_job_runs_it_before_length_of_service(self):
        src = open(os.path.join(ROOT, "jobs", "mx-collect.sh"), encoding="utf-8").read()
        self.assertLess(src.index("tools/mx_gaceta.py"), src.index("tools/member_service.py mx"))

    def test_no_new_schedule(self):
        wf = open(os.path.join(ROOT, ".github", "workflows", "mx-weekly.yml"),
                  encoding="utf-8").read()
        self.assertNotIn("\n  schedule:", wf.split("jobs:")[0])

    def test_edition_has_the_week_ahead(self):
        from src.editions import mx as ed
        self.assertIsNotNone(ed.COUNTRY.week_ahead)


class PdfAnexo(unittest.TestCase):
    """The PDF-only proposiciones anexos (10 December 2026)."""

    TEXT = ("Gaceta Parlamentaria\n"
            "Con punto de acuerdo, por el que se exhorta a la Secretaría de Salud a garantizar "
            "la atención materna,\na cargo de la diputada Ana López Pérez, del Grupo "
            "Parlamentario de Morena.\n"
            "La que suscribe somete a consideración la siguiente proposición sobre el aborto.\n"
            "Proposición con punto de acuerdo, relativo a la infraestructura carretera, suscrita "
            "por el diputado Luis Gómez, del Grupo Parlamentario del PAN.\n"
            "El suscrito expone las carreteras.\n")

    def test_split_at_each_heading_with_asker_and_party(self):
        got = g.pdf_proposiciones(self.TEXT, "2023-07-21", "https://x/a.pdf")
        self.assertEqual(len(got), 2)
        self.assertEqual(got[0]["asker"], "Ana López Pérez")
        self.assertEqual(got[0]["party"], "Morena")
        self.assertIn("aborto", got[0]["text"])
        self.assertNotIn("carreteras", got[0]["text"])
        self.assertEqual(got[1]["party"], "PAN")

    # From the real 2020-03-26 IV and 2018-10-15 I PDFs (pypdf text, trimmed).
    CONTENTS = ("GacetaParlamentaria\n"
                "Año XXIII Palacio Legislativo de San Lázaro, jueves 26 de marzo de 2020 Número 5487-IV\n"
                "Jueves 26 de marzo\nCONTENIDO\nProposiciones\n"
                "Con punto de acuerdo, a fin de exhortar al gobierno\nfederal a modificar el reglamento, "
                "a cargo del diputado Alejandro Viedma\nVelázquez, del Grupo Parlamentario de Morena\n"
                "Con punto de acuerdo, a fin de exhortar al gobierno\nfederal a adoptar medidas, "
                "suscrita por los\ndiputados René Juárez Cisneros y Héctor Yunes\nLanda e integrantes "
                "del Grupo Parlamentario del\nPRI\n"
                "3\n11\nPase a la página 2\nAnexo IV\n"
                "Gaceta Parlamentaria Jueves 26 de marzo de 2020\n"
                "Con punto de acuerdo, para exhortar a la Profeco a\nvigilar los precios, a cargo de la\n"
                "diputada Ana Laura Bernal Camarena, del Grupo\nParlamentario del PT\n"
                "Efemérides\nCon motivo del 30 de marzo, a cargo de la diputada X, del Grupo\n"
                "Parlamentario del PT\n"
                "59\n65\n1 \n \nPROPOSICIÓN CON PUNTO DE ACUERDO PARA EXHORTAR\n"
                "Con punto de acuerdo, para exhortar a la Secretaria de Hacienda, a cargo de Z, del "
                "Grupo Parlamentario de Morena.\n")
    NONE = ("GacetaParlamentaria\nLunes 15 de octubr e\nCONTENIDO\nAcuerdos\n"
            "De la Junta de Coordinación Política, relativo al procedimien-\nto a seguir\n"
            "Anexo I\nJunta de Coordinación Política\n")

    def test_contents_list_is_read(self):
        got = g.pdf_proposiciones(self.CONTENTS, "2020-03-26", "u")
        self.assertEqual(len(got), 3)
        self.assertEqual((got[0]["asker"], got[0]["party"]), ("Alejandro Viedma Velázquez", "Morena"))
        self.assertEqual((got[1]["asker"], got[1]["party"]),
                         ("René Juárez Cisneros y Héctor Yunes Landa", "PRI"))
        self.assertEqual((got[2]["asker"], got[2]["party"]), ("Ana Laura Bernal Camarena", "PT"))
        self.assertTrue(got[2]["text"].startswith("Con punto de acuerdo, para exhortar a la Profeco"))

    def test_contents_without_proposiciones(self):
        self.assertEqual(g.pdf_contents(self.NONE), (True, False, []))
        self.assertEqual(g.pdf_proposiciones(self.NONE, "2018-10-15", "u"), [])

    def test_no_heading_is_nothing(self):
        self.assertEqual(g.pdf_proposiciones("Programa de trabajo de la comisión", "2023-07-21", "u"), [])
        self.assertEqual(g.pdf_text(b"not a pdf"), "")


if __name__ == "__main__":
    unittest.main()


class HistoryAnexo(unittest.TestCase):
    """5 December 2026 (history probe run 47498237596): before 2024 the Anexo
    III is often the Iniciativas; the proposiciones anexo is found by title,
    and each issue is filed under its own legislature."""

    def issue(self, *anexos):
        return "".join('<p><a href="/Gaceta/64/2019/oct/20191001-{0}.html">Anexo {0}</a> {1}</p>'
                       .format(c, t) for c, t in anexos)

    def test_iii_titled_proposiciones(self):
        page = self.issue(("II", "Iniciativas"), ("III", "Proposiciones"))
        self.assertEqual(g.proposiciones_anexo(page)[0], "III")

    def test_iii_is_iniciativas_and_another_is_proposiciones(self):
        page = self.issue(("III", "Iniciativas"), ("IV", "Proposiciones con punto de acuerdo"))
        self.assertEqual(g.proposiciones_anexo(page)[0], "IV")

    def test_iii_is_iniciativas_alone(self):
        page = self.issue(("III", "Iniciativas"))
        self.assertEqual(g.proposiciones_anexo(page)[2], "Iniciativas")

    def test_untitled_iii_is_still_taken(self):
        page = self.issue(("III", ""))
        self.assertEqual(g.proposiciones_anexo(page)[0], "III")

    def test_before_the_lxiv_only_an_anexo_titled_proposiciones(self):
        # 14 December 2026 (probe run 49388819855): the LXII and LXIII number anexos by business.
        page = self.issue(("III", "Dictámenes a discusión"), ("IV", "Dictámenes a discusión de puntos de acuerdo"),
                          ("V", "Iniciativas"), ("VI", "Proposiciones de urgente u obvia resolución"))
        self.assertEqual(g.proposiciones_anexo(page, "2013-04-02")[0], "VI")
        self.assertIsNone(g.proposiciones_anexo(self.issue(("III", "Dictámenes negativos")), "2013-10-01"))
        self.assertEqual(g.proposiciones_anexo(page, "2019-10-01")[0], "III")   # the LXIV as before

    def test_sub_pages_of_another_code(self):
        page = self.issue(("IV", "Proposiciones"), ("IV-1", "Morena"), ("III-1", "x"))
        self.assertEqual([c for c, _h, _t in g.sub_pages(page, "IV")], ["IV-1"])

    def test_day_url_by_legislature(self):
        self.assertIn("/Gaceta/64/2019/", g.mxa.day_url("2019-10-01"))
        self.assertIn("/Gaceta/65/2021/", g.mxa.day_url("2021-09-01"))
        self.assertIn("/Gaceta/66/2026/", g.mxa.day_url("2026-10-13"))


class LxiIndexTests(unittest.TestCase):
    def test_lxi_issue_anexos_titled_in_table_cells_relative_links(self):
        # 15 December 2026: the LXI sets each anexo in its own table, no </p>,
        # sometimes listing the next day's anexos first.
        page = ('<table><tr><td><a href="20091111-III.html">Anexo III</a></td><td><font>Proposiciones</font>'
                '</td></tr></table><table><tr><td><a href="20091110-II.html">Anexo II</a></td><td><font>Iniciativas'
                '\r\n</font></td></tr></table><table><tr><td><a href="20091110-III.html">Anexo III</a></td><td>'
                '<font>Proposiciones\r\n</font></td></tr></table><table><tr><td><a href="20091110-IV.html">Anexo IV'
                '</a></td><td><font>Proposiciones II</font></td></tr></table>')
        self.assertEqual(g.proposiciones_anexo(page, "2009-11-10")[:2], ("III", "20091110-III.html"))
        self.assertEqual(g.absolute("20091110-III.html", "2009-11-10"), "/Gaceta/61/2009/nov/20091110-III.html")
        self.assertEqual(g.absolute("/Gaceta/62/x.html", "2012-10-02"), "/Gaceta/62/x.html")
        self.assertEqual([a[:2] for a in g.more_anexos(page, "2009-11-10", "III")],
                         [("IV", "/Gaceta/61/2009/nov/20091110-IV.html")])


class LxiAnexoTests(unittest.TestCase):
    def test_propo_anchors_self_closing(self):
        # 16 December 2026 (raw-2026-12-16, 20101207-VII): "#Propo<n>" and <a name="Propo1"/>.
        page = ('<div class="Indice"><a class="Indice" href="#Propo1">Con punto de acuerdo, por el que se exhorta '
                'a la SHCP, a cargo del diputado Rafael Rodríguez González, del Grupo Parlamentario del PRI</a>'
                '<a class="Indice" href="#ProposicionUOR1">Con punto de acuerdo de urgente resolución, a cargo de '
                'la diputada Gabriela Cuevas Barron, del Grupo Parlamentario del PAN</a></div>'
                '<a name="Propo1"/><p>Texto uno de la proposición.</p>'
                '<a name="ProposicionUOR1"></a><p>Texto dos.</p>')
        got = g.proposiciones(page, "2010-12-07", "u")
        self.assertEqual([(p["n"], p["asker"], p["text"]) for p in got],
                         [("Propo1", "Rafael Rodríguez González", "Texto uno de la proposición."),
                          ("ProposicionUOR1", "Gabriela Cuevas Barron", "Texto dos.")])
        self.assertEqual(got[0]["url"], "u#Propo1")

    def test_lxi_mixed_titles(self):
        self.assertTrue(g.older_title("Iniciativas y proposiciones", "2010-09-14"))
        self.assertFalse(g.older_title("Dictámenes negativos de proposiciones", "2011-03-09"))
        self.assertFalse(g.older_title("Iniciativas y proposiciones", "2013-04-02"))

    def test_pre_2018_days_read_before_all_anchors_are_asked_again(self):
        conn = sqlite3.connect(":memory:")
        cs.ensure_schema(conn, ("mx",))
        run = cs.Run("mx", conn, None, "2026-12-16", "2026-12-16", None, {})
        run.read("prop/2011-03-01", "questions", "2011-03-01", g.OLD_ALL_PAGES, 5, 0, 0)
        run.read("prop/2020-03-01", "questions", "2020-03-01", g.OLD_ALL_PAGES, 5, 0, 0)
        run.read("prop/2011-03-02", "questions", "2011-03-02", g.ALL_PAGES, 5, 0, 0)
        run.read("prop/2011-03-03", "questions", "2011-03-03", g.LXI_ALL_PAGES, 5, 0, 0)
        run.read("prop/2014-03-02", "questions", "2014-03-02", g.ALL_PAGES, 5, 0, 0)
        self.assertFalse(g.done_day(conn, "prop/2011-03-01"))
        self.assertTrue(g.done_day(conn, "prop/2020-03-01"))
        # LXI days read before the lone pages were (18 December 2026): once more.
        self.assertFalse(g.done_day(conn, "prop/2011-03-02"))
        self.assertTrue(g.done_day(conn, "prop/2011-03-03"))
        self.assertTrue(g.done_day(conn, "prop/2014-03-02"))


def test_proposiciones_2009_layout():
    # Sep 2009 to about May 2010: "#Prop<date>-<n>" links, uppercase NAME anchors.
    page = ('<b><font size=+0><a href="#Proposiciones">Proposiciones</a></font></b>\r\n<ul>\r\n<li>\r\n'
            '<font size=+0><a href="#Prop20091110-1">C</a>on punto de acuerdo, relativo a la vida,\r\n'
            'a cargo del diputado Jos&eacute; Luis Soto\r\nOseguera, del Grupo Parlamentario del PRI</font></li></ul>\r\n'
            '<ul>\r\n<li>\r\n<font size=+0><a href="#Prop20091110-2">C</a>on punto de acuerdo, sobre salud, '
            'a cargo de la diputada Ana P&eacute;rez, del Grupo Parlamentario del PAN</font></li></ul>\r\n'
            '<p><a NAME="Proposiciones"></a>\r\n<a NAME="Prop20091110-1"></a>\r\n'
            '<font color="#c00000">CON PUNTO DE ACUERDO, RELATIVO A LA VIDA</font><p>Primero texto.</p>\r\n'
            '<p><a NAME="Prop20091110-2"></a><p>Segundo texto.</p><a NAME="Excitativas"></a><p>Otra cosa</p>')
    out = g.proposiciones(page, "2009-11-10", "http://x/2009/nov/20091110-III.html")
    assert [p["n"] for p in out] == ["Prop20091110-1", "Prop20091110-2"]
    assert out[0]["title"].startswith("Con punto de acuerdo, relativo a la vida")
    assert out[0]["asker"] == "José Luis Soto Oseguera" and out[0]["party"] == "PRI"
    assert "Primero texto." in out[0]["text"] and "Segundo" not in out[0]["text"]
    assert "Otra cosa" not in out[1]["text"]
    assert out[1]["url"].endswith("#Prop20091110-2")


def test_proposiciones_2009_extra_pages():
    # 20090910-A: named id; 20091022-I: Senate remits skipped, an unlisted block read.
    page = ('<li><font size=+0><a href="#Prop20090910Mich">C</a>on punto de acuerdo, sobre Michoac&aacute;n, '
            'a cargo del diputado Juan P&eacute;rez, del Grupo Parlamentario del PRD</font></li>'
            '<li><font size=+0><a href="#Prop20091022Sen1">D</a>e la C&aacute;mara de Senadores, con el que remite '
            'proposici&oacute;n con punto de acuerdo</font></li>'
            '<a NAME="Prop20090910Mich"></a><p>Texto uno.</p><a NAME="Prop20091022Sen1"></a><p>Senado.</p>'
            '<a NAME="Prop20091022-1"></a>\n<br>\n<font color="#c00000"><font size=+0>CON PUNTO DE ACUERDO, '
            'POR EL QUE SE EXHORTA A LA PGR, A CARGO\nDEL DIPUTADO ANTONIO BEN&Iacute;TEZ LUCHO, DEL GRUPO '
            'PARLAMENTARIO DEL\nPRI</font></font>\n<p>Texto dos.</p>')
    out = g.proposiciones(page, "2009-10-22", "http://x/20091022-I.html")
    assert [p["n"] for p in out] == ["Prop20090910Mich", "Prop20091022-1"]
    assert out[0]["text"] == "Texto uno."
    assert out[1]["asker"] == "Antonio Benítez Lucho" and out[1]["party"] == "PRI"
    assert "Texto dos." in out[1]["text"]


def test_proposiciones_lone_page():
    # 20091028-I: one proposición alone, no index.
    page = ('<center>Gaceta Parlamentaria</center><hr>\r\n<font color="#c00000"><font size=+0>PROPOSICI&Oacute;N CON\r\n'
            'PUNTO DE ACUERDO, POR EL QUE SE SOLICITA RECURSOS, SUSCRITA POR EL DIPUTADO OVIDIO\r\n'
            'CORT&Aacute;ZAR RAMOS DEL GRUPO PARLAMENTARIO DEL PAN</font></font>\r\n<p><font>Texto.</font>')
    out = g.proposiciones(page, "2009-10-28", "http://x/20091028-I.html")
    assert len(out) == 1 and out[0]["n"] == "Prop20091028"
    assert out[0]["asker"] == "Ovidio Cortázar Ramos" and out[0]["party"] == "PAN"
    assert out[0]["text"] == "Texto."


def test_organ_acuerdos_only_page_names_no_deputy():
    t = ("Proposición de acuerdo de la Junta de Coordinación Política, por el que se integra la delegación "
         "que participará en la XVII Reunión Interparlamentaria México-Canadá")
    assert not g.DEPUTY_PRESENTER.search(t)
    assert g.DEPUTY_PRESENTER.search("relativo a la salud, a cargo del diputado Juan Pérez, del Grupo Parlamentario")


class IssueProposiciones(unittest.TestCase):
    """LXI issues with no anexo print their proposiciones in the issue (18 December 2026)."""

    def run_(self, conn):
        return cs.Run("mx", conn, mock.Mock(), "2026-12-18", "2026-12-18", mock.Mock(exhausted=lambda: False),
                      cs.load_taxonomies("mx"), log=lambda *a: None)

    def test_read_none_or_owed(self):
        conn = sqlite3.connect(":memory:")
        cs.ensure_schema(conn, ("mx",))
        run = self.run_(conn)
        with_props = ('<a href="#Proposiciones">Proposiciones</a><li><font><a href="#Prop20110822-1">C</a>on punto '
                      'de acuerdo, sobre el aborto, a cargo del diputado Juan P&eacute;rez, del Grupo Parlamentario '
                      'del PAN</font></li><a NAME="Prop20110822-1"></a><p>Texto sobre el aborto.</p>')
        g.read_issue_proposiciones(run, "prop/2011-08-22", "2011-08-22", "http://x/20110822.html", with_props)
        g.read_issue_proposiciones(run, "prop/2011-08-23", "2011-08-23", "http://x/20110823.html",
                                   '<a href="#Avisos">Avisos</a>')
        g.read_issue_proposiciones(run, "prop/2011-08-24", "2011-08-24", "http://x/20110824.html",
                                   '<a href="#Proposiciones">Proposiciones</a><p>???</p>')
        self.assertEqual(cs.read_state(conn, "mx", "prop/2011-08-22"), ("no Anexo III, issue read", "read"))
        self.assertEqual(cs.read_state(conn, "mx", "prop/2011-08-23"), ("no Anexo III, none in issue", "read"))
        self.assertEqual(cs.read_state(conn, "mx", "prop/2011-08-24"), ("no Anexo III", "partial"))


def test_lists_of_old_proposiciones_are_not_new_ones():
    # 18 December 2026: 20120713-II (PDF) and 20101215-I.
    assert g.DISCARD_LIST.search("DA A CO-\nNOCER SOBRE EL DESECHAMIENTO DE 710 PROPOSICIO-\nNES CON PUNTO")
    assert g.ADOPTED_LIST.search("De la Junta de Coordinación Política, por el que hace suyas proposiciones con "
                                 "punto de acuerdo presentadas por diputados")


def test_lone_proposicion_in_issue_section():
    # 2010-02-05: the issue's own Proposiciones section, one item, no link or anchor.
    page = ('<a href="#Proposiciones">Proposiciones</a><li><font>Con punto de acuerdo, x</font></li>'
            '<a NAME="Comunicaciones"></a><font color="#C00000"><font size=+0>CON PUNTO DE ACUERDO, OTRA COSA'
            '</font></font><p>No.</p>'
            '<a NAME="Proposiciones"></a>\n<font color="#C00000"><font size=+0>CON PUNTO DE ACUERDO, A FIN DE '
            'SOLICITAR, SUSCRITA POR\nEL DIPUTADO JAIME &Aacute;LVAREZ CISNEROS, DEL GRUPO PARLAMENTARIO DE '
            'CONVERGENCIA, Y RECIBIDA EN LA SESI&Oacute;N DEL JUEVES 4 DE FEBRERO DE 2010</font></font>'
            '<p>Consideraciones.</p><a NAME="Convocatorias"></a><p>Convocatoria.</p>')
    out = g.proposiciones(page, "2010-02-05", "http://x/20100205.html")
    assert len(out) == 1 and out[0]["title"].startswith("CON PUNTO DE ACUERDO, A FIN DE SOLICITAR")
    assert out[0]["asker"] == "Jaime Álvarez Cisneros" and out[0]["party"] == "Convergencia"
    assert out[0]["text"] == "Consideraciones."
