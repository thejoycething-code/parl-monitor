"""UPR answers filled from UPR Info's database (tools/upr_info_answers.py)."""

import json
import os
import sqlite3
import sys
import urllib.parse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src import db  # noqa: E402
import upr_info_answers as tool  # noqa: E402


def rec(title, words, response):
    meta = {"recommendation": [{"value": words}]}
    if response:
        meta["response"] = [{"label": response}]
    return {"title": title, "metadata": meta}


STATES = {"rows": [{"title": "Malta", "sharedId": "mt"},
                   {"title": "United Kingdom of Great Britain and Northern Ireland", "sharedId": "uk"},
                   {"title": "Korea, Republic of", "sharedId": "kr"},
                   {"title": "Lao People's Democratic Republic", "sharedId": "la"},
                   {"title": "Türkiye", "sharedId": "tr"}]}
RECS = {
    "mt": [rec("123.109", "Decriminalize abortion in all cases", "Noted"),
           rec("123.110", "Ratify the Istanbul Convention", "Supported"),
           rec("110.1", "Protect the family", "Supported"),
           rec("N/A", "Consider exceptions from the general prohibition of abortion", "Noted")],
    "uk": [rec("134.17", "Ensure that the law governing access to abortion in Northern Ireland complies", "Noted")],
    "tr": [rec("N/A", "Remove restrictions on freedom of expression under article 26", "Noted"),
           rec("N/A", "Remove restrictions on freedom of expression under article 26", "Supported")],
}


class FakeClient:
    def __init__(self):
        self.urls = []

    def get_json(self, url, feed, slug, timeout=None, archive=True):
        self.urls.append(url)
        q = dict(urllib.parse.parse_qsl(urllib.parse.urlparse(url).query))
        if json.loads(q["types"]) == [tool.STATE_TEMPLATE]:
            return STATES
        sid = json.loads(q["filters"])["state_under_review"]["values"][0]
        rows = RECS.get(sid, [])[int(q.get("from", 0)):]
        return {"rows": rows, "totalRows": len(RECS.get(sid, []))}


def store(rows):
    conn = db.init_db(sqlite3.connect(":memory:"))
    for symbol, reviewed, number, words, status in rows:
        conn.execute("INSERT INTO un_upr_recs (rec_id, symbol, session, reviewed, number, words, status,"
                     " first_seen, last_seen) VALUES (?,?,?,?,?,?,?,?,?)",
                     ("{0}#{1}".format(symbol, number), symbol, 56, reviewed, number, words, status,
                      "2026-12-18", "2026-12-18"))
    conn.commit()
    return conn


def status(conn, rec_id):
    return conn.execute("SELECT status FROM un_upr_recs WHERE rec_id=?", (rec_id,)).fetchone()[0]


def test_names_match_the_reports_spelling():
    index = {tool.norm_name(r["title"]): r["sharedId"] for r in STATES["rows"]}
    assert tool.find_state("Republic of Korea", index) == "kr"
    assert tool.find_state("Lao People\u2019s Democratic Republic", index) == "la"
    assert tool.find_state("Turkey", index) == "tr"
    assert tool.find_state("United Kingdom of Great Britain and Northern", index) == "uk"
    assert tool.find_state("Atlantis", index) is None


def test_fills_examined_by_number_and_words_only():
    conn = store([
        ("A/HRC/56/17", "Malta", "123.109", "Decriminalize abortion in all cases", "examined"),
        ("A/HRC/56/17", "Malta", "123.110", "Legalize same-sex marriage", "examined"),      # number, other words
        ("A/HRC/56/17", "Malta", "123.111", "Protect the family", "supported"),              # read from addendum
        ("A/HRC/24/9", "Malta", "88.4", "Consider exceptions from the general prohibition of abortion and remove", None),
        ("A/HRC/36/9", "United Kingdom of Great Britain and Northern", "134.170",
         "Ensure that the law governing access to abortion in Northern Ireland complies with", "examined"),
        ("A/HRC/29/15", "Turkey", "150.38", "Remove restrictions on freedom of expression under article 26 of the", "examined"),
    ])
    asked, filled, gaps = tool.run(conn, FakeClient(), "2026-12-24", log=lambda *a: None)
    assert asked == 5 and filled == 3
    assert status(conn, "A/HRC/56/17#123.109") == "noted"
    assert status(conn, "A/HRC/56/17#123.110") == "examined"
    assert status(conn, "A/HRC/56/17#123.111") == "supported"
    assert status(conn, "A/HRC/24/9#88.4") == "noted"                 # earlier cycle: words alone
    assert status(conn, "A/HRC/36/9#134.170") == "noted"              # title lost its trailing zero
    assert status(conn, "A/HRC/29/15#150.38") == "examined"           # two answers for those words: none
    assert sorted(gaps) == ["A/HRC/29/15: 1 recommendation(s) with no answer in the addendum or UPR Info",
                            "A/HRC/56/17: 1 recommendation(s) with no answer in the addendum or UPR Info"]


def test_accepted_in_part_and_dry_run():
    RECS["kr"] = [rec("90.1", "Abolish the crime of abortion in all cases", "Accepted in Part")]
    conn = store([("A/HRC/53/11", "Republic of Korea", "90.1", "Abolish the crime of abortion in all cases", "examined")])
    tool.run(conn, FakeClient(), "2026-12-24", dry_run=True, log=lambda *a: None)
    assert status(conn, "A/HRC/53/11#90.1") == "examined"
    tool.run(conn, FakeClient(), "2026-12-24", log=lambda *a: None)
    assert status(conn, "A/HRC/53/11#90.1") == "partly supported"


def test_nothing_waiting_asks_nothing():
    client = FakeClient()
    conn = store([("A/HRC/56/17", "Malta", "123.109", "x", "noted")])
    assert tool.run(conn, client, "2026-12-24", log=lambda *a: None) == (0, 0, [])
    assert client.urls == []
