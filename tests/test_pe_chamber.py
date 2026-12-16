"""Peru's plenary speeches from the Diario de los Debates (tools/pe_chamber.py,
10 December 2026). Fixtures: three rows of the sittings' list (ReadViewEntries) and a passage of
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
        rows, last, n = pc.list_page(fix("list.xml"))
        self.assertEqual((last, n, len(rows)), ("5.1.1.2.8", 4, 2))     # a heading and a conflict are no sitting
        date, unid, title, url, pdf = rows[0]
        self.assertEqual((date, title), ("2000-05-03", "Sesión Nro 3"))
        self.assertTrue(url.endswith(unid + "?OpenDocument"))
        self.assertTrue(pdf.endswith("05256D6E0073DFE9052576CE0077E0FD/$FILE/SLO-1999-3.pdf"))
        self.assertEqual((rows[1][2], rows[1][4]), ("Constancia", None))

    def test_the_list_is_asked_again_from_its_last_row(self):
        asked = []

        def get(url, *a, **k):
            asked.append(url.split("start=")[1].split("&")[0])
            return fix("list.xml").encode("utf-8")
        self.assertEqual(len(pc.sittings(SimpleNamespace(get_bytes=get))), 2)
        self.assertEqual(asked, ["1", "5.1.1.2.8"])

    def test_a_pdfs_turns(self):
        t = pc.pdf_turns(
            "El RELATOR da lectura:\n\nEl señor PRESIDENTE. Sólo quería hacer\nuna precisión, doctor Alva Orlandini.\n"
            "El señor ALVA\nORLANDINI (CODE-AP).\nEs sobre las dos votaciones.\n\nLo dice el señor Pérez.\n"
            "La señora CHÁVEZ COSSÍO.\x97 Presidente: gracias.\n")
        self.assertEqual([(x["label"], x["bracket"], x["role"]) for x in t],
                         [("PRESIDENTE", "", "chair"), ("ALVA ORLANDINI", "CODE-AP", "member"),
                          ("CHÁVEZ COSSÍO", "", "member")])
        self.assertEqual(t[1]["text"], "Es sobre las dos votaciones.\nLo dice el señor Pérez.")
        self.assertEqual(t[2]["text"], "Presidente: gracias.")

    def test_an_empty_page_is_read_from_its_pdf(self):
        asked, old = [], pc.pdf_text
        client = SimpleNamespace(get_bytes=lambda url, *a, **k: asked.append(url) or b"<html></html>")
        pc.pdf_text = lambda raw: "El señor ALVA ORLANDINI (CODE-AP).\nUno.\n"
        try:
            said, at = pc.transcript(client, "u", "page", "pdf")
            self.assertEqual((at, asked, said[0]["text"]), ("pdf", ["page", "pdf"], "Uno."))
            self.assertEqual(pc.transcript(client, "u", "page", None), ([], "page"))
        finally:
            pc.pdf_text = old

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

    def test_how_the_record_prints_a_speaker(self):
        for line, label, bracket, role in (
                ("El señor CÁCERES VELÁSQUEZ, Róger (FNTC).— Sí.", "CÁCERES VELÁSQUEZ, Róger", "FNTC", "member"),
                ("El señor ABOGADO DEFENSOR, doctor Luis Corvetto Cabrera.— Sí.",
                 "ABOGADO DEFENSOR, doctor Luis Corvetto Cabrera", "", "guest"),
                ("La señora PABLO MEDINA (ID) — Sí.", "PABLO MEDINA", "ID", "member"),
                ("La señora PRESIDENTA (Lady Camones Soriano.— Sí.", "PRESIDENTA", "Lady Camones Soriano", "chair")):
            t, = pc.turns("<p>" + line)
            self.assertEqual((t["label"], t["bracket"], t["role"], t["text"]), (label, bracket, role, "Sí."))
        self.assertEqual(pc.turns("<p>El señor Pérez.— No."), [])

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
        self.conn.execute("UPDATE pe_record_reads SET version='pe-1'")
        self.assertTrue(pc.due(self.conn, "diario/a"))

    def test_a_reread_parts_two_speakers_and_keeps_the_ids(self):
        run = cs.Run("pe", self.conn, None, "2026-12-14", "2011-07-27", None,
                     cs.load_taxonomies("pe"), log=lambda *_: None)
        page = ("<p>El señor LEÓN RIVERA (PP).— Gracias, ministra.</p>"
                "<p>La señora MINISTRA DE SALUD, Midori de Habich Rospigliosi.— No al aborto.</p>"
                "<p>La señora TAIT VILLACORTA.— El aborto es un crimen.</p>")
        said = pc.turns(page)
        self.assertEqual([i for i, _ in pc.numbered("d", said)], ["d#1", "d#1.1", "d#2"])
        self.conn.execute("INSERT INTO pe_speeches (speech_id, doc_id, text, areas) VALUES "
                          "('d#1', 'd', 'Gracias, ministra. La señora MINISTRA: No al aborto.', '[1]')")
        pc.process(run, "d", "2014-06-14", "13.ª Sesión", "https://x", said, pc.rosters(self.conn))
        rows = self.conn.execute("SELECT speech_id, speaker, text, areas='[]' FROM pe_speeches "
                                 "ORDER BY speech_id").fetchall()
        self.assertEqual(rows[0][0::2] + rows[0][3:], ("d#1", "Gracias, ministra.", 1))
        self.assertEqual(rows[1][:2], ("d#1.1", "MINISTRA DE SALUD, Midori de Habich Rospigliosi"))
        self.assertEqual([r[0] for r in rows], ["d#1", "d#1.1", "d#2"])

    def test_a_given_name_tells_two_members_apart(self):
        roster.store_roster(self.conn, 2006, {"CÁCERES VELÁSQUEZ, RÓGER": 1,
                                              "CÁCERES VELÁSQUEZ, PEDRO": 1}, "2026-12-10")
        rolls = pc.rosters(self.conn)
        self.assertIsNone(pc.resolve("CÁCERES VELÁSQUEZ", "2007-05-01", rolls))
        self.assertIn("pedro", pc.resolve("CÁCERES VELÁSQUEZ, Pedro", "2007-05-01", rolls)[0])

    def test_a_page_with_no_transcript_is_a_permanent_gap(self):
        run = cs.Run("pe", self.conn, None, "2026-12-10", "2011-07-27", None, [], log=lambda *_: None)
        pc.process(run, "diario/b", "2016-06-14", "13.ª Sesión", "https://x", [], {})
        self.assertTrue(run.only_permanent_gaps())

    def test_a_speaker_before_the_rosters(self):
        form = ('<select name="word3"><option>ALVA ORLANDINI JAVIER<option>CACERES VELASQUEZ ROGER'
                '<option>CACERES VELASQUEZ PEDRO</select>')
        asked = []
        run = cs.Run("pe", self.conn, SimpleNamespace(get_bytes=lambda u, *a, **k: asked.append(u) or form.encode()),
                     "2026-12-14", "1995-08-01", None, cs.load_taxonomies("pe"), log=lambda *_: None)
        run.until = "1996-12-31"
        early = pc.early_rosters(run)
        self.assertEqual((list(early), len(asked)), (["1995-2000"], 1))
        self.assertIsNone(pc.resolve_early("CÁCERES VELÁSQUEZ", "1996-10-03", early))       # two of them
        self.assertEqual(pc.resolve_early("CÁCERES VELÁSQUEZ, Róger", "1996-10-03", early)[1],
                         "CACERES VELASQUEZ, ROGER")
        self.assertIsNone(pc.resolve_early("ALVA ORLANDINI", "1994-10-03", early))
        rolls = dict(pc.rosters(self.conn), early=early)
        pc.process(run, "d", "1996-10-03", "11.ª A Sesión", "https://x",
                   [{"label": "ALVA ORLANDINI", "bracket": "CODE-AP", "role": "member", "text": "El aborto es un crimen."}],
                   rolls)
        row = self.conn.execute("SELECT s.speaker, m.name, m.period FROM pe_speeches s JOIN pe_members m "
                                "ON m.member_key = s.person_id").fetchone()
        self.assertEqual(tuple(row), ("Javier Alva Orlandini", "Alva Orlandini, Javier", "1995-2000"))

    def test_the_constituent_congress(self):
        run = cs.Run("pe", self.conn, None, "2026-12-15", "1992-12-30", None, cs.load_taxonomies("pe"),
                     log=lambda *_: None)
        run.until = "1995-07-26"
        early = pc.early_rosters(run)                       # no register is asked
        self.assertEqual(list(early), ["1992-1995"])
        self.assertEqual(len({name for _, name, _ in early["1992-1995"]}), 80)
        who = lambda label: (pc.resolve_early(label, "1993-03-19", early) or (None, None))[1]
        self.assertEqual(who("SAMBUCETI PEDRAGLIO"), "Sambucetti Pedraglio, Humberto")
        self.assertEqual(who("CÁCERES VELÁSQUEZ, Róger"), "Cáceres Velásquez, Roger")
        self.assertEqual(who("FLORES-ARAOZ ESPARZA"), "Flores-Aráoz Esparza, Ántero")
        self.assertEqual(who("TORRES Y TORRES LARA"), "Torres y Torres Lara, Carlos")
        for label in ("CÁCERES VELÁSQUEZ", "GARCÍA", "LEÓN ALEGRÍA, Rómulo"):
            self.assertIsNone(who(label))
        pc.early_member(run, "PEASE GARCÍA", "1993-03-19", early)
        self.assertEqual(tuple(self.conn.execute("SELECT name, period, party FROM pe_members WHERE period = '1992-1995'").fetchone()),
                         ("Pease García, Henry", "1992-1995", "Movimiento Democrático de Izquierda"))

    def test_the_two_chambers(self):
        page = ('<tr><td>12/12/2026</td><td><a href="https://s/2026/12/16_ctt_12.dic_.2026Senado.pdf">x</a></td></tr>'
                '<tr><td data-search="02/12/2026">02/12/2026</td><td><span class="snp26-sesion-texto">Sesión del '
                'miércoles</span></td><td><a href="https://s/2026/12/PLO-2026-15-SENADO-1.pdf">x</a></td></tr>')
        rows = pc.chamber_sittings(page)                # the 12 December sitting has no transcript yet
        self.assertEqual(rows, [("2026-12-02", "PLO-2026-15-SENADO", "Sesión del miércoles",
                                 "https://s/2026/12/PLO-2026-15-SENADO-1.pdf")])
        self.conn.execute("INSERT INTO pe_members (member_key, chamber, name, period, first_seen, last_seen) "
                          "VALUES ('senado/lopez', 'senado', 'López Chau Nava, Pablo Alfonso', '2026-2031', 'x', 'x')")
        asked, old = [], pc.pdf_text
        client = SimpleNamespace(get_bytes=lambda url, *a, **k: asked.append(url) or page.encode("utf-8"))
        run = cs.Run("pe", self.conn, client, "2026-12-14", "2026-10-15",
                     SimpleNamespace(exhausted=lambda: False), cs.load_taxonomies("pe"), log=lambda *_: None)
        run.until = None
        pc.pdf_text = lambda raw: "El señor LÓPEZ CHAU NAVA (AN).— El aborto no es un derecho.\n"
        try:
            pc.speeches(run)
        finally:
            pc.pdf_text = old
        self.assertFalse([u for u in asked if pc.HOST in u])            # the old Congress is not asked
        row = self.conn.execute("SELECT chamber, debate, speaker, party, person_id, date FROM pe_speeches "
                                "WHERE doc_id='senado/PLO-2026-15-SENADO'").fetchone()
        self.assertEqual(tuple(row), ("Senado", "Senado, Sesión del miércoles", "Pablo Alfonso López Chau Nava", "AN",
                               "senado/lopez", "2026-12-02"))

    def test_stored_speeches_are_linked_to_their_member(self):
        roster.store_roster(self.conn, 2016, ["Heresi Chicoma, Saleh Carlos Salvador"], "2026-12-15")
        roster.store_roster(self.conn, 2011, ["CHÁVEZ COSSÍO, MARTHA GLADYS", "MULDER BEDOYA, CLAUDE MAURICE"], "2026-12-15")
        for n, speaker, date in ((1, "CHÁVEZ COSSÍO DE OCAMPO", "2013-09-01"), (2, "Claude Maurice Mulder Bedoya", "2015-12-09"),
                                 (3, "HERESI CHICOMA", "2020-01-15"), (4, "VALLE RIESTRA GONZÁLEZ OLAECHEA", "2008-05-05"),
                                 (5, "HERESI CHICOMA", "2013-01-15")):
            self.conn.execute("INSERT INTO pe_speeches (speech_id, date, chamber, speaker, role) VALUES (?,?,?,?,'member')",
                              (str(n), date, pc.CHAMBER, speaker))
        roster.store_roster(self.conn, 2006, roster.CUTS[2006], "2026-12-15")
        self.assertEqual(pc.link_stored(self.conn, pc.rosters(self.conn)), 4)
        got = [r[0] and r[0].split("/", 1)[1][:22] for r in self.conn.execute("SELECT person_id FROM pe_speeches ORDER BY speech_id")]
        self.assertEqual(got, ["2011-2016/chavez-cossi", "2011-2016/mulder-bedoy", "2016-2019/heresi-chico",
                               "2006-2011/valle-riestr", None])

    def test_a_member_printed_with_a_husbands_surname_and_a_guest(self):
        self.assertEqual([pc.role_of(x) for x in ("ABOGADO DEFENSOR, doctor Humberto Abanto", "FISCAL DE LA NACIÓN, Pablo Sánchez Velarde",
                                                  "EX MINISTRO DE DEFENSA, César Saucedo", "MINISTRO DE DEFENSA, X", "DE LA MATA DE PUENTE",
                                                  "PRESIDENTA, señora X")], ["guest", "guest", "guest", "minister", "member", "chair"])
        for n, (speaker, date) in enumerate((("DE LA MATA DE PUENTE", "2003-05-08"), ("HILDEBRANDT PÉREZ TREVIÑO", "2010-06-23"),
                                             ("ABOGADO DEFENSOR, Humberto Abanto", "2018-09-27"), ("DE LA MATA DE PUENTE", "2008-05-08"))):
            self.conn.execute("INSERT INTO pe_speeches (speech_id, date, chamber, speaker, role) VALUES (?,?,?,?,'member')",
                              (str(n), date, pc.CHAMBER, speaker))
        rolls = {2006: [("congreso/2006-2011/h", "Hildebrandt Pérez-Treviño", "Martha", None)]}
        self.assertEqual(pc.link_stored(self.conn, rolls), 2)
        self.assertEqual([tuple(x) for x in self.conn.execute("SELECT person_id, role FROM pe_speeches ORDER BY speech_id")],
                         [("congreso/2001-2006/de-la-mata-fernandez-judith", "member"), ("congreso/2006-2011/h", "member"),
                          (None, "guest"), (None, "member")])
        self.assertEqual(self.conn.execute("SELECT name FROM pe_members WHERE period='2001-2006'").fetchone()[0], "De La Mata Fernández, Judith")

    def test_a_group_left_out_is_the_one_printed_either_side(self):
        m, other = "congreso/2011-2016/a", "congreso/2011-2016/b"
        for n, (key, date, group) in enumerate((
                (other, "2014-03-06", "FP"), (m, "2014-03-13", None), (m, "2014-05-08", None), (m, "2015-03-05", None), ("congreso/2011-2016/c", "2014-03-06", "FP"), (other, "2014-05-15", "FP"),
                (m, "2014-01-10", "FP"), (m, "2013-06-06", None))):
            self.conn.execute("INSERT INTO pe_speeches (speech_id, date, speaker, role, person_id, party) "
                              "VALUES (?,?,'X','member',?,?)", (str(n), date, key, group))
        for date, key, group in (("2014-03-06", other, "GPFP"), ("2014-03-06", m, "GPFP"), ("2014-03-20", m, "GPFP"),
                                 ("2014-05-01", m, "GPFP"), ("2014-05-15", m, "NA"), ("2014-12-04", m, "NA"), ("2013-06-06", m, "FA")):
            self.conn.execute("INSERT OR IGNORE INTO pe_divisions (division_key, chamber, date) VALUES (?,'congreso',?)", (date, date))
            self.conn.execute("INSERT INTO pe_votes (division_key, name_raw, member_key, bancada) VALUES (?,?,?,?)", (date, key, key, group))
        self.assertEqual(pc.fill_groups(self.conn), 1)
        # as the speeches abbreviate it; not where the member moved, nor with nothing printed near
        self.assertEqual([r[0] for r in self.conn.execute("SELECT party FROM pe_speeches ORDER BY speech_id")], ["FP", "FP", None, None, "FP", "FP", "FP", None])

    def test_a_speech_read_again_gains_its_member_and_never_loses_it(self):
        match = cs.Match([1], ["aborto"], 1, "aborto")
        for person_id in (None, "m1", None):
            cs.store_speech(self.conn, "pe", {"speech_id": "s", "speaker": "X", "text": "aborto", "person_id": person_id},
                            match, "2026-12-15")
        self.assertEqual(self.conn.execute("SELECT person_id FROM pe_speeches WHERE speech_id='s'").fetchone()[0], "m1")

    def test_the_run_keeps_to_its_window(self):
        asked = []

        class Client:
            def get_bytes(self, url, *a, **k):
                asked.append(url)
                return fix("list.xml").encode() if "ExpandView" in url else b"<p>nada"
        run = cs.Run("pe", self.conn, Client(), "2026-12-10", "1990-01-01",
                     SimpleNamespace(exhausted=lambda: False), [], log=lambda *_: None)
        run.until = "1990-12-31"
        pc.speeches(run)
        self.assertEqual(len(asked), 2)                 # the list, to its end


if __name__ == "__main__":
    unittest.main()
