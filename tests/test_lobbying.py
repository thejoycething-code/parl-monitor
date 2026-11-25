"""src/lobbying.py: members named in Ireland's lobbying returns (Chris, 24 November 2026)."""
import datetime
import json
import os
import sqlite3
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src import db, ie_store, lobbying  # noqa: E402
import pull_ie_lobbying as tool  # noqa: E402

TODAY = datetime.date(2026, 11, 24)
HEAD = ("﻿Id,Url,Lobbyist Name,Date Published,Period,Relevant Matter,Public Policy Area,Specific Details,"
        "DPOs Lobbied,Intended Results,Lobbying Activities,Person primarily responsible for lobbying on this activity,"
        "Client(s)\n")
CSV = HEAD + (
    '1,lobbying.ie/return/1/a,Pro Life Org,06/05/2026 09:52,1 May. 2026 to 31 Aug. 2026,Legislation,Health,'
    '"Assisted dying bill","Barry Heneghan|TD|Dáil Éireann, the Oireachtas::Ann Seanad|Senator|Seanad::'
    'Jo Cllr|Councillor|Wicklow County Council::Barry Heneghan|TD|Dáil Éireann, the Oireachtas",'
    'Oppose it,Briefing|Meeting|1::Follow up|Email|2-5,Someone,\n'
    '2,lobbying.ie/return/2/b,Other Org,01/09/2026 10:00,1 May. 2026 to 31 Aug. 2026,Public policy,Housing,'
    'Homes,"Pat Twin|TD|Dáil Éireann, the Oireachtas::Mary Mep|MEP|European Parliament",More homes,'
    'Letter|Letter|1,Someone,\n'
    '3,lobbying.ie/return/3/c,Third,01/09/2026 10:00,x,Public policy,Health,x,"Gerard Craughwell|Senator|Seanad",'
    'x,Letter|Letter|1,Someone,\n')


def store():
    conn = db.init_db(sqlite3.connect(":memory:"))
    ie_store.ensure_schema(conn)
    for code, name, end in (("Barry-Heneghan.D.2024-11-29", "Barry Heneghan", None),
                            ("Ann-Seanad.S.2025-01-01", "Ann Séanad", None),
                            ("Pat-Twin.D.2024-11-29", "Pat Twin", None),
                            ("Pat-Twin.S.2020-06-29", "Pat Twin", None),
                            ("Old-Member.D.2016-01-01", "Jo Cllr", "2020-01-01"),
                            ("Gerard-P-Craughwell.S.2014-10-10", "Gerard P. Craughwell", None)):
        conn.execute("INSERT INTO ie_members (member_code, name, house, first_seen, last_seen, end_date) "
                     "VALUES (?, ?, 'dail', 'x', 'x', ?)", (code, name, end))
    return conn


class LobbyingTests(unittest.TestCase):
    def test_export_url_carries_every_parameter(self):
        url = lobbying.export_url(47)
        self.assertTrue(url.startswith(lobbying.EXPORT + "?currentPage=0&pageSize=10000&queryText=&"))
        self.assertIn("&period=47&dpo=&", url)
        self.assertTrue(url.endswith("&lobbyistId="))

    def test_members_by_exact_name_never_a_shared_or_non_member_title(self):
        conn = store()
        hits = lobbying.ie_matches(lobbying.read_csv(CSV.encode()), lobbying.ie_members(conn))
        self.assertEqual([(k, r["Id"], t) for k, r, t in hits],
                         [("Barry-Heneghan.D.2024-11-29", "1", "TD"), ("Ann-Seanad.S.2025-01-01", "1", "Senator"),
                          ("Gerard-P-Craughwell.S.2014-10-10", "3", "Senator")])

    def test_stored_once_and_summarised(self):
        conn = store()
        hits = lobbying.ie_matches(lobbying.read_csv(CSV.encode()), lobbying.ie_members(conn))
        lobbying.store(conn, "ie", hits, TODAY)
        lobbying.store(conn, "ie", hits, TODAY)
        row = conn.execute("SELECT published, activities, url FROM lobbying WHERE member_key = "
                           "'Barry-Heneghan.D.2024-11-29'").fetchall()
        self.assertEqual(len(row), 1)
        self.assertEqual(row[0][0], "2026-05-06")
        self.assertEqual(json.loads(row[0][1])[0], ["Briefing", "Meeting", "1"])
        self.assertEqual(row[0][2], "https://www.lobbying.ie/return/1/a")
        s = lobbying.summary(conn, "ie", "Barry-Heneghan.D.2024-11-29", TODAY)
        self.assertEqual((s["total"], s["recent"], s["lobbyists"], s["meetings"]), (1, 1, 1, 1))
        text = "\n".join(lobbying.lines(s))
        self.assertIn("Named in 1 lobbying return(s)", text)
        self.assertIn("Pro Life Org, Health: Assisted dying bill", text)
        self.assertNotIn("—", text)
        self.assertIsNone(lobbying.summary(conn, "ie", "Pat-Twin.D.2024-11-29", TODAY))
        from src import politicians
        self.assertIn("Lobbied", politicians._lobbying_card({"lobbying": s}))

    def test_periods_newest_first_begun_only(self):
        raw = json.dumps([{"PeriodId": 48, "StartDate": "2026-09-01T00:00:00", "DisplayName": "Sep"},
                          {"PeriodId": 49, "StartDate": "2027-01-01T00:00:00", "DisplayName": "Jan"},
                          {"PeriodId": 47, "StartDate": "2026-05-01T00:00:00", "DisplayName": "May"}]).encode()
        self.assertEqual(tool.periods(raw, TODAY), [(48, "Sep"), (47, "May")])


if __name__ == "__main__":
    unittest.main()
