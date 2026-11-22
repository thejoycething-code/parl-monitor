"""Northern Ireland plenary speeches (23 October 2026: Chris, "backfill
everyone back to 2010"). No network."""

import os
import sqlite3
import sys
import tempfile
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import ni_speeches as ns  # noqa: E402
from src import db  # noqa: E402


def comp(cid, kind, type_id, text, parent="", related=""):
    return {"ComponentId": cid, "ParentComponentId": parent, "ComponentType": kind,
            "ComponentTypeId": type_id, "ComponentText": text, "RelatedItemId": related}


SITTING = {"AllHansardComponentsList": {"HansardComponent": [
    comp("1", "Header", "0", "Abortion Services"),
    comp("2", "Speaker (Speaker)", "2", "Mr Speaker:", "", "90"),
    comp("3", "Spoken Text", "-1", "I call Ms Bloggs.", "2"),
    comp("4", "Speaker (MlaName)", "2", "Ms Bloggs:", "", "5001"),
    comp("5", "Spoken Text", "-1", "Abortion services must be commissioned by the Department.", "4"),
    comp("6", "Header", "0", "Roads"),
    comp("7", "Speaker (MlaName)", "2", "Mr Smith:", "", "5002"),
    comp("8", "Spoken Text", "-1", "The A5 needs resurfacing.", "7"),
]}}


class Client:
    def __init__(self):
        self.urls = []

    def get_json(self, url, feed, slug, timeout=None):
        self.urls.append(url)
        if "GetAllHansardReports" in url:
            return {"AllHansardReportsList": {"HansardReport": [
                {"PlenaryDate": "2013-01-14T00:00:00"}, {"PlenaryDate": "2009-01-01T00:00:00"}]}}
        return SITTING


class NiSpeechesTests(unittest.TestCase):
    def test_members_speeches_on_our_ground_only_and_resume(self):
        from src.ingest import ni_hansard
        sitting = ni_hansard.parse_sitting(SITTING, None)
        got = ns.speeches_of(sitting)
        self.assertEqual([(k, p, s, h) for k, p, s, h, _ in got],
                         [("nis4", "5001", "Ms Bloggs", "Abortion Services"),
                          ("nis7", "5002", "Mr Smith", "Roads")])
        self.assertEqual(ns.report_dates(Client().get_json(ns.REPORTS, "", "")),
                         ["2013-01-14", "2009-01-01"])
        tmp = tempfile.mkdtemp()
        dbp = os.path.join(tmp, "s.db")
        client = Client()
        patch = mock.patch.object(ns, "HttpClient", lambda raw_dir: client)
        patch.start()
        self.addCleanup(patch.stop)
        self.assertEqual(ns.main(["--since", "2012-09-01", "--db", dbp, "--raw-dir", tmp]), 0)
        conn = sqlite3.connect(dbp)
        rows = conn.execute("SELECT speech_key, person_id, dated FROM ni_speeches").fetchall()
        self.assertEqual(rows, [("nis4", "5001", "2013-01-14")])
        self.assertEqual(conn.execute("SELECT dated FROM ni_speech_reads").fetchall(),
                         [("2013-01-14",)])
        n = len(client.urls)
        ns.main(["--since", "2012-09-01", "--db", dbp, "--raw-dir", tmp])
        self.assertEqual(len(client.urls), n + 1)        # the list only: the day is read


if __name__ == "__main__":
    unittest.main()
