"""Sitting days the legislatures list in a way our readers missed, and the
Yukon's 31st Legislature (16 December 2026)."""

import os
import sqlite3
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from src import prov_names as pn, prov_store as ps  # noqa: E402
from src.ingest import prov_ab as ab, prov_bc as bc, prov_mb as mb, prov_ns as ns, prov_yt as yt  # noqa: E402


class ListingTests(unittest.TestCase):
    def test_alberta_day_with_a_note_under_its_date(self):
        item = ('<div class="item">\n<div class="div1"><span class="rwd-show">{0}</span><span class="rwd-hide">{1}'
                '</span>{2}</div>\n<div class="div2"><a target="_blank" href="https://docs.assembly.ab.ca/LADDAR_files'
                '\\docs\\houserecords\\vp\\legislature_30\\session_1\\{3}_1200_01_vp.pdf"><i></i></a></div>\n</div>\n')
        html = (item.format("Jun 13, 2019", "Thursday, June 13, 2019", "", "20190613")
                + item.format("Jun 12, 2019", "Wednesday, June 12, 2019", "<br />Supplementary Supply Estimates", "20190612")
                + item.format("Jun 11, 2019", "Tuesday, June 11, 2019", "", "20190611"))
        got = ab.list_records(html)
        self.assertEqual([d for d, _u in got], ["2019-06-13", "2019-06-12", "2019-06-11"])
        for d, u in got:
            self.assertIn(d.replace("-", ""), u)

    def test_manitoba_calendar_table_with_a_width(self):
        html = ('<table width="97%" class="calendar"><tr><td colspan="7"><strong class="thead_title">December  2024'
                '</strong></td></tr><tr><td>1</td><td><a href="2nd/votes_009.pdf">2</a></td></tr></table>')
        self.assertEqual(mb.list_records(html, "https://x/43rd/"), [("2024-12-02", "https://x/43rd/2nd/votes_009.pdf")])

    def test_nova_scotia_link_with_an_extra_underscore(self):
        html = ('<tr><td>21-16</td><td><a href="/legislative-business/hansard-debates/assembly-64-session-1/'
                'house_21_nov04">2021-Nov-4</a></td></tr>')
        got = ns.list_records(html, "https://nslegislature.ca/x")
        self.assertEqual([(r["date"], r["sitting"], r["part"]) for r in got], [("2021-11-04", "21-16", None)])


    def test_british_columbia_publish_time_that_has_passed(self):
        def node(name, published, when):
            return {"fileName": name, "published": published, "publishTime": when, "filePath": "/Debates/43rd1st"}
        listing = {"allHansardFileAttributes": {"nodes": [
            node("20250310am-Hansard-n20.html", False, "2025-06-19T10:00:00"),
            node("20250311pm-Hansard-n23.html", True, None),
            node("20250312pm-Hansard-n24.html", False, None),
            node("20990312pm-Hansard-n25.html", False, "2099-03-13T10:00:00")]}}
        self.assertEqual([r[2] for r in bc.list_records(listing, "43rd1st")], ["20", "23"])


class ReviewedTests(unittest.TestCase):
    def test_unlisted_records_name_their_own_session_and_file(self):
        for prov in ("mb", "sk"):
            rows = pn.load_unlisted_records(prov)
            self.assertTrue(rows)
            self.assertEqual(len({r["record"] for r in rows}), len(rows))
            for r in rows:
                self.assertRegex(r["date"], r"^\d{4}-\d\d-\d\d$")
                self.assertRegex(r["session"], r"^\d\d-\d$")

    def test_yukon_31st_members_link_bare_surnames_and_keep_what_is_held(self):
        conn = sqlite3.connect(":memory:")
        ps.ensure_schema(conn)
        ps.upsert_member(conn, "yt", "brad-cathers", name="Brad Cathers", surname="Cathers", given="Brad",
                         riding="Lake Laberge", party="Independent", sitting=1)
        for key, sponsor in (("yt-31-1/10", "Hon. Mr. Jenkins"), ("yt-31-1/11", "Mr. Cathers")):
            ps.store_bill(conn, {"bill_key": key, "prov": "yt", "legislature": 31, "number": key[-2:],
                                 "sponsor": sponsor, "stages": [{"stage": "First Reading", "date": "2003-11-06"}]})
        self.assertEqual(yt.add_reviewed_members(conn), 19)
        yt.add_reviewed_members(conn)                       # again changes nothing
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM prov_member_terms").fetchone()[0], 19)
        self.assertEqual(conn.execute("SELECT party, sitting FROM prov_members WHERE member_key='brad-cathers'").fetchone(),
                         ("Independent", 1))
        pn.link_sponsors(conn, "yt")
        self.assertEqual(dict(conn.execute("SELECT bill_key, sponsor_key FROM prov_bills")),
                         {"yt-31-1/10": "peter-jenkins", "yt-31-1/11": "brad-cathers"})


if __name__ == "__main__":
    unittest.main()
