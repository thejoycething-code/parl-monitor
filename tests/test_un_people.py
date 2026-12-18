"""UN missions, diplomats and envoys' careers (18 December 2026)."""

import datetime
import os
import sqlite3
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db, un_people as up, un_profiles  # noqa: E402

BLUEBOOK = {
    "countries": [
        {"MC_Entity": "RUSSIAN FEDERATION", "MC_EntityBB": "Russian Federation", "MC_EntityLong": "Russian Federation",
         "MC_MembershipDate": "10/24/1945", "MC_Category": "1", "MC_Telephone": "212-861-4900",
         "MC_eMail": "press@russiaun.ru", "MC_Address": "Permanent Mission\r\n136 East 67th Street"},
        {"MC_Entity": "HOLY SEE", "MC_EntityBB": "Holy See", "MC_Category": "2"},
        {"MC_Entity": "AFRICAN UNION", "MC_EntityBB": "African Union", "MC_Category": "4"}],
    "bluebooks": [
        {"BB_RefId": "d1", "BB_Mission": "RUSSIAN FEDERATION", "BB_Title": "H.E. Mr.", "BB_FirstName": "Vassily A.",
         "BB_LastName": "Nebenzia", "BB_Dipl_Rank_Display": "Ambassador Extraordinary and Plenipotentiary",
         "BB_Function": "Permanent Representative", "BB_Position": 1, "BB_NameOrder": True,
         "BB_Appointment": "2017-07-26T05:00:00.000Z", "BB_Cred_Presented": "2017-07-28T04:00:00.000Z",
         "BB_PhnNumber": "212-861-4900", "BB_Email": "pr@russiaun.ru", "BB_Spouse": "Mrs. Private Person"},
        {"BB_RefId": "d2", "BB_Mission": "RUSSIAN FEDERATION", "BB_Title": "Mr.", "BB_FirstName": "Dmitry",
         "BB_LastName": "Kuzmin*", "BB_Dipl_Rank_Display": "Counsellor", "BB_Function": "", "BB_Position": 5,
         "BB_NameOrder": True, "BB_Appointment": "2020-01-01T05:00:00.000Z"}],
}


def _conn():
    return db.init_db(sqlite3.connect(":memory:"))


def test_bluebook_keeps_contacts_but_never_the_spouse():
    conn = _conn()
    assert up.store_bluebook(conn, BLUEBOOK, "2026-12-18") == (3, 2)
    row = conn.execute("SELECT name, phone, email, appointed, credentials FROM un_diplomats "
                       "WHERE diplomat_id='d1'").fetchone()
    assert row == ("Vassily A. Nebenzia", "212-861-4900", "pr@russiaun.ru", "2017-07-26", "2017-07-28")
    assert "Private" not in repr(conn.execute("SELECT * FROM un_diplomats").fetchall())
    assert conn.execute("SELECT last_name FROM un_diplomats WHERE diplomat_id='d2'").fetchone() == ("Kuzmin",)
    assert conn.execute("SELECT member_since FROM un_missions WHERE mission='RUSSIAN FEDERATION'").fetchone() == (
        "1945-10-24",)
    # An older copy never overwrites what a newer one says, only widens the dates.
    up.store_bluebook(conn, {"countries": [], "bluebooks": [dict(BLUEBOOK["bluebooks"][1], BB_Function="Adviser")]},
                      "2021-01-01")
    assert conn.execute("SELECT function, first_seen, last_seen FROM un_diplomats WHERE diplomat_id='d2'").fetchone() == (
        None, "2021-01-01", "2026-12-18")


def _b(**kv):
    return {k: {"value": v} for k, v in kv.items()}


def test_envoys_match_one_to_one_across_transliterations():
    env = up.envoys([_b(p="http://www.wikidata.org/entity/Q1000053", pLabel="Vasily Nebenzya",
                        posLabel="Permanent Representative of Russia to the United Nations", start="2017-07-27T00:00:00Z"),
                     _b(p="http://www.wikidata.org/entity/Q2", pLabel="Someone Else",
                        posLabel="Permanent Representative of Russia to the United Nations")])
    assert env["Q1000053"]["posts"] == [("Russia", "2017-07-27", None)]
    rows = [{"diplomat_id": "d1", "mission": "RUSSIAN FEDERATION", "first_name": "Vassily A.",
             "last_name": "Nebenzia", "name": "Vassily A. Nebenzia"}]
    assert up.match_envoys(rows, env, {"RUSSIAN FEDERATION": ("Russian Federation", "")}) == {"d1": "Q1000053"}
    # Another state's envoy of the same name is not them.
    env2 = {"Q9": {"name": "Vasily Nebenzya", "posts": [("Spain", None, None)]}}
    assert up.match_envoys(rows, env2, {"RUSSIAN FEDERATION": ("Russian Federation", "")}) == {}


def test_careers_keep_only_political_spouses_and_newest_first():
    car = up.careers([
        _b(p="http://www.wikidata.org/entity/Q1", pLabel="A B", posLabel="Minister of Foreign Affairs",
           start="2015-01-01T00:00:00Z", sp="http://www.wikidata.org/entity/Q7", spLabel="C B"),
        _b(p="http://www.wikidata.org/entity/Q1", pLabel="A B", posLabel="member of parliament",
           start="2005-01-01T00:00:00Z")])
    assert [x[0] for x in car["Q1"]["positions"]] == ["Minister of Foreign Affairs", "member of parliament"]
    assert car["Q1"]["spouses"] == [["Q7", "C B"]]


def test_speakers_link_only_to_the_one_diplomat_with_that_surname():
    rows = [{"diplomat_id": "d1", "mission": "RUSSIAN FEDERATION", "first_name": "Vassily", "last_name": "Nebenzia",
             "name": "Vassily Nebenzia"},
            {"diplomat_id": "d3", "mission": "CHINA", "first_name": "Kaili", "last_name": "Yu", "name": "Yu Kaili"},
            {"diplomat_id": "d4", "mission": "CHINA", "first_name": "Bo", "last_name": "Yu", "name": "Yu Bo"}]
    got = up.link_speakers([("s1", "Mr. Nebenzia", "Russian Federation"), ("s2", "Ms. Yu Kaili", "China"),
                            ("s3", "The President", None), ("s4", "Mr. Nebenzia", "Spain")],
                           rows, {"RUSSIAN FEDERATION": ("Russian Federation", ""), "CHINA": ("China", "")})
    assert got == {"s1": "d1", "s2": "d3"}


def test_pick_candidate_needs_one_human_of_that_state():
    d = {"mission": "MALTA", "first_name": "Vanessa", "last_name": "Frazier"}
    rows = [_b(p="http://www.wikidata.org/entity/Q1", pLabel="Vanessa Frazier", citLabel="Malta"),
            _b(p="http://www.wikidata.org/entity/Q2", pLabel="Vanessa Frazier", citLabel="United States")]
    assert up.pick_candidate(d, rows, {"MALTA": ("Malta", "")}) == "Q1"
    rows.append(_b(p="http://www.wikidata.org/entity/Q3", pLabel="Vanessa Frazier", citLabel="Malta"))
    assert up.pick_candidate(d, rows, {"MALTA": ("Malta", "")}) is None


def test_pages_build(tmp_path):
    conn = _conn()
    up.store_bluebook(conn, BLUEBOOK, "2026-12-18")
    conn.execute("UPDATE un_diplomats SET qid='Q1000053' WHERE diplomat_id='d1'")
    up.store_people(conn, {"Q1000053": {"name": "Vasily Nebenzya", "posts": [("Russia", "2017-07-27", None)]}},
                    {"Q1000053": {"name": "Vasily Nebenzya", "description": "Russian diplomat", "born": "1962-02-26",
                                  "positions": [["Permanent Representative of Russia to the United Nations",
                                                 "2017-07-27", None, None]], "spouses": []}}, "2026-12-18")
    conn.execute("INSERT INTO un_speeches (speech_id, symbol, body, date, speaker, state, words, areas, url, "
                 "first_seen, last_seen) VALUES ('A/77/PV.1#2','A/77/PV.1','General Assembly','2022-12-16',"
                 "'Mr. Nebenzia','Russian Federation','No to safe abortion.','[1]','u','x','x')")
    done = un_profiles.write(str(tmp_path), conn, datetime.date(2026, 12, 18))
    assert done == {"states": 2, "people": 1, "linked to their parliament": 0}
    page = (tmp_path / "un" / "people" / "Q1000053.html").read_text()
    assert "No to safe abortion." in page and "pr@russiaun.ru" in page and "1962" in page
    state = (tmp_path / "un" / "states" / "russian-federation.html").read_text()
    assert "Vassily A. Nebenzia" in state and "Kuzmin" in state and "Private" not in state
