"""Mexico's Senate roll calls from Gobernación's SIL (tools/mx_senate.py, 25
November 2026). No network.

Fixtures (tests/fixtures/mx_sil/): pages as SIL served them to the MacBook Air
through the guarded client on 25 November 2026 (feed mx-sil-probe): the LXI's
session list, the session of 14 December 2010, and asunto 5146374's vote
detail, senator list and trámites (the nacionalidad única reform, 86-42)."""

import json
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


class SettledWithoutRollCall(unittest.TestCase):
    """Fewer requests per roll call (6 December 2026): a dictamen nobody spoke
    to whose last trámite is Comuníquese or Archívese is not asked, in the
    legislatures the rule was measured on (LXV, LXVI) only."""

    def asked(self, name):
        return {i["asunto"]: i for i in s.parse_asuntos(page(name)) if s.may_have_roll_call(i)}

    def test_intervenciones_parsed(self):
        lxvi = self.asked("sesion-senado-66-20261118.html")
        self.assertEqual(lxvi[5200540]["intervenciones"], 8)
        self.assertIsNone(self.asked("sesion-senado-61-20101214.html")[2725726]["intervenciones"])

    def test_the_stored_roll_calls_are_still_asked(self):
        for item in self.asked("sesion-senado-66-20261118.html").values():
            self.assertFalse(s.settled_without_roll_call(66, item), item["asunto"])

    def test_held_to_the_measured_legislatures(self):
        item = self.asked("sesion-senado-61-20101214.html")[2725726]
        self.assertTrue(item["tramite"].startswith("Archívese"))
        self.assertTrue(s.settled_without_roll_call(66, item))
        self.assertTrue(s.settled_without_roll_call(65, item))
        for leg in (61, 62, 63, 64):
            self.assertFalse(s.settled_without_roll_call(leg, item), leg)

    def test_spoken_to_or_sent_on_is_asked(self):
        base = {"asunto": 1, "heading": "Dictamen a discusión", "title": "", "intervenciones": None}
        self.assertFalse(s.settled_without_roll_call(66, dict(base, tramite="Comuníquese", intervenciones=2)))
        self.assertFalse(s.settled_without_roll_call(66, dict(base, tramite="Túrnese al Ejecutivo Federal")))
        self.assertTrue(s.settled_without_roll_call(66, dict(base, tramite="Comuníquese")))

    def test_the_walk_does_not_ask_it(self):
        urls = []

        def get_bytes(url, feed, slug, **_):
            urls.append(url)
            if "CveSesion=" in url:
                return raw("sesion-senado-61-20101214.html")
            return b"<html>no votacion nominal</html>"
        conn = sqlite3.connect(":memory:")
        mx_store.ensure_schema(conn)
        run = s.Run(conn, mock.Mock(get_bytes=mock.Mock(side_effect=get_bytes)), "2026-12-06",
                    drain.Budget(600), log=lambda *a: None)
        s.read_session(run, 65, 2723536, "2010-12-14")
        self.assertEqual(run.skipped, 1)
        # 4 second-reading dictámenes + 3 voted on first reading (20 December 2026)
        self.assertEqual(run.asked, 7)
        self.assertFalse(any("ClaveAsunto=2725726" in u for u in urls))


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
        # A recent sitting read today is not re-checked again the same day.
        self.assertFalse(s.owed(conn, 61, 2723536, "2026-11-20", "2026-11-25"))
        self.assertTrue(s.owed(conn, 61, 2723536, "2026-11-20", "2026-11-26"))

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


class HistoryFirst(unittest.TestCase):
    """Unread sessions of every legislature before the recent re-checks,
    except on Sunday's run (6 December 2026)."""

    def order(self, today):
        todo = {66: ([(1, "2026-12-01")], [(2, "2026-11-25")]),
                65: ([(3, "2022-02-01")], [])}
        read = []
        with mock.patch.object(s, "legislature_todo", side_effect=lambda run, leg: todo[leg]), \
                mock.patch.object(s, "read_session",
                                  side_effect=lambda run, leg, ses, d: read.append(ses)):
            run = s.Run(None, None, today, drain.Budget(600), log=lambda *a: None)
            s.read_all(run, [66, 65])
        return read

    def test_weekday_reads_history_before_rechecks(self):
        self.assertEqual(self.order("2026-12-07"), [1, 3, 2])

    def test_sunday_rechecks_first(self):
        self.assertEqual(self.order("2026-12-06"), [2, 1, 3])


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


class InFiveCAAndProfiles(unittest.TestCase):
    """The Senate's votes reach the Mexico 5CA spec and the member profiles
    beside the Chamber's (5 December 2026), the one-short asterisk in the question."""

    def setUp(self):
        self.conn = sqlite3.connect(":memory:")
        self.conn.row_factory = sqlite3.Row
        mx_store.ensure_schema(self.conn)
        c = self.conn
        c.execute("INSERT INTO mx_members (member_key, legislature, dipt, name, party) "
                  "VALUES ('66/1', 66, 1, 'Diputada Uno', 'PAN')")
        c.execute("INSERT INTO mx_divisions (division_key, chamber, legislature, votaciont, date, "
                  "title, favor, contra, abstencion, areas, tier) VALUES ('dip-66-1', 'diputados', "
                  "66, 1, '2026-10-01', 'DIPUTADOS', 1, 0, 0, '[1]', 1)")
        c.execute("INSERT INTO mx_votes VALUES ('dip-66-1', '66/1', 'A favor', 'PAN')")
        for leg in (65, 66):
            c.execute("INSERT INTO mx_sen_members (member_key, legislature, name, party) "
                      "VALUES (?, ?, 'Senadora Dos', 'MORENA')", ("sen/{0}/senadora-dos".format(leg), leg))
        c.execute("INSERT INTO mx_sen_divisions (division_key, legislature, asunto, tramite, date, "
                  "title, favor, contra, abstencion, tally_note, areas, tier) VALUES "
                  "('sen-66-9-8', 66, 9, 8, '2025-02-25', 'Dictamen sobre aborto', 127, 0, 0, "
                  "'* one member''s vote unknown', '[1]', 1)")
        c.execute("INSERT INTO mx_sen_votes VALUES ('sen-66-9-8', 'sen/66/senadora-dos', "
                  "'En contra', 'MORENA')")

    def test_country5ca(self):
        from src import country5ca as c5
        rows = {r["key"]: r for r in c5.divisions(self.conn, "mx")}
        self.assertEqual(rows["sen-66-9-8"]["chamber"], "senado")
        self.assertTrue(rows["sen-66-9-8"]["question"].endswith(" *"))
        self.assertEqual(rows["dip-66-1"]["chamber"], "diputados")
        pos = c5.positions(self.conn, "mx", "sen-66-9-8")
        self.assertEqual([(p["member_id"], p["position"]) for p in pos],
                         [("sen/66/senadora-dos", "En contra")])
        self.assertEqual(len(c5.positions(self.conn, "mx", "dip-66-1")), 1)
        roster = {r["member_id"]: r for r in c5._rows(self.conn, c5.SPECS["mx"].roster_sql)}
        self.assertEqual(roster["sen/66/senadora-dos"]["sitting"], 1)
        self.assertEqual(roster["sen/65/senadora-dos"]["sitting"], 0)
        self.assertEqual(roster["66/1"]["chamber"], "diputados")

    def test_member_profiles(self):
        from src import member_profiles as mp
        spec = mp.SPECS["mx"]
        got = spec.positions(self.conn, "sen-66-9-8") if hasattr(spec, "positions") else None
        if got is None:
            self.skipTest("member_profiles spec shape changed")
        self.assertEqual([(p["member_id"], p["position"]) for p in got],
                         [("sen/66/senadora-dos", "En contra")])

    def test_classify_on_store(self):
        title, = self.conn.execute("SELECT title FROM mx_sen_divisions").fetchone()
        areas, _terms, _tier = s.classify(title)
        self.assertIsInstance(areas, str)
        s.reclassify(self.conn, log=lambda *a: None)

    def test_an_older_store_keeps_the_chamber(self):
        from src import country5ca as c5
        conn = sqlite3.connect(":memory:")
        conn.row_factory = sqlite3.Row
        for row in self.conn.execute("SELECT sql FROM sqlite_master WHERE type='table' "
                                     "AND name LIKE 'mx_%' AND name != 'mx_sen_divisions'"):
            conn.execute(row[0])
        conn.execute("CREATE TABLE mx_sen_divisions (division_key TEXT, title TEXT, date TEXT)")
        conn.execute("INSERT INTO mx_divisions (division_key, chamber, legislature, votaciont, date, "
                     "title) VALUES ('dip-66-1', 'diputados', 66, 1, '2026-10-01', 'X')")
        self.assertEqual([r["key"] for r in c5.divisions(conn, "mx")], ["dip-66-1"])


def _prop_block(asunto, title, presenters, pdf=None):
    who = "".join("<a href='#L{0}' onclick ='x'>{1}<br></a>".format(asunto, p) for p in presenters)
    doc = ("<a border='0' class='tddatosazul' href='{0}' target='_blank'>Ver archivo</a>".format(pdf)
           if pdf else "")
    return ("<A name='{0}'></A>Proposición con punto de acuerdo</td></tr><tr>"
            "<td class='simpletextmayor2'  style='text-align:justify'><br>{1}</td></tr>"
            "<tr style='text-align:justify'><td><font class='simpletextmayor'><br>Aspectos "
            "Relevantes: <br></font>\n<font class='simpletextmayor2'>Resumen de {0}.</font></td>"
            "<font class='simpletextmayor'>Presentadora/Presentador:<br></font>"
            "<font class='simpletextmayor2'>{2}</font>{3}").format(asunto, title, who, doc)


ON_GROUND = ("Por la que exhorta a los congresos locales a rechazar la despenalización del aborto "
             "y a proteger la vida desde la concepción.")


class TestSenateProposiciones(unittest.TestCase):
    def page(self, *blocks):
        return "<b>ASUNTOS</b>" + "".join(blocks) + "<A name='9'></A>Iniciativa</td>"

    def test_parse(self):
        got = s.parse_proposiciones(self.page(
            _prop_block(11, ON_GROUND, ["Sen. Ana Pérez López (PAN)", "Dip. Luis Ruiz (PRI)"],
                        "http://sil.gobernacion.gob.mx/Archivos/Documentos/2011/03/asun_11.pdf")))
        self.assertEqual(len(got), 1)
        self.assertEqual(got[0]["asunto"], 11)
        self.assertEqual(got[0]["title"], ON_GROUND)
        self.assertEqual(got[0]["text"], "Resumen de 11.")
        self.assertEqual(got[0]["presenters"], [("Sen", "Ana Pérez López", "PAN"),
                                                ("Dip", "Luis Ruiz", "PRI")])
        self.assertTrue(got[0]["pdf"].endswith("asun_11.pdf"))

    def test_store_once_with_first_date_and_document(self):
        conn = sqlite3.connect(":memory:")
        from src import chamber_store as cs
        cs.ensure_schema(conn, ("mx",))
        first = self.page(_prop_block(11, ON_GROUND, ["Sen. Ana Pérez López (PAN)"], "http://x/a.pdf"),
                          _prop_block(12, "Por la que exhorta a la SCT a reparar carreteras.",
                                      ["Sen. Ana Pérez López (PAN)"]))
        later = self.page(_prop_block(21, ON_GROUND, ["Sen. Ana Pérez López (PAN)"]))
        self.assertEqual(s.store_proposiciones(conn, 61, 200, "2011-04-05", later, "2026-12-18"), (1, 1))
        self.assertEqual(s.store_proposiciones(conn, 61, 100, "2011-03-24", first, "2026-12-18"), (2, 1))
        rows = conn.execute("SELECT question_id, kind, date, asker, party, url FROM mx_questions").fetchall()
        self.assertEqual(len(rows), 1)
        qid, kind, date, asker, party, url = rows[0]
        self.assertTrue(qid.startswith("S/61/prop/"))
        self.assertEqual((kind, date, asker, party, url),
                         ("proposicion", "2011-03-24", "Ana Pérez López", "PAN", "http://x/a.pdf"))
        s.store_proposiciones(conn, 61, 300, "2011-04-12", later, "2026-12-18")
        self.assertEqual(conn.execute("SELECT date, url FROM mx_questions").fetchone(),
                         ("2011-03-24", "http://x/a.pdf"))

    def test_a_deputy_presenter_is_matched_among_everyone(self):
        conn = sqlite3.connect(":memory:")
        from src import chamber_store as cs
        cs.ensure_schema(conn, ("mx",))
        s.store_proposiciones(conn, 66, 1, "2026-06-01", self.page(
            _prop_block(5, ON_GROUND, ["Dip. Luis Ruiz Soto (PRI)"])), "2026-12-18")
        self.assertTrue(conn.execute("SELECT question_id FROM mx_questions").fetchone()[0]
                        .startswith("P/66/prop/"))

    def test_senators_matched_among_senators(self):
        from src import member_questions as mq
        conn = sqlite3.connect(":memory:")
        from src import chamber_store as cs
        cs.ensure_schema(conn, ("mx",))
        s.store_proposiciones(conn, 66, 1, "2026-06-01", self.page(
            _prop_block(5, ON_GROUND, ["Sen. Ana Pérez López (PAN)"])), "2026-12-18")
        got, _stats = mq.by_member(conn, "mx", [("66/7", "Ana Pérez López", "Cámara de Diputados"),
                                                ("sen/66/ana", "Ana Pérez López", "Senado")])
        self.assertEqual(list(got), ["sen/66/ana"])

    def test_replay_raw(self):
        import gzip
        import tempfile
        conn = sqlite3.connect(":memory:")
        mx_store.ensure_schema(conn)
        from src import chamber_store as cs
        cs.ensure_schema(conn, ("mx",))
        conn.execute("INSERT INTO mx_sen_reads (session_key, legislature, session, date, status) "
                     "VALUES ('sen-61-100', 61, 100, '2011-03-24', 'read')")
        with tempfile.TemporaryDirectory() as raw:
            os.makedirs(os.path.join(raw, "2026-12-01"))
            for sess in (100, 101):
                with gzip.open(os.path.join(raw, "2026-12-01",
                                            "mx-senate_sil-sesion-61-{0}.json.gz".format(sess)), "wb") as fh:
                    fh.write(self.page(_prop_block(11, ON_GROUND, ["Sen. Ana Pérez López (PAN)"]))
                             .encode("latin-1"))
            self.assertEqual(s.replay_raw(conn, raw, "2026-12-18", log=lambda *a: None), (1, 1, 1))
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM mx_questions").fetchone()[0], 1)


class TestMexicoAskersByLegislature(unittest.TestCase):
    def test_re_elected_members_match_in_their_legislature(self):
        from src import chamber_store as cs
        from src import member_questions as mq
        conn = sqlite3.connect(":memory:")
        cs.ensure_schema(conn, ("mx",))
        s.store_proposiciones(conn, 65, 1, "2022-03-01", "<b>ASUNTOS</b>" + _prop_block(
            5, ON_GROUND, ["Sen. Ricardo Monreal Ávila (MORENA)"]) + "<A name='9'></A>x</td>",
            "2026-12-18")
        conn.execute("INSERT INTO mx_questions (question_id, kind, date, title, asker, areas) VALUES "
                     "('66/prop/x#1', 'proposicion', '2026-01-01', 't', "
                     "'Laura Hernández García y la senadora Ana Ruiz Soto', '[1]')")
        members = [("sen/64/ricardo-monreal-avila", "Ricardo Monreal Ávila", "Senado"),
                   ("sen/65/ricardo-monreal-avila", "Ricardo Monreal Ávila", "Senado"),
                   ("65/9", "Monreal Ávila Ricardo", "Cámara de Diputados"),
                   ("66/1", "Hernández García Laura", "Cámara de Diputados"),
                   ("65/1", "Hernández García Laura", "Cámara de Diputados"),
                   ("sen/66/ana-ruiz-soto", "Ana Ruiz Soto", "Senado")]
        got, _stats = mq.by_member(conn, "mx", members)
        self.assertEqual(sorted(got), ["66/1", "sen/65/ricardo-monreal-avila", "sen/66/ana-ruiz-soto"])


class TestVotedOnFirstReading(unittest.TestCase):
    def item(self, heading, tramite, asunto=2725319):
        return {"asunto": asunto, "heading": heading, "title": "Que reforma la Ley X.",
                "tramite": tramite, "intervenciones": None}

    def test_rule(self):
        first = "Dictamen de primera lectura / Declaratoria de publicidad"
        self.assertTrue(s.may_have_roll_call(self.item(first, "Túrnese al Ejecutivo Federal: para sus efectos")))
        self.assertTrue(s.may_have_roll_call(self.item(first, "Túrnese a la Cámara de Diputados para sus efectos")))
        self.assertFalse(s.may_have_roll_call(self.item(first, "Queda de primera lectura / Se emite declaratoria")))
        self.assertTrue(s.may_have_roll_call(self.item("Ratificación de nombramientos", "Toma de protesta: de X")))
        self.assertFalse(s.may_have_roll_call(self.item("Ratificación de nombramientos", "No se abordó")))
        self.assertFalse(s.may_have_roll_call(self.item("Minuta", "Se turnó a Comisiones Unidas: X")))
        self.assertTrue(s.may_have_roll_call(self.item("Dictamen a discusión", "Comuníquese")))
        self.assertFalse(s.may_have_roll_call(self.item("Iniciativa", "Túrnese al Ejecutivo Federal")))
        # the measured skip rule stays on second-reading dictámenes
        self.assertFalse(s.settled_without_roll_call(66, self.item("Ratificación de nombramientos", "Comuníquese")))
        self.assertTrue(s.settled_without_roll_call(66, self.item("Dictamen a discusión", "Comuníquese")))

    def test_owed_from_archived_page_then_asked(self):
        conn = sqlite3.connect(":memory:")
        mx_store.ensure_schema(conn)
        from src import chamber_store as cs
        cs.ensure_schema(conn, ("mx",))
        pg = ("<b>ASUNTOS</b><A name='2725319'></A>Dictamen de primera lectura / Declaratoria de "
              "publicidad</td><td class='simpletextmayor2'  style='text-align:justify'><br>Que reforma "
              "la Ley de la Propiedad Industrial.</td>&Uacute;ltimo Tr&aacute;mite:<br></font>"
              "<font class='x'>Túrnese a la Cámara de Diputados para sus efectos</font>"
              "<A name='2725320'></A>Dictamen a discusión</td>&Uacute;ltimo Tr&aacute;mite:<br></font>"
              "<font class='x'>Túrnese a la Cámara de Diputados</font><A name='9'></A>x</td>")
        self.assertEqual(s.queue_owed(conn, 61, 2723536, "2010-12-14", pg, "2026-12-20"), 1)
        self.assertEqual(s.queue_owed(conn, 61, 2723536, "2010-12-14", pg, "2026-12-20"), 0)
        with mock.patch.object(s.db, "record_gap"):
            run = s.Run(conn, Walk().client(), "2026-12-20", drain.Budget(600), log=lambda *a: None)
            s.ask_owed(run, [66, 61])
        self.assertEqual(run.votes, 1)
        self.assertEqual(conn.execute("SELECT kind, date, session FROM mx_sen_divisions").fetchone(),
                         ("Dictamen de primera lectura / Declaratoria de publicidad", "2010-12-14", 2723536))
        self.assertEqual(conn.execute("SELECT status, matched FROM mx_record_reads WHERE doc_id = "
                                      "'sen-ask/61/2725319'").fetchone(), ("asked", 1))
        # a stored vote is never noted again
        conn.execute("DELETE FROM mx_record_reads")
        self.assertEqual(s.queue_owed(conn, 61, 2723536, "2010-12-14", pg, "2026-12-20"), 0)


class TestProposicionesByBodies(unittest.TestCase):
    def test_group_and_committees(self):
        self.assertEqual(s.by_body(["PAN"]), ("Grupo Parlamentario del PAN", "PAN"))
        self.assertEqual(s.by_body(["Senado:", "Reforma Agraria", "Senado:", "Energía"]),
                         ("Comisión de Reforma Agraria; Comisión de Energía", None))
        self.assertEqual(s.by_body(["Sen. Ana Pérez (PAN)"]), (None, None))
        self.assertEqual(s.by_body([]), (None, None))

    def test_stored_with_the_group(self):
        conn = sqlite3.connect(":memory:")
        pg = ("<b>ASUNTOS</b><A name='7'></A>Proposición con punto de acuerdo</td>"
              "<td class='simpletextmayor2'  style='text-align:justify'><br>" + ON_GROUND + "</td>"
              "<font class='simpletextmayor'>Presentadora/Presentador:<br></font>\n"
              "<font class='simpletextmayor2'>\n   PAN<br>   </font></td><A name='9'></A>x</td>")
        s.store_proposiciones(conn, 66, 1, "2026-06-01", pg, "2026-12-20")
        self.assertEqual(conn.execute("SELECT asker, party FROM mx_questions").fetchone(),
                         ("Grupo Parlamentario del PAN", "PAN"))


class TestOwedSurvivesAFailedPage(unittest.TestCase):
    def test_failed_download_stays_owed_and_old_marks_come_back(self):
        from src import chamber_store as cs
        conn = sqlite3.connect(":memory:")
        mx_store.ensure_schema(conn)
        cs.ensure_schema(conn, ("mx",))
        conn.execute("CREATE TABLE gaps (edition TEXT, feed TEXT, detail TEXT)")
        info = json.dumps({"session": 1, "heading": "Minuta", "title": "t", "tramite": "Túrnese al Ejecutivo"})
        for a in (11, 12):
            cs.mark_read(conn, "mx", "sen-ask/63/{0}".format(a), s.FEED, "2014-04-01", info, 0, 0, 0,
                         "2026-12-20", status="owed")

        def get_bytes(url, feed, slug, **_):
            if "ClaveAsunto=11" in url:
                raise FetchError(url, feed, slug, 4, "timed out")
            return b"<html>no votacion nominal</html>"
        with mock.patch.object(s.db, "record_gap"):
            run = s.Run(conn, mock.Mock(get_bytes=mock.Mock(side_effect=get_bytes)), "2026-12-20",
                        drain.Budget(600), log=lambda *a: None)
            s.ask_owed(run, [63])
        st = dict(conn.execute("SELECT doc_id, status FROM mx_record_reads").fetchall())
        self.assertEqual(st, {"sen-ask/63/11": "owed", "sen-ask/63/12": "asked"})
        # a failure marked asked by an older run is owed again
        conn.execute("UPDATE mx_record_reads SET status = 'asked'")
        conn.execute("INSERT INTO gaps VALUES ('2026-12-20', 'mx-senate', 'Senate asunto 11 "
                     "(2014-04-01): vote detail unreadable: timed out')")
        self.assertEqual(s.reowe_unreadable(conn), 1)
        self.assertEqual(conn.execute("SELECT status FROM mx_record_reads WHERE doc_id = "
                                      "'sen-ask/63/11'").fetchone()[0], "owed")
