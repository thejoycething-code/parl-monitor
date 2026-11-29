"""Chile attendance: the committee half failing keeps the plenary half (29 November 2026)."""
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from src import attendance as att  # noqa: E402
from src.http import FetchError  # noqa: E402


class Client:
    def __init__(self, fail_list=False, fail_committees=False):
        self.fail_list, self.fail_committees = fail_list, fail_committees

    def get_text(self, url, feed, slug, **kw):
        if "retornarSesionesXAnno" in url:
            return "<x/>"
        if "retornarComisionesVigentes" in url:
            if self.fail_list:
                raise FetchError(url, feed, slug, 2, "HTTP Error 500")
            return "<x/>"
        if "retornarSesionesXComisionYAnno" in url and self.fail_committees:
            raise FetchError(url, feed, slug, 2, "HTTP Error 500")
        return "<x/>"


class TestChileAttendancePartial(unittest.TestCase):
    def setUp(self):
        self.parse = (att.parse_cl_sessions, att.parse_cl_committees)
        att.parse_cl_sessions = lambda raw: []
        att.parse_cl_committees = lambda raw: [("1", "a"), ("2", "b"), ("3", "c"), ("4", "d")]
        self.have = att.stored_keys
        att.stored_keys = lambda *a, **k: set()

    def tearDown(self):
        att.parse_cl_sessions, att.parse_cl_committees = self.parse
        att.stored_keys = self.have

    def test_committee_list_failure_keeps_plenary_and_leaves_committees_alone(self):
        lines = []
        att.parse_cl_committees = self.parse[1]
        got = att.fetch_cl(None, Client(fail_list=True), "2026-11-26", log=lines.append)
        self.assertIn("cl-sala", got)
        self.assertNotIn("cl-comisiones", got)
        self.assertTrue(any("[gap]" in l for l in lines))

    def test_three_failures_in_a_row_stop_the_walk(self):
        lines = []
        got = att.fetch_cl(None, Client(fail_committees=True), "2026-11-26", log=lines.append)
        self.assertNotIn("cl-comisiones", got)
        self.assertEqual(sum("failed (" in l for l in lines), 3)
        self.assertTrue(any("three times running" in l for l in lines))


if __name__ == "__main__":
    unittest.main()
