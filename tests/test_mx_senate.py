"""Mexico's Senate roll calls from Gobernación's SIL (tools/mx_senate.py, 25
November 2026). No network.

Fixtures (tests/fixtures/mx_sil/): pages as SIL served them to the MacBook Air
through the guarded client on 25 November 2026 (feed mx-sil-probe): the LXI's
session list, the session of 14 December 2010, and asunto 5146374's vote
detail, senator list and trámites (the nacionalidad única reform, 86-42)."""

import os
import re
import sqlite3
import sys
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import mx_senate as s  # noqa: E402
from src import drain, mx_store  # noqa: E402
from src.http import FetchError  # noqa: E402

FIX = os.path.join(ROOT, "tests", "fixtures", "mx_sil")


def raw(name):
    with open(os.path.join(FIX, name), "rb") as f:
        return f.read()


def page(name):
    return s.decode(raw(name))


class Parsers(unittest.TestCase):
    def test_sessions(self):
        got = s.parse_sessions(page("sesiones-senado-61.html"))
        self.assertEqual(len(got), 189)
        self.assertEqual(got[0], (2881380, "2012-04-30", "Sesión Solemne"))
        self.assertIn((2723536, "2010-12-14", "Sesión Ordinaria"), got)
        self.assertEqual(got[-1][:2], (2587914, "2009-08-31"))

    def test_asuntos_and_which_are_asked(self):
        items = s.parse_asuntos(page("sesion-senado-61-20101214.html"))
        self.assertGreater(len(items), 60)
        asked = {i["asunto"]: i for i in items if s.may_have_roll_call(i)}
        self.assertIn(2725319, asked)
        self.assertEqual(asked[2725319]["heading"], "Dictamen a discusión")
        self.assertTrue(asked[2725319]["title"].startswith("Que reforma diversos artículos de la Ley "
                                                           "de la Propiedad Industrial"))
        self.assertTrue(asked[2725319]["tramite"].startswith("Túrnese a la Cámara de Diputados"))
        # first readings, items turned to committee and dictámenes not taken up are not asked
        for i in items:
            if i["asunto"] in asked:
                continue
            self.assertTrue(not i["heading"].startswith("Dictamen") or
                            "primera lectura" in i["heading"] or
                            i["tramite"].startswith("No se abord"), i)
        self.assertLess(len(asked), 10)

    def test_detalle(self):
        d = s.parse_detalle(page("detalle-5146374.html"))
        self.assertEqual((d["favor"], d["contra"], d["abstencion"], d["total"]), (86, 42, 0, 128))
        self.assertEqual(d["tramites"], [5147018])
        self.assertTrue(d["title"].startswith("Con proyecto de decreto por el que reforma y adiciona "
                                              "los artículos 82, 116 y 122"))
        morena = [g for g in d["groups"] if g["group"] == "Morena"][0]
        self.assertEqual((morena["favor"], morena["total"]), (66, 66))
        self.assertEqual(sum(g["total"] for g in d["groups"]), 128)

    def test_lista(self):
        rows = s.parse_lista(page("legisladores-5146374-5147018.html"))
        self.assertEqual(len(rows), 128)
        self.assertEqual(rows[0], ("Heriberto Marcelo Aguilar Castillo", "Morena", "A favor"))
        self.assertEqual(rows[2], ("Ricardo Anaya Cortés", "PAN", "En contra"))
        self.assertEqual(sum(r[2] == "A favor" for r in rows), 86)
        self.assertIsNone(s.check(s.parse_detalle(page("detalle-5146374.html")), rows))

    def test_check_refuses_a_list_that_does_not_add_up(self):
        d = s.parse_detalle(page("detalle-5146374.html"))
        rows = s.parse_lista(page("legisladores-5146374-5147018.html"))[1:]
        self.assertIn("A favor 85 listed, 86 counted", s.check(d, rows))

    def test_lxvi_session_and_a_vote_with_no_list(self):
        items = s.parse_asuntos(page("sesion-senado-66-20261118.html"))
        self.assertEqual(len(items), 292)
        self.assertEqual(sorted(i["asunto"] for i in items if s.may_have_roll_call(i)),
                         [5200531, 5200536, 5200540])
        d = s.parse_detalle(page("detalle-no-roll-call-5138219.html"))
        self.assertEqual((d["favor"], d["total"], d["tramites"]), (105, 105, []))

    def test_member_key(self):
        self.assertEqual(s.member_key(66, "José Antonio Cruz Álvarez Lima"),
                         "sen/66/jose-antonio-cruz-alvarez-lima")


class Walk(unittest.TestCase):
    """One session: its dictámenes asked, the roll call stored, the session
    remembered; a list that does not add up is a gap, not a vote."""

    def client(self, lista=None):
        def get_bytes(url, feed, slug, **_):
            if "ResultadoSesiones2.php" in url and "CveSesion=" in url:
                return raw("sesion-senado-61-20101214.html")
            if "ResultadoSesiones2.php" in url:
                return raw("sesiones-senado-61.html")
            if "DetalleVotacion.php" in url:
                if "ClaveAsunto=2725319" in url:
                    return raw("detalle-5146374.html").replace(b"5146374", b"2725319")
                return b"<html>no votacion nominal</html>"
            if "LegisladoresVotacionAsunto.php" in url:
                return lista if lista is not None else raw("legisladores-5146374-5147018.html")
            raise FetchError(url, feed, slug, 1, "unexpected")
        return mock.Mock(get_bytes=mock.Mock(side_effect=get_bytes))

    def run_session(self, lista=None):
        conn = sqlite3.connect(":memory:")
        mx_store.ensure_schema(conn)
        with mock.patch.object(s.db, "record_gap"):
            run = s.Run(conn, self.client(lista), "2026-11-25", drain.Budget(600), log=lambda *a: None)
            s.read_session(run, 61, 2723536, "2010-12-14")
        return conn, run

    def test_stores_the_roll_call(self):
        conn, run = self.run_session()
        self.assertEqual(run.gaps, 0)
        divs = conn.execute("SELECT division_key, legislature, date, kind, favor, contra, total "
                            "FROM mx_sen_divisions").fetchall()
        self.assertEqual(divs, [("sen-61-2725319-5147018", 61, "2010-12-14", "Dictamen a discusión",
                                 86, 42, 128)])
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM mx_sen_votes").fetchone()[0], 128)
        self.assertEqual(conn.execute("SELECT party FROM mx_sen_members WHERE member_key = "
                                      "'sen/61/ricardo-anaya-cortes'").fetchone()[0], "PAN")
        reads = conn.execute("SELECT session_key, status, votes FROM mx_sen_reads").fetchall()
        self.assertEqual(reads, [("sen-61-2723536", "read", 1)])
        self.assertFalse(s.owed(conn, 61, 2723536, "2010-12-14", "2026-11-25"))
        self.assertTrue(s.owed(conn, 61, 2723536, "2026-11-20", "2026-11-25"))

    def test_one_unmarked_row_is_stored_with_an_asterisk(self):
        # One senator short (the one-member-unknown rule): stored, the
        # printed names trusted, that senator's vote left out, the note "*".
        body = raw("legisladores-5146374-5147018.html").replace(b">X<", b"><", 1)
        conn, run = self.run_session(lista=body)
        self.assertEqual(run.gaps, 0)
        note = conn.execute("SELECT tally_note FROM mx_sen_divisions").fetchone()[0]
        self.assertTrue(note.startswith("*"), note)
        self.assertIn("one member's vote unknown", note)
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM mx_sen_votes").fetchone()[0], 127)
        self.assertEqual(conn.execute("SELECT status FROM mx_sen_reads").fetchone()[0], "read")

    def test_one_missing_name_is_stored_with_an_asterisk(self):
        body = re.sub(rb'<tr>\s*<td class="beige">1</td>.*?</tr>', b"",
                      raw("legisladores-5146374-5147018.html"), count=1, flags=re.S)
        conn, run = self.run_session(lista=body)
        self.assertEqual(run.gaps, 0)
        self.assertIn("A favor 85 listed, 86 counted",
                      conn.execute("SELECT tally_note FROM mx_sen_divisions").fetchone()[0])
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM mx_sen_votes").fetchone()[0], 127)

    def test_two_short_is_a_gap_and_the_session_is_short(self):
        body = raw("legisladores-5146374-5147018.html").replace(b">X<", b"><", 2)
        conn, run = self.run_session(lista=body)
        self.assertEqual(run.gaps, 1)
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM mx_sen_divisions").fetchone()[0], 0)
        self.assertEqual(conn.execute("SELECT status FROM mx_sen_reads").fetchone()[0], "short")
        self.assertFalse(s.owed(conn, 61, 2723536, "2010-12-14", "2026-12-25"))

    def test_a_side_over_its_count_is_never_one_unknown(self):
        det = {"favor": 2, "contra": 1, "abstencion": 0}
        rows = [("a", "P", "A favor"), ("b", "P", "En contra"), ("c", "P", "En contra")]
        self.assertFalse(s.one_unknown(det, rows))
        self.assertTrue(s.one_unknown(det, rows[:2]))

    def test_sessions_held_back_before_the_rule_are_read_again(self):
        conn = sqlite3.connect(":memory:")
        conn.execute("CREATE TABLE IF NOT EXISTS gaps (edition TEXT, feed TEXT, detail TEXT)")
        mx_store.ensure_schema(conn)
        conn.execute("INSERT INTO gaps VALUES ('2026-11-28', 'mx-senate', 'Senate vote 1/2 "
                     "(2025-03-04) not stored: A favor 126 listed, 127 counted')")
        conn.execute("INSERT INTO mx_sen_reads (session_key, legislature, session, date, status, "
                     "read_on) VALUES ('sen-66-9', 66, 9, '2025-03-04', 'read', '2026-11-28')")
        held = s.held_back_dates(conn)
        self.assertEqual(held, {"2025-03-04"})
        self.assertTrue(s.owed(conn, 66, 9, "2025-03-04", "2026-12-02", held))
        conn.execute("UPDATE mx_sen_reads SET read_on = '2026-12-02'")
        self.assertFalse(s.owed(conn, 66, 9, "2025-03-04", "2026-12-03", held))


class Refusal(unittest.TestCase):
    """SIL's 'page can't be displayed' page (25 November 2026, after about 290
    requests at one a second) stops the run with a gap; nothing is marked read."""

    def test_refusal_page_stops_the_run(self):
        self.assertTrue(s.refused(page("error-page-incident.html")))
        self.assertFalse(s.refused(page("sesiones-senado-61.html")))
        conn = sqlite3.connect(":memory:")
        mx_store.ensure_schema(conn)

        def get_bytes(url, feed, slug, **_):
            if "CveSesion=" in url:
                return raw("error-page-incident.html")
            return raw("sesiones-senado-61.html")
        client = mock.Mock(get_bytes=mock.Mock(side_effect=get_bytes))
        with mock.patch.object(s, "make_client", return_value=client), \
                mock.patch.object(s.db, "connect", return_value=conn), \
                mock.patch.object(s.db, "init_db", side_effect=lambda c: c), \
                mock.patch.object(s.db, "record_gap") as gap:
            rc = s.main(["--legislatures", "61", "62", "--budget-seconds", "60"])
        self.assertEqual(rc, 3)
        self.assertIn("refused", gap.call_args[0][2])
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM mx_sen_reads").fetchone()[0], 0)
        # one session list and one session page asked, then nothing more
        self.assertEqual(client.get_bytes.call_count, 2)


if __name__ == "__main__":
    unittest.main()
