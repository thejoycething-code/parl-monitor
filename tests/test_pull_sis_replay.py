"""pull_sis --from-raw: rebuild uk_sis from a day's archived SI reads.

The SI API answered 503 on every request from 11 November 2026; the reads of
10 November were still in data/raw. Replaying them must need no network and
keep the same rules as the live run: on our issues (taxonomy) or made under
a board Act, everything else left out.
"""

import gzip
import json
import os
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db, filter as filt  # noqa: E402
from tools import pull_sis  # noqa: E402

FIX = os.path.join(ROOT, "tests", "fixtures", "si")


def _write(day, feed_slug, payload):
    with gzip.open(os.path.join(day, feed_slug + ".json.gz"), "wb") as handle:
        handle.write(json.dumps(payload).encode("utf-8"))


def _detail(sid, name, acts=()):
    return {"value": {"id": sid, "name": name, "procedure": {"name": "Made negative"},
                      "commonsLayingDate": "2026-10-01T00:00:00", "paperYear": 2026, "paperNumber": 900,
                      "link": "https://www.legislation.gov.uk/uksi/2026/900",
                      "enablingActs": [{"name": a} for a in acts]}}


class ReplayTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.day = os.path.join(self.tmp.name, "2026-11-10")
        os.makedirs(self.day)
        with open(os.path.join(FIX, "bi-made-negative.json"), encoding="utf-8") as handle:
            steps = json.load(handle)
        # Mixed-case ids, as the API's are; the archive's slugs are lower case.
        _write(self.day, "si_detail-abcdef12", _detail("AbCdEf12", "The Abortion (Amendment) Regulations 2026"))
        _write(self.day, "si_steps-abcdef12", steps)
        _write(self.day, "si_detail-zzzz9999", _detail("ZzZz9999", "The Road Vehicles Lighting Regulations 2026"))
        _write(self.day, "si_steps-zzzz9999", steps)
        _write(self.day, "si_detail-nosteps1", _detail("NoSteps1", "The Abortion (Fees) Regulations 2026"))
        self.conn = db.init_db(db.connect(os.path.join(self.tmp.name, "t.db")))
        self.tax = filt.load_taxonomy(os.path.join(ROOT, "config", "taxonomy.yaml"))
        self.wl = filt.load_watchlist(os.path.join(ROOT, "config", "watchlist.yaml"))

    def tearDown(self):
        self.conn.close()
        self.tmp.cleanup()

    def test_replays_ours_and_leaves_out_the_rest(self):
        got = pull_sis.replay(self.conn, self.day, self.tax, self.wl, today="2026-11-12", log=lambda *_: None)
        self.assertEqual((got["stored"], got["skipped"], got["failed"]), (1, 1, 1))
        rows = self.conn.execute("SELECT id, reason, paper, laid, text_link FROM uk_sis").fetchall()
        self.assertEqual([tuple(r) for r in rows], [("AbCdEf12", "taxonomy", "SI 2026/900", "2026-10-01",
                                 "https://www.legislation.gov.uk/uksi/2026/900")])

    def test_archive_client_never_fetches(self):
        client = pull_sis.ArchiveClient(self.day)
        with self.assertRaises(pull_sis.FetchError):
            client.get_json("https://example.invalid/x", "si", "detail-missing")
        self.assertEqual(client.get_json("u", "si", "detail-AbCdEf12")["value"]["id"], "AbCdEf12")

    def test_latest_archived_day_skips_today_and_days_without_reads(self):
        raw = self.tmp.name
        os.makedirs(os.path.join(raw, "2026-11-11"))
        _write(os.path.join(raw, "2026-11-11"), "si_act-some-act", [])
        os.makedirs(os.path.join(raw, "2026-11-12"))
        _write(os.path.join(raw, "2026-11-12"), "si_detail-x", _detail("X", "Abortion"))
        self.assertEqual(pull_sis.latest_archived_day(raw, before="2026-11-12"), self.day)
        self.assertIsNone(pull_sis.latest_archived_day(os.path.join(raw, "missing")))


FEED = """<feed xmlns="http://www.w3.org/2005/Atom" xmlns:ukm="http://www.legislation.gov.uk/namespaces/metadata">
<entry>
  <id>http://www.legislation.gov.uk/id/uksi/2026/1186</id>
  <title>The Withdrawal Agreement (Windsor Framework and Governance) (Amendment) Regulations 2026</title>
  <published>2026-11-11T17:33:33.301Z</published>
  <ukm:DocumentMainType Value="UnitedKingdomStatutoryInstrument"/><ukm:Year Value="2026"/><ukm:Number Value="1186"/>
  <ukm:CreationDate Date="2026-11-11"/><ukm:Subject Value="NORTHERN IRELAND"/>
  <summary>Regulation 2(6) omits section 15C.</summary>
</entry>
<entry>
  <title>The Abortion (Notification) (Amendment) Regulations 2026</title>
  <published>2026-11-11T10:00:00Z</published>
  <ukm:Year Value="2026"/><ukm:Number Value="1180"/><ukm:CreationDate Date="2026-11-10"/>
</entry>
<entry>
  <title>The Abortion (Fees) Regulations 2026</title>
  <published>2026-11-10T10:00:00Z</published>
  <ukm:Year Value="2026"/><ukm:Number Value="900"/><ukm:CreationDate Date="2026-10-01"/>
</entry>
<entry>
  <title>The Abortion (Old) Regulations 2026</title>
  <published>2026-11-01T10:00:00Z</published>
  <ukm:Year Value="2026"/><ukm:Number Value="1000"/>
</entry>
</feed>"""

ITEM_1186 = """<Legislation><ukm:Metadata><ukm:SecondaryMetadata><ukm:Made Date="2026-11-11"/>
<ukm:ComingIntoForce><ukm:DateTime Date="2026-11-12" Time="00:00:00"/></ukm:ComingIntoForce></ukm:SecondaryMetadata>
</ukm:Metadata><SecondaryPrelims><EnactingText><Para><Text>The Minister for the Cabinet Office makes these
Regulations in exercise of the powers conferred by section 8C(1) and (2) of, and paragraph 21 of Schedule 7 to,
the European Union (Withdrawal) Act 2018.</Text></Para><Para><Text>In accordance with paragraph 8F(1) of
Schedule 7 to the European Union (Withdrawal) Act 2018, a draft of this instrument has been laid before and
approved by a resolution of each House of Parliament.</Text></Para></EnactingText></SecondaryPrelims></Legislation>"""

ITEM_1180 = """<Legislation><ukm:Metadata><ukm:SecondaryMetadata><ukm:Made Date="2026-11-10"/>
<ukm:Laid Date="2026-11-11" Class="UnitedKingdomParliament"/>
<ukm:ComingIntoForce><ukm:DateTime Date="2026-12-01"/></ukm:ComingIntoForce></ukm:SecondaryMetadata></ukm:Metadata>
<SecondaryPrelims><LaidDate><Text>Laid before Parliament</Text></LaidDate><EnactingText><Text>The Secretary of
State makes these Regulations in exercise of the powers conferred by section 2 of the Abortion Act 1967.
</Text></EnactingText></SecondaryPrelims></Legislation>"""


class FakeLgu:
    def __init__(self):
        self.urls = []

    def get_text(self, url, feed, slug, **_):
        self.urls.append(url)
        if "data.feed" in url:
            return FEED
        if "/1186/" in url:
            return ITEM_1186
        if "/1180/" in url:
            return ITEM_1180
        raise pull_sis.FetchError(url, feed, slug, 1, "404")


class LegislationGovUkTests(ReplayTests):
    """While the SI API is down, legislation.gov.uk stands in (12 November 2026)."""

    def test_enabling_acts_from_the_enacting_words(self):
        text = ("powers conferred by section 8C(1) and (2) of, and paragraph 21 of Schedule 7 to, the European "
                "Union (Withdrawal) Act 2018. Listed in section 46 of the United Kingdom Internal Market Act "
                "2020, section 2 of the Representation of the People Act 1983 and the Police, Crime, "
                "Sentencing and Courts Act 2022.")
        self.assertEqual(pull_sis.enabling_from_text(text),
                         ["European Union (Withdrawal) Act 2018", "United Kingdom Internal Market Act 2020",
                          "Representation of the People Act 1983", "Police, Crime, Sentencing and Courts Act 2022"])

    def test_stand_in_rows_and_parliament_replaces_them(self):
        pull_sis.replay(self.conn, self.day, self.tax, self.wl, today="2026-11-12", log=lambda *_: None)
        client = FakeLgu()
        got = pull_sis.from_legislation_gov_uk(self.conn, client, self.tax, self.wl, "2026-11-10",
                                               today="2026-11-12", log=lambda *_: None)
        # 1186 not ours, 1180 ours, 900 already Parliament's (replayed), 1000 before the window
        self.assertEqual((got["listed"], got["stored"], got["skipped"]), (3, 1, 2))
        self.assertFalse(any("/900/" in u or "/1000/" in u for u in client.urls))
        row = dict(self.conn.execute("SELECT * FROM uk_sis WHERE id = 'lgu:uksi/2026/1180'").fetchone())
        self.assertEqual((row["paper"], row["procedure"], row["laid"], row["made"], row["in_force"], row["reason"]),
                         ("SI 2026/1180", "Made negative", "2026-11-11", "2026-11-10", "2026-12-01", "taxonomy"))
        self.assertEqual(json.loads(row["acts"]), ["Abortion Act 1967"])
        self.assertIsNone(row["deadline"])
        self.assertEqual(row["url"], "https://www.legislation.gov.uk/uksi/2026/1180/made")
        # Parliament's record of the same paper replaces the stand-in
        _write(self.day, "si_detail-realid99", {"value": dict(_detail("RealId99", "The Abortion (Notification) "
                                                "(Amendment) Regulations 2026")["value"], paperNumber=1180)})
        with open(os.path.join(FIX, "bi-made-negative.json"), encoding="utf-8") as handle:
            _write(self.day, "si_steps-realid99", json.load(handle))
        pull_sis.replay(self.conn, self.day, self.tax, self.wl, today="2026-11-13", log=lambda *_: None)
        ids = [r[0] for r in self.conn.execute("SELECT id FROM uk_sis WHERE paper = 'SI 2026/1180'")]
        self.assertEqual(ids, ["RealId99"])

    def test_unlaid_commencement_order_under_a_board_act_is_kept(self):
        self.conn.execute("INSERT INTO bills_board (bill_id, title, stage) VALUES (3909, "
                          "'Children''s Wellbeing and Schools Act 2026', 'Royal Assent')")
        feed = FEED.replace("</feed>", """<entry><title>The Children's Wellbeing and Schools Act 2026 (Commencement
 No. 1) Regulations 2026</title><published>2026-11-09T10:00:00Z</published><ukm:Year Value="2026"/>
 <ukm:Number Value="1165"/></entry></feed>""")
        item = """<Legislation><ukm:Metadata><ukm:Made Date="2026-11-06"/></ukm:Metadata><SecondaryPrelims>
<EnactingText><Text>The Secretary of State makes these Regulations in exercise of the powers conferred by
section 70(2) of the Children’s Wellbeing and Schools Act 2026.</Text></EnactingText></SecondaryPrelims></Legislation>"""

        class Client(FakeLgu):
            def get_text(self, url, feed_name, slug, **kw):
                if "data.feed" in url:
                    return feed
                if "/1165/" in url:
                    return item
                return FakeLgu.get_text(self, url, feed_name, slug, **kw)

        pull_sis.from_legislation_gov_uk(self.conn, Client(), self.tax, self.wl, "2026-10-11",
                                         today="2026-11-12", log=lambda *_: None)
        row = dict(self.conn.execute("SELECT * FROM uk_sis WHERE id = 'lgu:uksi/2026/1165'").fetchone())
        self.assertEqual((row["bill_id"], row["laid"], row["procedure"]), (3909, "2026-11-06", None))
        self.assertIn(row["reason"], ("act", "both"))      # the watchlist also names the Act

    def test_archived_instrument_is_not_fetched_again(self):
        raw = os.path.join(self.tmp.name, "raw")
        os.makedirs(os.path.join(raw, "2026-11-12"))
        with gzip.open(os.path.join(raw, "2026-11-12", "legislation-gov-uk_uksi-2026-1180.json.gz"), "wb") as h:
            h.write(ITEM_1180.encode("utf-8"))
        client = FakeLgu()
        client.raw_dir = raw
        got = pull_sis.from_legislation_gov_uk(self.conn, client, self.tax, self.wl, "2026-11-10",
                                               today="2026-11-12", log=lambda *_: None)
        self.assertEqual(got["stored"], 1)
        self.assertFalse(any("/1180/" in u for u in client.urls))
        self.assertTrue(any("/1186/" in u for u in client.urls))

    def test_affirmative_words_name_the_procedure(self):
        from src.secondary_leg_sources import _lgu
        self.assertTrue(_lgu.parse_item(ITEM_1186)["affirmative"])


if __name__ == "__main__":
    unittest.main()
