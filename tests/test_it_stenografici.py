"""The Camera's roll calls of 2008 to 2018 from its sitting records
(src/it_stenografici.py, tools/it_stenografici.py). No network: two real
records as the run archives them (16th, sitting 171; 17th, sitting 621)."""

import collections
import gzip
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db, filter as filt, it_stenografici as st  # noqa: E402
from src.http import FetchError  # noqa: E402

FIX = os.path.join(ROOT, "tests", "fixtures", "it_steno")
spec = importlib.util.spec_from_file_location("it_stenografici_tool", os.path.join(ROOT, "tools", "it_stenografici.py"))
tool = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tool)
TAX = filt.load_taxonomy(tool.rc.taxonomy_path(), country=tool.rc.TAXONOMY_COUNTRY)
WL = tool.rc.empty_watchlist()


def record(name):
    with gzip.open(os.path.join(FIX, "it-stenografici_{0}.json.gz".format(name))) as fh:
        return json.load(fh)


class Parsing(unittest.TestCase):
    def test_index_and_grid_add_up(self):
        for name, date, n in (("leg16-171", "2009-05-05", 1), ("leg17-621", "2016-05-10", 2)):
            parts = record(name)
            votes, notes = st.parse_annex(parts["bbox"])
            self.assertEqual((parts["header"][0], len(votes), notes), (date, n, []))
            for rec in votes.values():
                self.assertEqual(len(rec["cells"]), st.ROWS)
                self.assertTrue(st.adds_up(rec))

    def test_a_vote(self):
        votes, _ = st.parse_annex(record("leg17-621")["bbox"])
        rec = votes[1]
        self.assertEqual((rec["Fav"], rec["Contr"], rec["outcome"], rec["secret"]),
                         (31, 367, "Respinta", False))
        self.assertEqual(rec["label"], "Pdl 3634 - ques. preg. cost. 1 e 2")

    def test_a_misprinted_month_is_passed_over(self):
        line = "XVI LEGISLATURA — DISCUSSIONI — SEDUTA DEL 6 {0} 2011 — N. 496\n"
        self.assertEqual(st.sitting_header(line.format("LULGIO") + line.format("LUGLIO")), ("2011-07-06", 496))
        self.assertEqual(st.sitting_header(line.format("LULGIO")), (None, None))

    def test_every_name_is_one_deputy(self):
        for leg, name in ((16, "leg16-171"), (17, "leg17-621")):
            parts = record(name)
            votes, _ = st.parse_annex(parts["bbox"])
            deputies = st.Deputies(leg)
            ids = [deputies.resolve(n, parts["header"][0]) for n in votes[1]["cells"]]
            self.assertNotIn(None, ids)
            self.assertEqual(len(set(ids)), st.ROWS)

    def test_names_never_guessed(self):
        d = st.Deputies(16)
        self.assertIsNone(d.resolve("ROSSI"))                # several, or none by that name alone
        self.assertIsNone(d.resolve("PEPE MARIO"))
        self.assertNotEqual(d.resolve("PEPE MARIO (PD)"), d.resolve("PEPE MARIO (IR)"))
        self.assertIsNone(d.resolve("NESSUNO"))

    def test_run_of_letters_printed_as_one_word(self):
        self.assertEqual([c for *_x, c in st._split((189.0, 1, 293.0, "FCFF"))], list("FCFF"))

    def test_cut_short(self):
        cells = dict.fromkeys(map(str, range(624)))
        cells.update({"0": "F", "1": "C"})
        rec = {"cells": cells, "secret": False, "Fav": 1, "Contr": 3, "Ast": 0}
        self.assertEqual(st.cut_short(rec), 5)
        self.assertEqual(st.cut_short(dict(rec, Contr=9)), 0)       # more votes short than names
        self.assertEqual(st.cut_short(dict(rec, Fav=0)), 0)         # more than printed

    def test_subjects(self):
        labels = ["Ddl 2008-A/R e abb. - em. 2.100", "em. 2.101", "odg 9/2008/4", "Moz. Di Pietro e a 1-336",
                  "Moz. Bersani e a 1-340", "T.U. pdl 259 e abb.-B - em. 6.6", "em. 6.53", "TU pdl 3 e ab-bis-B-odg 9/3 e ab/4",
                  "odg 9/3 e ab-bis-B/5"]
        got = st.subjects({i + 1: {"label": x} for i, x in enumerate(labels)})
        self.assertEqual([got[i][0] for i in range(1, 10)],
                         ["2008", "2008", "2008", None, None, "259-B", "259-B", "3-bis-B", "3-bis-B"])
        self.assertEqual(got[2], ("2008", 1, "Ddl 2008-A/R e abb. - em. 2.101"))

    def test_index_titles(self):
        bills, motions = st.index_titles(
            "Testo unificato delle proposte di legge: Mantero ed altri; Roccella ed altri: Norme in materia di con-\n"
            "senso informato (A.C.\n:1142-1298-A) (Seguito della discussione)....... 1\n"
            "Mozioni Di Pietro ed altri n. 1-00336 e Bersani n. 1-00340 concernenti misure contro la crisi (Seguito)")
        self.assertEqual(bills["1142"], "Norme in materia di consenso informato")
        self.assertEqual(st.motion_subject("Moz. Di Pietro e a 1-336", motions), "misure contro la crisi")
        self.assertIsNone(st.motion_subject("Moz. Di Pietro e a 1-36", motions))


class ShiftedRow(unittest.TestCase):
    """16/674: a row whose name holds an accented capital is printed one
    character cell left of the column heads (synthetic grid, 3 votes)."""

    def test_letters_read_back_into_their_columns(self):
        y = 100.0
        head = [(20, y, 60, "DEPUTATI"), (100, y, 104, "1"), (110, y, 114, "2"), (120, y, 124, "3"),
                (300, y, 340, "DEPUTATI"), (380, y, 384, "1"), (390, y, 394, "2"), (400, y, 404, "3")]
        plain = [(20, 120, 60, "LOVELLI"), (100, 120, 104, "F"), (110, 120, 114, "C"), (120, 120, 124, "F")]
        shifted = [(20, 130, 50, "LUCÀ"), (95.2, 130, 99.2, "F"), (105.2, 130, 109.2, "F"),
                   (115.2, 130, 119.2, "A")]
        blank = [(20, 140, 60, "ROSSI"), (100, 140, 104, "-"), (110, 140, 114, "-"), (120, 140, 124, "-")]
        got = dict(st.parse_grid(st.rows_of(head + plain + shifted + blank), 1, 3))
        self.assertEqual(got["LOVELLI"], {1: "F", 2: "C", 3: "F"})
        self.assertEqual(got["LUCÀ"], {1: "F", 2: "F", 3: "A"})
        self.assertEqual(got["ROSSI"], {1: None, 2: None, 3: None})


class AccentedRows(unittest.TestCase):
    def test_sitting_16_674_adds_up(self):
        """LUCÀ, LIBÈ, VOLONTÈ and LAGANÀ FORTUGNO print their letters half a
        column left; read back, all 10 votes match their printed totals."""
        votes, notes = st.parse_annex(record("leg16-674")["bbox"])
        self.assertEqual((len(votes), notes), (10, []))
        self.assertTrue(all(st.adds_up(r) for r in votes.values()))
        self.assertEqual([votes[n]["cells"]["LUCÀ"] for n in (1, 8, 10)], ["A", "F", "F"])
        self.assertEqual(votes[1]["cells"]["LIBÈ"], "C")


class SharedNames(unittest.TestCase):
    def test_a_name_with_two_memberships_keeps_the_key_holding_the_legislatures_votes(self):
        conn = db.init_db(db.connect(":memory:"))
        for key in ("C:591", "C:718"):
            conn.execute("INSERT INTO it_members (member_key, chamber, name, first_seen, last_seen) "
                         "VALUES (?, 'camera', 'Alessandro Zan', '2026-10-10', '2026-12-12')", (key,))
        conn.execute("INSERT INTO it_divisions (division_key, chamber, legislature, sitting, number) "
                     "VALUES ('camera-vs17_100_001', 'camera', 17, 100, 1)")
        conn.execute("INSERT INTO it_votes (division_key, member_key, position) "
                     "VALUES ('camera-vs17_100_001', 'C:591', 'aye')")
        zan = tool.rc.name_tokens("Alessandro Zan")
        self.assertEqual(tool.Members(conn, 17, "2026-12-13").by_name.get(zan), "C:591")
        self.assertIsNone(tool.Members(conn, 16, "2026-12-13").by_name.get(zan))


class Store(unittest.TestCase):
    def setUp(self):
        self.conn = db.init_db(db.connect(":memory:"))

    def store(self, leg=17, n=621, name="leg17-621", **kw):
        return tool.store_sitting(self.conn, leg, n, record(name), tool.Members(self.conn, leg, "2026-12-11"),
                                  TAX, WL, "2026-12-11", **kw)

    def test_vote_on_our_ground(self):
        got = self.store()
        self.assertEqual((got["votes"], got["ground"], got["gaps"]), (2, 2, 0))
        row = self.conn.execute("SELECT bill_key, ayes, noes, outcome, date, positions_source, areas FROM "
                                "it_divisions WHERE division_key='camera-vs17_621_001'").fetchone()
        self.assertEqual(tuple(row), ("17/C.3634", 31, 367, "Respinta", "2016-05-10", "stenografico", "[9]"))
        held = collections.Counter(p for (p,) in self.conn.execute(
            "SELECT position FROM it_votes WHERE division_key='camera-vs17_621_001'"))
        self.assertEqual((held["aye"], held["no"], sum(held.values())), (31, 367, st.ROWS))

    def test_off_our_ground_keeps_totals_only(self):
        self.store(16, 171, "leg16-171")
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM it_divisions").fetchone()[0], 1)
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM it_votes").fetchone()[0], 0)
        self.assertEqual(self.store(16, 171, "leg16-171", positions="all")["positions"], st.ROWS)

    def test_untrusted_vote_keeps_totals(self):
        with mock.patch.object(st, "adds_up", return_value=False):
            got = self.store()
        self.assertEqual((got["untrusted"], got["positions"], got["gaps"]), (2, 0, 1))
        self.assertEqual({r[0] for r in self.conn.execute("SELECT positions_source FROM it_divisions")},
                         {tool.UNTRUSTED})

    def test_read_again_and_adds_up_is_no_longer_untrusted(self):
        with mock.patch.object(st, "adds_up", return_value=False), \
                mock.patch.object(st, "cut_short", return_value=0):
            self.store(16, 171, "leg16-171")
        self.assertEqual(self.store(16, 171, "leg16-171")["untrusted"], 0)
        self.assertEqual({tuple(r) for r in self.conn.execute(
            "SELECT positions_source, positions_fetched FROM it_divisions")}, {(None, 0)})

    def test_members(self):
        self.conn.execute("INSERT INTO it_members (member_key, chamber, name, camera_id) VALUES "
                          "('C:1','camera','Ivan Scalfarotto','305933')")
        self.store()
        keys = {r[0] for r in self.conn.execute("SELECT member_key FROM it_votes")}
        self.assertIn("C:1", keys)
        self.assertNotIn("CD:305933", keys)
        from src import country5ca
        self.assertEqual(self.conn.execute(
            "SELECT MAX(last_seen) FROM it_members WHERE member_key LIKE 'CD:%'").fetchone()[0], "2018-03-22")
        rows = {r[0]: r[4] for r in self.conn.execute(country5ca.SPECS["it"].roster_sql)}
        self.assertEqual((rows["C:1"], rows["CD:302950"]), (1, 0))

    def test_heading_of_another_sitting_stores_nothing(self):
        got = self.store(n=622)
        self.assertEqual((got["votes"], got["gaps"]), (0, 1))

    def test_another_legislatures_record_stores_nothing(self):
        # The Camera serves the 19th's sitting 9 at the 18th's address.
        got = self.store(18, 621, "leg17-621")
        self.assertEqual((got["votes"], got["gaps"]), (0, 1))
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM it_divisions").fetchone()[0], 0)
        self.assertEqual(self.conn.execute("SELECT status FROM it_steno_sittings").fetchone()[0], tool.WRONG)

    def test_votes_read_earlier_from_another_legislature_are_marked(self):
        self.store()
        votes = self.conn.execute("SELECT COUNT(*) FROM it_votes").fetchone()[0]
        self.conn.execute("UPDATE it_steno_sittings SET date='2022-11-10'")
        self.assertEqual(tool.mark_wrong(self.conn, 17), [621])
        self.assertEqual({tuple(r) for r in self.conn.execute(
            "SELECT positions_source, areas FROM it_divisions")}, {(tool.WRONG, "[]")})
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM it_votes").fetchone()[0], votes)
        tool.reclassify(self.conn, 17, TAX, WL)
        self.assertEqual({r[0] for r in self.conn.execute("SELECT areas FROM it_divisions")}, {"[]"})
        self.assertEqual(tool.mark_wrong(self.conn, 17), [])


class Walk(unittest.TestCase):
    def test_resumes_and_stops_at_a_refusal(self):
        conn = db.init_db(db.connect(":memory:"))
        asked = []

        def fetch(_client, leg, n):
            asked.append(n)
            if n == 621:
                return record("leg17-621")
            if n == 620:
                raise tool.Refused("403")
            return None
        with mock.patch.object(tool, "fetch", fetch), mock.patch.dict(tool.TOP, {17: 622}):
            total, done = tool.run(conn, None, 17, TAX, WL, "2026-12-11")
            self.assertEqual((asked, total["votes"], done), ([622, 621, 620], 2, False))
            asked.clear()
            tool.run(conn, None, 17, TAX, WL, "2026-12-11")
            self.assertEqual(asked, [620])

    def test_the_sitting_legislature_from_the_newest_sitting_held_to_the_first_unpublished(self):
        conn = db.init_db(db.connect(":memory:"))
        conn.execute("INSERT INTO it_divisions (division_key, chamber, legislature, sitting, number, date, "
                     "positions_source) VALUES ('camera-vs19_756_001', 'camera', 19, 756, 1, '2026-12-02', "
                     "'openpolis')")
        asked = []

        def fetch(_client, leg, n):
            asked.append(n)
            return {"index": "", "header": ("2026-12-0" + str(n - 754), n), "bbox": "", "url": "u"} \
                if n < 759 else None
        with mock.patch.object(tool, "fetch", fetch):
            total, done = tool.run(conn, None, 19, TAX, WL, "2026-12-15")
            self.assertEqual(asked, [757, 758, 759])
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM it_steno_sittings WHERE status='missing'")
                             .fetchone()[0], 0)
            asked.clear()
            tool.run(conn, None, 19, TAX, WL, "2026-12-15")
            self.assertEqual(asked, [759])          # read ones are not asked again

    def test_old_missing_sittings_of_the_16th_asked_again_at_the_new_address(self):
        conn = db.init_db(db.connect(":memory:"))
        old = "https://documenti.camera.it/_dati/leg16/lavori/stenografici/sed{0:03d}/SINTERO.pdf"
        for n in (2, 3):
            conn.execute("INSERT INTO it_steno_sittings (legislature, sitting, votes, status, url, read_at) "
                         "VALUES (16,?,0,'missing',?,'2026-12-11')", (n, old.format(n)))
        conn.execute("INSERT INTO it_steno_sittings (legislature, sitting, votes, status, url, read_at) "
                     "VALUES (16,1,5,'read',?,'2026-12-11')", (old.format(1),))
        asked = []

        def fetch(_client, leg, n):
            asked.append(n)
            return None
        with mock.patch.object(tool, "fetch", fetch), mock.patch.dict(tool.TOP, {16: 3}):
            tool.run(conn, None, 16, TAX, WL, "2026-12-13")
            self.assertEqual(asked, [3, 2])
            self.assertEqual({u for (u,) in conn.execute("SELECT url FROM it_steno_sittings WHERE status='missing'")},
                             {"https://documenti.camera.it/leg16/resoconti/assemblea/html/sed0002/stenografico.pdf",
                              "https://documenti.camera.it/leg16/resoconti/assemblea/html/sed0003/stenografico.pdf"})
            asked.clear()
            tool.run(conn, None, 16, TAX, WL, "2026-12-13")
            self.assertEqual(asked, [])

    def test_fetch_tries_the_16ths_second_address(self):
        asked = []

        class Client:
            def get_bytes(self, url, *_a, **_k):
                asked.append(url)
                if "SINTERO" in url:
                    raise FetchError("u", "f", "s", 1, Exception("x"))
                return b"%PDF-1.4"
        with mock.patch.object(tool.rc, "_status", return_value=404), \
                mock.patch.object(tool, "read_pdf", return_value={"index": "", "header": (None, None), "bbox": ""}):
            client = Client()
            client.archive = lambda *a, **k: None
            parts = tool.fetch(client, 16, 700)
        self.assertEqual(asked, ["https://documenti.camera.it/_dati/leg16/lavori/stenografici/sed700/SINTERO.pdf",
                                 "https://documenti.camera.it/leg16/resoconti/assemblea/html/sed0700/stenografico.pdf"])
        self.assertEqual(parts["url"], asked[-1])

    def test_the_18ths_walk_skips_sittings_another_source_holds(self):
        # The 18th to May 2021 came from dati.camera.it and Openpolis (15 December 2026).
        conn = db.init_db(db.connect(":memory:"))
        conn.executemany("INSERT INTO it_divisions (division_key, chamber, legislature, sitting, number, date, "
                         "positions_source) VALUES (?,'camera',18,?,1,'2021-05-20',?)",
                         [("camera-vs18_2_001", 2, None), ("camera-vs18_3_001", 3, "openpolis")])
        asked = []

        def fetch(_client, leg, n):
            asked.append(n)
            return None
        with mock.patch.object(tool, "fetch", fetch), mock.patch.dict(tool.TOP, {18: 4}):
            tool.run(conn, None, 18, TAX, WL, "2026-12-15")
        self.assertEqual(asked, [4, 1])

    def test_the_18ths_address_and_roster(self):
        self.assertEqual(st.urls(18, 741)[-1],
                         "https://documenti.camera.it/leg18/resoconti/assemblea/html/sed0741/stenografico.pdf")
        d = st.Deputies(18)
        self.assertEqual(d.resolve("QUARTAPELLE PROCOPIO", "2022-05-24"), "306189")
        self.assertEqual(d.resolve("DI SAN MARTINO LORENZATO", "2022-05-24"), "307159")

    def test_numbers_past_the_last_sitting_are_forgotten(self):
        conn = db.init_db(db.connect(":memory:"))
        conn.executemany("INSERT INTO it_steno_sittings (legislature, sitting, votes, status, url, read_at) "
                         "VALUES (17,?,0,'missing',?,'2026-12-11')",
                         [(n, st.urls(17, n)[-1]) for n in (2, 3)])
        with mock.patch.object(tool, "fetch", lambda *_a: None), mock.patch.dict(tool.TOP, {17: 2}):
            tool.run(conn, None, 17, TAX, WL, "2026-12-13")
        self.assertEqual([n for (n,) in conn.execute("SELECT sitting FROM it_steno_sittings ORDER BY 1")], [1, 2])

    def test_fetch_uses_todays_archived_parts(self):
        archived = json.dumps({"url": "https://x/sed0674/stenografico.pdf", "sha256": "0", "index": "i",
                               "header": ["2012-07-10", 674], "bbox": "<page >"}).encode()

        class Client:
            def get_bytes(self, *_a, **_k):
                return archived
        parts = tool.fetch(Client(), 16, 674)
        self.assertEqual((parts["header"], parts["url"], parts["bbox"]),
                         (("2012-07-10", 674), "https://x/sed0674/stenografico.pdf", "<page >"))

    def test_fetch(self):
        class Client:
            def __init__(self, out):
                self.out = out

            def get_bytes(self, *_a, **_k):
                if isinstance(self.out, Exception):
                    raise self.out
                return self.out
        with self.assertRaises(tool.Refused):
            tool.fetch(Client(b"<html>Just a moment"), 17, 1)
        for status, wanted in ((404, None), (403, tool.Refused), (503, FetchError)):
            with mock.patch.object(tool.rc, "_status", return_value=status):
                if wanted is None:
                    self.assertIsNone(tool.fetch(Client(FetchError("u", "f", "s", 1, Exception("x"))), 17, 1))
                else:
                    with self.assertRaises(wanted):
                        tool.fetch(Client(FetchError("u", "f", "s", 1, Exception("x"))), 17, 1)


class JobScript(unittest.TestCase):
    """jobs/it-stenografici-backfill.sh, run beside stubs that only say how they were called."""

    def _run(self, **env):
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        with tempfile.TemporaryDirectory() as tmp:
            for d in ("jobs", "tools"):
                os.mkdir(os.path.join(tmp, d))
            shutil.copy(os.path.join(root, "jobs", "it-stenografici-backfill.sh"), os.path.join(tmp, "jobs"))
            for name in ("raw_state", "db_state", "it_stenografici"):
                with open(os.path.join(tmp, "tools", name + ".py"), "w") as fh:
                    fh.write("import sys; print('CALL {0}', *sys.argv[1:])\n".format(name))
            base = {k: v for k, v in os.environ.items() if k not in ("LEGS", "SITTINGS", "MINUTES")}
            done = subprocess.run(["bash", os.path.join(tmp, "jobs", "it-stenografici-backfill.sh")],
                                  env=dict(base, **env), capture_output=True, text=True)
        calls = [line for line in done.stdout.splitlines() if line.startswith("CALL it_stenografici")]
        return done, calls

    def test_whole_legislatures_by_default(self):
        done, calls = self._run()
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual([c.split()[3] for c in calls], ["17", "16"])
        self.assertFalse(any("--sittings" in c for c in calls))

    def test_only_the_sittings_named(self):
        done, calls = self._run(SITTINGS="16:10,674 17:320")
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual([(c.split()[3], c.split()[-2:]) for c in calls],
                         [("16", ["--sittings", "10,674"]), ("17", ["--sittings", "320"])])
        self.assertIn("CALL db_state --push", done.stdout)

    def test_a_malformed_list_reads_nothing(self):
        done, calls = self._run(SITTINGS="674")
        self.assertEqual((done.returncode, calls), (2, []))


if __name__ == "__main__":
    unittest.main()
