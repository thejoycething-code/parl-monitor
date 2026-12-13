"""Hungary's papers, members, speeches and sitting days from the Országgyűlés's
public pages (src/hu_felicitas.py, tools/hu_felicitas.py, tools/hu_chamber.py;
15 November 2026), while the W-API answers 401.

Fixtures: the site's own replies, captured from the Mac Mini on 15 November
2026 (tests/fixtures/hu/felicitas/2026-11-15/, README.md there): the papers of
1 to 13 November (first page of 20), T/961's record and events, the speeches
of 2 and 3 November (first page of 20), one speech's text (the Finance
Minister opening T/961), and member 0032's record. No network: a fake client
answers from the files."""
import json
import os
import sqlite3
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import hu_chamber  # noqa: E402
import hu_felicitas as tool  # noqa: E402
from src import chamber_store as cs, db, drain, hu_felicitas as hf, hu_store  # noqa: E402

FIX = os.path.join(ROOT, "tests", "fixtures", "hu", "felicitas", "2026-11-15")
T961 = "beee2992-f79f-473a-ab1b-d0d8273ed3ed"
SPEECH = "f0a518b7-3a81-4804-9a70-e1598517af39"


def load(name):
    with open(os.path.join(FIX, name), encoding="utf-8") as f:
        return json.load(f)


def whole(name):
    """A captured first page, its total cut to what it holds (one page)."""
    reply = load(name)
    reply["response"]["totalSize"] = len(reply["rows"])
    return reply


def empty():
    return {"metadata": {"fields": []}, "rows": [], "response": {"totalSize": 0}}


class FakeClient:
    def __init__(self, papers=None, speeches=None):
        self.posts = []
        self.papers = papers

    def post_json(self, url, body, feed, slug):
        b = json.loads(body)
        self.posts.append((url, b))
        if hf.LIST_QUERY in url:
            return empty()
        if hf.PAPERS_QUERY in url:
            reply = whole("papers-list.json")
            if self.papers:
                reply["rows"] = reply["rows"] + self.papers
                reply["response"]["totalSize"] = len(reply["rows"])
            return reply
        if hf.PAPER_QUERY in url:
            return load("paper-header-T961.json") if b["pId"] == T961 else empty()
        if hf.PAPER_EVENTS_QUERY in url:
            return load("paper-events-T961.json") if b["pId"] == T961 else empty()
        if hf.SPEECHES_QUERY in url:
            return whole("speeches-by-date.json")
        if hf.SPEECH_QUERY in url:
            # one captured text stands for every speech asked; an id ending
            # '0' is not transcribed yet
            return empty() if b["pId"].endswith("0") else load("speech-text.json")
        if "kepviselo-query-provider" in url:
            if b["pId"] != "0032":
                return empty()
            for name, q in hf.MEMBER_QUERIES.items():
                if q in url:
                    return load({"details": "member-adatok-0032.json",
                                 "groups": "member-frakcio-0032.json",
                                 "mandates": "member-mandates-0032.json"}[name])
        raise AssertionError("unexpected query " + url)


def t961_row():
    """T/961 as the papers list would name it (it was submitted on 2
    November, before the captured page's 20 newest)."""
    reply = load("papers-list.json")
    fields = [f["name"] for f in reply["metadata"]["fields"]]
    row = dict(zip(fields, reply["rows"][0]))
    row.update({"iromanyId": T961, "iromanyNev": "T/961", "iromanyszam": 961,
                "iromanyFotipus": "törvényjavaslat",
                "iromanyCime": "Az abortuszról szóló törvény módosításáról",
                "benyujtasDatuma": "2026-11-02T10:39:00Z", "benyujto": [],
                "allapot": "kihirdetés előtt"})
    return [row[f] for f in fields]


class Parsing(unittest.TestCase):
    def test_paper_row(self):
        p = hf.parse_paper_row(hf.rows(load("papers-list.json"))[0])
        self.assertEqual((p["paper_key"], p["izon"], p["kind"], p["main_type"]),
                         ("K/1091", "1091", "K", "kérdés"))
        self.assertEqual(p["submitted_on"], "2026-11-13")
        self.assertEqual(p["submitters"], ["Nagy Bálint (Fidesz)"])

    def test_paper_record_and_events(self):
        d = hf.parse_paper(load("paper-header-T961.json"), load("paper-events-T961.json"))
        self.assertEqual((d["paper_key"], d["type"], d["procedure"], d["last_sub"]),
                         ("T/961", "törvényjavaslat", "kivételes tárgyalásban", 4))
        self.assertEqual(d["text_url"], "https://www.parlament.hu/irom43/00961/00961.pdf")
        self.assertEqual(len(d["events"]), 10)
        final = [e for e in d["events"] if e["description"] == "önálló indítvány elfogadva"][0]
        # the W-API's speech form, sitting day / speech number
        self.assertEqual((final["date"], final["speech"]), ("2026-11-03", "39/52"))
        self.assertIn("Törvényalkotási Bizottság", [e["related"] for e in d["events"]])

    def test_speech_row_and_text(self):
        rows = [hf.parse_speech_row(d) for d in hf.rows(load("speeches-by-date.json"))]
        self.assertEqual((rows[0]["day_no"], rows[0]["seq"], rows[0]["date"]), (39, 1, "2026-11-03"))
        grouped = rows[1]            # '2 - 4 - 6 - 8': the chair's turns between them
        self.assertEqual((grouped["seq"], grouped["member_id"]), (2, "t058"))
        self.assertEqual(grouped["kinds"], ["napirend előtti felszólalás"])
        s = hf.parse_speech(load("speech-text.json"))
        self.assertEqual((s["member_id"], s["name"], s["party"], s["position"]),
                         ("k122", "Kármán András", "TISZA", "pénzügyminiszter"))
        self.assertEqual(s["papers"], ["T/961"])
        self.assertTrue(s["text"].startswith("KÁRMÁN ANDRÁS pénzügyminiszter"))
        self.assertNotIn("<", s["text"])
        self.assertGreater(s["text"].count("\n"), 3)

    def test_member(self):
        m = hf.parse_member(load("member-adatok-0032.json"), load("member-frakcio-0032.json"),
                            load("member-mandates-0032.json"))
        self.assertEqual((m["member_id"], m["name"], m["faction"]), ("0032", "Dr. Árvay Nikolett", "TISZA"))
        # 22:00 UTC on 8 May is 9 May in Budapest, the term's first day
        self.assertEqual(m["mandates"], [{"ciklus": "2026-", "term": 43, "elected_on": "2026-04-12",
                                          "start": "2026-05-09", "end": None,
                                          "district": "Komárom-Esztergom 3. OEVK", "kind": "egyeni"}])
        self.assertEqual(m["groups"], [{"ciklus": "2026-", "term": 43, "group": "TISZA",
                                        "start": "2026-05-09", "end": None}])


class Store(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.conn = db.connect(os.path.join(self.dir, "t.db"))
        db.init_db(self.conn)
        hu_store.ensure_schema(self.conn)
        self.tax, self.wl = hu_store.load_taxonomy(), hu_store.watchlist()

    def one(self, sql, *a):
        row = self.conn.execute(sql, a).fetchone()
        return tuple(row) if row is not None else None

    def run_step(self, client):
        return tool.run(self.conn, hf.FelicitasRecord(client), "2026-11-15", drain.Budget(600),
                        self.tax, self.wl, log=lambda *a: None)

    def test_papers_are_listed_and_ours_read_with_events(self):
        # a W-API paper stays the W-API's
        self.conn.execute("INSERT INTO hu_papers (paper_key, izon, kind, title, source, details_at) "
                          "VALUES ('K/1090', '1090', 'K', 'a W-API cím', 'wapi', '2026-10-30')")
        s = self.run_step(FakeClient(papers=[t961_row()]))
        self.assertEqual(s["papers"], 21)
        self.assertEqual(self.one("SELECT title, source FROM hu_papers WHERE paper_key = 'K/1090'"),
                         ("a W-API cím", "wapi"))
        self.assertEqual(self.one("SELECT main_type, status, source FROM hu_papers WHERE "
                                  "paper_key = 'K/1091'"),
                         ("kérdés", "írásos válaszra vár", "felicitas"))
        # T/961 (on our ground by its test title): its record and events
        self.assertEqual(s["papers_read"], 1)
        self.assertEqual(self.one("SELECT procedure, url, source, details_at FROM hu_papers WHERE "
                                  "paper_key = 'T/961'"),
                         ("kivételes tárgyalásban", "https://www.parlament.hu/irom43/00961/00961.pdf",
                          "felicitas", "2026-11-15"))
        self.assertEqual(self.one("SELECT COUNT(*) FROM hu_paper_events WHERE paper_key = 'T/961'")[0],
                         10)
        # read once a day; a paper whose record did not come is asked again
        client = FakeClient(papers=[t961_row()])
        self.run_step(client)
        asked = [b["pId"] for u, b in client.posts if hf.PAPER_QUERY in u]
        self.assertNotIn(T961, asked)
        self.assertTrue(asked)

    def test_a_new_member_gets_mandates_and_groups(self):
        self.conn.execute("INSERT INTO hu_members (member_id, name, current, source) VALUES "
                          "('0032', 'Árvay Nikolett', 1, 'felicitas')")
        s = self.run_step(FakeClient())
        self.assertEqual(s["members"], 1)
        self.assertEqual(self.one("SELECT name, faction, mandate_from, mandate_kind, mandates_read "
                                  "FROM hu_members WHERE member_id = '0032'"),
                         ("Dr. Árvay Nikolett", "TISZA", "2026-05-09", "egyeni", "2026-11-15"))
        self.assertEqual(self.one("SELECT term, district, kind, source FROM hu_mandates WHERE "
                                  "member_id = '0032'"),
                         (43, "Komárom-Esztergom 3. OEVK", "egyeni", "felicitas"))
        self.assertEqual(self.one("SELECT grp, start FROM hu_group_spells WHERE member_id = '0032'"),
                         ("TISZA", "2026-05-09"))
        # read: not due again
        client = FakeClient()
        self.run_step(client)
        self.assertFalse(any("kepviselo-query-provider" in u for u, _ in client.posts))


class Speeches(unittest.TestCase):
    def test_speeches_from_the_public_pages(self):
        conn = db.init_db(sqlite3.connect(":memory:"))
        run = cs.Run("hu", conn, FakeClient(), "2026-11-15", "2026-11-02", drain.Budget(600),
                     cs.load_taxonomies("hu"), log=lambda *a: None)
        hu_chamber.felicitas_speeches(run)
        # the day the list names
        self.assertEqual(conn.execute("SELECT date, day_no, source FROM hu_sittings").fetchall(),
                         [("2026-11-03", 39, "felicitas")])
        # the chair's turns are not asked; each substantive speech once, under the W-API's ids
        reads = {r[0] for r in conn.execute("SELECT doc_id FROM hu_record_reads")}
        self.assertIn("43/39", reads)
        self.assertIn("43/39#2", reads)
        self.assertNotIn("43/39#1", reads)
        asked = [b["pId"] for u, b in run.client.posts if hf.SPEECH_QUERY in u]
        self.assertEqual(len(asked), len(set(asked)))
        # T/961's opening speech is on our ground? stored under its own speaker
        stored = conn.execute("SELECT person_id, party FROM hu_speeches").fetchall()
        self.assertTrue(all(r == ("k122", "TISZA") for r in stored))
        # a speech not transcribed yet leaves its day part-read, asked again next run
        untranscribed = [r for r in (hf.parse_speech_row(d) for d in
                                     hf.rows(load("speeches-by-date.json")))
                         if r["felicitas_id"].endswith("0")
                         and any(hu_chamber.substantive(k) for k in r["kinds"])]
        state = cs.read_state(conn, "hu", "43/39")[1]
        self.assertEqual(state, "partial" if untranscribed else "read")
        if untranscribed:
            return
        # a second run asks only for the list
        run2 = cs.Run("hu", conn, FakeClient(), "2026-11-15", "2026-11-02", drain.Budget(600),
                      cs.load_taxonomies("hu"), log=lambda *a: None)
        hu_chamber.felicitas_speeches(run2)
        self.assertFalse(any(hf.SPEECH_QUERY in u for u, _ in run2.client.posts))



class Captcha(unittest.TestCase):
    def test_nothing_more_is_asked_after_a_captcha(self):
        class Walled(FakeClient):
            def post_json(self, url, body, feed, slug):
                self.posts.append((url, json.loads(body)))
                return json.loads("\n<!DOCTYPE html><title>CAPTCHA Ellen</title>")
        site = hf.FelicitasRecord(Walled())
        for _ in range(3):
            with self.assertRaises(hf.Challenged):
                site.speeches("2014-05-06", "2018-05-07", term=40)
        self.assertEqual(len(site.client.posts), 1)
        conn = db.init_db(sqlite3.connect(":memory:"))
        lines = []
        run = cs.Run("hu", conn, Walled(), "2026-11-15", "2026-11-02", drain.Budget(600),
                     cs.load_taxonomies("hu"), log=lines.append)
        hu_chamber.felicitas_speeches(run)
        self.assertEqual(run.gaps, 1)
        self.assertTrue(any(cs.SOURCE_DOWN in x for x in lines))

    def test_the_w_apis_captcha_leaves_the_public_pages_alone(self):
        from unittest import mock
        conn = db.init_db(sqlite3.connect(":memory:"))
        run = cs.Run("hu", conn, FakeClient(), "2026-11-15", "2026-11-02", drain.Budget(600),
                     cs.load_taxonomies("hu"), log=lambda *a: None)
        why = hu_chamber.hu_wapi.is_blocked(b"<html><title>CAPTCHA</title>")
        with mock.patch.object(hu_chamber.hu_wapi, "Wapi") as wapi:
            wapi.return_value.token = "t"
            wapi.return_value.get.side_effect = hu_chamber.hu_wapi.Blocked(why)
            hu_chamber.speeches(run)
        self.assertEqual((run.client.posts, run.gaps), ([], 1))


class NotTranscribed(unittest.TestCase):
    def test_a_speech_without_its_text_yet_leaves_the_day_part_read(self):
        class Late(FakeClient):
            def post_json(self, url, body, feed, slug):
                if hf.SPEECH_QUERY in url and json.loads(body)["pId"].endswith("c"):
                    self.posts.append((url, json.loads(body)))
                    return empty()
                return FakeClient.post_json(self, url, body, feed, slug)
        conn = db.init_db(sqlite3.connect(":memory:"))
        run = cs.Run("hu", conn, Late(), "2026-11-15", "2026-11-02", drain.Budget(600),
                     cs.load_taxonomies("hu"), log=lambda *a: None)
        hu_chamber.felicitas_speeches(run)
        self.assertEqual(cs.read_state(conn, "hu", "43/39")[1], "partial")
        self.assertNotEqual(cs.read_state(conn, "hu", "43/39#10")[1], "read")
        run2 = cs.Run("hu", conn, FakeClient(), "2026-11-15", "2026-11-02", drain.Budget(600),
                      cs.load_taxonomies("hu"), log=lambda *a: None)
        hu_chamber.felicitas_speeches(run2)
        self.assertEqual(len([u for u, _ in run2.client.posts if hf.SPEECH_QUERY in u]), 1)
        self.assertEqual(cs.read_state(conn, "hu", "43/39")[1], "read")


if __name__ == "__main__":
    unittest.main()
