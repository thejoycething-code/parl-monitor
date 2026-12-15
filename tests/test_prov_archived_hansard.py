"""A province's owed Hansard days re-read from our own archive
(tools/prov_archived_hansard.py)."""

import gzip
import importlib.util
import json
import os
import sys
import tempfile
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db  # noqa: E402
from src.ingest import prov_yt_hansard as yh  # noqa: E402

_spec = importlib.util.spec_from_file_location(
    "prov_archived_hansard", os.path.join(ROOT, "tools", "prov_archived_hansard.py"))
tool = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(tool)

DAY = "Speaker: Order.\n\nHon. Mr. Pasloski: I rise on the budget.\n\nThe House adjourned at 5:30 p.m.\n"


class ArchivedHansard(unittest.TestCase):
    def setUp(self):
        self.conn = db.init_db(db.connect(":memory:"))
        for key, date, status in (("yt-33-1-2011-12-08", "2011-12-08", "unreadable"),
                                  ("yt-33-1-2012-12-13", "2012-12-13", "unreadable"),
                                  ("yt-33-1-2012-12-12", "2012-12-12", "ok")):
            self.conn.execute(
                "INSERT INTO prov_speech_sittings (sitting_key, prov, legislature, session, date, record_url, "
                "status, read_at) VALUES (?, 'yt', 33, 1, ?, ?, ?, '2026-11-15')",
                (key, date, "https://example.test/{0}.pdf".format(date), status))
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        for key in ("yt-33-1-2011-12-08", "yt-33-1-2012-12-12"):
            with gzip.open(os.path.join(self.tmp.name, "prov-yt_hansard-yt-{0}.json.gz".format(key)), "wb") as f:
                f.write(b"%PDF-1.4 " + key.encode())

    def test_only_owed_days_with_a_copy_are_read_and_the_site_is_not_asked(self):
        read = []
        with mock.patch.object(yh, "pdf_text", side_effect=lambda raw: read.append(raw) or DAY):
            stats, _gaps = tool.run(self.conn, "yt", self.tmp.name, log=lambda *_: None)
        self.assertEqual(read, [b"%PDF-1.4 yt-33-1-2011-12-08"])
        self.assertEqual(stats["days_listed"], 1)
        self.assertEqual(self.conn.execute("SELECT status FROM prov_speech_sittings WHERE date='2012-12-13'")
                         .fetchone()[0], "unreadable")

    def test_a_dry_run_stores_nothing(self):
        tool.run(self.conn, "yt", self.tmp.name, dry_run=True, log=lambda *_: None)
        self.assertEqual(self.conn.execute("SELECT status FROM prov_speech_sittings WHERE date='2011-12-08'")
                         .fetchone()[0], "unreadable")

    def test_a_day_the_folder_names_is_read_once_and_keeps_where_it_came_from(self):
        day = {"key": "yt-34-3-2020-03-17", "date": "2020-03-17", "legislature": 34, "session": 3,
               "url": "https://web.archive.org/web/2022id_/https://yukonassembly.ca/3-34-037.pdf", "file": "d.json.gz"}
        with open(os.path.join(self.tmp.name, "days.json"), "w") as f:
            json.dump([day], f)
        with gzip.open(os.path.join(self.tmp.name, "d.json.gz"), "wb") as f:
            f.write(b"%PDF-1.4")
        with mock.patch.object(yh, "pdf_text", return_value=DAY):
            first, _ = tool.run(self.conn, "yt", self.tmp.name, log=lambda *_: None)
            again, _ = tool.run(self.conn, "yt", self.tmp.name, log=lambda *_: None)
        self.assertEqual((first["days_listed"], again["days_listed"]), (2, 0))      # the owed day and the named one
        self.assertEqual(self.conn.execute("SELECT status, record_url FROM prov_speech_sittings WHERE "
                                           "date='2020-03-17'").fetchone()[:], ("ok", day["url"]))


class MisnamedFiles(unittest.TestCase):
    def row(self, date, name):
        return ('<time datetime="%sT12:00:00Z">x</time> </td> <td>Hansard - <a href="/h/hansard/%s.mht">MHT</a> | '
                '<a href="/h/hansard/%s.pdf">PDF</a></td>' % (date, name, name))

    def test_a_name_that_disagrees_with_both_its_neighbours_takes_their_session(self):
        page = "".join(self.row(*r) for r in (
            ("2020-03-18", "34-3-038"), ("2020-03-17", "3-34-037"), ("2020-03-16", "34-3-036"),
            ("2017-04-20", "34-2-001"), ("2017-01-12", "34-1-001"), ("2016-05-31", "33-1-280")))
        self.assertEqual([(d, l, s) for d, _u, l, s in yh.index_rows(page)], [
            ("2016-05-31", 33, 1), ("2017-01-12", 34, 1),       # a session of one sitting keeps its own
            ("2017-04-20", 34, 2), ("2020-03-16", 34, 3), ("2020-03-17", 34, 3), ("2020-03-18", 34, 3)])


if __name__ == "__main__":
    unittest.main()
