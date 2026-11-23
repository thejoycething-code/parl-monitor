"""Supporters per seat, drafted asks and target outcomes (Chris, 22 November 2026: "build 1, 2, 3")."""
import datetime
import csv
import json
import os
import sqlite3
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "tools")]

import pressure_map as pm  # noqa: E402
import target_asks as ta_tool  # noqa: E402
from src import db, mp_brief, target_asks, target_outcomes  # noqa: E402

TODAY = datetime.date(2026, 11, 22)
TIA = "Terminally Ill Adults (End of Life) Bill"


def vote(day, verdict, word="Aye", stage="Second Reading"):
    return {"d": day, "bill": TIA, "stage": stage, "word": word, "party": "Lab", "v": verdict, "auto": False,
            "reb": False, "u": None, "a": [2]}


def person(key, name, seat, votes, words=None, supporters=None):
    return {"key": str(key), "name": name, "party": "Labour", "seat": seat, "votes": votes, "words": words or {},
            "said": [], "on_record": [], "supporters": supporters, "campaigned": False}


SWING_A = person(101, "Sam Swing", "Northtown", [vote("2025-06-20", "bad"), vote("2025-06-13", "bad", stage="Report"),
                                                 vote("2024-11-29", "good", "No")],
                 {2: [(datetime.date(2025, 5, 1), 2, {"date": "2025-05-01", "kind": "debate", "ref": "hansard:1",
                                                      "line": "Spoke: palliative care first", "stance": 2})]},
                 supporters=40)
SWING_B = person(102, "Bo Swing", "Southtown", [vote("2025-06-20", "bad"), vote("2024-11-29", "good", "No")],
                 supporters=900)
CHAMBERS = [{"slug": "mps", "people": [SWING_A, SWING_B]}]


def store():
    conn = sqlite3.connect(":memory:")
    conn.executescript(db.SCHEMA)
    conn.execute("INSERT INTO bills_board (bill_id, title, house, stage, next_key_date, areas, status) "
                 "VALUES (4157, ?, 'Commons', '2nd reading', '2026-12-05', '2', 'live')", (TIA,))
    return conn


class PressureMapTests(unittest.TestCase):
    def test_postcodes_are_normalised_and_counted_from_one_column(self):
        self.assertEqual(pm.norm_postcode(" sw1a1aa "), "SW1A 1AA")
        self.assertIsNone(pm.norm_postcode("not a postcode"))
        d = tempfile.mkdtemp()
        path = os.path.join(d, "x.csv")
        with open(path, "w") as fh:
            fh.write("Email,Post Code\na@x,SW1A 1AA\nb@x,sw1a1aa\nc@x,\n")
        self.assertEqual(pm.read_postcodes(path), {"SW1A 1AA": 2})

    def test_an_iterable_geolocations_column_gives_only_the_newest_uk_postcode(self):
        geo = json.dumps([{"city": "Leeds", "country": "GB", "postalCode": "ls1 4ap", "date": "2025-01-01"},
                          {"city": "Hull", "country": "GB", "postalCode": "HU1 1AA", "date": "2026-03-01"},
                          {"city": "Paris", "country": "FR", "postalCode": "75001", "date": "2026-09-01"}])
        self.assertEqual(pm.cell_postcode(geo), "HU1 1AA")
        self.assertEqual(pm.cell_postcode(json.dumps({"country": "United Kingdom", "postalCode": "M1 1AE"})),
                         "M1 1AE")
        self.assertIsNone(pm.cell_postcode(json.dumps([{"country": "FR", "postalCode": "75001"}])))
        self.assertIsNone(pm.cell_postcode("[not json"))
        path = os.path.join(tempfile.mkdtemp(), "it.csv")
        with open(path, "w", newline="") as fh:
            w = csv.writer(fh)
            w.writerow(["email", "geolocations"])
            w.writerow(["a@x.org", geo])
            w.writerow(["b@x.org", ""])
        self.assertEqual(pm.read_many([path])[0], {"HU1 1AA": 1})

    def test_lookup_sends_bare_postcodes_and_archives_nothing(self):
        calls = []

        class Client:
            def post_json(self, url, body, feed, slug, archive=True):
                calls.append((url, json.loads(body), archive))
                return {"result": [{"query": "SW1A 1AA", "result": {"parliamentary_constituency_2024":
                                                                     "Cities of London and Westminster"}},
                                   {"query": "ZZ1 1ZZ", "result": None}]}
        seats = pm.lookup(Client(), {"SW1A 1AA": 7, "ZZ1 1ZZ": 1})
        self.assertEqual(calls[0][1], {"postcodes": ["SW1A 1AA", "ZZ1 1ZZ"]})
        self.assertFalse(calls[0][2])
        self.assertEqual(pm.by_seat({"SW1A 1AA": 7, "ZZ1 1ZZ": 1}, seats),
                         ({"Cities of London and Westminster": 7}, 1))

    def test_small_counts_are_written_as_zero_and_read_back_by_seat(self):
        path = os.path.join(tempfile.mkdtemp(), "s.csv")
        pm.store({"Ynys Môn": 3, "St. Albans": 120}, "test", "2026-11-22", path)
        got = pm.supporters(path)
        self.assertEqual(got[pm.norm_seat("Ynys Mon")], 0)
        self.assertEqual(got[pm.norm_seat("St Albans")], 120)

    def test_an_export_inside_the_repo_is_refused(self):
        self.assertTrue(pm.inside_repo(os.path.join(ROOT, "data", "x.csv")))
        self.assertEqual(pm.main(["--import", os.path.join(ROOT, "data", "x.csv")]), 1)

    def test_several_files_count_each_person_once_by_email(self):
        d = tempfile.mkdtemp()
        a, b, c = (os.path.join(d, n) for n in ("a.csv", "b.csv", "c.csv"))
        with open(a, "w") as fh:
            fh.write("Email,Postcode\nX@x.org,SW1A 1AA\ny@x.org,SW1A 1AA\nx@x.org ,SW1A 1AA\n")
        with open(b, "w") as fh:
            fh.write("email,Post Code\nx@x.org,SW1A1AA\nz@x.org,M1 1AE\n")
        with open(c, "w") as fh:
            fh.write("Postcode\nM1 1AE\n")
        counts, no_mail = pm.read_many([a, b, c])
        self.assertEqual(counts, {"SW1A 1AA": 2, "M1 1AE": 2})          # x once, y, z, and c's one row
        self.assertEqual(no_mail, ["c.csv"])
        calls = []
        orig = pm.lookup
        pm.lookup = lambda client, counts: calls.append(dict(counts)) or {}
        try:
            out = os.path.join(d, "out.csv")
            self.assertEqual(pm.main(["--import", a, b, "--out", out]), 0)
        finally:
            pm.lookup = orig
        self.assertEqual(calls, [{"SW1A 1AA": 2, "M1 1AE": 1}])
        self.assertNotIn("x.org", open(out).read())

    def test_marketable_is_membership_of_the_marketable_export_by_email(self):
        d = tempfile.mkdtemp()
        path, mark = os.path.join(d, "uk.csv"), os.path.join(d, "mk.csv")
        geo = lambda pc: json.dumps({"country": "GB", "postalCode": pc})
        with open(path, "w", newline="") as fh:
            w = csv.writer(fh)
            w.writerow(["email", "geolocations"])
            w.writerow(["a@x.org", geo("SW1A 1AA")])
            w.writerow(["b@x.org", geo("SW1A 1AA")])
            w.writerow(["c@x.org", geo("M1 1AE")])
            w.writerow(["A@x.org ", geo("M1 1AE")])                   # a again: counted once
        with open(mark, "w") as fh:
            fh.write("email\n a@X.org\nz@x.org\n")                 # z: marketable but not in the UK file
        mk = {}
        counts, _ = pm.read_many([path], None, mk, [mark])
        self.assertEqual(counts, {"SW1A 1AA": 2, "M1 1AE": 1})
        self.assertEqual(mk, {"SW1A 1AA": 1, "M1 1AE": 0})
        seats = {"SW1A 1AA": "Cities of London and Westminster", "M1 1AE": "Manchester Central"}
        orig = pm.lookup
        pm.lookup = lambda client, counts: seats
        try:
            per_seat, missed, marketable, people = pm.count_seats([path], log=lambda *_: None, client=object(),
                                                          mark_paths=[mark])
            self.assertIsNone(pm.count_seats([path], log=lambda *_: None, client=object())[2])
        finally:
            pm.lookup = orig
        self.assertEqual(marketable, {"Cities of London and Westminster": 1, "Manchester Central": 0})
        out = os.path.join(d, "out.csv")
        pm.lookup = lambda client, counts: seats
        try:
            self.assertEqual(pm.main(["--import", path, "--marketable", mark, "--out", out]), 0)
        finally:
            pm.lookup = orig
        self.assertNotIn("x.org", open(out).read())

    def test_projection_shares_out_the_unplaced_in_proportion_and_adds_up(self):
        got = pm.project({"A": 600, "B": 300, "C": 100}, 1300)
        self.assertEqual(got, {"A": 780, "B": 390, "C": 130})
        got = pm.project({"A": 1, "B": 1, "C": 1}, 4)                 # remainders: whole people, exact total
        self.assertEqual(sum(got.values()), 4)
        self.assertEqual(pm.project({"A": 5}, None), {"A": 5})
        self.assertEqual(pm.project({"A": 5}, 3), {"A": 5})             # never shrinks the counted

    def test_people_without_a_postcode_count_towards_the_totals(self):
        d = tempfile.mkdtemp()
        path, mark = os.path.join(d, "uk.csv"), os.path.join(d, "mk.csv")
        with open(path, "w", newline="") as fh:
            w = csv.writer(fh)
            w.writerow(["email", "geolocations"])
            w.writerow(["a@x.org", json.dumps({"country": "GB", "postalCode": "SW1A 1AA"})])
            w.writerow(["b@x.org", ""])                                  # no postcode, marketable
            w.writerow(["c@x.org", ""])                                  # no postcode, not
            w.writerow(["a@x.org", ""])                                  # a again
        with open(mark, "w") as fh:
            fh.write("email\na@x.org\nb@x.org\n")
        people = {}
        counts, _ = pm.read_many([path], None, {}, [mark], people)
        self.assertEqual(counts, {"SW1A 1AA": 1})
        self.assertEqual(people, {"all": 3, "marketable": 2})
        out = os.path.join(d, "s.csv")
        pm.store({"Hull East": 600, "Leeds Central": 300}, "t", "2026-11-28", out,
                 {"Hull East": 100, "Leeds Central": 50}, {"all": 1200, "marketable": 180})
        got = pm.split(out)
        self.assertEqual(got[pm.norm_seat("Hull East")], (800, 120, 680, True))
        self.assertEqual(got[pm.norm_seat("Leeds Central")], (400, 60, 340, True))
        self.assertEqual(pm.supporters(out)[pm.norm_seat("Hull East")], 600)     # briefs keep the counted

    def test_the_split_keeps_small_parts_hidden_and_unknown_marketable_blank(self):
        path = os.path.join(tempfile.mkdtemp(), "s.csv")
        pm.store({"Hull East": 400, "Leeds Central": 300, "Ynys Môn": 3}, "t", "2026-11-28", path,
                 {"Hull East": 397, "Leeds Central": 2, "Ynys Môn": 3})
        got = pm.split(path)
        self.assertEqual(got[pm.norm_seat("Hull East")], (400, 397, 0, False))       # 3 not marketable: hidden
        self.assertEqual(got[pm.norm_seat("Leeds Central")], (300, 0, 300, False))
        self.assertEqual(got[pm.norm_seat("Ynys Mon")], (0, 0, 0, False))
        self.assertEqual(pm.supporters(path)[pm.norm_seat("Hull East")], 400)
        pm.store({"Hull East": 400}, "t", "2026-11-28", path)
        self.assertEqual(pm.split(path)[pm.norm_seat("Hull East")], (400, None, None, False))

    def test_a_missing_export_is_a_plain_error_not_a_traceback(self):
        self.assertEqual(pm.main(["--import", "/no/such/export.csv"]), 1)

    def test_supporters_break_ties_and_show_in_the_list(self):
        bill = mp_brief.live_bills(store())[0]
        persuadable, _ = mp_brief.rank(bill, [SWING_A, SWING_B], TODAY)
        self.assertEqual(persuadable[1][1]["name"], "Bo Swing")      # Sam has more openings
        md = mp_brief.targets(bill, [SWING_A, SWING_B], TODAY, asks={101: "ask draft"})
        self.assertIn("| Our supporters |", md)
        self.assertIn("| 900 |", md)
        self.assertIn("ask draft", md)


class SinnFeinAndExtentTests(unittest.TestCase):
    def test_sinn_fein_mps_are_left_out_and_counted(self):
        bill = mp_brief.live_bills(store())[0]
        sf = dict(SWING_B, key="103", name="Abs Tentionist", party="Sinn Féin", supporters=5000)
        persuadable, allies = mp_brief.rank(bill, [SWING_A, sf], TODAY)
        self.assertNotIn("Abs Tentionist", [p["name"] for _s, p, *_ in persuadable + allies])
        self.assertIn("Sinn Féin's 1 MP(s) are left out", mp_brief.targets(bill, [SWING_A, sf], TODAY))

    def test_extent_comes_from_the_file_then_the_title(self):
        path = os.path.join(tempfile.mkdtemp(), "e.yaml")
        with open(path, "w") as fh:
            fh.write("extent:\n  4157: England and Wales\n")
        self.assertEqual(mp_brief.bill_extent(4157, TIA, path), "England and Wales")
        self.assertEqual(mp_brief.bill_extent(4277, "Registration of Stillbirths (England and Wales) Bill", path),
                         "England and Wales")
        self.assertIsNone(mp_brief.bill_extent(9, "Health Bill", path))
        self.assertIn("must not say it would", mp_brief.extent_note("England and Wales"))
        bill = dict(mp_brief.live_bills(store())[0], extent="England and Wales")
        self.assertIn("Extends to England and Wales only", mp_brief.targets(bill, [SWING_A], TODAY))
        self.assertIn("- where the bill applies: Extends to England and Wales only",
                      "\n".join(target_asks.context(bill, SWING_A, [])))


class AskTests(unittest.TestCase):
    def test_round_trip_through_the_queue(self):
        conn = store()
        path = os.path.join(tempfile.mkdtemp(), "q.md")
        orig = ta_tool.uk_chambers
        ta_tool.uk_chambers = lambda conn, today, site: CHAMBERS
        try:
            self.assertEqual(ta_tool.queue_out(conn, path, "2026-11-22", 5, None, log=lambda *_: None), 2)
        finally:
            ta_tool.uk_chambers = orig
        text = open(path).read()
        self.assertIn("our position on the bill: we oppose it", text)    # No at Second Reading was with us
        self.assertIn("Spoke: palliative care first", text)
        text = text.replace("### item: 4157 || 101\n", "### item: 4157 || 101\n", 1)
        parts = text.split("(write the ask here)")
        text = parts[0] + "Subject: Palliative care first\n\nDear Sam Swing, ...\n\nCitizenGO UK" + parts[1] + "SKIP" + parts[2]
        with open(path, "w") as fh:
            fh.write(text)
        lines = []
        self.assertEqual(ta_tool.queue_in(conn, path, "2026-11-22", log=lines.append), 1)
        self.assertIn("session queue: 1 item(s) scored", lines)
        self.assertIn("1 skipped", lines[-1])
        self.assertEqual(target_outcomes.ask_status(conn), {4157: {101: "ask draft"}})
        pages = target_asks.pages(conn, CHAMBERS)
        self.assertIn("## Sam Swing (draft, Northtown)", pages[4157])
        # a rejected ask is never drafted again
        conn.execute("UPDATE target_asks SET status = 'rejected'")
        left = target_asks.pending(conn, CHAMBERS, TODAY, 10)
        self.assertEqual([p["key"] for _b, p, _o in left], ["102"])

    def test_em_dashes_and_long_drafts_are_refused(self):
        path = os.path.join(tempfile.mkdtemp(), "q.md")
        with open(path, "w") as fh:
            fh.write(ta_tool.QUEUE_MARKER + "\n### item: 1 || 2\nASK:\nHello — there\nEND ASK\n"
                     "### item: 1 || 3\nASK:\n" + "word " * 300 + "\nEND ASK\n")
        got, _skip, refused, _blank = ta_tool.read_queue(path)
        self.assertEqual(got, {})
        self.assertEqual(len(refused), 2)


class OutcomeTests(unittest.TestCase):
    def test_a_snapshot_is_marked_by_the_next_division(self):
        conn = store()
        target_outcomes.snapshot(conn, CHAMBERS, datetime.date(2026, 9, 1), log=lambda *_: None)
        self.assertEqual(target_outcomes.snapshot(conn, CHAMBERS, datetime.date(2026, 9, 3), log=lambda *_: None), 0)
        conn.execute("INSERT INTO uk_bill_divisions (division_id, bill_id, date, title, seen) "
                     "VALUES (2428, 4157, '2026-09-11', 'Second Reading', '2026-09-12')")
        conn.executemany("INSERT INTO mp_events (member_id, date, kind, ref, line, areas) VALUES (?, ?, 'vote', ?, '', '[2]')",
                         [(101, "2026-09-11", "div:c2428:no"), (102, "2026-09-11", "div:c2428:aye")])
        conn.executemany("INSERT INTO stance (ref, stance) VALUES (?, ?)", [("div:c2428:no", 2), ("div:c2428:aye", -2)])
        rows = target_outcomes.marked(conn)
        self.assertEqual({(r["member_id"], r["with_us"]) for r in rows}, {(101, True), (102, False)})
        md = target_outcomes.report(conn)
        self.assertIn("| 2026-09-11 | Second Reading | 2 | 1 |", md)
        self.assertEqual(target_outcomes.learned_weights(conn), {})           # too few to learn
        orig = target_outcomes.MIN_N
        target_outcomes.MIN_N = 1
        try:
            w = target_outcomes.learned_weights(conn)
        finally:
            target_outcomes.MIN_N = orig
        self.assertEqual(w["said-with"], mp_brief.WEIGHTS["said-with"] * 2)  # Sam's opening: 100% vs 50%


if __name__ == "__main__":
    unittest.main()
