"""El Salvador: Asamblea Legislativa votes, sessions and deputies
(tools/sv_rollcalls.py, src/sv_pdf.py). No network.

Fixtures under tests/fixtures/sv/ are real responses saved on 9 October 2026.
The five vote PDFs had their image, metadata and embedded font-program
streams emptied to keep the repository small (345-545 KB -> 48-111 KB);
every page content stream, font dictionary and ToUnicode map is untouched,
and the text read from each file was checked to be identical before and
after.
"""

import datetime
import gzip
import importlib.util
import json
import os
import sqlite3
import sys
import unittest
import zlib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db, sv_pdf, sv_store  # noqa: E402
from src.http import FetchError  # noqa: E402

FIX = os.path.join(ROOT, "tests", "fixtures", "sv")


def _load():
    spec = importlib.util.spec_from_file_location("sv_rollcalls", os.path.join(ROOT, "tools", "sv_rollcalls.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


sv = _load()


def fixture(name):
    with open(os.path.join(FIX, name), "rb") as fh:
        data = fh.read()
    return gzip.decompress(data) if name.endswith(".gz") else data


class FakeClient:
    """Serves fixtures by URL; records what was asked."""

    def __init__(self, gets=None, posts=None):
        self.gets = gets or {}
        self.posts = posts or {}
        self.asked = []

    def _get(self, url):
        self.asked.append(url)
        for key, value in self.gets.items():
            if key in url:
                if isinstance(value, Exception):
                    raise value
                return value
        raise FetchError(url, "sv", "x", 1, "no fixture")

    def get_json(self, url, feed, slug, **kw):
        return json.loads(self._get(url))

    def get_text(self, url, feed, slug, **kw):
        return self._get(url).decode("utf-8")

    def get_bytes(self, url, feed, slug, **kw):
        return self._get(url)

    def post_form(self, url, fields, feed, slug, **kw):
        key = (url.rsplit("/", 1)[-1], tuple(sorted(fields.items())))
        self.asked.append(key)
        if key not in self.posts:
            if key[0] == "historico-sesion-ajax":
                # what the archive answers for a day with no sitting
                return '{"sesiones":null,"validar":false,"archivos":[]}'
            raise FetchError(url, "sv", slug, 1, "no fixture")
        return self.posts[key].decode("utf-8")


def store():
    return db.init_db(sqlite3.connect(":memory:"))


class LabelTests(unittest.TestCase):
    def test_dictamen_labels(self):
        self.assertEqual(sv.classify_label("COMISION DE HACIENDA DICTAMEN # 267 FAVORABLE"),
                         ("dictamen", 267, None, "HACIENDA"))
        kind, n, _, com = sv.classify_label("COM. DE SALUD, AGRICULTURA Y MEDIO AMBIENTE DICT#13 APROBANDO INFORME")
        self.assertEqual((kind, n), ("dictamen", 13))
        self.assertTrue(com.startswith("SALUD"))
        self.assertEqual(sv.classify_label("COM. DE TECNOLOGIA TURISMO E INVERSION DICT. #26 FAVORABLE")[:2],
                         ("dictamen", 26))
        self.assertEqual(sv.classify_label("Dictamen #11 Favorable - Ley para la Estabilidad del Sistema Financiero")[:2],
                         ("dictamen", 11))
        self.assertEqual(sv.classify_label("COMISION DE HACIENDA DICTAMEN No148 FAVORABLE")[:2], ("dictamen", 148))
        self.assertEqual(sv.classify_label("HACIENDA DICTAMEN No2 FAVORABLE")[:2], ("dictamen", 2))

    def test_pieza_labels(self):
        self.assertEqual(sv.classify_label("PIEZA 2A FS"), ("pieza", 2, "FS", None))
        self.assertEqual(sv.classify_label("PIEZA 1 A DT"), ("pieza", 1, "DT", None))
        self.assertEqual(sv.classify_label("Pieza 1A Dispensa de Tramites"), ("pieza", 1, "DT", None))
        self.assertEqual(sv.classify_label("PIEZA 1A FS REGIMEN DE EXCEPCION")[:3], ("pieza", 1, "FS"))

    def test_other_labels(self):
        self.assertEqual(sv.classify_label("NOTIFICACIONES CSJ")[0], "other")
        self.assertEqual(sv.classify_label("MODIFICACION DE AGENDA - CONSTITUCION DE LA REPUBLICA")[0], "other")


class VoteListTests(unittest.TestCase):
    def test_parse_first_page(self):
        payload = json.loads(fixture("votelist-start0-len10.json"))
        rows = sv.parse_vote_list(payload)
        self.assertEqual(len(rows), 10)
        self.assertEqual(sv.total_of(payload), 6710)
        first = rows[0]
        self.assertEqual(first["date"], "2026-10-07")
        self.assertEqual(first["session"], 129)
        self.assertEqual(first["legislature"], "2024-2027")
        self.assertEqual(first["kind"], "dictamen")
        self.assertEqual(first["number"], 39)
        self.assertTrue(first["pdf_url"].startswith("https://www.asamblea.gob.sv/sites/default/files/documents/votaciones/"))
        self.assertTrue(first["pdf_url"].endswith(first["doc"] + ".pdf"))
        kinds = {(r["kind"], r["stage"]) for r in rows}
        self.assertIn(("pieza", "DT"), kinds)
        self.assertIn(("pieza", "FS"), kinds)

    def test_only_the_current_legislature_is_stored(self):
        conn = store()
        client = FakeClient(gets={"start=0&": fixture("votelist-boundary.json")})
        leg = sv.pull_vote_list(conn, client, "2026-10-09", log=lambda *a: None)
        self.assertEqual(leg, "2024-2027")
        legs = {r[0] for r in conn.execute("SELECT legislature FROM sv_divisions")}
        self.assertEqual(legs, {"2024-2027"})
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM sv_divisions").fetchone()[0], 3)


class VoteListFallbackTests(unittest.TestCase):
    """11 October 2026: the Mini's 500-row request failed four times while the
    site root answered. The endpoint and the page's own script were unchanged
    (probed from the laptop that afternoon), so a failed 500-row page is asked
    again at 100 rows, the page's own largest size; a list that answers
    neither is a gap and the run stops cleanly. The 100-row fixture is the
    live response of 11 October 2026."""

    NEW = "votelist-2026-10-11-start0-len100.json"

    @staticmethod
    def _refusal(code):
        import urllib.error
        return FetchError("u", "sv", "x", 1, urllib.error.HTTPError("u", code, "x", {}, None))

    def test_the_new_response_has_the_old_shape(self):
        payload = json.loads(fixture(self.NEW))
        rows = sv.parse_vote_list(payload)
        self.assertEqual(len(rows), 100)
        self.assertEqual(sv.total_of(payload), 6710)
        self.assertEqual(rows[0]["date"], "2026-10-07")
        self.assertEqual({r["legislature"] for r in rows}, {"2024-2027"})
        self.assertTrue(all(r["doc"] and r["pdf_url"] for r in rows))

    def test_a_failed_500_row_page_is_asked_again_at_100(self):
        conn = store()
        last = json.loads(fixture(self.NEW))["data"][-1]["documentofk"]
        conn.execute("INSERT INTO sv_divisions (division_key, legislature, date, kind) "
                     "VALUES (?, '2024-2027', '2026-06-24', 'other')", ("sv-" + last,))
        client = FakeClient(gets={"length=500": FetchError("u", "sv", "x", 4, "HTTP Error 504"),
                                  "start=0&length=100": fixture(self.NEW)})
        leg = sv.pull_vote_list(conn, client, "2026-10-11", log=lambda *a: None)
        self.assertEqual(leg, "2024-2027")
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM sv_divisions").fetchone()[0], 100)
        self.assertEqual([("length=500" in u, "length=100" in u) for u in client.asked],
                         [(True, False), (False, True)])
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM gaps").fetchone()[0], 0)

    def test_a_later_page_that_fails_is_a_gap_not_the_end(self):
        conn = store()
        client = FakeClient(gets={"length=500": self._refusal(504),
                                  "start=0&length=100": fixture(self.NEW)})
        leg = sv.pull_vote_list(conn, client, "2026-10-11", log=lambda *a: None, full=True)
        self.assertEqual(leg, "2024-2027")
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM sv_divisions").fetchone()[0], 100)
        detail = conn.execute("SELECT detail FROM gaps").fetchone()[0]
        self.assertIn("vote list from row 100", detail)

    def test_a_refusal_is_told_apart_from_silence(self):
        for answer, refused in ((self._refusal(403), True), (self._refusal(429), True),
                                (b"<html>Just a moment...</html>", True),
                                (FetchError("u", "sv", "x", 4, TimeoutError("timed out")), False)):
            client = FakeClient(gets={"votaciones-ajax": answer})
            with self.assertRaises(sv.VoteListUnavailable) as caught:
                sv.pull_vote_list(store(), client, "2026-10-11", log=lambda *a: None)
            self.assertEqual(caught.exception.refused, refused, answer)
            self.assertEqual(len(client.asked), 2, "500 rows, then 100, then no more")

    def test_an_older_legislature_reads_past_the_current_ones_pages(self):
        def page(leg, n, first):
            fecha = "01/03/2021" if leg == "2018-2021" else "01/06/2022"
            return json.dumps({"recordsTotal": 1200, "data": [
                {"documentofk": "%s-%d" % (leg, first + i), "fecha": fecha, "no_sesion": "1",
                 "legislatura": leg, "leyenda": "<a href='/v/%d.pdf'>PIEZA 1</a>" % (first + i)}
                for i in range(n)]})
        older = json.loads(page("2021-2024", 300, 500))
        older["data"] += json.loads(page("2018-2021", 200, 800))["data"]
        client = FakeClient(gets={"start=0&length=500": page("2024-2027", 500, 0),
                                  "start=500&length=500": json.dumps(older)})
        conn = store()
        leg = sv.pull_vote_list(conn, client, "2026-12-08", "2021-2024", log=lambda *a: None,
                                full=True)
        self.assertEqual(leg, "2021-2024")
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM sv_divisions WHERE legislature="
                                      "'2021-2024'").fetchone()[0], 300)
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM sv_divisions").fetchone()[0], 300)
        # two list pages, and the one-row ask for the list's oldest row (unread
        # here, so the walk goes on: oldest_listed, 23 December 2026)
        self.assertEqual(len(client.asked), 3)

    def test_main_records_the_gap_and_stops_cleanly(self):
        import io
        import tempfile
        from contextlib import redirect_stdout
        from tests.robots_fakes import RobotsServing
        client = FakeClient(gets={"votaciones-ajax": self._refusal(403)})
        real = sv.HttpClient
        # main() wraps its client in src/robots_guard; robots.txt answers 404
        # (no rules) so the run reaches the vote list as before.
        sv.HttpClient = lambda **kw: RobotsServing(client, {})
        try:
            with tempfile.TemporaryDirectory() as tmp:
                path = os.path.join(tmp, "s.db")
                with redirect_stdout(io.StringIO()) as out:
                    rc = sv.main(["--db", path, "--raw-dir", tmp])
                conn = sqlite3.connect(path)
                gaps = [r[0] for r in conn.execute("SELECT detail FROM gaps WHERE feed='sv-rollcalls'")]
                conn.close()
        finally:
            sv.HttpClient = real
        self.assertEqual(rc, 3)
        self.assertEqual(len(gaps), 1)
        self.assertIn("refused (a block or a challenge)", gaps[0])
        self.assertIn("[gap]", out.getvalue())
        self.assertFalse(any("diputados" in str(u) for u in client.asked), "nothing else is asked")


class LegislatureRangeTests(unittest.TestCase):
    """23 December 2026: a 2012-2015 history run asked the session archive about
    every unanswered day since 2012, newest first (2024, 2018 ...), and
    re-walked the whole vote list though it holds nothing before 2017."""

    def test_the_legislature_ends_before_the_next_takes_office(self):
        self.assertEqual(sv.legislature_end("2012-2015"), "2015-04-30")
        self.assertEqual(sv.legislature_end("2024-2027"), "2027-04-30")
        self.assertIsNone(sv.legislature_end("x"))

    def test_an_older_legislature_asks_only_its_own_days(self):
        days = sv.days_to_read(store(), "2026-12-23", "2012-2015")
        self.assertEqual((days[0], days[-1]), ("2015-04-30", "2012-05-01"))
        self.assertEqual(len(days), (datetime.date(2015, 4, 30) - datetime.date(2012, 5, 1)).days + 1)

    def test_the_sitting_legislature_still_runs_to_today(self):
        days = sv.days_to_read(store(), "2026-12-23", "2024-2027")
        self.assertEqual((days[0], days[-1]), ("2026-12-23", "2024-05-01"))

    @staticmethod
    def _page(leg, n, total):
        return json.dumps({"recordsTotal": total, "data": [
            {"documentofk": "%s-%d" % (leg, i), "fecha": "01/06/2018", "no_sesion": "1",
             "legislatura": leg, "leyenda": "<a href='/v/%d.pdf'>PIEZA 1</a>" % i}
            for i in range(n)]})

    def test_a_legislature_older_than_the_list_is_not_walked(self):
        said = []
        client = FakeClient(gets={"start=0&length=500": self._page("2024-2027", 500, 6781),
                                  "start=6780&length=1": self._page("2015-2018", 1, 6781)})
        conn = store()
        leg = sv.pull_vote_list(conn, client, "2026-12-23", "2012-2015", log=said.append, full=True)
        self.assertEqual(leg, "2012-2015")
        self.assertEqual(len(client.asked), 2)          # the first page and the last row only
        self.assertIn("older than the oldest the site lists (2015-2018", said[-1])
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM sv_divisions").fetchone()[0], 0)

    def test_a_listed_legislature_is_walked_as_before(self):
        client = FakeClient(gets={"start=0&length=500": self._page("2015-2018", 300, 300),
                                  "start=299&length=1": self._page("2015-2018", 1, 300)})
        conn = store()
        sv.pull_vote_list(conn, client, "2026-12-23", "2015-2018", log=lambda *a: None, full=True)
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM sv_divisions").fetchone()[0], 300)

    def test_a_mislabelled_row_does_not_stop_the_walk(self):
        """25 December 2026: one 2017 vote is labelled 2009-2012 (row 4485), and
        that label ended every 2015-2018 and 2012-2015 walk there."""
        def rows(leg, n, first, fecha):
            return [{"documentofk": "%s-%d" % (leg, first + i), "fecha": fecha, "no_sesion": "1",
                     "legislatura": leg, "leyenda": "<a href='/v/%d.pdf'>PIEZA 1</a>" % (first + i)}
                    for i in range(n)]
        page1 = rows("2015-2018", 499, 0, "05/09/2017") + rows("2009-2012", 1, 999, "05/09/2017")
        page2 = rows("2015-2018", 100, 500, "30/06/2016")
        client = FakeClient(gets={
            "start=0&length=500": json.dumps({"recordsTotal": 600, "data": page1}),
            "start=500&length=500": json.dumps({"recordsTotal": 600, "data": page2}),
            "start=599&length=1": json.dumps({"recordsTotal": 600, "data": page2[-1:]})})
        conn = store()
        sv.pull_vote_list(conn, client, "2026-12-25", "2015-2018", log=lambda *a: None, full=True)
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM sv_divisions").fetchone()[0], 599)

    def test_an_unreadable_last_row_walks_the_list(self):
        client = FakeClient(gets={"start=0&length=500": self._page("2015-2018", 300, 300)})
        conn = store()
        sv.pull_vote_list(conn, client, "2026-12-23", "2015-2018", log=lambda *a: None, full=True)
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM sv_divisions").fetchone()[0], 300)


class VotePdfTests(unittest.TestCase):
    def test_dictamen_vote(self):
        v = sv.parse_vote_pdf(fixture("vote-dictamen-39.pdf"))
        self.assertEqual(v["meeting"], "PLENARIA ORDINARIA #129")
        self.assertEqual(v["vote_name"], "COMISION DE INFRAESTRUCTURA Y DESARROLLO TERRITORIAL DICTAMEN #39 FAVORABLE")
        self.assertEqual(v["started"], "2026-10-07T14:12:23")
        self.assertEqual(v["totals"], {"SI": 59, "NO": 0, "ABST": 0, "No Votado": 1})
        self.assertEqual(v["groups"]["NUEVAS IDEAS"], [54, 0])
        self.assertEqual(len(v["positions"]), 60)
        yes = [p for p in v["positions"] if p[2] == "SI"]
        self.assertEqual(len(yes), 59)
        self.assertIn(("REINALDO CARBALLO", "PDC", "No Votado"), v["positions"])
        self.assertIn(("ESTUARDO RODRÍGUEZ", "NUEVAS IDEAS", "SI"), v["positions"])  # a split cell
        for party, (y, _n) in v["groups"].items():
            self.assertEqual(sum(1 for p in yes if p[1] == party), y, party)

    def test_pieza_vote_with_a_no(self):
        v = sv.parse_vote_pdf(fixture("vote-pieza-1a-fs-regimen.pdf"))
        self.assertEqual(v["vote_name"], "PIEZA 1A FONDO DE LO SOLICITADO")
        self.assertEqual(v["totals"]["NO"], 1)
        self.assertIn(("CLAUDIA ORTIZ", "VAMOS", "NO"), v["positions"])
        self.assertTrue(all(p[1] for p in v["positions"]), "every position carries a party")

    def test_split_name_cells_rejoin(self):
        v = sv.parse_vote_pdf(fixture("vote-pieza-2a-fs.pdf"))
        names = {p[0]: p for p in v["positions"]}
        self.assertEqual(names["CLAUDIA ORTIZ"][1:], ("VAMOS", "No Votado"))
        self.assertEqual(v["totals"]["SI"], 57)
        self.assertEqual(sum(1 for p in v["positions"] if p[2] == "SI"), 57)

    def test_the_spanish_layout_before_july_2025(self):
        v = sv.parse_vote_pdf(fixture("vote-pieza-3a-fs-2025-es-layout.pdf"))
        self.assertEqual(v["meeting"], "PLENARIA ORDINARIA #40")
        self.assertEqual(v["vote_name"], "PIEZA 3A FONDO DE LO SOLICITADO")
        self.assertEqual(v["started"], "2025-01-22T13:11:37", "p.m. read as the afternoon")
        self.assertEqual(v["totals"], {"SI": 55, "NO": 1, "ABST": 0, "No Votado": 4})
        self.assertEqual(v["groups"]["NUEVAS IDEAS"], [52, 0])
        self.assertEqual(len(v["positions"]), 60)
        self.assertIn(("Claudia Ortiz", "VAMOS", "NO"), v["positions"])
        self.assertIn(("Francisco Lira", "ARENA", "No Votado"), v["positions"])
        self.assertEqual(sum(1 for p in v["positions"] if p[1] == "NUEVAS IDEAS" and p[2] == "SI"), 52)

    def test_the_hybrid_layout_of_late_2025(self):
        """Spanish labels, English structure: positions by position, the
        party on each line. Routed by label alone it read nothing."""
        v = sv.parse_vote_pdf(fixture("vote-pieza-3a-dt-2025-10-hybrid-layout.pdf"))
        self.assertEqual(v["meeting"], "PLENARIA ORDINARIA #80")
        self.assertEqual(v["vote_name"], "PIEZA 3A DISPENSA DE TRÁMITES")
        self.assertEqual(v["totals"], {"SI": 57, "NO": 0, "ABST": 0, "No Votado": 3})
        self.assertEqual(v["groups"]["NUEVAS IDEAS"], [54, 0])
        self.assertEqual(len(v["positions"]), 60)
        self.assertIn(("MARICELA DE GUARDADO", "NUEVAS IDEAS", "SI"), v["positions"])
        self.assertIn(("CLAUDIA ORTIZ", "VAMOS", "No Votado"), v["positions"])

    def test_garbage_is_none_not_an_exception(self):
        self.assertIsNone(sv.parse_vote_pdf(b"not a pdf"))


class PdfReaderTests(unittest.TestCase):
    """src/sv_pdf.py on a synthetic two-font page: WinAnsi with /Widths and a
    Type0 Identity-H font with a /ToUnicode CMap (both seen in the resúmenes)."""

    @staticmethod
    def _pdf():
        content = (b"BT /F1 10 Tf 1 0 0 1 50 700 Tm [(Dict)-3(amen)] TJ ET\n"
                   b"BT /F1 10 Tf 1 0 0 1 82 700 Tm [( No. 3)] TJ ET\n"
                   b"BT /F1 10 Tf 1 0 0 1 300 700 Tm (FAVORABLE) Tj ET\n"
                   b"BT /F2 10 Tf 1 0 0 1 50 680 Tm <00210022> Tj ET\n")
        cmap = (b"begincmap 1 begincodespacerange <0000> <FFFF> endcodespacerange "
                b"2 beginbfchar <0021> <00E9> <0022> <00F1> endbfchar endcmap")
        stream = zlib.compress(content)
        objs = [
            b"<</Type/Catalog/Pages 2 0 R>>",
            b"<</Type/Pages/Count 1/Kids[ 3 0 R] >>",
            b"<</Type/Page/Parent 2 0 R/Resources<</Font<</F1 5 0 R/F2 6 0 R>> >>/Contents 4 0 R>>",
            b"<</Filter/FlateDecode/Length %d>>\nstream\n" % len(stream) + stream + b"\nendstream",
            b"<</Type/Font/Subtype/TrueType/BaseFont/Arial/Encoding/WinAnsiEncoding/FirstChar 32/LastChar 126"
            b"/Widths[" + b" ".join([b"500"] * 95) + b"]>>",
            b"<</Type/Font/Subtype/Type0/BaseFont/X/Encoding/Identity-H/ToUnicode 7 0 R>>",
            b"<</Length %d>>\nstream\n" % len(cmap) + cmap + b"\nendstream",
        ]
        out = b"%PDF-1.7\n"
        for n, body in enumerate(objs, 1):
            out += b"%d 0 obj\n" % n + body + b"\nendobj\n"
        return out + b"%%EOF"

    def test_runs_join_and_cells_split(self):
        pages = sv_pdf.pdf_lines(self._pdf())
        self.assertEqual(len(pages), 1)
        self.assertEqual(pages[0][0], "Dictamen No. 3\tFAVORABLE")

    def test_identity_h_through_tounicode(self):
        self.assertEqual(sv_pdf.pdf_lines(self._pdf())[0][1], "éñ")

    def test_a_damaged_file_yields_nothing(self):
        self.assertEqual(sv_pdf.pdf_lines(b"%PDF-1.7 rubbish"), [])


class ArchiveAndMembersTests(unittest.TestCase):
    def test_session_files(self):
        payload = json.loads(fixture("historico-2026-09-29.json"))
        self.assertEqual(payload["sesiones"][0]["sesion"], "128")
        dictamenes, piezas, resumen, agenda = sv.parse_session_files(payload["archivos"])
        self.assertEqual(len(dictamenes), 7)
        d266 = next(d for d in dictamenes if d["numero"] == 266)
        self.assertEqual(d266["expediente"], "755-9-2026-1")
        self.assertEqual(d266["comision_id"], "97")
        self.assertEqual(d266["resultado"], "Favorable")
        self.assertTrue(d266["pdf_url"].endswith(".pdf") and "/dictamenes/" in d266["pdf_url"])
        self.assertEqual(len(piezas), 6)
        self.assertEqual(piezas[1]["orden"], 2)
        self.assertTrue(piezas[1]["leyenda"].startswith("Ley Esp. Participación de la Fuerza Armada"))
        self.assertEqual(resumen, "9E23FD5E-5191-4808-AA85-54558A8039C3")
        self.assertTrue(agenda)

    def test_members(self):
        members = sv.parse_members(fixture("diputados.html.gz").decode("utf-8"))
        self.assertEqual(len(members), 60)
        by_party = {}
        for m in members:
            by_party[m["party"]] = by_party.get(m["party"], 0) + 1
        self.assertEqual(by_party, {"NI": 54, "ARENA": 2, "PCN": 2, "PDC": 1, "VAMOS": 1})
        self.assertTrue(all(m["department"] for m in members))
        self.assertEqual(len({m["member_id"] for m in members}), 60)


class EndToEndTests(unittest.TestCase):
    def _client(self):
        posts = {
            ("historico-sesion-ajax", (("desde", "2026-09-29"), ("hasta", "2026-09-29"))):
                fixture("historico-2026-09-29.json"),
            ("historico-sesion-ajax", (("desde", "2026-10-07"), ("hasta", "2026-10-07"))):
                fixture("historico-2026-10-07.json"),
        }
        gets = {"start=0&": fixture("votelist-start0-len10.json"),
                "asamblea/diputados": fixture("diputados.html.gz"),
                "61C47464-E186-4899-91F0-21ABEA0FD8B8.pdf": fixture("vote-pieza-2a-fs.pdf"),
                "A8688AB6-7602-43F5-BBDF-4241A8C01E95.pdf": fixture("vote-dictamen-39.pdf")}
        return FakeClient(gets=gets, posts=posts)

    def test_a_weekly_run(self):
        conn = store()
        client = self._client()
        quiet = lambda *a: None  # noqa: E731
        leg = sv.pull_vote_list(conn, client, "2026-10-09", log=quiet)
        self.assertEqual(sv.pull_members(conn, client, "2026-10-09", log=quiet), 60)
        read, gaps = sv.pull_days(conn, client, "2026-10-09", leg, log=quiet)
        self.assertEqual((read, gaps), (1, 0), "7 October not filed yet is not a gap")
        self.assertEqual(conn.execute("SELECT archived FROM sv_vote_days WHERE day='2026-10-07'").fetchone()[0], 0)
        read, gaps = sv.pull_positions(conn, client, "2026-10-09", leg, log=quiet)
        self.assertEqual(read, 2)
        self.assertEqual(gaps, 8, "the other eight PDFs have no fixture: each is a recorded gap")
        sv.link_divisions(conn)
        rows = dict(conn.execute("SELECT label, item_key FROM sv_divisions WHERE date='2026-09-29'").fetchall())
        self.assertEqual(rows["PIEZA 2A FS"], "2024-2027/128/2A")
        self.assertEqual(rows["PIEZA 2A DT"], "2024-2027/128/2A")
        self.assertEqual(rows["COMISION DE HACIENDA DICTAMEN # 267 FAVORABLE"], "2024-2027/97/267")
        exp = conn.execute("SELECT expediente FROM sv_divisions WHERE item_key='2024-2027/97/267'").fetchone()[0]
        self.assertEqual(exp, "756-9-2026-1")
        # 7 October's votes stay unlinked until the archive files the day
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM sv_divisions WHERE date='2026-10-07' "
                                      "AND item_key IS NOT NULL").fetchone()[0], 0)
        pos = conn.execute("SELECT position, COUNT(*) FROM sv_votes WHERE division_key="
                           "'sv-61C47464-E186-4899-91F0-21ABEA0FD8B8' GROUP BY 1").fetchall()
        self.assertEqual(dict(pos)["SI"], 57)
        # no taxonomy: areas stay NULL (unclassified), never '[]'
        self.assertIsNone(conn.execute("SELECT areas FROM sv_dictamenes LIMIT 1").fetchone()[0])
        gaps = conn.execute("SELECT COUNT(*) FROM gaps WHERE feed='sv-rollcalls'").fetchone()[0]
        self.assertEqual(gaps, 8)

    def test_a_vote_pdf_missing_at_the_source_is_a_permanent_gap(self):
        conn = store()
        client = self._client()
        quiet = lambda *a: None  # noqa: E731
        leg = sv.pull_vote_list(conn, client, "2026-10-09", log=quiet)
        missing = [r[0] for r in conn.execute("SELECT pdf_url FROM sv_divisions WHERE pdf_url NOT LIKE "
                                              "'%61C47464%' AND pdf_url NOT LIKE '%A8688AB6%'")]
        for url in missing[:3]:
            client.gets[url.rsplit("/", 1)[-1]] = FetchError(url, "sv", "x", 1, "HTTP Error 404: Not Found")
        perm = []
        read, gaps = sv.pull_positions(conn, client, "2026-10-09", leg, log=quiet, perm=perm)
        self.assertEqual((read, gaps), (2, 8))
        self.assertEqual(len(perm), 3, "only the 404s; a fetch that failed otherwise is retried")

    def test_a_header_short_of_its_rows_is_read_again(self):
        conn = store()
        client = self._client()
        quiet = lambda *a: None  # noqa: E731
        leg = sv.pull_vote_list(conn, client, "2026-10-09", log=quiet)
        sv.pull_positions(conn, client, "2026-10-09", leg, log=quiet)
        key = "sv-61C47464-E186-4899-91F0-21ABEA0FD8B8"
        full = conn.execute("SELECT positions, yes FROM sv_divisions WHERE division_key=?", (key,)).fetchone()
        conn.execute("UPDATE sv_divisions SET positions=positions-20, yes=1 WHERE division_key=?", (key,))
        sv.pull_positions(conn, client, "2026-10-09", leg, log=quiet)
        self.assertEqual(conn.execute("SELECT positions, yes FROM sv_divisions WHERE division_key=?",
                                      (key,)).fetchone(), full)

    def test_a_day_still_missing_after_the_grace_is_a_gap(self):
        conn = store()
        client = FakeClient(posts={("historico-sesion-ajax", (("desde", "2026-10-07"), ("hasta", "2026-10-07"))):
                                   fixture("historico-2026-10-07.json")})
        conn.execute("INSERT INTO sv_divisions (division_key, legislature, date, kind) "
                     "VALUES ('sv-x', '2024-2027', '2026-10-07', 'other')")
        read, gaps = sv.pull_days(conn, client, "2026-11-20", "2024-2027", log=lambda *a: None)
        self.assertEqual((read, gaps), (0, 1))

    def test_every_day_of_the_legislature_is_asked_once(self):
        """Sessions 41-64 published no recorded vote, so vote days are not
        enough: a sitting with no vote is still read, and an answered day
        is not asked again outside the re-read window."""
        conn = store()
        day = ("historico-sesion-ajax", (("desde", "2025-03-05"), ("hasta", "2025-03-05")))
        client = FakeClient(posts={day: fixture("historico-2026-09-29.json")})
        read, gaps = sv.pull_days(conn, client, "2026-10-09", "2024-2027", log=lambda *a: None)
        self.assertEqual((read, gaps), (1, 0))
        asked = [k for k in client.asked if isinstance(k, tuple)]
        self.assertEqual(len(asked), (datetime.date(2026, 10, 9) - datetime.date(2024, 5, 1)).days + 1)
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM sv_dictamenes").fetchone()[0], 7)
        # asked again: only the days still inside the filing grace, whose
        # "nothing" may yet become a session (it covers the re-read window)
        again = sv.days_to_read(conn, "2026-10-09", "2024-2027")
        self.assertEqual(len(again), sv.ARCHIVE_GRACE_DAYS + 1)
        self.assertEqual(again[-1], "2026-09-18")

    def test_the_watchlist_lends_areas_by_key(self):
        path = os.path.join(FIX, "..", "..", "..", "config", "watchlist-sv.yaml")
        self.assertEqual(sv_store.watchlist(os.path.abspath(path)), {})
        tmp = os.path.join(FIX, "_watch_test.yaml")
        with open(tmp, "w", encoding="utf-8") as fh:
            fh.write('expedientes:\n  "755-9-2026-1": {areas: [6], why: test}\n'
                     'piezas:\n  "2024-2027/128/2A": {areas: [8], why: test}\n')
        try:
            self.assertEqual(sv_store.watch_areas("755-9-2026-1", path=tmp), [6])
            self.assertEqual(sv_store.watch_areas("2024-2027/128/2A", "755-9-2026-1", path=tmp), [6, 8])
            self.assertEqual(sv_store.watch_areas("nope", path=tmp), [])
        finally:
            os.remove(tmp)

    def test_tables_are_declared(self):
        for t in sv_store.TABLES:
            self.assertIn(t, db.TABLES)



class ObjectStreamTests(unittest.TestCase):
    """23 December 2026: 69 vote PDFs of 2015-21 (Acrobat PDFMaker for Word,
    PDF 1.5) keep their pages in compressed object streams, so the reader
    found no pages and logged "no positions read"."""

    def test_a_meeting_reporter_file_with_broken_glyph_maps_is_read(self):
        # 2018-21: the bold font's map is shuffled ('SIs'), Calibri's 'ti'
        # ligature maps to 't', and two names share a line split by a bare tab.
        got = sv.parse_vote_pdf(fixture("sv-DC21093D-7607-4DB1-A03B-A984248BD535.pdf"))
        self.assertEqual(sum(1 for p in got["positions"] if p[2] == "SI"), 78)
        self.assertEqual(sum(v[0] for v in got["groups"].values()), 78)
        names = [p[0] for p in got["positions"]]
        self.assertIn("Portillo Cuadra", names)
        self.assertIn("Alberto Romero", names)
        self.assertIn("Alejandrina Castro", names)
        self.assertTrue(all(len(n.split()) <= 3 for n in names), names)

    def test_both_fonts_shuffled_take_calibris_own_glyph_order(self):
        # 24 August 2018: spaces read 'g', 'ARENA' 'A ENA', in both fonts.
        got = sv.parse_vote_pdf(fixture("sv-C7035547-5984-49D9-B33F-1E09BB5219F5.pdf"))
        self.assertEqual(got["totals"]["SI"], 65)
        self.assertEqual(sum(1 for p in got["positions"] if p[2] == "SI"), 65)
        self.assertEqual(len(got["positions"]), 82)
        self.assertIn("ARENA", got["groups"])
        self.assertIn("Portillo Cuadra", [p[0] for p in got["positions"]])

    def test_a_zero_filled_file_is_cut_short(self):
        good = fixture("sv-180123_102302_-757750079.pdf")
        self.assertFalse(sv.cut_short(good))
        self.assertTrue(sv.cut_short(good[:5000] + b"\x00" * 4000))
        self.assertFalse(sv.cut_short(b"<html>oops</html>"))

    def test_a_packed_vote_pdf_is_read(self):
        got = sv.parse_vote_pdf(fixture("sv-180123_102302_-757750079.pdf"))
        self.assertEqual(got["totals"], {"SI": 59, "NO": 0, "ABST": 0, "No Votado": 21})
        self.assertEqual(len(got["positions"]), 80)
        self.assertEqual(sum(1 for p in got["positions"] if p[2] == "SI"), 59)
        self.assertIn(("Rodolfo Parker", "PDC", "No Votado"), got["positions"])

if __name__ == "__main__":
    unittest.main()


class TwoNamesALineTests(unittest.TestCase):
    """2015-2021 PDFs print two names a line, the second after a tab and a
    space (30 August 2018, PIEZA 16A); a tab alone may fall inside a name."""

    def test_two_names_a_line_are_two_members(self):
        from unittest import mock
        lines = ["Resultados de Votos Totales", "SI:\t3\t76%", "NO:\t0\t0%", "ABST.\t0\t0%",
                 "Resultados de Votos en Grupo", "ARENA", "SI:\t3", "NO:\t0",
                 "Resultados de Votos Individuales", "ARENA", "SI:",
                 "Alejandrina Castro\t Ana Larrave", "Página 4 / 5", "Informe de la Votación",
                 "Mario\tMarroquín", "No se Votó", "Rodrigo Avila", "SIN GRUPO", "SI:", "Carlos Reyes"]
        with mock.patch.object(sv.sv_pdf, "pdf_lines", return_value=[lines]):
            v = sv.parse_vote_pdf(b"%PDF")
        self.assertEqual(v["positions"], [("Alejandrina Castro", "ARENA", "SI"), ("Ana Larrave", "ARENA", "SI"),
                                          ("Mario Marroquín", "ARENA", "SI"),
                                          ("Rodrigo Avila", "ARENA", "No Votado"),
                                          ("Carlos Reyes", "SIN GRUPO", "SI")])


class CsvLayoutTests(unittest.TestCase):
    """2012-2015: the vote PDFs are comma-separated lines (5 April 2013, ACTAS)."""

    def test_a_tab_inside_one_of_two_names(self):
        self.assertEqual(sv._two_names("Cristina\t Cornejo\t Yanci Urbina"),
                         ["Cristina Cornejo", "Yanci Urbina"])
        self.assertEqual(sv._two_names("Carlos\t Mendoza\t Francisco Zablah"),
                         ["Carlos Mendoza", "Francisco Zablah"])
        self.assertEqual(sv._two_names("Carlos Reyes\t Claudia Zamora"),
                         ["Carlos Reyes", "Claudia Zamora"])
        self.assertEqual(sv._two_names("Victor Suazo"), ["Victor Suazo"])

    def test_csv_vote_with_a_long_title_and_no_list_word(self):
        from unittest import mock
        title = ["DICTAMEN No. 18, FAVORABLE, a la iniciativa del", "Presidente de la Republica",
                 "por medio del Ministro", "de la Defensa", "MINUSMA", "Expediente", "No. 1772-10-2014-1."]
        for head in ("List Votos,2,0", "Votos,2,0"):
            lines = title + ["08-01-2015 13:02", head, "Sí,2", "No,0", "Abstención,0", "No votaron,0",
                             "1,Reyes Sigfrido,FMLN,Sí", "2,Romero Alberto,ARENA,Sí"]
            with mock.patch.object(sv.sv_pdf, "pdf_lines", return_value=[lines]):
                v = sv.parse_vote_pdf(b"%PDF")
            self.assertEqual(v["started"], "2015-01-08T13:02:00")
            self.assertTrue(v["vote_name"].startswith("DICTAMEN No. 18") and v["vote_name"].endswith("1772-10-2014-1."))
            self.assertEqual(len(v["positions"]), 2)
            self.assertEqual(v["totals"]["SI"], 2)

    def test_two_report_votes_in_one_file_keep_their_own_names(self):
        from unittest import mock

        def vote(stage, names):
            return (["Informe de la Votación", "Reunión:\tSESIÓN PLENARIA ORDINARIA No86",
                     'Nombre de Voto:\tPIEZA "16A" ' + stage, "Inicio de los votos:\t25/08/2016 05:27:14 p.m.",
                     "Resultados de Votos Totales", "SI:\t%d\t100%%" % len(names), "NO:\t0\t0%",
                     "Resultados de Votos Individuales", "ARENA", "SI:"] + names)
        lines = vote("DISPENSA DE TRAMITE", ["Ana Vilma de Escobar", "Rodrigo Avila"]) + \
            vote("FONDO DE LO SOLICITADO", ["Ana Vilma de Escobar"])
        with mock.patch.object(sv.sv_pdf, "pdf_lines", return_value=[lines]):
            fs = sv.parse_vote_pdf(b"%PDF", "PIEZA 16A FS.")
            dt = sv.parse_vote_pdf(b"%PDF", "PIEZA 16A DISPENSA DE TRAMITE")
            none = sv.parse_vote_pdf(b"%PDF")
        self.assertEqual([p[0] for p in fs["positions"]], ["Ana Vilma de Escobar"])
        self.assertEqual(fs["totals"]["SI"], 1)
        self.assertEqual(len(dt["positions"]), 2)
        self.assertEqual(none["positions"], fs["positions"])     # no row: the FONDO vote

    def test_two_csv_votes_in_one_file_keep_their_own_names(self):
        from unittest import mock
        lines = ["PIEZA 13A DISPENSA DE TRAMITE", "14-06-2012 10:04", "List Votos,2,0", "Sí,2", "No,0",
                 "1,Reyes Sigfrido,FMLN,Sí", "2,Romero Alberto,ARENA,Sí",
                 "PIEZA 13A FONDO", "14-06-2012 10:05", "List Votos,1,0", "Sí,1", "No,0",
                 "1,Reyes Sigfrido,FMLN,Sí"]
        with mock.patch.object(sv.sv_pdf, "pdf_lines", return_value=[lines]):
            fs = sv.parse_vote_pdf(b"%PDF", "PIEZA 13A FS")
        self.assertEqual(fs["vote_name"], "PIEZA 13A FONDO")
        self.assertEqual(fs["positions"], [("Reyes Sigfrido", "FMLN", "SI")])

    def test_a_line_inside_one_csv_list_does_not_cut_it(self):
        from unittest import mock
        lines = ["ACTAS", "18-05-2012 10:04", "List Votos,3,0", "Sí,3", "No,0",
                 "1,Reyes Sigfrido,FMLN,Sí", "Página 1", "2,Romero Alberto,ARENA,Sí", "3,de Escobar Ana",
                 "Vilma,ARENA,Sí"]
        with mock.patch.object(sv.sv_pdf, "pdf_lines", return_value=[lines]):
            v = sv.parse_vote_pdf(b"%PDF", "ACTAS")
        self.assertEqual(len(v["positions"]), 2)
        self.assertNotIn("ambiguous", v)

    def test_a_dt_fs_row_keeps_the_fondo_vote_and_its_own_names(self):
        from unittest import mock

        def vote(name, names):
            return (["Asunto: PIEZA 20A; Solicitud del Diputado", "de reforma"] +
                    ["Nombre de Voto:\t" + name, "Reunión:\tSESIÓN PLENARIA ORDINARIA No 64",
                     "Resultados de Votos Totales", "SI:\t%d\t60%%" % len(names), "NO:\t0\t0%",
                     "Resultados de Votos Individuales", "PDC", "SI:"] + names)
        lines = vote("VOTACION", ["Rodolfo Parker", "Mario Ponce"]) + \
            vote("FONDO DE LO SOLICITADO", ["Rodolfo Parker"])
        with mock.patch.object(sv.sv_pdf, "pdf_lines", return_value=[lines]):
            v = sv.parse_vote_pdf(b"%PDF", "PIEZA 20A DT-FS")
            dt = sv.parse_vote_pdf(b"%PDF", "PIEZA 20A DISPENSA")
        self.assertEqual(v["vote_name"], "FONDO DE LO SOLICITADO")
        self.assertEqual(v["positions"], [("Rodolfo Parker", "PDC", "SI")])
        self.assertEqual(dt["ambiguous"], 2)        # 'VOTACION' names neither stage

    def test_two_one_word_halves_are_one_name(self):
        self.assertEqual(sv._two_names("Jaime\t Valdes"), ["Jaime Valdes"])

    def test_a_csv_seat_printed_twice_counts_once(self):
        from unittest import mock
        lines = ["ACTAS", "31-05-2012 16:21", "List Votos,2,0", "Sí,2", "No,0",
                 "2,Romero Alberto,ARENA,Sí", "53,Mata Guillermo,FMLN,Sí", "LEGISLATURA 2012-2015",
                 "53,Mata Guillermo,FMLN,Sí"]
        with mock.patch.object(sv.sv_pdf, "pdf_lines", return_value=[lines]):
            v = sv.parse_vote_pdf(b"%PDF", "ACTAS")
        self.assertEqual(len(v["positions"]), 2)

    def test_a_pieza_rows_two_untitled_csv_votes_keep_the_later(self):
        from unittest import mock
        lines = ["15-05-2014 13:01", "List Votos,2,0", "Sí,2", "No,0",
                 "1,Reyes Sigfrido,FMLN,Sí", "2,Romero Alberto,ARENA,Sí",
                 "15-05-2014 13:02", "List Votos,1,0", "Sí,1", "No,0", "1,Reyes Sigfrido,FMLN,Sí"]
        with mock.patch.object(sv.sv_pdf, "pdf_lines", return_value=[lines]):
            v = sv.parse_vote_pdf(b"%PDF", "PIEZA 3A")
            other = sv.parse_vote_pdf(b"%PDF", "NOTIFICACIONES")
        self.assertEqual(v["positions"], [("Reyes Sigfrido", "FMLN", "SI")])
        self.assertEqual(other["ambiguous"], 2)

    def test_a_fragment_split_off_a_name_joins_it(self):
        self.assertEqual(sv._two_names("Lucia de Leon\t Marta Batre\t s"), ["Lucia de Leon", "Marta Batres"])

    def test_a_two_line_title_in_a_page_head_is_not_a_member(self):
        from unittest import mock
        lines = ["Reunión:\tSESIÓN PLENARIA ORDINARIA No132",
                 "Nombre de Voto:\tCOMISION DE LEGISLACION DICTAMEN No.79, FAVORABLE",
                 "Inicio de los votos:\t01/03/2017 05:27:14 p.m.",
                 "Resultados de Votos Totales", "SI:\t2\t100%", "Resultados de Votos Individuales",
                 "FMLN", "SI:", "Alma Cruz\t Ana Alvarenga", "Página 4 / 5",
                 "SESIÓN PLENARIA ORDINARIA No132", "Informe de la Votación",
                 "COMISION DE LEGISLACION DICTAMEN No.79,", "FAVORABLE", "GANA", "SI:", "Francisco Zablah"]
        with mock.patch.object(sv.sv_pdf, "pdf_lines", return_value=[lines]):
            v = sv.parse_vote_pdf(b"%PDF")
        self.assertEqual([p[0] for p in v["positions"]], ["Alma Cruz", "Ana Alvarenga", "Francisco Zablah"])

    def test_a_one_number_header_and_a_very_long_title(self):
        from unittest import mock
        for title, head in ((["COMISION DE HACIENDA DICTAMEN No158 FAVORABLE"], "Votos,1"),
                            (["linea %d del titulo" % n for n in range(23)], "List Votos,1,0")):
            lines = title + ["13-06-2013 10:19", head, "Sí,1", "No,0", "1,Reyes Sigfrido,FMLN,Sí"]
            with mock.patch.object(sv.sv_pdf, "pdf_lines", return_value=[lines]):
                v = sv.parse_vote_pdf(b"%PDF", "DICTAMEN")
            self.assertEqual(v["positions"], [("Reyes Sigfrido", "FMLN", "SI")])

    def test_csv_vote(self):
        from unittest import mock
        lines = ["ACTAS", "05-04-2013 10:57", "List Votos,3,0", "Sí,2", "No,1", "Abstención,0", "No votaron,1",
                 "1,Reyes Sigfrido,FMLN,Sí", "4,d`Aubuisson Roberto,ARENA,No", "33,Soto Rigoberto ,ARENA,Sí",
                 "34,Peña Mariela,ARENA,No votó"]
        with mock.patch.object(sv.sv_pdf, "pdf_lines", return_value=[lines[:6], lines[6:]]):
            v = sv.parse_vote_pdf(b"%PDF")
        self.assertEqual(v["vote_name"], "ACTAS")
        self.assertEqual(v["started"], "2013-04-05T10:57:00")
        self.assertEqual(v["totals"], {"SI": 2, "NO": 1, "ABST": 0, "No Votado": 1})
        self.assertEqual(v["positions"], [("Reyes Sigfrido", "FMLN", "SI"), ("d`Aubuisson Roberto", "ARENA", "NO"),
                                          ("Soto Rigoberto", "ARENA", "SI"), ("Peña Mariela", "ARENA", "No Votado")])
        self.assertEqual(v["groups"], {"FMLN": [1, 0], "ARENA": [1, 1]})


class UnreadVoteRowsTests(unittest.TestCase):
    """25 December 2026: six two-vote files the list does not tell apart keep
    their old mixed rows (never deleted); positions NULL or 0 keeps them out
    of the 5CA sheet, the vote brief and member profiles."""

    def test_rows_of_a_vote_not_read_as_one_are_not_used(self):
        from src import country5ca, country_vote_brief, member_profiles
        conn = store()
        for key, positions in (("sv-a", 2), ("sv-b", 0), ("sv-c", None)):
            conn.execute("INSERT INTO sv_divisions (division_key, legislature, positions) VALUES (?,?,?)",
                         (key, "2012-2015", positions))
            conn.execute("INSERT INTO sv_votes (division_key, name, party, position) VALUES (?,?,?,?)",
                         (key, "Reyes Sigfrido", "FMLN", "SI"))
        sqls = [country5ca.SPECS["sv"].positions_sql, country_vote_brief.LATAM_POSITIONS["sv"][0]]
        for sql in sqls:
            got = {k: len(conn.execute(sql, (k,)).fetchall()) for k in ("sv-a", "sv-b", "sv-c")}
            self.assertEqual(got, {"sv-a": 1, "sv-b": 0, "sv-c": 0})
        run = member_profiles.SPECS["sv"].positions
        self.assertEqual([len(run(conn, k)) for k in ("sv-a", "sv-b", "sv-c")], [1, 0, 0])
