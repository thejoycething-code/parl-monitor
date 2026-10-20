"""Secondary legislation, the scrutiny collectors of 20 October 2026: Italy's
atti del Governo before the committees, Argentina's decrees under Ley
26.122, Uruguay's decrees from IMPO (src/secondary_leg_sources/it.py, ar.py,
uy.py). Fixtures captured live on 20 October 2026 (tests/fixtures/secondary_leg/)."""

import json
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db, secondary_leg as SL  # noqa: E402
from src.http import FetchError  # noqa: E402
from src.secondary_leg_sources import ar, it, uy  # noqa: E402

FIX = os.path.join(ROOT, "tests", "fixtures", "secondary_leg")
TODAY = "2026-10-20"


def fixture(name, mode="r"):
    with open(os.path.join(FIX, name), mode, **({} if "b" in mode else {"encoding": "utf-8"})) as fh:
        return fh.read()


def fetch_error(why):
    return FetchError("u", "feed", "slug", 1, why)


def store():
    return db.init_db(db.connect(":memory:"))


class FakeClient:
    """Answers by URL substring; raises FetchError for anything unknown."""

    def __init__(self, routes):
        self.routes = routes
        self.asked = []

    def set_host_throttle(self, host, seconds):
        pass

    def _answer(self, url):
        self.asked.append(url)
        for key, value in self.routes.items():
            if key in url:
                if isinstance(value, Exception):
                    raise value
                return value(url) if callable(value) else value
        raise fetch_error("no route for " + url)

    def get_text(self, url, feed, slug, **kw):
        return self._answer(url)

    def get_bytes(self, url, feed, slug, **kw):
        return self._answer(url)

    def get_json(self, url, feed, slug, **kw):
        return self._answer(url)


# --- Italy -------------------------------------------------------------------------

class ItalyListTests(unittest.TestCase):
    def setUp(self):
        self.atti = {a["number"]: a for a in it.parse_list(fixture("it_camera_atti.html"))}

    def test_atti_only_no_nominations(self):
        self.assertEqual(sorted(self.atti), ["139", "199", "439", "440", "441", "442"])

    def test_assignments_deadlines_and_opinions(self):
        a = self.atti["440"]
        self.assertEqual(a["natura"], "regolamento")
        self.assertEqual(a["phase"], "Parere espresso")
        primary = [x for x in a["assignments"] if x["kind"] == "primary"][0]
        self.assertEqual(primary["committee"], "Commissioni riunite VII (Cultura) e XII (Affari sociali)")
        self.assertEqual((primary["assigned"], primary["deadline"]), ("2026-09-09", "2026-10-09"))
        self.assertEqual((primary["opinion"], primary["opinion_date"]), ("favorevole", "2026-09-23"))
        rilievi = [x for x in a["assignments"] if x["kind"] == "rilievi"][0]
        self.assertEqual((rilievi["committee"], rilievi["deadline"]), ("V Bilancio e Tesoro", "2026-09-24"))
        self.assertFalse(a["title"].endswith("(440)"))

    def test_pending_atto_has_a_deadline_ahead(self):
        inst = it.build(self.atti["439"], classified=([2], ["x"], 1, []))
        dl = [s for s in inst["steps"] if s["step"] == "scrutiny_deadline"]
        self.assertEqual([(s["date"], s["house"]) for s in dl], [("2026-11-08", "Camera")])
        self.assertIn("I Affari Costituzionali", dl[0]["detail"])
        _st, _sd, deadline, kind, status = SL.stage_of(inst["steps"], TODAY, "it")
        self.assertEqual((deadline, kind), ("2026-11-08", "scrutiny_deadline"))
        self.assertIn("opinion period closes (Camera) 2026-11-08", status)

    def test_opinion_not_given_and_withdrawn(self):
        a = self.atti["199"]
        self.assertTrue(any(x["opinion"] == "Parere non espresso" for x in a["assignments"]))
        self.assertEqual(self.atti["139"]["phase"], "Ritirato")


class ItalySchedaTests(unittest.TestCase):
    def test_transmission_and_final_decree(self):
        s = it.parse_scheda(fixture("it_camera_scheda_300.html"))
        self.assertEqual(s["transmitted"], "2025-09-19")
        self.assertEqual(s["announced"], "2025-09-23")
        self.assertEqual(s["final"], "Decreto Legislativo n. 169/2025, Gazzetta Ufficiale n. 268")
        self.assertEqual(s["final_number"], (169, 2025))
        self.assertEqual(s["final_date"], "2025-11-18")
        self.assertIn("normattiva.it", s["final_url"])

    def test_final_links_the_gazzetta_row(self):
        conn = store()
        conn.execute("INSERT INTO gov_docs (cc, doc_id, source, title, doc_type, published, first_seen, last_seen) "
                     "VALUES ('it', 'gu:25G00177', 'gu', 'DECRETO LEGISLATIVO 31 ottobre 2025, n. 169: ...', "
                     "'law', '2025-11-18', '2025-11-18', '2025-11-18')")
        self.assertEqual(it.gu_ref(conn, it.parse_scheda(fixture("it_camera_scheda_300.html"))), "gu:25G00177")


class ItalyReadTests(unittest.TestCase):
    def test_read_stores_on_ground_with_the_senate_down(self):
        conn = store()
        client = FakeClient({"camera.it/leg19/142": fixture("it_camera_atti.html"),
                             "dati.senato.it": fetch_error("HTTP 403"),
                             "atto=439": fixture("it_camera_scheda_300.html")})
        taxes = []          # classification is the test's: atto 439 is put on our ground below
        orig = it.classify
        it.classify = lambda atto, t, w: (([2], ["vigili del fuoco"], 1, []) if atto["number"] == "439"
                                          else ([], [], None, []))
        try:
            got = it.read_atti(conn, client, TODAY, print, taxes=taxes, wl={})
        finally:
            it.classify = orig
        self.assertEqual(len(got.instruments), 6)
        self.assertEqual(len(got.gaps), 1)
        self.assertIn("Senato", got.gaps[0])
        ours = [i for i in got.instruments if SL.on_ground(i)]
        self.assertEqual([i["inst_id"] for i in ours], ["ag:439"])
        # the scheda read for the atto on our ground (the fixture is atto 300's: its final decree)
        self.assertTrue(any(s["step"] == "final" for s in ours[0]["steps"]))
        SL.store(conn, "it", ours, TODAY)
        rows = SL.deadline_rows(conn, "it", TODAY, "2026-12-31")
        self.assertEqual([(r["deadline_date"], r["what"]) for r in rows],
                         [("2026-11-08", "Camera opinion period closes")])

    def test_countdown_words_elsewhere_unchanged(self):
        self.assertEqual(SL.deadline_words("scrutiny_deadline", "Senate", "au"), "Senate disallowance period closes")
        self.assertEqual(SL.deadline_words("scrutiny_deadline", "Camera", "it"), "Camera opinion period closes")
        self.assertEqual(SL.deadline_words("comment_closes", cc="it"), "comment period closes")


# --- Argentina ---------------------------------------------------------------------

BILLS = [
    {"exp_key": "dip/12-JGM-2025", "origin": "JGM", "tipo": "MENSAJE", "proyecto_id": "HCDN285654",
     "title": "COMUNICA EL DICTADO DEL DECRETO DE NECESIDAD Y URGENCIA N° 340/25 SOBRE ...",
     "published": "2025-05-30", "areas": "[4]", "matched_terms": '["huelga"]', "tier": 1},
    {"exp_key": "dip/4000-D-2025", "origin": "D", "tipo": "RESOLUCION", "proyecto_id": "HCDN290000",
     "title": "RECHAZAR, EN LOS TERMINOS DE LA LEY 26122, EL DECRETO DE NECESIDAD Y URGENCIA 340/2025.",
     "published": "2025-06-02", "areas": "[]", "matched_terms": "[]", "tier": None},
    {"exp_key": "sen/152-PE-2025", "origin": "PE", "tipo": "AC", "proyecto_id": None,
     "title": "REMITE MENSAJE QUE COMUNICA EL DICTADO DEL DECRETO N° 810/25, QUE SOLICITA ACUERDO",
     "published": "2025-11-01", "areas": "[]", "matched_terms": "[]", "tier": None},
]


class ArgentinaTests(unittest.TestCase):
    def test_decree_numbers(self):
        self.assertEqual(ar.decree_numbers("DNU 70/23 y Decreto N° 1161/2026"), ["70/2023", "1161/2026"])
        self.assertEqual(ar.decree_kind("DECRETO DE NECESIDAD Y URGENCIA N° 70/23"),
                         "Decreto de necesidad y urgencia")

    def test_dictamenes_parse(self):
        d = ar.parse_dictamenes(json.loads(fixture("ar_hcdn_dictamenes.json")))
        self.assertEqual(len(d), 5)
        self.assertEqual((d[-1]["proyecto_id"], d[-1]["od"], d[-1]["date"]), ("HCDN285651", "885", "2025-06-17"))
        self.assertNotIn("ORDER BY", ar.dictamenes_sql("2023-10-21"))

    def test_build_joins_the_dictamen_the_resolution_and_the_senate(self):
        dicts = ar.parse_dictamenes(json.loads(fixture("ar_hcdn_dictamenes.json")))
        divisions = [{"title": "Rechazo del DNU 340/25.", "date": "2025-07-10", "result": "AFIRMATIVO",
                      "ayes": 40, "noes": 25, "abstentions": 1, "source_url": "u"}]
        bo = [{"doc_id": "bo:326000", "title": "Decreto 340/2025: Régimen de huelga", "published": "2025-05-21",
               "url": "b", "areas": "[4, 11]", "matched_terms": '["huelga"]', "tier": 1}]
        insts = ar.build(BILLS, dicts, divisions, bo)
        dnu = insts["dnu:340/2025"]
        kinds = [(s["step"], s["date"], s["house"]) for s in dnu["steps"]]
        self.assertIn(("laid", "2025-05-30", "Diputados"), kinds)
        self.assertIn(("committee", "2025-06-17", "Bicameral"), kinds)
        self.assertIn(("motion", "2025-06-02", "Diputados"), kinds)
        # one House's rejection is a motion, never 'disallowed' (Ley 26.122 needs both)
        self.assertIn(("motion", "2025-07-10", "Senado"), kinds)
        self.assertNotIn("disallowed", [s["step"] for s in dnu["steps"]])
        self.assertIn(("made", "2025-05-21", ""), kinds)
        self.assertEqual(dnu["areas"], [4, 11])
        self.assertIn("bo:326000", dnu["refs"])
        # a request for consent naming a decree is not a decree's communication
        self.assertNotIn("dnu:810/2025", insts)
        # dictámenes whose expediente the register lacks: kept, never on our ground
        loose = [i for k, i in insts.items() if k.startswith("dnu:HCDN")]
        self.assertEqual(len(loose), 4)
        self.assertFalse(any(SL.on_ground(i) for i in loose))

    def test_read_refused_is_a_gap_and_offline_rows_stand(self):
        conn = store()
        client = FakeClient({"datos.hcdn.gob.ar": fetch_error("timed out")})
        got = ar.read_dnu(conn, client, TODAY, print)
        self.assertEqual(len(got.gaps), 1)
        self.assertEqual(got.instruments, [])

    def test_the_dnu_window_is_three_years(self):
        src = [s for s in ar.SOURCES if s.code == "dnu"][0]
        self.assertEqual(src.window_days, 3 * 365)
        old = SL.instrument("dnu", "1/2024", "t", "k", [SL.step("committee", "2024-08-20")], areas=[4])
        self.assertFalse(SL.in_window(old, TODAY))
        self.assertTrue(SL.in_window(old, TODAY, src.window_days))


# --- Uruguay -----------------------------------------------------------------------

class UruguayTests(unittest.TestCase):
    def test_parse_decree_and_missing(self):
        d = uy.parse_decree(fixture("uy_impo_decreto_236_2026.json", "rb"))
        self.assertEqual((d["number"], d["year"]), (236, 2026))
        self.assertTrue(d["name"].startswith("MODIFICACION DEL DECRETO 129/005"))
        self.assertTrue(d["published"] and d["promulgated"])
        self.assertIsNone(uy.parse_decree(fixture("uy_impo_missing.html", "rb")))

    def _client(self, top, year=2026, last_year_top=0):
        raw = fixture("uy_impo_decreto_236_2026.json", "rb")
        missing = fixture("uy_impo_missing.html", "rb")

        def answer(url):
            n, y = url.rsplit("/", 1)[1].split("?")[0].split("-")
            n, y = int(n), int(y)
            limit = top if y == year else last_year_top
            if n > limit:
                return missing
            return raw.replace(b'"nroNorma" : "236"', '"nroNorma" : "{0}"'.format(n).encode()).replace(
                b'"anioNorma" : 2026', '"anioNorma" : {0}'.format(y).encode())
        return FakeClient({"impo.com.uy": answer})

    def test_walk_finds_the_top_then_stops_after_misses(self):
        conn = store()
        from src import uy_store
        uy_store.ensure_schema(conn)
        client = self._client(top=37)
        w = uy.Walker(conn, client, TODAY, None, 1e6)
        w.record = lambda n, y, d: conn.execute(          # no taxonomy needed for the cursor
            "INSERT OR REPLACE INTO uy_decrees (number, year, status, first_seen, last_seen) VALUES (?,?,?,?,?)",
            (n, y, "read" if d else "missing", TODAY, TODAY))
        self.assertEqual(w.probe_top(2026), 37)
        w.forward(2026)
        self.assertEqual(w.top(2026), 37)
        asked = len(client.asked)
        self.assertLess(asked, 20)          # doubling and halving, then three misses: not 40 requests
        w.deadline = 0                      # no time left: nothing more is asked
        w.backfill(2026, "2025-10-20")
        self.assertEqual(len(client.asked), asked)
        w.deadline = float("inf")
        w.backfill(2026, "2025-10-20")
        got = [r[0] for r in conn.execute("SELECT number FROM uy_decrees WHERE year=2026 AND status='read' "
                                          "ORDER BY number")]
        self.assertEqual(got, list(range(1, 38)))
        # newest first: the backfill asks in descending order
        nums = [int(u.rsplit("/", 1)[1].split("-")[0]) for u in client.asked[asked:]]
        self.assertEqual(nums, sorted(nums, reverse=True))
        self.assertGreater(nums[0], 30)

    def test_gate_keeps_only_tier_one_or_watched(self):
        conn = store()
        from src import uy_store
        uy_store.ensure_schema(conn)
        rows = [(1, "read", "[4]", '["huelga"]', 1), (2, "read", "[5]", '["familia"]', 2),
                (3, "read", "[8]", '["watch:decreto:3-2026"]', 2), (4, "missing", None, None, None)]
        for n, status, areas, terms, tier in rows:
            conn.execute("INSERT INTO uy_decrees (number, year, status, name, promulgated, published, url, areas, "
                         "matched_terms, tier, first_seen, last_seen) VALUES (?,2026,?,?,?,?,?,?,?,?,?,?)",
                         (n, status, "D{0}".format(n), "2026-09-01", "2026-09-05", "u", areas, terms, tier,
                          TODAY, TODAY))
        insts = {i["inst_id"]: i for i in uy.instruments(conn, "2025-10-20")}
        self.assertEqual(sorted(insts), ["impo:1-2026", "impo:2-2026", "impo:3-2026"])
        self.assertTrue(SL.on_ground(insts["impo:1-2026"]))
        self.assertFalse(SL.on_ground(insts["impo:2-2026"]))
        self.assertTrue(SL.on_ground(insts["impo:3-2026"]))
        self.assertEqual([s["step"] for s in insts["impo:1-2026"]["steps"]], ["made", "registered"])

    def test_uruguay_left_the_gaps_list(self):
        self.assertNotIn("uy", SL.GAPS)
        self.assertIn("uy", SL.countries())


if __name__ == "__main__":
    unittest.main()
