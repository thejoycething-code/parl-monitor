"""The Dominican Senate vote-sheet watch (27 November 2026; Chris: "create a
job that will automatically look for those sheets and do the desired work
when it first comes up"). src/do_senate_actas.read_sheets and friends,
tools/do_senate_actas.py's store, alert and change check.

No published acta carries a sheet yet, so the sheets here are synthetic:
acta 0127 of 22 July 2026 (tests/fixtures/do/senate/) with a sheet added
after its signatures, in the plain 'name ... vote' layout the reader
accepts. No network, no poppler."""
import glob
import json
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db, do_store  # noqa: E402
from src import do_senate_actas as sa  # noqa: E402
from tools import do_senate_actas as tool  # noqa: E402

FIX = os.path.join(ROOT, "tests", "fixtures", "do", "senate")
ACTA_0127 = os.path.join(FIX, "2026-07-22-0127.txt")
AGAINST = {"Omar Leonel Fernández Domínguez", "Félix Ramón Bautista Rosario", "Eduard Alexis Espiritusanto Castillo"}


def text_0127():
    with open(ACTA_0127, encoding="utf-8") as fh:
        return fh.read()


def sheet(number=None, against=AGAINST, word_yes="Sí", word_no="No", absent=()):
    """A sheet for acta 0127's vote boxes (25 in favour, 28 present): its
    final roll, the three Fuerza del Pueblo senators against."""
    names = sa.parse(text_0127())["final"]
    lines = ["\f                                   SENADO",
             "                          REPÚBLICA DOMINICANA"]
    if number:
        lines.append("            Votación electrónica núm. {0}".format(number))
    lines.append("   Senador                                   Provincia           Voto")
    for i, n in enumerate(names, 1):
        lines.append("   {0:<2} {1:<48} Santo Domingo       {2}".format(
            i, n, word_no if n in against else word_yes))
    for n in absent:
        lines.append("   {0:<51} Santo Domingo       Ausente".format(n))
    return "\n".join(lines) + "\n"


class ReaderTest(unittest.TestCase):
    def test_no_published_acta_raises_the_alarm(self):
        """Every acta fixture (2022 to 2026, 17 of them) ends on its
        signatures, an empty annex box or the certification: no alarm."""
        files = glob.glob(os.path.join(FIX, "*.txt")) + glob.glob(os.path.join(FIX, "incomplete", "*.txt"))
        self.assertGreaterEqual(len(files), 17)
        for f in files:
            with open(f, encoding="utf-8") as fh:
                t = fh.read()
            got = sa.read_sheets(t, votes=sa.parse(t)["votes"])
            self.assertFalse(got["found"], os.path.basename(f))
            self.assertEqual(got["sheets"], {})

    def test_a_numbered_sheet_names_its_vote(self):
        t = text_0127() + sheet("002")
        got = sa.read_sheets(t, votes=sa.parse(t)["votes"])
        self.assertTrue(got["found"])
        self.assertEqual(list(got["sheets"]), ["002"])
        rows = dict(got["sheets"]["002"])
        self.assertEqual(sum(p == "SI" for p in rows.values()), 25)
        self.assertEqual({n for n, p in rows.items() if p == "NO"}, AGAINST)

    def test_an_unnumbered_sheet_that_fits_two_boxes_is_not_guessed(self):
        # votes 001 and 002 are both 25 of 28: the tallies cannot choose
        t = text_0127() + sheet()
        got = sa.read_sheets(t, votes=sa.parse(t)["votes"])
        self.assertTrue(got["found"])
        self.assertEqual(got["sheets"], {})
        self.assertEqual(got["unmatched"], 1)

    def test_an_unnumbered_sheet_that_fits_one_box_is_used(self):
        # 24 of 28 fits votes 003 and 004; drop 004 and only 003 is left
        t = text_0127() + sheet(against=AGAINST | {"Alexis Victoria Yeb"})
        votes = [v for v in sa.parse(t)["votes"] if v["n"] != "004"]
        self.assertEqual(list(sa.read_sheets(t, votes=votes)["sheets"]), ["003"])

    def test_numbers_that_do_not_add_up_are_refused(self):
        # a sheet numbered 002 with four against cannot be the 25-of-28 box
        t = text_0127() + sheet("002", against=AGAINST | {"Alexis Victoria Yeb"})
        got = sa.read_sheets(t, votes=sa.parse(t)["votes"])
        self.assertEqual(got["sheets"], {})
        self.assertEqual(got["unmatched"], 1)

    def test_vote_words_and_absent_senators(self):
        self.assertEqual([sa.position_of(w) for w in ("SÍ", "A favor", "EN CONTRA", "Abst.", "Se abstuvo",
                                                      "No votó", "AUSENTE")],
                         ["SI", "SI", "NO", "ABST", "ABST", "NO_VOTO", "AUSENTE"])
        # an absent senator on the sheet is not a voter: 28 voters still
        t = text_0127() + sheet("001", word_yes="A favor", word_no="En contra", absent=["Nadie Ausente Ejemplo"])
        got = sa.read_sheets(t, votes=sa.parse(t)["votes"])
        self.assertEqual(list(got["sheets"]), ["001"])

    def test_text_after_the_signatures_raises_the_alarm_unread(self):
        prose = "\f" + ("Resultado de la votación nominal de la iniciativa, con el detalle de cada senador. " * 8)
        t = text_0127() + prose
        got = sa.read_sheets(t, votes=sa.parse(t)["votes"])
        self.assertTrue(got["found"])
        self.assertEqual(got["sheets"], {})

    def test_a_sheet_uploaded_on_its_own_is_read_whole(self):
        alone = sheet("002").lstrip("\f")
        self.assertEqual(sa.sheet_region(alone)[0], 0)
        self.assertTrue(sa.read_sheets(alone, votes=[])["found"])

    def test_a_document_we_cannot_place_is_not_an_alarm(self):
        """The archive item named acta 0096 of 18 December 2025 holds acta 026
        of 7 January 2021, set in the older form: 25 KB of prose with no
        signature heading. It raised a false alarm on the 29 November
        weekly; only a real sheet table may do that."""
        with open(os.path.join(FIX, "sheets", "misfiled-0096-holds-2021-acta-026.txt"), encoding="utf-8") as f:
            t = f.read()
        self.assertEqual(sa.parse(t).get("acta"), "26")          # the older form, read since 13 December 2026
        got = sa.read_sheets(t, votes=[])
        self.assertFalse(got["found"])
        self.assertTrue(sa.read_sheets(t + sheet("002"), votes=[])["found"])


class OcrTest(unittest.TestCase):
    def test_a_sheet_read_by_tesseract(self):
        """The synthetic 0127 sheet for vote 002, drawn as a picture and read on
        the Mini by tesseract (--psm 6, preserve_interword_spaces, spa): it
        lower-cases 'sí' and runs a long name into the next column."""
        with open(os.path.join(FIX, "sheets", "synthetic-0127-vote-002-tesseract.txt"), encoding="utf-8") as fh:
            ocr = fh.read()
        a = sa.parse(text_0127())
        got = sa.read_sheets(text_0127(), ocr, a["votes"])
        self.assertEqual(list(got["sheets"]), ["002"])
        conn = db.init_db(db.connect(":memory:"))
        do_store.ensure_schema(conn)
        a["sheets"] = got["sheets"]
        tool.store_acta(conn, a, {"uuid": "u", "name": "n", "date": "2026-07-22"}, "2026-11-27", {})
        keys = {r[0] for r in conn.execute("SELECT member_key FROM do_votes WHERE label LIKE '%hoja%'")}
        rolled = {tool.senator_key(n) for n in a["final"]}
        self.assertEqual(keys, rolled)          # every name back to its roll-call spelling


class StoreTest(unittest.TestCase):
    def setUp(self):
        self.conn = db.init_db(db.connect(":memory:"))
        do_store.ensure_schema(self.conn)
        self.today = "2026-11-27"
        self.sent = []

    def read(self, text, uuid="u-0127", lm="2026-11-17T15:56:46Z"):
        a = sa.parse(text)
        tool.watch_sheets(a, text, b"")
        it = {"uuid": uuid, "name": "Acta núm. 0127", "date": "2026-07-22", "last_modified": lm}
        tool.store_acta(self.conn, a, it, self.today, {})
        tool.report_sheets(self.conn, it, a, self.today, self.sent.append, log=lambda *_: None)
        return a

    def test_schema_gains_the_watch_columns_once(self):
        do_store.ensure_schema(self.conn)       # a second call must not fail
        cols = {r[1] for r in self.conn.execute("PRAGMA table_info(do_senate_actas)")}
        self.assertTrue({"last_modified", "pdf_checksum", "sheet_found", "sheet_votes"} <= cols)

    def test_sheet_rows_are_stored_and_flagged(self):
        self.read(text_0127() + sheet("002"))
        rows = self.conn.execute("SELECT position, label, COUNT(*) FROM do_votes WHERE "
                                 "division_key='sen/2026-07-22/127/002' GROUP BY 1, 2 ORDER BY 1").fetchall()
        self.assertEqual([tuple(r) for r in rows], [("NO", "No (hoja de votación)", 3),
                                                    ("SI", "Sí (hoja de votación)", 25)])
        read, n = self.conn.execute("SELECT positions_read, positions FROM do_divisions "
                                    "WHERE division_key='sen/2026-07-22/127/002'").fetchone()
        self.assertEqual((read, n), (1, 28))
        found, votes = self.conn.execute("SELECT sheet_found, sheet_votes FROM do_senate_actas").fetchone()
        self.assertEqual((found, votes), (self.today, 1))

    def test_the_sheet_outranks_a_press_row(self):
        a = sa.parse(text_0127() + sheet("002"))
        tool.watch_sheets(a, text_0127() + sheet("002"), b"")
        press = {("127", "002"): {"names": sorted(AGAINST), "position": "NO", "date": "2026-07-22"}}
        tool.store_acta(self.conn, a, {"uuid": "x", "name": "x", "date": "2026-07-22"}, self.today, press)
        labels = {r[0] for r in self.conn.execute(
            "SELECT DISTINCT label FROM do_votes WHERE division_key='sen/2026-07-22/127/002'")}
        self.assertEqual(labels, {"No (hoja de votación)", "Sí (hoja de votación)"})

    def test_reresolve_keeps_the_sheet(self):
        self.read(text_0127() + sheet("002"))
        tool.reresolve(self.conn, self.today, log=lambda *_: None)
        n = self.conn.execute("SELECT COUNT(*) FROM do_votes WHERE label LIKE '%hoja%'").fetchone()[0]
        self.assertEqual(n, 28)
        # and the watch's columns survive the re-store
        self.assertIsNotNone(self.conn.execute("SELECT sheet_found FROM do_senate_actas").fetchone()[0])

    def test_the_first_sheet_ever_is_a_dm_and_a_clean_second_is_not(self):
        self.read(text_0127() + sheet("002"))
        self.assertEqual(len(self.sent), 1)
        self.assertIn("First Dominican Senate vote sheet found", self.sent[0])
        self.assertIn("1 of 4 votes", self.sent[0])
        self.read(text_0127() + sheet("001"), uuid="other")
        self.assertEqual(len(self.sent), 1)

    def test_a_sheet_that_cannot_be_read_is_a_dm_and_a_gap(self):
        self.read(text_0127() + sheet("002"))           # the first, read cleanly
        self.read(text_0127() + sheet(), uuid="other")  # fits two boxes
        self.assertEqual(len(self.sent), 2)
        self.assertIn("needs a look", self.sent[1])
        gaps = [r[0] for r in self.conn.execute("SELECT detail FROM gaps WHERE feed='do-senate-actas'")]
        self.assertTrue(any("not fully read" in g for g in gaps))

    def test_nothing_found_is_silent(self):
        self.read(text_0127())
        self.assertEqual(self.sent, [])
        self.assertIsNone(self.conn.execute("SELECT sheet_found FROM do_senate_actas").fetchone()[0])

    def test_a_picture_without_ocr_is_reported(self):
        a = sa.parse(text_0127())
        a["sheets"] = {}
        a["sheet_watch"] = {"found": False, "image_unread": True, "lines": 0, "residual": 0, "unmatched": 0}
        it = {"uuid": "u", "name": "n", "date": "2026-07-22"}
        tool.store_acta(self.conn, a, it, self.today, {})
        tool.report_sheets(self.conn, it, a, self.today, self.sent.append, log=lambda *_: None)
        self.assertEqual(len(self.sent), 1)
        self.assertIn("no OCR", self.sent[0])


class FakeClient:
    """The DSpace answers run() asks for: one collection, the items given,
    and each item's ORIGINAL bundle with the checksum given."""

    def __init__(self, items, checksums):
        self.items, self.checksums, self.downloads = items, checksums, []

    def get_json(self, url, feed, tag):
        if "/collections" in url:
            return {"_embedded": {"collections": [{"uuid": "c", "name": "2026 Primera Legislatura"}]}}
        if "discover/search" in url:
            objs = [{"_embedded": {"indexableObject": {
                "uuid": i["uuid"], "name": i["name"], "lastModified": i["lm"],
                "metadata": {"dc.date": [{"value": "2026-07-22"}]}}}} for i in self.items]
            return {"_embedded": {"searchResult": {"_embedded": {"objects": objs}, "page": {"totalPages": 1}}}}
        uuid = url.split("/items/")[1].split("/")[0] if "/items/" in url else url.rsplit("/", 1)[-1]
        if url.endswith("/bundles"):
            return {"_embedded": {"bundles": [{"name": "ORIGINAL", "_links": {"bitstreams": {
                "href": "https://x/bitstreams/" + uuid}}}]}}
        return {"_embedded": {"bitstreams": [{"name": "acta.pdf", "sizeBytes": 1, "checkSum": {
            "value": self.checksums[uuid]}, "_links": {"content": {"href": "https://x/content/" + uuid}}}]}}

    def get_bytes(self, url, feed, tag, archive=False):
        self.downloads.append(url.rsplit("/", 1)[-1])
        return b""


class ChangeCheckTest(unittest.TestCase):
    def setUp(self):
        self.conn = db.init_db(db.connect(":memory:"))
        do_store.ensure_schema(self.conn)
        self.texts = {"a": text_0127(), "b": text_0127()}
        self._pdftotext = tool.pdftotext
        self._dissent = tool.load_dissent
        tool.pdftotext = lambda raw: self.current
        tool.load_dissent = lambda: {}
        self.sent = []

    def tearDown(self):
        tool.pdftotext = self._pdftotext
        tool.load_dissent = self._dissent

    def run_once(self, items, checksums, text):
        self.current = text
        client = FakeClient(items, checksums)
        tool.run(self.conn, client, "2026-11-27", 600, log=lambda *_: None, notify=self.sent.append)
        return client.downloads

    def test_a_re_uploaded_acta_is_read_again_and_its_sheet_found(self):
        items = [{"uuid": "a", "name": "Acta 0127", "lm": "t1"}]
        self.assertEqual(self.run_once(items, {"a": "md5-1"}, text_0127()), ["a"])     # first read
        self.assertEqual(self.run_once(items, {"a": "md5-1"}, text_0127()), [])        # nothing changed
        items[0]["lm"] = "t2"                                                          # metadata edit only
        self.assertEqual(self.run_once(items, {"a": "md5-1"}, text_0127()), [])
        self.assertEqual(self.conn.execute("SELECT last_modified FROM do_senate_actas").fetchone()[0], "t2")
        items[0]["lm"] = "t3"                                                          # a new PDF, with its sheet
        self.assertEqual(self.run_once(items, {"a": "md5-2"}, text_0127() + sheet("002")), ["a"])
        self.assertEqual(len(self.sent), 1)
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM do_votes WHERE label LIKE '%hoja%'").fetchone()[0], 28)

    def test_actas_read_before_the_watch_are_dated_not_fetched(self):
        a = sa.parse(text_0127())
        tool.store_acta(self.conn, a, {"uuid": "a", "name": "x", "date": "2026-07-22"}, "2026-11-20", {})
        self.conn.commit()
        items = [{"uuid": "a", "name": "Acta 0127", "lm": "t1"}]
        self.assertEqual(self.run_once(items, {"a": "md5-1"}, text_0127()), [])
        self.assertEqual(self.conn.execute("SELECT last_modified FROM do_senate_actas").fetchone()[0], "t1")


if __name__ == "__main__":
    unittest.main()
