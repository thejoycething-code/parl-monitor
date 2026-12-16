"""The Dominican Senate's vote board read from sitting videos
(tools/do_senate_boards.py, 10 December 2026). Fixtures: bar strips of three
22 July 2026 boards, a mid-vote board and a non-board frame, at 480x270
(tests/fixtures/do/senate/boards/), and the 28 boards of that day as read for
PR 956. No network, no video."""
import copy
import gzip
import json
import os
import shutil
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db, do_store  # noqa: E402
from src import do_senate_actas as sa  # noqa: E402
from tools import do_senate_actas as tool  # noqa: E402
from tools import do_senate_boards as B  # noqa: E402

FIX = os.path.join(ROOT, "tests", "fixtures", "do", "senate")
BFX = os.path.join(FIX, "boards")


def frame(name, layout=0):
    """A 480x270 frame holding the fixture's bar strips (black elsewhere)."""
    with gzip.open(os.path.join(BFX, name + ".strips.gz")) as fh:
        strips = fh.read()
    raw = bytearray(B.W * B.H * 3)
    row = B.W * 3
    for k, y in enumerate(B.LAYOUTS[layout]["ys"]):
        y0 = round(y * B.W / B.REF_W) - 2
        raw[y0 * row:(y0 + 5) * row] = strips[k * 5 * row:(k + 1) * 5 * row]
    return bytes(raw)


def july_boards():
    with open(os.path.join(BFX, "2026-07-22-tiles.json"), encoding="utf-8") as fh:
        return [(b["t"], b["tiles"]) for b in json.load(fh)["boards"]]


def acta(stem):
    with open(os.path.join(FIX, stem + ".txt"), encoding="utf-8") as fh:
        return sa.parse(fh.read())


class FrameTest(unittest.TestCase):
    def test_the_bars_read_as_on_22_july(self):
        self.assertEqual(B.tiles(frame("0127-002")), "G.GG..GGG.GGGGGGGGGGGGGGGGGGRRRG")
        self.assertEqual(B.tiles(frame("0126-001")), "G.G...GG..GG.R.GGGGG..GGG..GRGR.")
        # the interpreter's box covers the last tile: unreadable, never a position
        self.assertEqual(B.tiles(frame("0126-002")), "G.G...GG..GG.G.GGGGG..GGG..GYYR?")

    def test_a_board_is_told_from_any_other_frame(self):
        self.assertTrue(B.is_grid(B.tiles(frame("0127-002"))))
        self.assertTrue(B.is_grid(B.tiles(frame("0127-002-mid-vote"))))
        self.assertIn("Y", B.tiles(frame("0127-002-mid-vote")))
        self.assertFalse(B.is_grid(B.tiles(frame("not-a-board"))))

    def test_the_design_of_august_2026_is_read_too(self):
        raw = frame("0130-new-design", layout=1)
        self.assertFalse(B.is_grid(B.tiles(raw)))
        self.assertEqual(B.board_of(raw), ("GYGG..YGGGYY..GGGYGGGGR.G.G.GYGY", 1))
        self.assertEqual(B.board_of(frame("0127-002"))[1], 0)
        self.assertEqual(B.board_of(frame("not-a-board"))[1], 0)

    def test_the_board_pushed_up_the_frame_is_read_too(self):
        """23 April 2026, 108/003: 19 Sí in and four senators still to press."""
        raw = frame("0108-higher", layout=2)
        self.assertFalse(B.is_grid(B.tiles(raw)))
        self.assertEqual(B.board_of(raw), ("GGGG.GG.YGY.GG..G.GGGY.GGGGYG.G.", 2))

    def test_the_board_as_it_closed_is_the_last_grid_frame_of_a_run(self):
        mid, done, other = frame("0127-002-mid-vote"), frame("0127-002"), frame("not-a-board")

        def source(path, start=None, length=None, fps=None, keyframes=False):
            seq = [(100, other), (110, mid), (112, mid), (114, done), (116, other), (900, other)]
            if keyframes:
                return iter(seq)
            return iter([(t, f) for t, f in seq if start <= t <= start + length])
        got = B.read_video("x.mp4", frame_source=source)
        self.assertEqual([g[:2] for g in got], [(114, B.tiles(done))])


class PortraitTest(unittest.TestCase):
    """Seats move between sittings, so a tile is known by its picture."""

    def setUp(self):
        with open(B.MAPS, encoding="utf-8") as fh:
            self.portraits = json.load(fh)["periods"][0]["portraits"][:32]

    def test_a_moved_and_greyed_portrait_is_found(self):
        def grey(hx):
            return bytes(round(255 - (255 - q) * 0.3) for q in bytes.fromhex(hx)).hex()
        order = [(i * 5 + 3) % 32 for i in range(32)]
        board = [grey(self.portraits[k]) if i % 3 == 0 else self.portraits[k] for i, k in enumerate(order)]
        seats = B.seating([board], self.portraits)
        self.assertEqual([seats.get(i) for i in range(32)], order)
        tl = "".join("R" if k == 13 else "G" for k in order)
        self.assertEqual(B.by_portrait(tl, seats, 32).index("R"), 13)

    def test_a_covered_tile_is_not_identified_nor_learned(self):
        covered = list(self.portraits)
        covered[31] = bytes((i * 37) % 251 for i in range(144)).hex()
        self.assertNotIn(31, B.seating([covered], self.portraits))
        known = list(self.portraits)
        B.learn([covered, self.portraits], known)
        self.assertEqual(len(known), 32)

    def test_two_tiles_claiming_one_portrait_are_both_left_out(self):
        twin = list(self.portraits)
        twin[4] = twin[7]
        seats = B.seating([twin], self.portraits)
        self.assertNotIn(4, seats)
        self.assertNotIn(7, seats)

    def test_a_new_senate_s_portraits_are_learned(self):
        known = []
        B.learn([self.portraits, self.portraits], known)
        self.assertEqual(len(known), 32)

    def test_the_29_april_2025_board_is_read_by_picture(self):
        """Taveras sat at tile 22 that day, and the dark tiles are exactly the
        senators the acta lists absent, all day and at the final roll."""
        with open(B.MAPS, encoding="utf-8") as fh:
            p = json.load(fh)["periods"][0]
        with open(os.path.join(BFX, "2025-04-29.json"), encoding="utf-8") as fh:
            fx = json.load(fh)
        seats = B.seating(fx["fingerprints"], p["portraits"])
        self.assertEqual(len(seats), 32)
        who = {i: p["tiles"][str(k)]["name"] for i, k in seats.items()}
        self.assertEqual(who[22], "Antonio Manuel Taveras Guzmán")
        mk = sa.member_key
        dark = {mk(who[i]) for i in range(32) if fx["boards"][-1][i] == "."}
        self.assertEqual(dark, {mk(n) for n in fx["final_absent"]})
        dark = {mk(who[i]) for i in range(32) if all(b[i] == "." for b in fx["boards"])}
        self.assertEqual(dark, {mk(n) for n in fx["opening_absent"]})

    def test_the_5_july_2023_board_is_read_by_picture(self):
        with open(os.path.join(BFX, "2023-07-05.json"), encoding="utf-8") as fh:
            fx = json.load(fh)
        maps = B.load_maps()
        B.add_names(maps)
        self.assertEqual(B.add_names(maps), 0)             # adding twice changes nothing
        p = B.period_of(maps, "2023-07-05")
        self.assertIs(p["store"], True)
        seats = B.seating(fx["fingerprints"], p["portraits"])
        self.assertEqual(len(seats), 32)
        who = {i: p["tiles"][str(k)]["name"] for i, k in seats.items()}
        self.assertEqual(len(set(who.values())), 32)
        for key, dark in (("final_absent", lambda i: fx["boards"][-1][i] == "."),
                          ("opening_absent", lambda i: all(b[i] == "." for b in fx["boards"]))):
            self.assertEqual({sa.member_key(who[i]) for i in range(32) if dark(i)},
                             {sa.member_key(n) for n in fx[key]})

    def test_the_names_land_on_portraits_a_run_has_already_learned(self):
        maps = B.load_maps()
        with open(B.REFS, encoding="utf-8") as fh:
            refs = json.load(fh)["periods"]["2020-2024"]["portraits"]
        maps["periods"][1]["portraits"] = [refs[9]["fp"], refs[4]["fp"]]
        B.add_names(maps)
        p = maps["periods"][1]
        self.assertEqual(p["tiles"]["0"]["name"], refs[9]["name"])
        self.assertEqual(p["tiles"]["1"]["name"], refs[4]["name"])
        self.assertEqual(len({t["name"] for t in p["tiles"].values()}), 32)

    def test_only_a_checked_senate_s_map_stores(self):
        with open(B.MAPS, encoding="utf-8") as fh:
            got = {p["name"]: p["store"] for p in json.load(fh)["periods"]}
        # 2020-24 since its names were checked (senate-portrait-names.json), 11 December 2026
        self.assertEqual(got, {"2024-2028": True, "2020-2024": True})


class TitleTest(unittest.TestCase):
    def test_sitting_titles(self):
        self.assertEqual(B.title_sitting("Transmision en vivo de la sesión No. 0126, Miércoles 22 de julio del 2026"),
                         ("2026-07-22", 126))
        self.assertEqual(B.title_sitting("Live stream of session No. 0150, Friday, December 4, 2026"),
                         ("2026-12-04", 150))
        self.assertEqual(B.title_sitting("Transmisión en vivo de la sesión No. 088 | Martes 30 de Noviembre de 2021"),
                         ("2021-11-30", 88))
        self.assertIsNone(B.title_sitting("Reconocimiento a la Abogada y arqueóloga Kathleen Martínez"))

    def test_the_channel_listing_keeps_sittings_from_april_2022(self):
        got = B.channel_videos(lambda: [
            ("WPAKY8C2yNg", "Transmision en vivo de la sesión No. 0126, Miércoles 22 de julio del 2026"),
            ("old", "Sesión Ordinaria 002 - 20 de agosto de 2020"),
            ("x", "Recognition of Monsignor Jesús Castro Marte")])
        self.assertEqual(got, {"2026-07-22": [(126, "WPAKY8C2yNg")]})


class StoreBase(unittest.TestCase):
    DATES = ("2026-07-22",)

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.patches = [(B, "BOARDS", os.path.join(self.tmp, "boards")), (B, "READS", os.path.join(self.tmp, "reads")),
                        (tool, "BOARDS", os.path.join(self.tmp, "boards"))]
        self.saved = [(m, a, getattr(m, a)) for m, a, _ in self.patches]
        for m, a, v in self.patches:
            setattr(m, a, v)
        os.makedirs(B.BOARDS)
        self.today = "2026-12-10"
        self.conn = db.connect(":memory:")
        self.template().backup(self.conn)

    TEMPLATES = {}

    @classmethod
    def template(cls):
        """The store with the day's actas, built once per set of dates."""
        if cls.DATES not in StoreBase.TEMPLATES:
            conn = db.init_db(db.connect(":memory:"))
            do_store.ensure_schema(conn)
            for date in cls.DATES:
                for stem in ("2026-07-22-0126", "2026-07-22-0127"):
                    a = acta(stem)
                    a["date"] = date
                    tool.store_acta(conn, a, {"uuid": stem + date, "name": stem, "date": date}, "2026-12-10",
                                    tool.load_dissent(), boards={})
            conn.commit()
            StoreBase.TEMPLATES[cls.DATES] = conn
        return StoreBase.TEMPLATES[cls.DATES]

    def maps_copy(self):
        with open(B.MAPS, encoding="utf-8") as fh:
            return json.load(fh)

    def tearDown(self):
        for m, a, v in self.saved:
            setattr(m, a, v)
        shutil.rmtree(self.tmp)

    def read(self, date):
        return B.read_day(self.conn, self.today, date, [(126, "WPAKY8C2yNg")],
                          read_video_=lambda p: july_boards(), download_=lambda v: os.path.join(self.tmp, v),
                          log=lambda *_: None)

    def gaps(self):
        return [g[0] for g in self.conn.execute("SELECT detail FROM gaps WHERE feed=?", (B.FEED,))]


class MatchTest(StoreBase):
    def test_the_22_july_boards_find_their_votes_in_order(self):
        r = self.read("2026-07-22")
        got = {"sen/2026-07-22/%s/%s" % (b["acta"], b["vote"]): b["fit"] for b in r["boards"] if b.get("vote")}
        want = [b[1] for b in july_boards()]
        self.assertEqual(len(r["boards"]), 28)
        # 26 fit the acta's yes and present counts; 126/010's board shows 27 live tiles where the acta
        # prints 24 present (a gap, never stored); 127/003's board shows 25 Si where the acta has 24
        self.assertEqual(sum(1 for f in got.values() if f == 2), 26)
        self.assertEqual(got.get("sen/2026-07-22/126/010"), 1)
        self.assertNotIn("sen/2026-07-22/127/003", got)
        for b, (t, tl) in zip(r["boards"], july_boards()):
            self.assertEqual(b["tiles"], tl)
        self.assertTrue(any("126 vote 010" in g for g in self.gaps()))
        self.assertTrue(any("match no acta vote" in g for g in self.gaps()))
        self.assertEqual(len(want), 28)


class AmbiguousMatchTest(unittest.TestCase):
    """Votes in a row with the same totals are never guessed between."""

    ALL = "G" * 24 + "." * 8

    def votes(self, *totals):
        return [("1", "%03d" % (n + 1), y, p) for n, (y, p) in enumerate(totals)]

    def test_as_many_boards_as_votes_stay_in_step(self):
        got = B.match([(1, self.ALL), (2, self.ALL)], self.votes((24, 24), (24, 24)))
        self.assertEqual(got, {0: (0, 2), 1: (1, 2)})

    def test_a_missing_board_leaves_its_neighbours_unstored(self):
        other = "R" * 3 + "G" * 21 + "." * 8
        got = B.match([(1, self.ALL), (2, other)], self.votes((24, 24), (24, 24), (21, 24)))
        self.assertEqual(got[0][1], 1)
        self.assertEqual(got[1], (2, 2))

    def test_a_spare_board_is_not_chosen_between(self):
        got = B.match([(1, self.ALL), (2, "." * 8 + "G" * 24)], self.votes((24, 24)))
        self.assertTrue(all(f == 1 for _, f in got.values()))


class RunTest(StoreBase):
    def test_a_sitting_an_older_reader_saw_no_board_in_is_read_again(self):
        saved, B.MAPS = B.MAPS, os.path.join(self.tmp, "maps.json")
        with open(saved, encoding="utf-8") as src, open(B.MAPS, "w", encoding="utf-8") as dst:
            dst.write(src.read())
        os.makedirs(B.READS, exist_ok=True)
        read = os.path.join(B.READS, "2026-07-22.json")
        with open(read, "w", encoding="utf-8") as fh:
            json.dump({"date": "2026-07-22", "videos": ["v"], "boards": []}, fh)

        class Budget:
            def exhausted(self):
                return False
        path = os.path.join(self.tmp, "v.mp4")

        def go():
            return B.run(self.conn, self.today, Budget(), 5, log=lambda *_: None,
                         lister=lambda: [("v", "Sesión No. 0126, Miércoles 22 de julio del 2026")],
                         download_=lambda vid: path, read_video_=lambda p: [])
        try:
            self.assertEqual(go()["read"], 1)
            with open(read, encoding="utf-8") as fh:
                self.assertEqual(json.load(fh)["reader"], B.READER)
            self.assertEqual(go()["read"], 0)
        finally:
            B.MAPS = saved
        self.assertTrue(any("no board found" in g for g in self.gaps()))


class ThirdDesignTest(unittest.TestCase):
    """23 and 29 April and 6 May 2026: the board pushed up the frame."""

    def test_the_three_sittings_seat_every_senator_as_in_mid_april(self):
        maps, reads = B.load_maps(), B.load_reads()
        B.add_names(maps)
        p = maps["periods"][0]
        B.reseat(reads, p)
        seat = lambda d: [p["tiles"][str(k)]["name"] for k in reads[d]["seats"]]
        for d, n in (("2026-04-23", 20), ("2026-04-29", 30), ("2026-05-06", 20)):
            self.assertEqual(len(reads[d]["boards"]), n)
            self.assertEqual(seat(d), seat("2026-04-15"), d)

    def test_a_sitting_with_no_board_on_screen_is_not_fetched_again(self):
        reads = B.load_reads()
        for d in B.NO_BOARD:
            self.assertEqual(reads[d]["boards"], [], d)


class DriftTest(unittest.TestCase):
    """21 October 2025: the board drawn narrower, its pictures sliding out of
    place to the right; every senator in their usual seat."""

    def setUp(self):
        path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixtures", "do", "senate",
                            "2025-10-21-drift.json")
        with open(path, encoding="utf-8") as fh:
            self.day = json.load(fh)

    def test_a_narrower_board_is_every_senator_in_their_seat(self):
        d = self.day
        self.assertLess(len(B.seating([d["tiles"]], d["portraits"])), 32)
        got = B.drift_seating([d["tiles"]], d["portraits"])
        self.assertEqual([got.get(i) for i in range(32)], d["seats"])

    def test_one_unknown_picture_and_nothing_is_identified(self):
        d = self.day
        self.assertEqual(B.drift_seating([d["tiles"]], [q for k, q in enumerate(d["portraits"]) if k != 14]), {})


class DoubtfulTest(unittest.TestCase):
    """15 December 2026: a board that could be the next vote's as well."""
    A, C = "G" * 22 + "R" * 2 + "." * 8, "R" * 2 + "G" * 22 + "." * 8

    def doubt(self, boards, votes, i, j):
        return B.doubtful_match([(n, b) for n, b in enumerate(boards)], votes, i, j)

    def test_totals_no_neighbour_shares_settle_it(self):
        votes = [("1", "001", 24, 24), ("1", "002", 22, 24), ("1", "003", 20, 24)]
        self.assertFalse(self.doubt(["G" * 24 + "." * 8, self.A, "G" * 20 + "R" * 4 + "." * 8], votes, 1, 1))

    def test_shared_totals_and_other_senators_do_not(self):
        votes = [("1", "001", 22, 24), ("1", "002", 22, 24)]
        self.assertTrue(self.doubt([self.A, self.C], votes, 0, 0))
        self.assertTrue(self.doubt([self.A], votes, 0, 0))        # the other board is missing
        self.assertFalse(self.doubt([self.A, self.A], votes, 0, 0))     # one out is the same names

    def test_a_near_board_that_fits_a_neighbour_is_doubtful(self):
        short = "G" * 21 + "Y" * 3 + "." * 8
        self.assertTrue(self.doubt([short, self.A], [("1", "001", 22, 24), ("1", "002", 22, 24)], 0, 0))
        self.assertFalse(self.doubt([short, self.A], [("1", "001", 22, 24), ("1", "002", 10, 24)], 0, 0))


class BesideTest(unittest.TestCase):
    """13 December 2026: a board its neighbours settle."""

    @staticmethod
    def board(g, r=0, y=0):
        return (0, "G" * g + "R" * r + "Y" * y + "." * (32 - g - r - y))

    def place(self, boards, votes):
        return B.beside(boards, votes, B.match(boards, votes))

    def test_one_board_one_vote_between_two_sure_ones(self):
        votes = [("81", "003", 23, 24), ("81", "004", 21, 22), ("81", "005", 19, 22)]
        boards = [self.board(23, 1), self.board(20, 0, 2), self.board(19, 2, 1)]
        self.assertEqual(self.place(boards, votes), {0: (0, 2), 1: (1, B.NEAR), 2: (2, 2)})

    def test_two_boards_for_one_vote_stay_unplaced(self):
        votes = [("89", "005", 18, 23), ("89", "006", 22, 23), ("89", "007", 15, 23)]
        boards = [self.board(18, 5), self.board(21, 0, 2), self.board(23), self.board(15, 8)]
        self.assertEqual({i for i, (_, f) in self.place(boards, votes).items() if f in (2, B.NEAR)}, {0, 3})

    def test_a_missing_vote_number_places_nothing(self):
        votes = [("81", "003", 23, 24), ("81", "005", 21, 22), ("81", "006", 19, 22)]
        boards = [self.board(23, 1), self.board(20, 0, 2), self.board(19, 2, 1)]
        self.assertNotIn(1, self.place(boards, votes))

    def test_a_lost_vote_number_takes_its_own_board(self):
        """29 June 2022: 118/010 is not in the acta, but its board was shown."""
        votes = [("118", "009", 22, 22), ("118", "011", 20, 22), ("118", "012", 22, 22), ("118", "013", 24, 24)]
        boards = [self.board(22), self.board(20), self.board(19), self.board(21), self.board(24)]
        got = {i: v for i, v in self.place(boards, votes).items() if v[1] != 1}
        self.assertEqual(got, {0: (0, 2), 2: (1, B.NEAR), 3: (2, B.NEAR), 4: (3, 2)})

    def test_with_a_spare_board_only_an_exact_one_is_placed(self):
        votes = [("1", "001", 20, 20), ("1", "002", 18, 23), ("1", "003", 25, 25), ("1", "004", 22, 22)]
        boards = [self.board(20), self.board(12, 11), self.board(18, 5), self.board(24), self.board(22)]
        got = B.beside(boards, votes, {0: (0, 2), 4: (3, 2)})
        self.assertEqual(got, {0: (0, 2), 2: (1, 2), 4: (3, 2)})

    def test_a_board_with_more_yes_or_more_no_than_the_acta_is_not_near(self):
        self.assertFalse(B.near(self.board(26, 0, 1)[1], ("88", "015", 25, 27)))
        self.assertFalse(B.near(self.board(22, 4)[1], ("93", "030", 22, 24)))
        self.assertFalse(B.near(self.board(26, 1)[1], ("123", "011", 27, 26)))

    def test_a_board_short_of_the_acta_stores_its_yes_alone(self):
        tl = "GRY" + "." * 29
        names = {str(i): {"name": n, "confidence": "high"} for i, n in enumerate(("Uno A", "Dos B", "Tres C"))}
        read = {"date": "2025-10-09", "videos": ["x"], "read_on": "2026-12-13", "boards": [
            {"t": 1, "board": tl, "tiles": tl, "acta": "81", "vote": "004", "fit": B.NEAR, "acta_yes": 2}]}
        b = B.board_file(read, names)["boards"]["sen/2025-10-09/81/004"]
        self.assertEqual([(p["name"], p["position"]) for p in b["positions"]], [("Uno A", "SI")])
        self.assertEqual((b["no_vote"], b["undecided"]), ([], ["Dos B", "Tres C"]))


    def test_senators_who_never_pressed_show_no_bar(self):
        """6 July 2022, 119/004: 21 Sí and one No on the board, 25 present."""
        self.assertTrue(B.near(self.board(21, 1)[1], ("119", "004", 21, 25)))
        self.assertTrue(B.near(self.board(21)[1], ("119", "006", 22, 24)))
        self.assertFalse(B.near(self.board(21)[1], ("119", "006", 21, 26)))

    def test_a_board_still_filling_is_set_aside(self):
        """13 September 2023: the board was caught as the votes came in."""
        votes = [("187", "008", 25, 27), ("187", "009", 26, 26), ("187", "011", 24, 26)]
        at = lambda t, g, r=0, y=0: (t, self.board(g, r, y)[1])
        boards = [at(100, 25, 2), at(130, 2, 0, 24), at(131, 9, 0, 17), at(140, 26), at(200, 24, 2)]
        self.assertEqual(B.filling(boards), {1, 2})
        self.assertEqual(B.pair(boards, votes), {0: (0, 2), 3: (1, 2), 4: (2, 2)})

    def test_two_votes_in_quick_succession_are_both_kept(self):
        self.assertEqual(B.filling([(100, self.board(26)[1]), (120, self.board(26)[1])]), set())
        self.assertEqual(B.filling([(100, self.board(2, 20, 4)[1]), (120, self.board(26)[1])]), set())

    def test_one_more_vote_seconds_later_is_the_same_board(self):
        """22 June 2022, 117/044, six seconds apart; 5 October 2022, two votes
        seventeen seconds apart."""
        at = lambda t, g, r=0: (t, self.board(g, r)[1])
        self.assertEqual(B.filling([at(100, 21), at(106, 22)]), {0})
        self.assertEqual(B.filling([at(100, 25), at(117, 26)]), set())


class ReseatTest(unittest.TestCase):
    """25 August to 22 November 2023: six of 32 pictures fell between two crops."""

    def reads(self, gap_day):
        mk = lambda d, seats: {"date": d, "seats": seats, "boards": [{"board": "G" * 31 + "R", "tiles": ""}]}
        seats = list(range(32))
        moved = [31] + seats[1:31] + [0]
        return {"2023-08-08": mk("2023-08-08", moved), "2023-09-26": mk("2023-09-26", gap_day),
                "2023-11-28": mk("2023-11-28", seats)}

    def period(self):
        return {"from": "2022-04-01", "to": "2024-08-15", "portraits": ["00"] * 32,
                "tiles": {str(i): {"name": "S %d" % i} for i in range(32)}}

    def test_the_sitting_that_seats_the_rest_alike_fills_the_gaps(self):
        r = self.reads([0, 1, None, None] + list(range(4, 32)))
        self.assertEqual(B.reseat(r, self.period()), ["2023-09-26"])
        self.assertEqual(r["2023-09-26"]["seats"], list(range(32)))
        self.assertEqual(r["2023-09-26"]["seated_as"], ["2023-11-28"])
        self.assertEqual(r["2023-09-26"]["boards"][0]["tiles"], "G" * 31 + "R")

    def test_neighbours_that_disagree_fill_nothing(self):
        r = self.reads([None] + list(range(1, 31)) + [None])
        self.assertEqual(B.reseat(r, self.period()), [])

    def test_too_few_identified_tiles_fill_nothing(self):
        r = self.reads(list(range(20)) + [None] * 12)
        self.assertEqual(B.reseat(r, self.period()), [])

    def test_the_twelve_sittings_of_autumn_2023_are_all_filled(self):
        maps, reads = B.load_maps(), B.load_reads()
        B.add_names(maps)
        p = maps["periods"][1]
        B.reseat(reads, p)
        for d, r in reads.items():
            if "2022-06-01" <= d <= "2024-08-15" and r.get("seats"):
                names = {(p["tiles"].get(str(k)) or {}).get("name") for k in r["seats"]}
                self.assertEqual((len(names), None in names), (32, False), d)


class PressConflictTest(unittest.TestCase):
    """8 February 2023, 156/012: one outlet had Sánchez voting No, the board
    shows Sí. One press row doesn't hold back the Senate's own board."""

    def broken(self, known):
        names = {str(i): {"name": n, "confidence": "high"} for i, n in enumerate(("Uno A", "Dos B"))}
        rolled, tl = {B._mk(n): n for n in ("Uno A", "Dos B")}, "GG" + "." * 30
        days = [({"date": "2023-02-%02d" % d, "seats": list(range(32)), "boards": [
            {"t": 1, "board": tl, "tiles": tl, "acta": "156", "vote": "012", "fit": 2}]}, rolled) for d in range(1, 13)]
        return list(B.verify({"tiles": names, "portraits": ["00"] * 32}, days, known)[2])

    def test_press_alone_gives_way_and_the_acta_does_not(self):
        at = ("sen/2023-02-08/156/012", "sen/dos-b")
        self.assertEqual(self.broken({at: "NO"}), ["2023-02-08"])
        self.assertEqual(self.broken({at: "NO", ("press",) + at: True}), [])


class OffTheRollTest(unittest.TestCase):
    """18 May 2026: the acta lists Taveras absent, the board shows that tile
    voting twice. The other 31 tiles still stand."""

    def broken(self, seats):
        names = {str(i): {"name": n, "confidence": "high"} for i, n in enumerate(("Uno A", "Dos B", "Tres C"))}
        rolled = {B._mk(n): n for n in ("Uno A", "Dos B")}

        def day(date, tl, who):
            tl += "." * (32 - len(tl))
            return ({"date": date, "seats": seats, "boards": [
                {"t": 1, "board": tl, "tiles": tl, "acta": "112", "vote": "001", "fit": 2}]}, who)
        every = dict(rolled, **{B._mk("Tres C"): "Tres C"})
        days = [day("2026-04-%02d" % d, "GGG", every) for d in range(1, 13)] + [day("2026-05-18", "GGG", rolled)]
        return B.verify({"tiles": names, "portraits": ["00"] * 32}, days, {})[2]

    def test_one_senator_off_the_roll_does_not_hold_the_day_back(self):
        self.assertEqual(self.broken(list(range(32))), {})

    def test_without_every_portrait_told_it_does(self):
        self.assertEqual(list(self.broken(None)), ["2026-05-18"])


class OtherCropTest(unittest.TestCase):
    """14 December 2026: 18 July 2025 drew the same pictures a few pixels
    aside, and the board since 19 August 2026 at another size, so all 32 were
    taken for new ones. They are named in senate-portrait-names.json."""

    def test_every_tile_of_the_four_sittings_has_its_own_senator(self):
        maps, reads = B.load_maps(), B.load_reads()
        B.add_names(maps)
        tiles = maps["periods"][0]["tiles"]
        senate = {B._mk(tiles[str(k)]["name"]) for k in range(33)}
        self.assertEqual(len(senate), 32)
        for d in ("2025-07-18", "2025-09-02", "2026-08-19", "2026-08-26", "2026-09-02"):
            names = [B._mk(tiles[str(k)]["name"]) for k in reads[d]["seats"]]
            self.assertEqual((len(names), set(names)), (32, senate), d)

    def test_18_july_2025_sits_as_the_day_before(self):
        maps, reads = B.load_maps(), B.load_reads()
        B.add_names(maps)
        tiles = maps["periods"][0]["tiles"]
        seat = lambda d: [tiles[str(k)]["name"] for k in reads[d]["seats"]]
        self.assertEqual(seat("2025-07-18"), seat("2025-07-17"))


class BotCheckTest(StoreBase):
    def test_the_run_stops_at_youtube_s_bot_check(self):
        saved, B.MAPS = B.MAPS, os.path.join(self.tmp, "maps.json")
        with open(saved, encoding="utf-8") as src, open(B.MAPS, "w", encoding="utf-8") as dst:
            dst.write(src.read())

        class Budget:
            def exhausted(self):
                return False
        tried = []

        def refuse(vid):
            tried.append(vid)
            raise OSError("ERROR: [youtube] x: Sign in to confirm you\u2019re not a bot.")
        try:
            st = B.run(self.conn, self.today, Budget(), 5, log=lambda *_: None, download_=refuse,
                       lister=lambda: [("a", "Sesión No. 0126, Miércoles 22 de julio del 2026"),
                                       ("b", "Sesión No. 0127, Miércoles 29 de julio del 2026"),
                                       ("c", "Sesión No. 0128, Miércoles 5 de agosto del 2026")])
        finally:
            B.MAPS = saved
        self.assertEqual((len(tried), st["read"]), (1, 0))


class RematchTest(StoreBase):
    def test_a_read_matched_to_the_wrong_vote_is_put_right(self):
        r = self.read("2026-07-22")
        want = [(b.get("vote"), b.get("fit")) for b in r["boards"]]
        for b in r["boards"]:
            b.update({"acta": "999", "vote": "999", "fit": 2})
        B.rematch(self.conn, {"2026-07-22": r})
        self.assertEqual([(b.get("vote"), b.get("fit")) for b in r["boards"]], want)


class ApplyTest(StoreBase):
    DATES = ("2026-07-22", "2026-07-29", "2026-08-05")

    def reads(self):
        return {d: self.read(d) for d in self.DATES}

    def tablero(self):
        return self.conn.execute("SELECT COUNT(*) FROM do_votes WHERE label LIKE '%tablero%'").fetchone()[0]

    def test_one_day_does_not_verify_a_map(self):
        reads = {"2026-07-22": self.read("2026-07-22")}
        st = B.apply(self.conn, self.today, reads=reads, maps=self.maps_copy(), write=False, log=lambda *_: None)
        self.assertEqual(st["verified"], [])
        self.assertEqual(self.tablero(), 0)

    def test_three_clean_days_verify_the_map_and_store_the_boards(self):
        maps = copy.deepcopy(self.maps_copy())
        saved = B.MAPS
        B.MAPS = os.path.join(self.tmp, "maps.json")
        try:
            st = B.apply(self.conn, self.today, reads=self.reads(), maps=maps, log=lambda *_: None)
        finally:
            B.MAPS = saved
        self.assertEqual(st["verified"], ["2024-2028"])
        self.assertEqual(st["days_written"], 3)
        self.assertTrue(os.path.exists(os.path.join(B.BOARDS, "2026-07-29.json")))
        # 26 boards a day x 28 senators, less the unread tile on 126/002 and 2+2+1+... yellow tiles
        n = self.tablero()
        self.assertGreater(n, 3 * 600)
        row = self.conn.execute("SELECT position, label FROM do_votes WHERE division_key='sen/2026-07-29/127/002' "
                                "AND member_key=?", (tool.senator_key("Omar Leonel Fernández Domínguez"),)).fetchone()
        # 127/002 and the vote beside it share their totals: kept, not scored
        self.assertEqual(tuple(row), ("SIN_CONFIRMAR", "No (tablero de votación, sin confirmar)"))
        sure = {r[0] for r in self.conn.execute("SELECT DISTINCT position FROM do_votes WHERE label LIKE "
                                                "'%(tablero de votación)'")}
        self.assertEqual(sure, {"SI", "NO"})
        self.assertFalse([g for g in self.gaps() if "breaks" in g])

    def test_with_storing_off_nothing_reaches_the_store(self):
        maps = self.maps_copy()
        maps["periods"][0]["store"] = False
        st = B.apply(self.conn, self.today, reads=self.reads(), maps=maps,
                     write=False, log=lambda *_: None)
        self.assertEqual(st["verified"], ["2024-2028"])
        self.assertEqual((st["days_written"], self.tablero()), (0, 0))

    def test_an_unnamed_tile_is_named_by_attendance(self):
        maps = copy.deepcopy(self.maps_copy())
        p = maps["periods"][0]
        self.assertEqual(p["tiles"].pop("3")["name"], "Aracelis Villanueva Figueroa")
        for k in [k for k, t in p["tiles"].items() if t["name"] == "Aracelis Villanueva Figueroa"]:
            p["tiles"].pop(k)                  # the same senator's other pictures
        saved, B.REFS = B.REFS, os.path.join(self.tmp, "no-names.json")      # no hand-read names here
        try:
            st = B.apply(self.conn, self.today, reads=self.reads(), maps=maps, write=False, log=lambda *_: None)
        finally:
            B.REFS = saved
        self.assertEqual(st["named"], 1)
        self.assertEqual(p["tiles"]["3"]["name"], "Aracelis Villanueva Figueroa")
        self.assertEqual(p["tiles"]["3"]["confidence"], "medium")

    def test_a_tile_mapped_to_an_absent_senator_is_doubtful_and_stores_nothing(self):
        maps = copy.deepcopy(self.maps_copy())
        maps["periods"][0]["tiles"]["0"]["name"] = "Héctor Elpidio Acosta Restituyo"
        st = B.apply(self.conn, self.today, reads=self.reads(), maps=maps, write=False, log=lambda *_: None)
        self.assertEqual(st["doubtful"]["2024-2028"], [0])
        self.assertEqual(st["verified"], ["2024-2028"])       # the other tiles still verify the map
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM do_votes WHERE member_key=? AND label LIKE "
                                           "'%tablero%'", (tool.senator_key("Héctor Elpidio Acosta Restituyo"),)
                                           ).fetchone()[0], 0)
        self.assertTrue(any("tile 0" in g and "stores nothing" in g for g in self.gaps()))

    def test_the_22_july_map_has_no_doubtful_tile_on_its_own_day(self):
        maps = copy.deepcopy(self.maps_copy())
        reads = self.reads()
        st = B.apply(self.conn, self.today, reads=reads, maps=maps, write=False, log=lambda *_: None)
        self.assertEqual(st["doubtful"]["2024-2028"], [])
        self.assertEqual(st["broken"], 0)

    def test_a_hand_read_day_is_left_to_its_own_file(self):
        with open(os.path.join(B.BOARDS, "2026-07-22.json"), "w") as fh:
            json.dump({"boards": {}}, fh)
        maps = copy.deepcopy(self.maps_copy())
        st = B.apply(self.conn, self.today, reads=self.reads(), maps=maps, write=False, log=lambda *_: None)
        self.assertEqual(st["days_written"], 2)


class BillNumbers(unittest.TestCase):
    """The initiative number printed on a board's header, 2024 on (the real
    boards and votes of 25 July 2024 and 15 September 2025)."""

    @staticmethod
    def board(g, r=0, y=0, bill="", t=0):
        tl = "G" * g + "R" * r + "Y" * y + "." * (32 - g - r - y)
        return {"t": t, "board": tl, "tiles": tl, "bill": bill}

    def pairs(self, boards, votes, bills):
        read = {"boards": boards}
        said = B.told(read, votes, bills)
        return B.pair([(b["t"], b["board"]) for b in boards], votes, said), said

    def test_numbers_however_the_ocr_spells_them(self):
        self.assertEqual(B.bill_numbers("O1IO89-2025-SLO-SE y."), {B._digits("01089")})
        self.assertEqual(B.bill_numbers("0412,0439 Y 0514 y."), {"4" + B._digits("12"), "439", "5" + B._digits("14")})
        self.assertEqual(B.bill_numbers("O0866-2025-PLO-SE y"), {"866"})
        for nothing in ("VARIAS y.", "ORDEN DEL DIA", "LAS DUNAS", "", None):
            self.assertEqual(B.bill_numbers(nothing), set())
        self.assertEqual(B.bill_text("Sesion No. 0076 y\nIniciativa: 0866 y.\n0:02"), "0866 y.")
        self.assertEqual(B.bill_text("Sesion No. 0117\n0:10"), "")

    def test_an_exact_board_naming_another_bill_is_not_that_vote(self):
        votes = [("76", "014", 23, 25), ("76", "015", 24, 26), ("76", "016", 24, 25), ("76", "017", 26, 26)]
        bills = {("76", "014"): {"609"}, ("76", "015"): {"412", "439", "514"}, ("76", "016"): {"835", "836", "866"},
                 ("76", "017"): {"836"}}
        boards = [self.board(23, 2, 0, "00609", 10), self.board(24, 0, 1, "0412,0439 Y 0514", 90),
                  self.board(23, 0, 3, "VARIAS", 180), self.board(26, 0, 0, "00836", 240)]
        bills = {k: {B._digits(x) for x in v} for k, v in bills.items()}
        self.assertEqual(B.pair([(b["t"], b["board"]) for b in boards], votes)[1], (2, 2))     # by the totals alone
        got, _ = self.pairs(boards, votes, bills)
        self.assertEqual(got, {0: (0, 2), 1: (1, B.NEAR), 2: (2, B.NEAR), 3: (3, 2)})

    def test_a_number_places_a_board_and_moves_a_match_nothing_confirms(self):
        votes = [("230", "017", 22, 22), ("230", "018", 20, 22), ("230", "019", 15, 22), ("230", "020", 19, 22),
                 ("230", "021", 19, 22), ("230", "022", 20, 22)]
        bills = {("230", "017"): {"2705"}, ("230", "018"): {"2699"}, ("230", "019"): {"2931"},
                 ("230", "020"): {"2542", "2928"}, ("230", "021"): {"2542"}, ("230", "022"): {"2947"}}
        bills = {k: {B._digits(x) for x in v} for k, v in bills.items()}
        boards = [self.board(22, 0, 0, "LAS DUNAS", 0), self.board(19, 3, 0, "VARIAS", 90),
                  self.board(22, 0, 0, "02699-2024-PLO-SE", 150), self.board(14, 0, 8, "02931-2024-PLO-SE", 200),
                  self.board(19, 0, 3, "02542-2023-SLO-SE", 260), self.board(20, 0, 2, "02947-2024-PLO-SE", 320)]
        got, _ = self.pairs(boards, votes, bills)
        self.assertEqual(got.get(3), (2, B.NEAR))
        self.assertNotIn(1, got)                       # shown before 019's board: it can't be 020
        self.assertNotIn(got.get(2, (None, 0))[1], (2, B.NEAR))     # 22 Sí where the acta has 20

    def test_a_number_no_motion_names_says_nothing(self):
        votes = [("62", "001", 23, 25), ("62", "002", 27, 27)]
        bills = {("62", "001"): {"437"}, ("62", "002"): {"437"}}
        boards = [self.board(23, 2, 0, "00621-2025-PLO-SE", 0), self.board(27, 0, 0, "00621-2025-PLO-SE", 90)]
        got, said = self.pairs(boards, votes, bills)
        self.assertEqual((got, said), ({0: (0, 2), 1: (1, 2)}, {}))

    def test_one_number_out_of_step_between_two_in_step_is_the_slip(self):
        # 23 April 2024: 02829 on the board of 02819
        votes = [("216", "005", 19, 23), ("216", "006", 24, 24), ("216", "007", 23, 24), ("216", "008", 22, 24)]
        bills = {("216", "005"): {"2829", "2808"}, ("216", "006"): {"2819"}, ("216", "007"): {"2808"},
                 ("216", "008"): {"2836"}}
        bills = {k: {B._digits(x) for x in v} for k, v in bills.items()}
        boards = [self.board(19, 4, 0, "VARIAS", 0), self.board(24, 0, 0, "02829-2024-PLO-SE", 60),
                  self.board(23, 0, 1, "02808-2024-PLO-SE", 100), self.board(22, 0, 2, "02836-2024-PLO-SE", 150)]
        self.assertEqual(self.pairs(boards, votes, bills)[0], {k: (k, 2) for k in range(4)})

    def test_the_number_confirms_only_against_a_neighbour_it_rules_out(self):
        votes = [("1", "001", 20, 22), ("1", "002", 20, 22)]
        boards = [self.board(20, 2, 0, "00500", 0), self.board(20, 0, 2, "00600", 90)]
        flat = [(b["t"], b["board"]) for b in boards]
        self.assertTrue(B.doubtful_match(flat, votes, 0, 0))
        other = B.told({"boards": boards}, votes, {("1", "001"): {"500"}, ("1", "002"): {"600"}})
        self.assertFalse(B.doubtful_match(flat, votes, 0, 0, other))
        same = B.told({"boards": boards}, votes, {("1", "001"): {"500"}, ("1", "002"): {"500", "600"}})
        self.assertTrue(B.doubtful_match(flat, votes, 0, 0, same))

    def test_a_vote_its_board_no_longer_fits_is_held_back_not_dropped(self):
        b = self.board(19, 3, 0, "VARIAS")
        read = {"date": "2024-07-25", "videos": ["x"], "read_on": "2026-12-15", "boards": [b],
                "ruled_out": [{"acta": "230", "vote": "020", "board": 0}]}
        got = B.board_file(read, {"0": {"name": "Uno"}})["boards"]
        self.assertEqual(list(got), ["sen/2024-07-25/230/020"])
        self.assertTrue(got["sen/2024-07-25/230/020"]["unconfirmed"])
        self.assertEqual(got["sen/2024-07-25/230/020"]["positions"][0]["position"], "SI")


if __name__ == "__main__":
    unittest.main()
