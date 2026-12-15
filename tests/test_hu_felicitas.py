"""Hungary's votes from the Országgyűlés's public votes pages (src/hu_felicitas.py,
tools/hu_felicitas.py; 13 November 2026), while the W-API answers 401.

Fixtures: the site's own replies, captured from the Mac Mini on 13 November
2026 (tests/fixtures/hu/felicitas/): the votes of 3 to 13 November (32, all
on 3 November; the first page of 20), and every member's position on the
final vote on T/961 at 12:35:18 UTC (199; and the yes, no, abstain, absent
and not-voting lists asked by name). No network: a fake client answers
from the files."""
import json
import os
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import hu_felicitas as tool  # noqa: E402
import hu_rollcalls as hr  # noqa: E402
from src import db, drain, hu_felicitas, hu_store  # noqa: E402

FIX = os.path.join(ROOT, "tests", "fixtures", "hu", "felicitas")
FINAL_ID = "0e4a8c91-f46d-4566-a250-8a8fed1c7aab"


def load(name):
    with open(os.path.join(FIX, name), encoding="utf-8") as f:
        return json.load(f)


def all_positions(abstainers=True):
    """The unfiltered voters reply for the final vote on T/961 (all 199
    members); without its four abstainers when asked, so the tally check has
    something to find."""
    reply = load("positions-all.json")
    if not abstainers:
        reply["rows"] = [r for r in reply["rows"] if r[1] != "Tartózkodás"]
        reply["response"]["totalSize"] = len(reply["rows"])
    return reply


class FakeClient:
    """Answers the list query with the captured page (once, as if complete),
    and the unfiltered voters query for the final vote on T/961; any other
    vote's list is empty, which the step must report, not hide."""

    abstainers = False

    def __init__(self):
        self.posts = []

    def post_json(self, url, body, feed, slug):
        self.posts.append((url, json.loads(body)))
        if hu_felicitas.LIST_QUERY in url:
            reply = load("vote-list-2026-11-03.json")
            reply["response"]["totalSize"] = len(reply["rows"])
            return reply
        b = json.loads(body)
        if b["pSzavazasId"] == FINAL_ID and b["pSzavazatErtek"] is None:
            return all_positions(self.abstainers)
        return {"metadata": load("positions-igen.json")["metadata"], "rows": [],
                "response": {"totalSize": 0}}


class Parsing(unittest.TestCase):
    def test_list_params_reply_names_the_date_range(self):
        got = load("list-params.json")
        self.assertEqual(set(hu_felicitas.list_body("2026-11-03", "2026-11-13", "2026-11-13")),
                         set(got))

    def test_vote_row(self):
        rows = hu_felicitas.rows(load("vote-list-2026-11-03.json"))
        self.assertEqual(len(rows), 20)
        v = hu_felicitas.parse_vote(rows[0])
        # 12:35:18 UTC is 13:35:18 in Budapest (CET in November)
        self.assertEqual(v["ts"], "2026.11.03.13:35:18")
        self.assertEqual((v["date"], v["time"]), ("2026-11-03", "13:35:18"))
        self.assertEqual((v["yes"], v["no"], v["abstain"], v["total"]), (115, 38, 4, 157))
        self.assertEqual((v["mode"], v["result"]), ("Listás", "Elfogadva"))
        self.assertEqual(v["felicitas_id"], FINAL_ID)
        m = v["motions"][0]
        self.assertEqual(m["iromany"], "T/961")
        self.assertEqual(m["outcome"], "önálló indítvány elfogadva")
        self.assertEqual(m["by"], ["kormány (pénzügyminiszter)"])
        self.assertTrue(m["title"].startswith("Az államhoz kapcsolódó vagyon"))
        secret = hu_felicitas.parse_vote(rows[2])
        self.assertEqual(secret["motions"][0]["iromany"], "S/833")
        self.assertEqual(hu_store.mode_of(secret["mode"])[1], 1)

    def test_summer_time(self):
        self.assertEqual(hu_felicitas.local_ts("2026-07-13T16:19:08Z"), "2026.07.13.18:19:08")
        self.assertIsNone(hu_felicitas.local_ts("13 July"))

    def test_header_carries_the_total(self):
        v = hu_felicitas.parse_vote(hu_felicitas.rows(load("vote-header.json"))[0])
        self.assertEqual(v["total"], 157)

    def test_position_words(self):
        for word, pos in (("Igen", "igen"), ("Nem", "nem"), ("Tartózkodás", "tartozkodott"),
                          ("Jelen, nem szavazott", "jelen_nem_szavazott"),
                          ("Nem szavazott", "nem_szavazott"),
                          ("Előre bejelentett hiányzó", "bejelentett_hianyzo")):
            self.assertEqual(hu_store.wapi_position(word), pos)
        row = hu_felicitas.parse_voters(all_positions())[0]
        self.assertEqual(row, ("a011", "Ágh Péter", "Fidesz", "Jelen, nem szavazott"))

    def test_voters(self):
        yes = hu_felicitas.parse_voters(load("positions-igen.json"))
        no = hu_felicitas.parse_voters(load("positions-nem.json"))
        self.assertEqual((len(yes), len(no)), (115, 38))
        self.assertEqual(yes[0], ("0032", "Árvay Nikolett", "TISZA", "Igen"))
        self.assertIn(("b007", "Balla György", "Fidesz", "Nem"), no)
        self.assertEqual({f for _, _, f, _ in no}, {"Fidesz", "KDNP"})


class Collecting(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.conn = db.connect(os.path.join(self.dir, "t.db"))
        db.init_db(self.conn)
        hu_store.ensure_schema(self.conn)
        # Members as the W-API stored them: the record's own name (with "Dr.")
        self.conn.execute("INSERT INTO hu_members (member_id, name, faction, current, source) "
                          "VALUES ('0032', 'Dr. Árvay Nikolett', 'TISZA', 1, 'wapi')")
        self.conn.execute("INSERT INTO hu_members (member_id, name, faction, current, source) "
                          "VALUES ('b007', 'Balla György', 'Fidesz', 1, 'wapi')")
        # The W-API's last fully read day
        self.conn.execute("INSERT INTO hu_divisions (vote_ts, date, time, source, positions_read, "
                          "secret, kind) VALUES ('2026.10.19.17:46:24', '2026-10-19', '17:46:24', "
                          "'wapi', 1, 0, 'dontes')")
        self.conn.commit()
        self.tax, self.wl = hu_store.load_taxonomy(), hu_store.watchlist()

    def one(self, sql, *a):
        row = self.conn.execute(sql, a).fetchone()
        return tuple(row) if row is not None else None

    def run_step(self, budget=600, abstainers=False):
        client = FakeClient()
        client.abstainers = abstainers
        site = hu_felicitas.Felicitas(client)
        s = tool.run(self.conn, site, "2026-11-13", drain.Budget(budget), self.tax, self.wl,
                     log=lambda *a: None)
        return s, client

    def test_a_list_cut_at_the_service_cap_is_asked_again_from_its_last_day(self):
        # 15 December 2026: titles-term-38 listed the same first 5,100 votes on every run
        def row(day, hh):
            return {"id": "f{0}{1}".format(day, hh), "idopont": "2026-10-{0}T{1}:00:00Z".format(day, hh),
                    "igen": 100, "nem": 50, "tartozkodas": 0, "szavazasTargya": []}

        class Site:
            def __init__(self):
                self.starts = []

            def votes(self, since, until, today, **kw):
                self.starts.append(since)
                if since == "2026-10-20":
                    self.listed_total = 3
                    return [row(20, 10), row(21, 10)]
                self.listed_total = 2
                return [row(21, 10), row(22, 10)]

            def voters(self, vote_id, value=None):
                return [], None

        site = Site()
        s = tool.run(self.conn, site, "2026-11-13", drain.Budget(600), self.tax, self.wl,
                     since="2026-10-20", log=lambda *a: None)
        self.assertEqual(site.starts, ["2026-10-20", "2026-10-21"])
        self.assertEqual((s["listed"], s["new"]), (3, 3))

    def test_reads_from_fourteen_days_before_the_last_full_day(self):
        self.assertEqual(tool.start_date(self.conn), "2026-10-05")
        self.assertEqual(tool.start_date(self.conn, "2026-11-01"), "2026-11-01")

    def test_votes_and_positions_are_stored(self):
        s, client = self.run_step()
        self.assertEqual((s["listed"], s["new"], s["kept"]), (20, 20, 0))
        body = client.posts[0][1]
        self.assertEqual((body["pCiklus"], body["pIdoszakEleje"], body["pIdoszakVege"]),
                         (43, "2026-10-05", "2026-11-13"))
        row = self.one("SELECT yes, no, abstain, motion, paper_key, source, secret, positions_read "
                       "FROM hu_divisions WHERE vote_ts = '2026.11.03.13:35:18'")
        # positions_read stays 0: the fake leaves out the abstainers for a tally of 4,
        # so the vote is asked again next run
        self.assertEqual(row, (115, 38, 4, "T/961", "T/961", "felicitas", 0, 0))
        # the amendment's paper is joined through the bill the list names
        self.assertEqual(self.one("SELECT paper_key FROM hu_divisions WHERE motion = '961/2'")[0],
                         "T/961")
        n = self.one("SELECT COUNT(*) FROM hu_votes WHERE vote_ts = '2026.11.03.13:35:18'")[0]
        self.assertEqual(n, 195)
        # a member the store did not hold is kept on the record's own id
        self.assertEqual(self.one("SELECT name, faction, source FROM hu_members WHERE "
                                  "member_id = '002M'"), ("Bakos Csaba Attila", "TISZA", "felicitas"))
        self.assertEqual(self.one("SELECT COUNT(*) FROM hu_votes WHERE member_id LIKE 'hu-name:%'")[0],
                         0)
        self.assertEqual(self.one("SELECT name, faction, position FROM hu_votes WHERE vote_ts = "
                                  "'2026.11.03.13:35:18' AND member_id = '0032'"),
                         ("Dr. Árvay Nikolett", "TISZA", "igen"))
        self.assertEqual(self.one("SELECT position FROM hu_votes WHERE vote_ts = "
                                  "'2026.11.03.13:35:18' AND member_id = 'b007'")[0], "nem")
        tallies = json.loads(self.one("SELECT group_tallies FROM hu_divisions WHERE vote_ts = "
                                      "'2026.11.03.13:35:18'")[0])
        self.assertEqual(tallies[0], {"faction": "TISZA", "igen": 115, "nem": 0, "tartozkodott": 0,
                                      "jelen_nem_szavazott": 5, "nem_szavazott": 16,
                                      "bejelentett_hianyzo": 5, "osszesen": 141})
        # a secret ballot is never asked for names
        self.assertFalse(any(b.get("pSzavazasId") == hu_felicitas.rows(
            load("vote-list-2026-11-03.json"))[2]["id"] for _, b in client.posts))
        # the abstainers' list came back empty for a tally of 4: a gap, said
        gaps = [r[0] for r in self.conn.execute("SELECT detail FROM gaps WHERE feed = ?",
                                                (tool.FEED,))]
        self.assertTrue(any("2026.11.03.13:35:18 tartozkodott: 0 name(s) listed for a tally of 4"
                            in g for g in gaps))
        # one call per vote: no list is asked for by name
        self.assertTrue(all(b.get("pSzavazatErtek") is None for _, b in client.posts[1:]))
        self.assertEqual(self.one("SELECT source FROM hu_sources WHERE source = 'felicitas'")[0],
                         "felicitas")

    def test_every_position_is_stored_and_a_whole_list_is_read_once(self):
        s, _ = self.run_step(abstainers=True)
        self.assertEqual(s["mismatch"], 0)
        self.assertEqual(self.one("SELECT positions_read FROM hu_divisions WHERE vote_ts = "
                                  "'2026.11.03.13:35:18'")[0], 1)
        got = dict(self.conn.execute(
            "SELECT position, COUNT(*) FROM hu_votes WHERE vote_ts = '2026.11.03.13:35:18' "
            "GROUP BY position").fetchall())
        self.assertEqual(got, {"igen": 115, "nem": 38, "tartozkodott": 4, "jelen_nem_szavazott": 9,
                               "nem_szavazott": 23, "bejelentett_hianyzo": 10})
        tallies = {t["faction"]: t for t in json.loads(self.one(
            "SELECT group_tallies FROM hu_divisions WHERE vote_ts = '2026.11.03.13:35:18'")[0])}
        self.assertEqual(sum(t["osszesen"] for t in tallies.values()), 199)
        self.assertEqual({f: t["osszesen"] for f, t in tallies.items()},
                         {"TISZA": 141, "Fidesz": 44, "KDNP": 8, "Mi Hazánk": 6})
        self.assertEqual(tallies["Mi Hazánk"]["tartozkodott"], 4)
        self.assertEqual(self.one("SELECT position FROM hu_votes WHERE vote_ts = "
                                  "'2026.11.03.13:35:18' AND member_id = 'a011'")[0],
                         "jelen_nem_szavazott")

    def test_the_by_name_lists_agree_with_the_whole_list(self):
        whole = hu_felicitas.parse_voters(load("positions-all.json"))
        for name, word in (("tartozkodas", "Tartózkodás"),
                           ("jelen-nem-szavazott", "Jelen, nem szavazott"),
                           ("nem-szavazott", "Nem szavazott"),
                           ("elore-bejelentett-hianyzo", "Előre bejelentett hiányzó")):
            part = {r[0] for r in hu_felicitas.parse_voters(load("positions-{0}.json".format(name)))}
            self.assertEqual(part, {r[0] for r in whole if r[3] == word}, name)

    def test_a_second_run_asks_only_for_the_list(self):
        self.run_step()
        before = self.conn.execute("SELECT COUNT(*) FROM hu_votes").fetchone()[0]
        self.conn.execute("UPDATE hu_divisions SET positions_read = 1")
        s, client = self.run_step()
        self.assertEqual(len(client.posts), 1)
        self.assertEqual(s["new"], 0)
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM hu_votes").fetchone()[0], before)

    def test_a_vote_the_wapi_holds_is_kept(self):
        # the W-API's row, an hour off the reader's conversion: matched, kept
        self.conn.execute("INSERT INTO hu_divisions (vote_ts, date, time, yes, no, abstain, motion, "
                          "source, positions_read, secret, kind) VALUES ('2026.11.03.12:35:18', "
                          "'2026-11-03', '12:35:18', 115, 38, 4, 'T/961', 'wapi', 1, 0, 'dontes')")
        s, _ = self.run_step()
        self.assertEqual(s["kept"], 1)
        self.assertEqual(s["offsets"], {-1: 1})
        self.assertIsNone(self.one("SELECT 1 FROM hu_divisions WHERE vote_ts = "
                                   "'2026.11.03.13:35:18'"))
        self.assertEqual(self.one("SELECT source FROM hu_divisions WHERE vote_ts = "
                                  "'2026.11.03.12:35:18'")[0], "wapi")

    def test_the_wapi_takes_a_row_back_and_rereads_its_positions(self):
        self.run_step()
        v = hu_felicitas.parse_vote(hu_felicitas.rows(load("vote-list-2026-11-03.json"))[0])
        hr.store_division(self.conn, v, self.tax, self.wl, "2026-11-20")
        self.assertEqual(self.one("SELECT source, positions_read FROM hu_divisions WHERE vote_ts = "
                                  "'2026.11.03.13:35:18'"), ("wapi", 0))

    def test_a_timeout_on_one_vote_is_a_gap_and_the_run_goes_on(self):
        class Slow(FakeClient):
            def post_json(self, url, body, feed, slug):
                if json.loads(body).get("pSzavazasId") == FINAL_ID:
                    raise TimeoutError("The read operation timed out")
                return FakeClient.post_json(self, url, body, feed, slug)
        client = Slow()
        s = tool.run(self.conn, hu_felicitas.Felicitas(client), "2026-11-13", drain.Budget(600),
                     self.tax, self.wl, log=lambda *a: None)
        self.assertEqual(s["new"], 20)
        self.assertGreater(len(client.posts), 2)      # it went on to the next votes
        self.assertTrue(any("failed" in r[0] and FINAL_ID in r[0] for r in self.conn.execute(
            "SELECT detail FROM gaps WHERE feed = ?", (tool.FEED,))))

    def test_budget_spent_leaves_positions_for_next_run(self):
        s, client = self.run_step(budget=0)
        self.assertEqual(s["positions_read"], 0)
        self.assertGreater(s["left"], 0)
        self.assertEqual(len(client.posts), 1)

    def test_an_earlier_term_asks_for_that_term_from_its_first_day(self):
        # The history drain (15 November 2026): --term N, votes only.
        client = FakeClient()
        site = hu_felicitas.Felicitas(client)
        lines = []
        tool.run(self.conn, site, "2026-11-13", drain.Budget(0), self.tax, self.wl,
                 log=lines.append, term=42)
        url, body = client.posts[0]
        self.assertEqual(body["pCiklus"], 42)
        self.assertEqual(body["hCiklusElejeLimit"], "2022-05-02")
        self.assertEqual(body["pIdoszakEleje"], "2022-05-02")
        self.assertEqual(body["pIdoszakVege"], "2026-05-08")
        self.assertTrue(any("left for later" in l for l in lines))
        # inside the term, resume from 14 days before its last fully read day
        self.conn.execute("INSERT INTO hu_divisions (vote_ts, date, time, source, positions_read, "
                          "secret, kind) VALUES ('2023.03.07.12:00:00', '2023-03-07', '12:00:00', "
                          "'felicitas', 1, 0, 'dontes')")
        self.assertEqual(tool.start_date(self.conn, None, "2022-05-02", "2026-05-08"), "2023-02-21")


if __name__ == "__main__":
    unittest.main()
