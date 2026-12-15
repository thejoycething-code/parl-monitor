"""Peru's typed vote sheets of the virtual sessions (src/pe_nominal.py), the
several readings of a vote page (src/pe_sicr.combine) and the CCITT scans'
TIFF (src/ocr._whole_tiff), 11 December 2026. The sheets here are drawn: no
network, no Tesseract."""
import os
import struct
import sys
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src import ocr, pe_nominal as pn, pe_sicr  # noqa: E402
import pe_congress_roster as roster  # noqa: E402

try:
    import numpy as np
except ImportError:
    np = None

XS = [255, 330, 456, 910, 1020, 1131, 1242, 1316, 1441, 1892, 2003, 2114, 2226]
ROWS, ROW0, HIGH = 65, 520, 36


def sheet(marks):
    """A drawn sheet; marks[(half, row)] is 0, 1, 2 (a tick), 'word' or absent."""
    dark = np.zeros((3507, 2480), bool)
    end = ROW0 + ROWS * HIGH
    dark[330:end + 3, [x + d for x in (XS[0], XS[6], XS[12]) for d in (0, 1, 2)]] = True
    for x in XS:
        dark[420:end + 3, x:x + 3] = True
    for y in [330, 420] + [ROW0 + i * HIGH for i in range(ROWS + 1)]:
        dark[y:y + 3, XS[0]:XS[12] + 3] = True
    for (half, i), m in marks.items():
        y = ROW0 + i * HIGH
        x = XS[3 + 6 * half:7 + 6 * half]
        if m == "word":
            for k in (1, 2):
                dark[y + 3:y + HIGH, x[k]:x[k] + 3] = False
            dark[y + 12:y + 26, x[1] + 40:x[1] + 60] = True
        else:
            dark[y + 14:y + 24, x[m] + 50:x[m] + 56] = True
    return dark


def cell(name, position=None, blank=False, bancada="AP"):
    return {"bancada": bancada, "name_raw": name, "position": position, "blank": blank}


def lines(*texts):
    return [[{"x": i * 50, "y": n * 40, "w": 40, "text": w, "conf": 90.0}
             for i, w in enumerate(t.split())] for n, t in enumerate(texts)]


HEAD = lines("SESIÓN VIRTUAL DEL PLENO DEL CONGRESO DE LA REPÚBLICA", "VOTACIÓN NOMINAL",
             "Presidente: LUIS ALBERTO VALDEZ FARÍAS", "Sesión del viernes 16 de octubre de 2020",
             "ASUNTO: Texto sustitutorio del proyecto de ley 5927, que propone la ley de", "compras estatales.",
             "GRUPO CONGRESISTA SI NO ABST.")
FOOT = lines("RESULTADO DE LA VOTACIÓN", "SI 2", "NO 1", "ABSTENCIONES 1 :", "AUSENTES 1 a", "LICENCIAS 1",
             "16:30 hrs.")


@unittest.skipIf(np is None, "numpy")
class PixelTests(unittest.TestCase):
    def test_the_rules_are_found(self):
        xs, left, right, _ = pn.grid(np, sheet({}))
        self.assertEqual(len(xs), 13)
        self.assertEqual((len(left), len(right)), (ROWS, ROWS))
        self.assertLess(max(abs(a - b) for a, b in zip(xs, XS)), 5)

    def test_a_sheet_of_one_half(self):
        dark = sheet({})
        dark[:, XS[6] + 4:] = False
        xs, left, right, _ = pn.grid(np, dark)
        self.assertEqual((len(xs), len(left), right), (7, ROWS, []))
        dark[1500:1800, 20:24] = True       # a seal's signature in the margin
        self.assertEqual(len(pn.grid(np, dark)[0]), 7)

    def test_a_plain_page_has_no_grid(self):
        self.assertIsNone(pn.grid(np, np.zeros((3507, 2480), bool)))

    def test_a_crooked_scan_is_straightened(self):
        # 2 December 2020: half a degree, 97 of 130 members read, or no table found.
        crooked = pn.straightened(np, sheet({}), 0.0095)
        got = pn.grid(np, crooked)
        self.assertTrue(got is None or (len(got[1]), len(got[2])) != (ROWS, ROWS))
        k = pn.tilt(np, crooked)
        self.assertAlmostEqual(k, -0.0095, delta=0.0006)
        _, left, right, _ = pn.grid(np, pn.straightened(np, crooked, k))
        self.assertEqual((len(left), len(right)), (ROWS, ROWS))
        self.assertLess(abs(pn.tilt(np, sheet({}))), 0.001)      # a straight one is left alone

    def test_ticks_words_and_blanks(self):
        marks = {(0, i): 0 for i in range(ROWS)}
        marks.update({(1, i): 2 for i in range(ROWS)})
        marks.update({(0, 3): "word", (1, 7): 1})
        del marks[(0, 5)]
        dark = sheet(marks)
        columns = []

        def column(_np, _ink, rows, x0, x1):
            columns.append((x0, x1))
            wide = x1 - x0
            return ["AUS" if wide < 350 and wide > 250 else "NOMBRE UNO"] * len(rows)
        kept = []
        with mock.patch.object(pn, "pixels", return_value=np.where(dark, 0, 255)), \
                mock.patch.object(pn, "_column", side_effect=column), \
                mock.patch.object(pn, "_words", return_value=[]), \
                mock.patch.object(pn, "record", side_effect=lambda c, *a: kept.extend(c) or {"unread": 1, "cells": c}):
            pn.parse(b"x")
        got = [c["position"] for c in kept]
        self.assertEqual(got[0], "SI")
        self.assertEqual(got[3], "AUS")
        self.assertIsNone(got[5])
        self.assertTrue(kept[5]["blank"])
        self.assertEqual(got[ROWS + 7], "NO")
        self.assertEqual(got[ROWS], "ABST")
        self.assertEqual(sum(c["blank"] for c in kept), 1)

    def read(self, dark):
        kept = []
        with mock.patch.object(pn, "_column", side_effect=lambda _n, _i, rows, *a: ["NOMBRE UNO"] * len(rows)), \
                mock.patch.object(pn, "_words", return_value=[]), \
                mock.patch.object(pn, "record", side_effect=lambda c, *a: kept.extend(c) or {"unread": 1, "cells": c}):
            pn.read_sheet(np, dark)
        return kept

    @staticmethod
    def stroke(dark, rows, x):
        for n, y in enumerate(range(rows[-6][0], rows[-1][1])):
            dark[y, x + n // 3:x + n // 3 + 7] = True

    def test_a_pens_stroke_is_no_mark(self):
        # 16 May 2020: a signature down the abstentions of rows 60 to 65.
        dark = sheet({(0, i): 1 for i in range(ROWS)})
        _, left, _, _ = pn.grid(np, dark)
        self.stroke(dark, left, XS[5] + 30)
        self.assertEqual([c["position"] for c in self.read(dark)[ROWS - 8:ROWS]], ["NO"] * 8)

    def test_a_stroke_over_the_tick_itself_leaves_it_unread(self):
        dark = sheet({(0, i): 1 for i in range(ROWS)})
        _, left, _, _ = pn.grid(np, dark)
        for k in (4, 5):
            self.stroke(dark, left, XS[k] + 30)
        self.assertIsNone(self.read(dark)[ROWS - 3]["position"])

    def test_the_heads_grey_is_no_row(self):
        # 22 May 2020: the shaded head read as a member above the first.
        dark = sheet({})
        _, left, _, top = pn.grid(np, dark)
        y, h = left[0][0], left[0][1] - left[0][0]
        for k in (0, 6):
            dark[y - h:y, XS[k]:XS[k + 6]][::2, ::2] = True
            dark[y - h - 1:y - h + 2, XS[k]:XS[k + 6]] = True
        _, l2, r2, _ = pn.grid(np, dark)
        self.assertEqual((len(l2), len(r2)), (ROWS, ROWS))


class RecordTests(unittest.TestCase):
    def cells(self, *more):
        return [cell("MERINO DE LAMA", blank=True), cell("ALDEZ FARÍAS", blank=True),
                cell("CABRERA VEGA", "SI"), cell("ACATE CORONEL", "SI"), cell("AYASTA DE DÍAZ", "NO"),
                cell("COSTA SANTOLALLA", "ABST"), cell("URRESTI ELERA", "AUS"),
                cell("HUAMANI MACHACA", "LO")] + list(more)

    def test_a_sheet_that_adds_up(self):
        rec = pn.record(self.cells(), HEAD, FOOT)
        self.assertEqual((rec["date"], rec["time"]), ("2020-10-16", "16:30"))
        self.assertEqual(rec["subject"], "Texto sustitutorio del proyecto de ley 5927, que propone la "
                                         "ley de compras estatales.")
        self.assertTrue(pe_sicr.adds_up(rec))
        # the chair is named by the header; the President, who has no mark either, is left out
        self.assertEqual([c["name_raw"] for c in rec["cells"] if c["position"] == "PRES"], ["ALDEZ FARÍAS"])
        self.assertNotIn("MERINO DE LAMA", [c["name_raw"] for c in rec["cells"]])

    def test_members_with_no_mark_are_left_out_when_every_number_agrees(self):
        # 8 October 2020: 'Presidente: VALDEZ FARÍAS, LUIS' with a tick of his
        # own, and the President of the Congress with none.
        def sheet_of(*more):
            return [cell("MERINO DE LAMA", blank=True), cell("VALDEZ FARÍAS", "SI"), cell("CABRERA VEGA", "SI"),
                    cell("AYASTA DE DÍAZ", "NO"), cell("COSTA SANTOLALLA", "ABST"), cell("URRESTI ELERA", "AUS"),
                    cell("HUAMANI MACHACA", "LO")] + list(more)
        rec = pn.record(sheet_of(), HEAD, FOOT)
        self.assertTrue(pe_sicr.adds_up(rec))
        self.assertNotIn("MERINO DE LAMA", [c["name_raw"] for c in rec["cells"]])
        # a tick missed leaves a number one short, and nothing is left out
        short = sheet_of()
        short[2] = cell("CABRERA VEGA", blank=True)
        self.assertFalse(pe_sicr.adds_up(pn.record(short, HEAD, FOOT)))
        self.assertEqual(len(pn.record(short, HEAD, FOOT)["cells"]), 7)

    def test_the_subjects_line_above_its_label_is_kept(self):
        head = lines("Sesión del Pleno del Congreso de la República 1", "VOTACIÓN NOMINAL",
                     "Periodo de sesiones 2020-2021 Sesión del jueves 7 de mayo de 2020",
                     "PROYECTO DE RESOLUCIÓN LEGISLATIVA 4523; QUE APRUEBA EL ACUERDO", "ASUNTO: DE SEDE ENTRE LA REPÚBLICA",
                     "Y LA OFICINA", "GRUPO CONGRESISTA SI NO ABST.")
        self.assertEqual(pn.record(self.cells(), head, FOOT)["subject"],
                         "PROYECTO DE RESOLUCIÓN LEGISLATIVA 4523; QUE APRUEBA EL ACUERDO DE SEDE ENTRE LA REPÚBLICA "
                         "Y LA OFICINA")

    def test_a_vote_over_two_pages_is_one(self):
        # 7 May 2020: members 1 to 70, then 71 to 130 over the three votes' results.
        def half(cells, foot):
            return {"kind": "half", "cells": cells, "head": HEAD[:2] + HEAD[3:], "foot": foot, "heads": ["126 2 1"]}
        first = half([cell("MERINO DE LAMA", blank=True)] + [cell("UNO A{0}".format(i), "SI") for i in range(69)],
                     lines("Congreso de la República"))
        second = half([cell("DOS B{0}".format(i), "SI") for i in range(57)] + [cell("X Y", "NO"), cell("X Z", "NO"),
                                                                               cell("W Z", "ABST")],
                      lines("RESULTADO DE LA VOTACIÓN", "A FAVOR 126", "EN CONTRA 2", "ABSTENCIONES 1"))
        rec = pn.joined(first, second)
        self.assertTrue(rec["three"] and pe_sicr.adds_up(rec))
        self.assertEqual((rec["date"], len(rec["cells"]), rec["totals"]["SI"]), ("2020-10-16", 130, 126))
        self.assertIsNone(pn.joined(second, first))
        self.assertIsNone(pn.joined(dict(first, cells=first["cells"][:50]), second))
        absent = dict(second, cells=second["cells"][:-1] + [cell("W Z", "AUS")])
        self.assertFalse(pe_sicr.adds_up(pn.joined(first, absent)))

    def test_the_chair_is_known_with_a_comma_after_the_surnames(self):
        head = [[dict(w, text=w["text"].replace("FARÍAS", "FARÍAS,")) for w in ws] for ws in HEAD]
        rec = pn.record(self.cells(), head, FOOT)
        self.assertEqual([c["name_raw"] for c in rec["cells"] if c["position"] == "PRES"], ["ALDEZ FARÍAS"])

    def test_one_mark_too_many_does_not(self):
        self.assertFalse(pe_sicr.adds_up(pn.record(self.cells(cell("TITO ORTEGA", "SI"), cell("X Y", "NO")),
                                                   HEAD, FOOT)))

    def test_an_unread_mark_does_not(self):
        self.assertFalse(pe_sicr.adds_up(pn.record(self.cells(cell("TITO ORTEGA")), HEAD, FOOT)))

    def test_leave_is_one_total(self):
        more = self.cells()
        more[-1]["position"] = "LE"
        rec = pn.record(more, HEAD, FOOT)
        self.assertEqual((rec["totals"]["LE"], rec["totals"]["LO"]), (1, 0))
        self.assertTrue(pe_sicr.adds_up(rec))
        more = self.cells(cell("TITO ORTEGA", "LP"))
        self.assertFalse(pe_sicr.adds_up(pn.record(more, HEAD, FOOT)))

    def test_the_heads_settle_a_misread_total(self):
        rec = pn.record(self.cells(), HEAD, lines("SI 2", "NO 7", "AUSENTES 1", "LICENCIAS 1"),
                        ["2 1 1", "2 1 1"])
        self.assertEqual((rec["totals"]["NO"], rec["totals"]["ABST"]), (1, 1))

    def test_the_box_of_february_2026(self):
        # No LICENCIAS row; 'SI' alone in its cell reads as anything, 'NO' as 'HO'.
        cells = [cell("ROSPIGLIOS CAPURRO", blank=True)] + [cell("M {0}".format(i), "SI") for i in range(76)] + \
            [cell("N {0}".format(i), "NO") for i in range(24)] + [cell("B {0}".format(i), "ABST") for i in range(3)] + \
            [cell("A {0}".format(i), "AUS") for i in range(12)] + [cell("L {0}".format(i), "L25A") for i in range(14)]
        head = lines("Presidencia: Fernando Miguel Rospigliosi Capurro", "Sesión extraordinaria del 17 de febrero de 2026")
        foot = lines("RESULTADO DE LA VOTACIÓN", "E] 76", "No 24", "ABSTENCIONES 3", "AUSENTES 12", "1425 h",
                     "RESL T4D0", "5l 76", "HO 24", "ABSTENCIONES 3", "AUSENTES 12")
        rec = pn.record([dict(c) for c in cells], head, foot, ["+6 24 3", "FO 24 3"])
        self.assertEqual((rec["totals"]["SI"], rec["totals"]["NO"], rec["time"]), (76, 24, "14:25"))
        self.assertEqual(rec["cells"][0]["position"], "PRES")
        self.assertTrue(pe_sicr.adds_up(rec))
        cells[5]["position"] = "L25A"           # a vote taken for leave is one short
        self.assertFalse(pe_sicr.adds_up(pn.record(cells, head, foot, [])))

    def test_words_of_leave(self):
        for text, code in (("Aus", "AUS"), ("ALS", "AUS"), ("As", "AUS"), ("ALIS", "AUS"), ("LO", "LO"), ("10", "LO"),
                           ("LE", "LE"), ("LP", "LP"), ("L", None), ("E", None), ("", None), ("RATE", None)):
            self.assertEqual(pn.leave_of(text), code, text)

    @unittest.skipIf(np is None, "numpy not installed")
    def test_a_lone_l(self):
        ink = np.zeros((30, 320), bool)
        ink[6:24, 150:153] = ink[21:24, 150:161] = True
        self.assertTrue(pn.lone_l(np, ink, 1.0))
        for more in ((slice(6, 9), slice(150, 161)), (slice(6, 24), slice(166, 169))):     # an 'E', an 'LI'
            other = ink.copy()
            other[more] = True
            self.assertFalse(pn.lone_l(np, other, 1.0))
        self.assertFalse(pn.lone_l(np, np.zeros((30, 320), bool), 1.0))

    def test_the_form_is_known_by_its_head(self):
        head = "level\tpage_num\tblock_num\tpar_num\tline_num\tword_num\tleft\ttop\twidth\theight\tconf\ttext\n" \
               "1\t1\t0\t0\t0\t0\t0\t0\t2480\t3507\t-1\t\n"
        row = "5\t1\t1\t1\t1\t{0}\t{1}\t100\t90\t30\t90\t{2}\n"
        self.assertTrue(pn.is_nominal(head + row.format(1, 100, "VOTACIÓN") + row.format(2, 300, "NOMINAL")))
        self.assertFalse(pn.is_nominal(head + row.format(1, 100, "ASISTENCIA")))


class ReadingsTests(unittest.TestCase):
    def rec(self, second, si, unread=0):
        return {"kind": "vote", "date": "2021-04-23", "time": "10:38", "record": None, "unread": unread,
                "cells": [{"bancada": "AP", "name_raw": "A, B", "position": "SI"},
                          {"bancada": "AP", "name_raw": "C, D", "position": second}],
                "totals": dict({c: 0 for c in pe_sicr.TOTALS}, SI=si, NO=1)}

    def test_two_readings_mend_each_other(self):
        got = pe_sicr.combine([self.rec(None, 1, 1), self.rec("NO", None)])
        self.assertEqual(got["unread"], 0)
        self.assertTrue(pe_sicr.adds_up(got))

    def test_they_never_outvote_the_totals(self):
        got = pe_sicr.combine([self.rec("SI", 1), self.rec("SI", 1), self.rec("NO", 1)])
        self.assertFalse(pe_sicr.adds_up(got))

    def test_surnames_alone_link_one_member_only(self):
        members = [("k1", "MERINO DE LAMA", "MANUEL", None), ("k2", "ACUÑA PERALTA", "HUMBERTO", None),
                   ("k3", "ACUÑA PERALTA", "SEGUNDO", None)]
        self.assertEqual(roster.resolve(members, "MERINO DE LAMA"), "k1")
        self.assertIsNone(roster.resolve(members, "ACUÑA PERALTA"))


class TiffTests(unittest.TestCase):
    def test_the_missing_tags_are_added(self):
        strip = b"\x01\x02\x03\x04"
        tags = [(256, 4, 1656), (257, 4, 2339), (258, 3, 1), (259, 3, 4), (262, 3, 0), (273, 4, 108),
                (278, 4, 2339), (279, 4, 4)]
        raw = b"II*\x00" + struct.pack("<IH", 8, 8)
        for tag, typ, v in tags:
            raw += struct.pack("<HHI", tag, typ, 1) + (struct.pack("<H2x", v) if typ == 3 else struct.pack("<I", v))
        raw = raw.ljust(108, b"\0") + strip
        out = ocr._whole_tiff(raw)
        self.assertNotEqual(out, raw)
        self.assertTrue(out.endswith(strip))
        self.assertEqual(ocr._whole_tiff(out), out)
        self.assertEqual(ocr._whole_tiff(b"\xff\xd8jpeg"), b"\xff\xd8jpeg")


if __name__ == "__main__":
    unittest.main()
