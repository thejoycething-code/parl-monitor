"""Peru's 2006-2026 plenary vote scans on SICR (src/pe_sicr.py,
tools/pe_sicr_votes.py), 9 December 2026. Fixtures: Tesseract's TSV (spa,
--psm 6) of three real pages, read on the Mac Mini: the vote of 2 May 2019
(page 3 of its session's record), and the vote and attendance of 19 October
2023 (pages 3 and 4). No network, no Tesseract."""
import os
import sqlite3
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src import db, pe_sicr, pe_store  # noqa: E402
import pe_sicr_votes as tool  # noqa: E402

FIX = os.path.join(ROOT, "tests", "fixtures", "pe_sicr")


def page(name):
    with open(os.path.join(FIX, name + ".tsv"), encoding="utf-8") as fh:
        return pe_sicr.parse_page(fh.read())


class ParseTests(unittest.TestCase):
    def test_a_vote_that_adds_up(self):
        r = page("vote-2019-05-02-p3")
        self.assertEqual((r["kind"], r["date"], r["time"], r["record"]),
                         ("vote", "2019-05-02", "11:06", "15474-20258-02184"))
        self.assertTrue(r["subject"].startswith("DICTAMEN DE LA COMISIÓN DE LEVANTAMIENTO DE INMUNIDAD"))
        self.assertEqual(len(r["cells"]), 130)
        self.assertEqual(r["totals"]["SI"], 93)
        self.assertEqual(pe_sicr.tally(r)["SI"], 93)
        self.assertTrue(pe_sicr.adds_up(r))
        cells = {c["name_raw"]: c for c in r["cells"]}
        self.assertEqual(cells["SALAVERRY VILLA, DANIEL"]["position"], "PRES")   # presiding: '***'
        self.assertEqual(cells["AGUILAR MONTENEGRO, WILMER"]["bancada"], "GPFP")

    def test_the_seals_ink_is_no_member_beside_a_whole_congress(self):
        row = lambda n: {"name_raw": n, "position": "LE", "bancada": None}
        whole = [row("APELLIDO, NOMBRE {0}".format(i)) for i in range(130)]
        for ink in ("ES", "¿3%", "ES DE LA", None):
            self.assertEqual(pe_sicr._less_the_seal(whole + [row(ink)]), whole)
        self.assertEqual(len(pe_sicr._less_the_seal(whole[1:] + [row(",")])), 130)     # a name lost
        self.assertEqual(len(pe_sicr._less_the_seal(whole + [row("QUISPE MAMANI")])), 131)

    def test_a_vote_with_cells_not_read_is_never_trusted(self):
        r = page("vote-2023-10-19-p3")
        self.assertEqual(r["totals"]["SI"], 74)
        self.assertGreater(r["unread"], 0)
        self.assertFalse(pe_sicr.adds_up(r))

    def test_the_2026_form(self):
        # 2026: a wider margin (columns found from the bancada codes), totals
        # read by label (a new 'Lic. sin goce de haber (L25A)' row; no Comisión,
        # CEI, Junta or Bancada rows), bancadas with hyphens, and 'q4us' for aus.
        r = page("vote-2026-03-05-p15")
        self.assertEqual((r["kind"], r["date"], r["record"]), ("vote", "2026-03-05", "32456-50802-09532"))
        self.assertEqual((r["totals"]["SI"], r["totals"]["AUS"], r["totals"]["L25A"], r["totals"]["COM"]),
                         (49, 48, 1, 0))
        self.assertEqual(len(r["cells"]), 130)
        self.assertTrue(pe_sicr.adds_up(r))
        cells = {c["name_raw"]: c for c in r["cells"]}
        self.assertEqual(cells["CHIRINOS VENEGAS, PATRICIA ROSA"]["position"], "L25A")
        self.assertEqual(cells["HERRERA MEDINA, NOELIA ROSSVITH"]["position"], "AUS")
        self.assertEqual(cells["ROSPIGLIOSI CAPURRO FERNANDO MIGUEL"]["position"], "PRES")

    def test_attendance(self):
        r = page("attendance-2023-10-19-p4")
        self.assertEqual((r["kind"], r["totals"]["PRE"], len(r["cells"])), ("attendance", 112, 130))
        self.assertTrue(pe_sicr.adds_up(r))

    def test_totals_must_match_category_by_category(self):
        r = page("vote-2019-05-02-p3")
        for c in r["cells"]:
            if c["position"] == "SI":
                c["position"] = "NO"        # one SI read as NO: SI 92, NO 1
                break
        self.assertFalse(pe_sicr.adds_up(r))

    def test_positions(self):
        P = pe_sicr.position_of
        self.assertEqual(P(["SURNAME,", "NAME", "SI", "+++"])[0], "SI")
        self.assertEqual(P(["SURNAME,", "NAME", "NO", "---"])[0], "NO")
        self.assertEqual(P(["SURNAME,", "NAME", "SI", "444"])[0], "SI")
        self.assertEqual(P(["SURNAME,", "NAME", "aus"])[0], "AUS")
        self.assertEqual(P(["SURNAME,", "NAME", "Abst."])[0], "ABST")
        self.assertEqual(P(["SURNAME,", "NAME", "SinRes"])[0], "SR")
        self.assertIsNone(P(["SURNAME,", "NAME", "ao"])[0])
        self.assertEqual(P(["SURNAME,", "NAME", "CO"])[0], "COM")


class StoreTests(unittest.TestCase):
    def setUp(self):
        self.conn = db.init_db(db.connect(":memory:"))
        pe_store.ensure_schema(self.conn)
        self.conn.execute("INSERT INTO pe_members (member_key, chamber, name) VALUES "
                          "('senado/aguilar-montenegro-wilmer', 'senado', 'Aguilar Montenegro, Wilmer')")

    def store(self, name):
        import pe_rollcalls as rc
        unmatched = {}
        key, ok = tool.store_vote(self.conn, page(name), 3, "https://x/y.pdf", 2016,
                                  rc.load_taxonomy(), rc.empty_watchlist(), tool.member_index(self.conn),
                                  "2026-12-09", unmatched)
        return key, ok, unmatched

    def test_trusted_vote_stores_positions_and_links_only_exact_members(self):
        key, ok, unmatched = self.store("vote-2019-05-02-p3")
        self.assertEqual((key, ok), ("congreso/15474-20258-02184", True))
        n = self.conn.execute("SELECT COUNT(*) FROM pe_votes WHERE division_key=?", (key,)).fetchone()[0]
        self.assertEqual(n, 130)
        linked = [tuple(r) for r in self.conn.execute(
            "SELECT name_raw FROM pe_votes WHERE member_key IS NOT NULL")]
        self.assertEqual(linked, [("AGUILAR MONTENEGRO, WILMER",)])
        self.assertEqual(len(unmatched), 129)
        row = tuple(self.conn.execute("SELECT yes, counts_match, chamber FROM pe_divisions").fetchone())
        self.assertEqual(row, (93, 1, "congreso"))

    def test_a_reread_never_undoes_a_vote_that_added_up(self):
        key, ok, _ = self.store("vote-2019-05-02-p3")
        self.conn.execute("INSERT INTO pe_vote_files (url, chamber, uploaded, text_layer, divisions, read_at) "
                          "VALUES ('https://x/y.pdf', 'congreso', '2019-05-02', 0, 1, '2026-12-09')")
        self.assertTrue(tool.file_done(self.conn, "https://x/y.pdf", redo_untrusted=True))
        bad = page("vote-2019-05-02-p3")
        bad["cells"][0]["position"] = None
        bad["unread"] = 1
        import pe_rollcalls as rc
        self.assertEqual(tool.store_vote(self.conn, bad, 3, "https://x/y.pdf", 2016, rc.load_taxonomy(),
                                         rc.empty_watchlist(), tool.member_index(self.conn), "2026-12-10", {}),
                         (key, True))
        self.assertEqual(self.conn.execute("SELECT counts_match FROM pe_divisions").fetchone()[0], 1)
        self.conn.execute("UPDATE pe_divisions SET counts_match=0")
        self.assertFalse(tool.file_done(self.conn, "https://x/y.pdf", redo_untrusted=True))
        self.assertTrue(tool.file_done(self.conn, "https://x/y.pdf"))

    def test_a_reread_never_adds_a_member_twice(self):
        key, _, _ = self.store("vote-2019-05-02-p3")
        self.conn.execute("UPDATE pe_votes SET name_raw='sP ' || name_raw")
        self.store("vote-2019-05-02-p3")
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM pe_votes").fetchone()[0], 130)

    def test_a_misread_total_is_stored_as_the_cells_count_it(self):
        import pe_rollcalls as rc
        rec = page("vote-2019-05-02-p3")
        rec["totals"] = dict({c: 0 for c in pe_sicr.TOTALS}, **pe_sicr.tally(rec))
        rec["totals"]["SI"] = 993
        tool.store_vote(self.conn, rec, 3, "https://x/y.pdf", 2016, rc.load_taxonomy(),
                        rc.empty_watchlist(), tool.member_index(self.conn), "2026-12-11", {})
        self.assertEqual(self.conn.execute("SELECT yes FROM pe_divisions").fetchone()[0], 93)
        self.conn.execute("UPDATE pe_divisions SET yes=993, source_url=?", (tool.BASE + "x.pdf",))
        self.assertEqual(tool.mend_totals(self.conn), 1)
        self.assertEqual(self.conn.execute("SELECT yes FROM pe_divisions").fetchone()[0], 93)

    def test_a_column_of_lost_cells_is_not_one_misread_total(self):
        rec = page("vote-2019-05-02-p3")
        lost = [c for c in rec["cells"] if c["position"] == "SI"][:20]
        rec["cells"] = [c for c in rec["cells"] if not any(c is x for x in lost)]
        self.assertFalse(pe_sicr.adds_up(rec))

    def test_untrusted_vote_keeps_totals_and_no_positions(self):
        key, ok, _ = self.store("vote-2023-10-19-p3")
        self.assertFalse(ok)
        self.assertEqual(tuple(self.conn.execute("SELECT yes, counts_match FROM pe_divisions WHERE "
                                                 "division_key=?", (key,)).fetchone()), (74, 0))
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM pe_votes").fetchone()[0], 0)


class ListTests(unittest.TestCase):
    def test_list_files(self):
        page = ("<b>Congreso de la República - Periodo Parlamentario 2021 - 2026</b>"
                "<tr><td><font>06/24/2026</font></td><td><A HREF=javascript:openWindow("
                "'Apleno/6133/$FILE/Asistencia_y_votación_sesión_24_6_2026.pdf')><div>Asistencias y "
                "votaciones de la sesión del 24-6-2026</A></td></tr>"
                "<b>Congreso de la República - Periodo Parlamentario 2016 - 2021</b>"
                "<tr><td><font>07/16/2021</font></td><td><A HREF=javascript:openWindow("
                "'Apleno/E48E/$FILE/Asis-vot-OFICIAL-16-07-21.pdf')><div>Asistencias</A></td></tr>")
        got = tool.list_files(page)
        self.assertEqual([(f["period"], f["date"]) for f in got], [(2021, "2026-06-24"), (2016, "2021-07-16")])
        self.assertTrue(got[0]["url"].endswith("/Apleno/6133/$FILE/Asistencia_y_votaci%C3%B3n_sesi%C3%B3n_24_6_2026.pdf"))



class YearTests(unittest.TestCase):
    def test_only_the_year_asked_for_is_read(self):
        from unittest import mock
        conn = db.init_db(db.connect(":memory:"))
        pe_store.ensure_schema(conn)
        files = [{"period": 2016, "date": d, "title": "", "url": d} for d in
                 ("2021-02-04", "2020-12-12", "2020-06-04", "2019-09-12")]
        client = mock.Mock()
        client.get_bytes.return_value = b"%PDF"
        with mock.patch.object(tool, "list_files", return_value=files), \
                mock.patch.object(tool, "read_pdf", return_value=[]):
            tool.run(conn, client, 2016, "2026-12-13", log=lambda *a: None, year=2020, oldest_first=True)
        self.assertEqual([c.args[0] for c in client.get_bytes.call_args_list], ["2020-06-04", "2020-12-12"])


class SettleTests(unittest.TestCase):
    """13 December 2026: a page's readings and its crops' put together."""

    @staticmethod
    def rec(marks, totals, **kw):
        cells = [{"bancada": "F", "name_raw": "APELLIDO{0} X, N".format(chr(65 + i // 26) + chr(65 + i % 26)),
                  "position": p, "at": (0, 0.2 + i * 0.02)} for i, p in enumerate(marks)]
        tot = dict({k: 0 for k in pe_sicr.TOTALS}, **totals)
        return dict({"kind": "vote", "date": None, "time": None, "record": None, "cells": cells, "totals": tot,
                     "unread": sum(p is None for p in marks), "apart": False, "head": []}, **kw)

    def got(self, *a):
        r = pe_sicr.settle(*a)
        return r and [c["position"] for c in r["cells"]]

    def test_a_crop_fills_a_mark_and_a_total(self):
        r = self.rec(["SI", None, "NO", None], {"SI": 2, "NO": None})
        self.assertEqual(self.got([r], [{"NO": 2}], [{1: "SI", 3: "NO"}]), ["SI", "SI", "NO", "NO"])

    def test_one_disputed_leave_mark_is_settled_by_the_totals(self):
        r = self.rec(["SI", "LE", "LE", "NO"], {"SI": 1, "NO": 1, "LE": 1, "LO": 1})
        self.assertEqual(self.got([r], [], [{2: "LO"}]), ["SI", "LE", "LO", "NO"])
        # either of two could be the one: not settled
        self.assertIsNone(self.got([r], [], [{1: "LO", 2: "LO"}, {1: "LE", 2: "LE"}]))

    def test_yes_and_no_are_never_settled_by_the_totals(self):
        r = self.rec(["SI", "SI", "NO", "AUS"], {"SI": 1, "NO": 2, "AUS": 1})
        self.assertIsNone(self.got([r], [], [{1: "NO"}]))

    def test_a_position_nobody_read_is_not_supposed(self):
        r = self.rec(["SI", "SI", "LE", "NO"], {"SI": 2, "NO": 1, "LO": 1})
        self.assertIsNone(self.got([r], [], [{2: "LE"}]))

    def test_the_president_does_not_vote_on_the_older_form(self):
        r = self.rec(["SI", "SI", "NO"], {"SI": 1, "NO": 1}, apart=True,
                     head=["x", "*** Presidente: APELLIDOAA X, N"])
        r["cells"][1]["name_raw"], r["cells"][2]["name_raw"] = "OTRO ZUÑIGA, LUIS", "QUISPE MAMANI, EVA"
        self.assertEqual(self.got([r], [], []), ["PRES", "SI", "NO"])

    def test_a_crops_words_go_to_the_cell_on_their_line(self):
        cells = [{"at": (0, 0.20)}, {"at": (1, 0.20)}, {"at": (0, 0.22)}, {"at": (0, 0.24)}]
        head = "level\tpage_num\tblock_num\tpar_num\tline_num\tword_num\tleft\ttop\twidth\theight\tconf\ttext"
        row = "5\t1\t1\t1\t{0}\t1\t{1}\t{2}\t40\t20\t90\t{3}"
        tsv = "\n".join([head, "1\t1\t0\t0\t0\t0\t0\t0\t100\t100\t-1\t", row.format(1, 5, 12, "NO---"),
                         row.format(2, 1, 52, "O"), row.format(2, 9, 52, "SI+++"), row.format(3, 5, 72, "NO---")])
        # 1000 of the crop's pixels to the page width, its top at 0.19: lines at 0.202, 0.242 and 0.262
        self.assertEqual(pe_sicr.crop_marks(tsv, 1000, 0.3, 0.19, 0, cells), {0: "NO", 3: "SI"})


class RowTests(unittest.TestCase):
    """14 December 2026: the rough typewriter scans of late 2011, line by line."""
    HEAD = "level\tpage_num\tblock_num\tpar_num\tline_num\tword_num\tleft\ttop\twidth\theight\tconf\ttext"

    def tsv(self, *words):
        return "\n".join([self.HEAD, "1\t1\t0\t0\t0\t0\t0\t0\t300\t20\t-1\t"] +
                         ["5\t1\t1\t1\t1\t{0}\t{1}\t5\t20\t9\t50\t{2}".format(i, x, w)
                          for i, (x, w) in enumerate(words)])

    def test_the_marks_as_the_2011_scans_read(self):
        for words, want in ((["NQana"], "NO"), (["HQ"], "NO"), (["M0"], "NO"), (["SI0p+"], "SI"),
                            (["514+w+"], "SI"), (["SNRAS"], "SR"), (["AB5st.,"], "ABST"), (["4E"], "LE"),
                            (["aus"], "AUS"), (["Sus"], "SUS"), (["GARCÍA"], None), (["de"], None), ([], None)):
            self.assertEqual(pe_sicr.row_mark(words), want, words)

    def test_a_line_alone_gives_its_name_and_mark(self):
        got = pe_sicr.row_cell(self.tsv((15, "F"), (55, "ROSAS"), (95, "HUARANGA,"), (150, "JULIO"),
                                        (190, "PABLO"), (276, "NQana")), 1000, 0.3, 0.575)
        self.assertEqual(got, {"bancada": "F", "name_raw": "ROSAS HUARANGA, JULIO PABLO", "position": "NO"})

    def test_the_lines_missing_from_a_column(self):
        def column(k, rows):
            return [{"at": (k, 0.22 + 0.02 * i)} for i in rows]
        cells = column(0, range(30)) + column(1, [i for i in range(30) if i not in (7, 8)]) + column(2, range(1, 28))
        self.assertEqual([(k, round(y, 3)) for k, y in pe_sicr.missing_rows(cells)],
                         [(1, 0.36), (1, 0.38), (2, 0.22)])       # none below a column's last

    def rows(self, reading):
        """read_rows on a page with one mark unread and one member too many in SUS."""
        from unittest import mock
        cells = [{"bancada": "F", "name_raw": "APELLIDO, N{0}".format(i), "position": "SI",
                  "at": (0, 0.2 + 0.02 * i)} for i in range(10)]
        cells[2]["position"], cells[5]["position"], cells[6]["position"] = None, "SUS", "SUS"
        rec = {"kind": "vote", "cells": cells, "unread": 1, "marks_x": [0.28, None, None],
               "totals": dict({c: 0 for c in pe_sicr.TOTALS}, SI=7, NO=1, AUS=1, SUS=1), "head": [],
               "record": None, "date": None, "time": None}
        asked = []

        def cropped(_data, boxes, _name):
            asked.extend(boxes)
            return [(round((b[1] + 0.006 - 0.2) / 0.02), 1000) for b in boxes]
        with mock.patch.object(tool.ocr, "cropped", side_effect=cropped), \
                mock.patch.object(tool.ocr, "image_tsv", side_effect=lambda im, *a, **k: im or "x"), \
                mock.patch.object(tool.pe_sicr, "row_cell", side_effect=lambda i, *a: {
                    "bancada": None, "name_raw": None, "position": reading.get(i)}):
            full, marks = tool.read_rows(b"x", "p.jpg", rec, [])
        return asked, pe_sicr.settle([full], [], marks)

    def test_only_the_doubtful_lines_are_read_and_the_totals_still_decide(self):
        asked, got = self.rows({2: "NO", 5: "AUS", 6: "SUS"})
        self.assertEqual(len(asked), 3 * 4)
        self.assertEqual([got["cells"][i]["position"] for i in (2, 5, 6)], ["NO", "AUS", "SUS"])
        self.assertTrue(pe_sicr.adds_up(got))
        self.assertIsNone(self.rows({2: "SI", 5: "AUS", 6: "SUS"})[1])
        self.assertIsNone(self.rows({})[1])


class StoredKeyTests(unittest.TestCase):
    def test_a_better_reading_of_the_number_updates_the_same_vote(self):
        conn = db.init_db(db.connect(":memory:"))
        pe_store.ensure_schema(conn)
        for key, time, yes, no in (("congreso/01114-09760-00573", "10:11", None, 0),
                                   ("congreso/a", "11:00", 50, 40), ("congreso/b", "12:00", 60, 1),
                                   ("congreso/c", "12:00", 61, 2)):
            conn.execute("INSERT INTO pe_divisions (division_key, chamber, date, time, source_url, yes, no, "
                         "counts_match) VALUES (?,'congreso','2017-03-08',?,'u',?,?,0)", (key, time, yes, no))

        def got(time, yes, no, key="congreso/new", url="u", others=()):
            return tool.stored_key(conn, {"date": "2017-03-08", "time": time, "totals": {"SI": yes, "NO": no}},
                                   key, url, others)
        self.assertEqual(got("10:11", 102, 0), "congreso/01114-09760-00573")
        self.assertEqual(got("10:11", 102, 0, key="congreso/a"), "congreso/a")      # stored as itself
        self.assertEqual(got("10:11", 102, 0, url="v"), "congreso/new")              # another sheet
        self.assertEqual(got("10:11", 102, 0, others={"congreso/01114-09760-00573"}), "congreso/new")
        self.assertEqual(got("11:00", 80, 3), "congreso/new")                        # another vote that minute
        self.assertEqual(got("12:00", None, None), "congreso/new")                   # either of two
        self.assertEqual(got(None, 102, 0), "congreso/new")


class DateTests(unittest.TestCase):
    """14 December 2026: 22 sheets stored under a date with one digit misread."""

    def test_a_misread_digit_takes_the_sittings_day(self):
        def got(day, *sheets):
            return tool.settle_dates(day, [tuple(s.split("T")) if "T" in s else (s, None) for s in sheets])
        self.assertEqual(got("2026-02-17", "2026-02-17T10:00", "2076-02-17T11:47"), ["2026-02-17"] * 2)
        self.assertEqual(got("2012-12-06", "2012-12-06T10:00", "2042-12-06T23:34"), ["2012-12-06"] * 2)
        self.assertEqual(got("2011-10-13", "2011-19-13T18:00"), ["2011-10-13"])       # no such day
        self.assertEqual(got("2018-11-06", "2013-11-06T18:00"), ["2018-11-06"])       # another Congress
        # After midnight: the sheet of 01:15 is the next day's.
        self.assertEqual(got("2022-12-28", "2022-12-28T10:39", "2022-12-29T00:05", "2022-12-23T01:15"),
                         ["2022-12-28", "2022-12-29", "2022-12-29"])

    def test_what_may_be_so_is_left(self):
        for day, sheets in (("2012-12-13", [("2012-12-13", "10:00"), ("2012-12-14", "00:10")]),
                            ("2011-08-25", [("2011-08-23", "10:00")]),      # the sheet is right, the list wrong
                            ("2018-01-11", [("2018-01-11", "10:00"), ("2018-01-09", "11:00")]),   # two digits off
                            ("2018-01-11", [("2018-01-11", "10:00"), (None, "11:00")])):
            self.assertEqual(tool.settle_dates(day, sheets), [d for d, _ in sheets])

    def test_the_stored_are_mended_and_found_again_by_their_page(self):
        conn = db.init_db(db.connect(":memory:"))
        pe_store.ensure_schema(conn)
        conn.execute("INSERT INTO pe_vote_files (url, chamber, uploaded) VALUES ('u','congreso','2020-06-18')")
        for key, date in (("congreso/sicr-2020-06-13-0000-p10", "2020-06-13"),
                          ("congreso/sicr-2020-06-18-0000-p2", "2020-06-18")):
            conn.execute("INSERT INTO pe_divisions (division_key, chamber, date, source_url, counts_match) "
                         "VALUES (?,'congreso',?,'u',1)", (key, date))
        self.assertEqual(tool.mend_dates(conn), 1)
        self.assertEqual(tool.mend_dates(conn), 0)
        self.assertEqual(conn.execute("SELECT DISTINCT date FROM pe_divisions").fetchall()[0][0], "2020-06-18")
        rec = {"date": "2020-06-18", "time": None, "totals": {}}
        self.assertEqual(tool.stored_key(conn, rec, tool.division_key(rec, 10), "u", page=10),
                         "congreso/sicr-2020-06-13-0000-p10")
        self.assertEqual(tool.stored_key(conn, rec, tool.division_key(rec, 11), "u", page=11),
                         "congreso/sicr-2020-06-18-0000-p11")


class RedoTests(unittest.TestCase):
    def test_a_redo_reads_a_file_once_per_reader(self):
        conn = db.init_db(db.connect(":memory:"))
        pe_store.ensure_schema(conn)
        for url, read_at, n in (("old", "2026-12-13", 3), ("new", "2099-01-01T08:00", 3),
                                ("new-none", "2099-01-01T08:00", 0), ("old-none", "2026-12-10", 0),
                                ("old-good", "2026-12-10", 3)):
            conn.execute("INSERT INTO pe_vote_files (url, chamber, divisions, read_at) "
                         "VALUES (?,'congreso',?,?)", (url, n, read_at))
            conn.execute("INSERT INTO pe_divisions (division_key, chamber, source_url, counts_match) "
                         "VALUES (?,'congreso',?,?)", (url, url, int(url == "old-good")))
        self.assertEqual([u for u in ("old", "new", "new-none", "old-none", "old-good", "unseen")
                          if not tool.file_done(conn, u, redo_untrusted=True)], ["old", "old-none", "unseen"])
        self.assertTrue(tool.now() > tool.READER_SINCE)

    def test_the_virtual_sessions_are_read_once_more_whole(self):
        conn = db.init_db(db.connect(":memory:"))
        pe_store.ensure_schema(conn)
        for url, day, read_at in (("v", "2020-12-02", "2026-12-13T09:50"), ("v-again", "2020-12-02", "2099-01-01T08:00"),
                                  ("later", "2021-04-01", "2026-12-13T09:50")):
            conn.execute("INSERT INTO pe_vote_files (url, chamber, uploaded, divisions, read_at) "
                         "VALUES (?,'congreso',?,3,?)", (url, day, read_at))
        self.assertEqual([tool.file_done(conn, u, redo_untrusted=True) for u in ("v", "v-again", "later")],
                         [False, True, True])
        self.assertTrue(tool.file_done(conn, "v"))
        # and those with a vote still untrusted once more, for the May 2020 sheets
        conn.execute("UPDATE pe_vote_files SET read_at='2026-12-13T20:00'")
        conn.execute("INSERT INTO pe_divisions (division_key, chamber, source_url, counts_match) "
                     "VALUES ('v1','congreso','v',0)")
        self.assertEqual([tool.file_done(conn, u, redo_untrusted=True) for u in ("v", "v-again", "later")],
                         [False, True, True])

    def test_a_sheet_with_no_table_found_is_not_passed_over(self):
        from unittest import mock
        with mock.patch.object(tool.ocr, "image_tsv", return_value="x"), \
                mock.patch.object(tool.pe_sicr, "parse_page", return_value=None), \
                mock.patch.object(tool.pe_nominal, "is_nominal", return_value=True), \
                mock.patch.object(tool.pe_nominal, "parse", return_value=None):
            self.assertEqual(tool.read_page(b"x", "p.jpg"), {"kind": "lost"})


class HalvesTests(unittest.TestCase):
    def test_two_pages_become_one_record_and_a_half_alone_is_lost(self):
        from unittest import mock
        half, vote = {"kind": "half"}, {"kind": "vote"}
        with mock.patch.object(tool.pe_nominal, "joined", side_effect=[vote, None]):
            self.assertEqual(tool.join_halves([(1, None), (2, half), (3, half), (4, half), (5, half), (6, vote)]),
                             [(1, None), (2, vote), (3, None), (4, {"kind": "lost"}), (5, {"kind": "lost"}), (6, vote)])


class MarkMisreadTests(unittest.TestCase):
    """10 December 2026: marks misread in the 2021-26 votes that did not add up."""

    def test_misread_marks(self):
        z = pe_sicr.zone_position
        for text, want in (("SIT +++", "SI"), ("SI+2+", "SI"), ("Si HH", "SI"), ("SE ++", "SI"),
                           ("i++", "SI"), ("+44", "SI"), ("Ny-===", "NO"), ("MO. --=", "NO"),
                           ("NI =>", "NO"), ("us", "AUS"), ("AbDSst.", "ABST")):
            self.assertEqual(z(text), want, text)

    def test_still_unread(self):
        z = pe_sicr.zone_position
        for text in ("aer", "Qs", "2.", "SE", "+", "---", "NA"):
            self.assertIsNone(z(text), text)

    def test_lowercase_group_and_rule_ink(self):
        words = [{"text": t, "x": x} for t, x in (("sP", 100), ("AZURIN", 300), ("LOAYZA,", 450),
                                                  ("ALFREDO", 600), ("SI", 1060), ("+++", 1120))]
        cell = pe_sicr.parse_cell(words, width=3400)
        self.assertEqual((cell["bancada"], cell["name_raw"], cell["position"]),
                         ("SP", "AZURIN LOAYZA, ALFREDO", "SI"))



class SidewaysScanTests(unittest.TestCase):
    """10 December 2026: 2022-2023 pages scanned on their side read as noise;
    turned 270 degrees, the 21 December 2022 vote page reads and adds up."""

    def test_the_turned_page_adds_up(self):
        rec = page("vote-2022-12-21-p3")
        self.assertEqual((rec["kind"], len(rec["cells"]), rec["date"]), ("vote", 130, "2022-12-21"))
        self.assertTrue(pe_sicr.adds_up(rec))

    def test_a_page_read_as_nothing_is_turned_and_read_again(self):
        from unittest import mock
        sv = tool
        with open(os.path.join(FIX, "vote-2022-12-21-p3.tsv"), encoding="utf-8") as fh:
            good = fh.read()
        turned = []
        with mock.patch.object(sv.ocr, "page_images", return_value=[(1, [("p.jpg", b"sideways")])]), \
                mock.patch.object(sv.ocr, "rotated", side_effect=lambda d, n, deg: turned.append(deg) or b"T%d" % deg), \
                mock.patch.object(sv.ocr, "image_tsv",
                                  side_effect=lambda d, *a, **k: good if d == b"T270" else "level\tpage\n"):
            got = sv.read_pdf(b"%PDF", workers=1)
        self.assertEqual(turned, [270])
        self.assertEqual(got[0][1]["kind"], "vote")

    def test_redo_reads_a_file_that_gave_no_vote(self):
        conn = db.init_db(db.connect(":memory:"))
        pe_store.ensure_schema(conn)
        conn.execute("INSERT INTO pe_vote_files (url, chamber, divisions, read_at) VALUES "
                     "('u0', 'congreso', 0, '2026-12-09'), ('u5', 'congreso', 5, '2026-12-09')")
        self.assertTrue(tool.file_done(conn, "u0"))
        self.assertFalse(tool.file_done(conn, "u0", redo_untrusted=True))
        self.assertTrue(tool.file_done(conn, "u5", redo_untrusted=True))



class InferOneTests(unittest.TestCase):
    """10 December 2026: one unread cell proven from the printed totals."""

    def vote(self, positions, **totals):
        cells = [{"bancada": "FP", "name_raw": "SOCIO{0}, ANA".format(i), "position": p}
                 for i, p in enumerate(positions)]
        t = {code: 0 for code in pe_sicr.TOTALS}
        t.update(totals)
        return {"kind": "vote", "cells": cells, "totals": t, "unread": sum(1 for p in positions if not p)}

    def test_one_covered_cell_one_short_column(self):
        rec = self.vote(["SI"] * 5 + ["AUS"] * 2 + [None], SI=5, AUS=3)
        self.assertFalse(pe_sicr.adds_up(rec))
        self.assertEqual(pe_sicr.infer_one(rec), (7, "AUS"))

    def test_anything_looser_stays_flagged(self):
        two = self.vote(["SI"] * 5 + ["AUS"] + [None, None], SI=6, AUS=2)
        lost = self.vote(["SI"] * 5 + ["AUS"] * 2 + [None], SI=None, AUS=3)
        two_cols = self.vote(["SI"] * 6 + ["AUS"] + [None], SI=5, NO=1, AUS=2)
        short_cells = self.vote(["SI"] * 5 + ["AUS"] * 2 + [None], SI=5, AUS=4)
        noname = self.vote(["SI"] * 5 + ["AUS"] * 2 + [None], SI=5, AUS=3)
        noname["cells"][7]["name_raw"] = "DE LA REGA"
        for rec in (two, lost, two_cols, short_cells, noname):
            self.assertIsNone(pe_sicr.infer_one(rec))

    def test_stored_trusted_and_flagged(self):
        conn = db.init_db(db.connect(":memory:"))
        pe_store.ensure_schema(conn)
        rec = self.vote(["SI"] * 5 + ["AUS"] * 2 + [None], SI=5, AUS=3)
        rec.update(date="2025-04-16", time="12:01", record="1-2-3", subject="X")
        key, ok = tool.store_vote(conn, rec, 6, "u", 2021, tool.rc.load_taxonomy(),
                                  tool.rc.empty_watchlist(), [], "2026-12-10", {})
        self.assertTrue(ok)
        self.assertEqual(conn.execute("SELECT counts_match FROM pe_divisions").fetchone()[0], 1)
        rows = conn.execute("SELECT name_raw, position, inferred FROM pe_votes WHERE inferred=1").fetchall()
        self.assertEqual([tuple(r) for r in rows], [("SOCIO7, ANA", "AUS", 1)])
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM pe_votes WHERE inferred IS NULL").fetchone()[0], 7)



class UndatedVoteTests(unittest.TestCase):
    """10 December 2026: a vote whose header went unread takes its file's date."""

    def test_backfilled_from_the_file(self):
        conn = db.init_db(db.connect(":memory:"))
        pe_store.ensure_schema(conn)
        conn.execute("INSERT INTO pe_vote_files (url, chamber, uploaded, text_layer, divisions, read_at) "
                     "VALUES ('u', 'congreso', '2024-10-17', 0, 1, '2026-12-09')")
        conn.execute("INSERT INTO pe_divisions (division_key, chamber, date, source_url, counts_match) "
                     "VALUES ('k', 'congreso', NULL, 'u', 1)")
        n = conn.execute(
            "UPDATE pe_divisions SET date = (SELECT f.uploaded FROM pe_vote_files f WHERE f.url = "
            "pe_divisions.source_url) WHERE date IS NULL AND source_url IN (SELECT url FROM pe_vote_files "
            "WHERE uploaded IS NOT NULL)").rowcount
        self.assertEqual(n, 1)
        self.assertEqual(conn.execute("SELECT date FROM pe_divisions").fetchone()[0], "2024-10-17")
        self.assertIn("rec[\"date\"] = f[\"date\"]", open(tool.__file__).read())


class OlderFormTests(unittest.TestCase):
    """10 December 2026: the 2006-2016 form. 'VOTACION Fecha:' with no colon, a
    'Representación (Rep)' row and no personal leave, and totals that leave the
    presiding member out."""

    def test_2010_adds_up_without_the_presiding_member(self):
        r = page("vote-2010-11-29-p4")
        self.assertEqual((r["kind"], r["date"], r["time"]), ("vote", "2010-11-29", "20:35"))
        self.assertEqual((len(r["cells"]), r["unread"], r["totals"]["SI"], r["totals"]["LP"]), (120, 0, 86, 0))
        self.assertEqual(pe_sicr.tally(r)["SR"], 2)     # the presiding member and one other
        self.assertEqual(r["totals"]["SR"], 1)
        self.assertTrue(pe_sicr.adds_up(r))

    def test_the_one_mark_unread_is_the_presiding_member(self):
        r = self.headless()
        self.assertFalse(pe_sicr.adds_up(r))
        at, pos = pe_sicr.infer_one(r)
        self.assertEqual((r["cells"][at]["name_raw"], pos), ("SOLÓRZANO FLORES, ANA MARIA", "PRES"))
        # names that run past their column keep every word, and their mark is read
        cells = {c["name_raw"]: c["position"] for c in r["cells"]}
        self.assertEqual(cells["PÉREZ TELLO DE RODRÍGUEZ, MARÍA SOL"], "SI")
        self.assertEqual(cells["SARMIENTO BETANCOURT, FREDDY FERNAN"], "NO")

    def test_the_header_names_the_one_in_the_chair(self):
        # 13 December 2026: read through the seal, so the vote adds up as read
        r = page("vote-2015-06-18-p8")
        self.assertEqual([c["name_raw"] for c in r["cells"] if c["position"] == "PRES"],
                         ["SOLÓRZANO FLORES, ANA MARIA"])
        self.assertTrue(pe_sicr.adds_up(r))

    def headless(self):
        """The 2015 page with nobody read as presiding."""
        from unittest import mock
        with mock.patch.object(pe_sicr, "_in_the_chair", return_value=None):
            return page("vote-2015-06-18-p8")

    def test_not_inferred_when_another_mark_does_not_add_up(self):
        r = self.headless()
        next(c for c in r["cells"] if c["position"] == "SI")["position"] = "NO"
        self.assertIsNone(pe_sicr.infer_one(r))

    def test_not_inferred_on_the_later_form(self):
        r = self.headless()
        r["apart"] = False
        self.assertIsNone(pe_sicr.infer_one(r))

    def test_representation_is_a_mark(self):
        self.assertEqual(pe_sicr.zone_position("Rep"), "REP")
        # 26 September 2018 prints 'CO' and 'FA' for its 'Com' and 'F' rows.
        self.assertEqual([pe_sicr.zone_position(x) for x in ("CO", "FA", "LO", "CE")], ["COM", "F", "LO", "LE"])


class FormsOf2011To2017Tests(unittest.TestCase):
    """13 December 2026: why 2 votes in 100 of 2016-17, and none of 2011, added up."""

    def rec(self, totals, n=130, **cells):
        got = [p for p, k in cells.items() for _ in range(k)]
        got += [None] * (n - len(got))
        t = {code: 0 for code in pe_sicr.TOTALS}
        t.update(totals)
        return {"kind": "vote", "totals": t, "unread": got.count(None),
                "cells": [{"bancada": "FP", "name_raw": "SOCIO{0}, ANA".format(i), "position": p}
                          for i, p in enumerate(got)]}

    def test_2016_prints_leave_on_representation_as_LR(self):
        r = page("vote-2016-03-10-p4")
        self.assertEqual((r["kind"], r["date"], len(r["cells"]), r["unread"]), ("vote", "2016-03-10", 130, 0))
        self.assertEqual((r["totals"]["REP"], pe_sicr.tally(r)["REP"]), (13, 13))
        self.assertTrue(pe_sicr.adds_up(r))
        cells = {c["name_raw"]: c["position"] for c in r["cells"]}
        self.assertEqual(cells["GALARRETA VELARDE, LUIS"], "REP")

    def test_2012_group_codes_with_a_dash_and_the_first_row(self):
        r = page("vote-2012-03-15-p5")
        self.assertEqual(len(r["cells"]), 130)              # 122 before: 'NGP—' dropped its cell
        cells = {c["name_raw"]: c for c in r["cells"]}
        self.assertEqual((cells["ACHA ROMANÍ, WALTER"]["bancada"], cells["ACHA ROMANÍ, WALTER"]["position"]),
                         ("NGP", "SI"))
        self.assertTrue(pe_sicr.adds_up(r))

    def test_marks(self):
        z = pe_sicr.zone_position
        for text, want in (("LR", "REP"), ("HO-==", "NO"), ("KO===", "NO"), ("WNO-=-", "NO"), ("SIr++", "SI"),
                           ("$I+++", "SI"), ("S51+++", "SI"), ("Sie.»", "SI"), ("SNIReS", "SR"), ("5nRes", "SR"),
                           ("2us", "AUS"), ("Sus", "SUS")):
            self.assertEqual(z(text), want, text)
        for text in ("SOL SI+++", "Eñz", "o)", "REF", "DE LEY", "SOL"):
            self.assertIsNone(z(text), text)

    def test_a_group_not_read_is_not_the_surname(self):
        words = [{"text": t, "x": x} for t, x in (("SALGADO", 2370), ("RUBIANES,", 2500), ("LUZ", 2680),
                                                  ("SI+++", 3080))]
        cell = pe_sicr.parse_cell(words, width=3300, edge=2215)
        self.assertEqual((cell["bancada"], cell["name_raw"], cell["position"]),
                         (None, "SALGADO RUBIANES, LUZ", "SI"))

    def test_blank_and_stray_totals_nobody_is_in(self):
        self.assertTrue(pe_sicr.adds_up(self.rec({"SI": 91, "AUS": 39, "LP": None, "BAN": 2}, SI=91, AUS=39)))
        # one unread cell, every other category agreeing, a blank the rest prove to be 0
        r = self.rec({"SI": 91, "AUS": 39, "LP": None}, SI=90, AUS=39)
        self.assertEqual(pe_sicr.infer_one(r), (129, "SI"))

    def test_what_still_is_not_trusted(self):
        for totals, n, cells in (
                ({"SI": 90, "AUS": 39, "LP": None}, 130, dict(SI=91, AUS=39)),     # the blank may be the 91st
                ({"SI": 90, "AUS": 39, "BAN": 1}, 130, dict(SI=91, AUS=39)),       # two disagree
                ({"SI": None, "AUS": 39}, 110, dict(SI=71, AUS=39)),               # cells lost from a lost total
                ({"SI": 91, "AUS": 39, "LP": None, "BAN": 2}, 130, dict(SI=90, AUS=39))):   # a cell not read
            r = self.rec(totals, n, **cells)
            self.assertFalse(pe_sicr.adds_up(r), totals)
        self.assertIsNone(pe_sicr.infer_one(self.rec({"SI": 90, "AUS": 39, "LP": None}, SI=90, AUS=39)))



class ChairNotCountedTests(unittest.TestCase):
    """2006-2015: the presiding member is in no printed total (15 December 2026)."""

    def test_the_chair_never_stands_in_for_a_misread_member(self):
        # 10 November 2011, 10:44: 76 'SI' and 6 'SinRes' printed; one 'SinRes'
        # read as 'SI' used to pass with the chair as the sixth.
        def rec(si, sr, date):
            marks = ["PRES"] + ["SI"] * si + ["SR"] * sr + ["LO"] * 23 + ["AUS"] * 23 + ["SUS"]
            return {"kind": "vote", "record": None, "date": date, "time": "10:44", "unread": 0,
                    "cells": [{"name_raw": "M{0}, X".format(i), "position": m} for i, m in enumerate(marks)],
                    "totals": dict({k: 0 for k in pe_sicr.TOTALS}, SI=76, SR=6, LO=23, AUS=23, SUS=1)}
        self.assertFalse(pe_sicr.adds_up(rec(77, 5, "2011-11-10")))
        self.assertFalse(pe_sicr.adds_up(dict(rec(77, 5, None), apart=True)))
        self.assertTrue(pe_sicr.adds_up(rec(76, 6, "2011-11-10")))


if __name__ == "__main__":
    unittest.main()
