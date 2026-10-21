"""Parity package 4 (21 October 2026, branch day-sweep-more): the daily sweep
for Canada, the United States, Ireland, Australia and Hungary
(src/day_sweep_sources.py), and same-day vote readers for France, Hungary,
Croatia, Belgium, Argentina's Senate and Austria (src/vote_brief_sources.py).

No network. The readers are driven with the collectors' own fixtures
(tests/fixtures/<cc>/) and payloads the live sources returned on 21 October
2026, trimmed (tests/fixtures/day-sweep-more/); a few small payloads are
built here in the sources' shapes (an OpenAustralia day file, the Austrian
Termine reply). The W-API token is a placeholder set for the test only.
"""

import gzip
import json
import os
import shutil
import sqlite3
import sys
import tempfile
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src import country_day_sweep as sweep  # noqa: E402
from src import country_vote_brief as cvb  # noqa: E402
from src import day_sweep_sources as sources  # noqa: E402
from src import db, noise  # noqa: E402
from src import vote_brief_sources as vs  # noqa: E402
from src.http import FetchError  # noqa: E402

FIX = os.path.join(ROOT, "tests", "fixtures")
QUIET = dict(log=lambda *a: None)


def _fix(*parts):
    path = os.path.join(FIX, *parts)
    opener = gzip.open if path.endswith(".gz") else open
    with opener(path, "rb") as fh:
        return fh.read()


def _read(*parts):
    with open(os.path.join(ROOT, *parts), encoding="utf-8") as fh:
        return fh.read()


class FakeClient:
    """Answers by URL substring, first match wins; anything else is a 404."""

    def __init__(self, routes):
        self.routes = list(routes)
        self.calls = []
        self.headers = []

    def _find(self, url):
        for needle, answer in self.routes:
            if needle in url:
                return answer(url) if callable(answer) else answer
        raise FetchError(url, "test", "x", 1, "HTTP Error 404: Not Found")

    def get_bytes(self, url, feed, slug, timeout=None, first_bytes=None, archive=True,
                  headers=None):
        self.calls.append(url)
        self.headers.append(headers)
        got = self._find(url)
        return got if isinstance(got, bytes) else json.dumps(got).encode("utf-8")

    def get_json(self, url, feed, slug, timeout=None, archive=True):
        return json.loads(self.get_bytes(url, feed, slug, archive=archive).decode("utf-8"))

    def get_text(self, url, feed, slug, timeout=None, archive=True, **kw):
        return self.get_bytes(url, feed, slug, archive=archive).decode("utf-8")

    def post_json(self, url, body, feed, slug, headers=None, timeout=None):
        self.calls.append(url + " " + body)
        got = self._find(url + " " + body)
        return json.loads(got) if isinstance(got, bytes) else got

    def post_form(self, url, fields, feed, slug, timeout=None, archive=False, encoding="utf-8"):
        self.calls.append(url + " " + json.dumps(fields))
        got = self._find(url)
        return got.decode(encoding) if isinstance(got, bytes) else got

    def archive(self, raw, feed, slug):
        return None


def scratch():
    conn = db.init_db(db.connect(":memory:"))
    conn.row_factory = None
    return conn


class Base(unittest.TestCase):
    def setUp(self):
        noise.load_yaml.__globals__["_FILES"].clear()
        self.tmp = tempfile.mkdtemp()

    def tearDown(self):
        noise.load_yaml.__globals__["_FILES"].clear()
        shutil.rmtree(self.tmp)


# --- the sweep ---------------------------------------------------------------------

class SweepWiringTests(unittest.TestCase):
    def test_the_five_are_swept_with_a_reader_each(self):
        for cc in ("ca", "us", "ie", "au", "hu"):
            self.assertIn(cc, sources.SWEEP)
            self.assertIn(cc, sources.READERS)
            self.assertNotIn(cc, sources.LATAM)
        self.assertFalse(sources.HU.AGENDA)          # the W-API has no agenda service
        self.assertTrue(sources.AU.ONCE_A_DAY)       # the Notice Paper is 600 KB
        self.assertNotIn("Hungary (not measured", _read("src", "day_sweep_sources.py"))

    def test_older_editions_are_read_by_their_bill_links(self):
        tmp = tempfile.mkdtemp()
        try:
            with open(os.path.join(tmp, "ca-monitor-2026-10-20.md"), "w") as fh:
                fh.write("[C-218](https://www.parl.ca/legisinfo/en/bill/45-1/c-218)\n")
            with open(os.path.join(tmp, "us-monitor-2026-10-20.md"), "w") as fh:
                fh.write("(https://www.congress.gov/bill/119th-congress/house-joint-resolution/44)\n")
            with open(os.path.join(tmp, "ie-monitor-2026-10-20.md"), "w") as fh:
                fh.write("(https://www.oireachtas.ie/en/bills/bill/2026/92/)\n")
            self.assertIn("45-1/C-218", sweep.edition_keys("ca", "2026-10-21", directory=tmp))
            self.assertIn("119/hjres/44", sweep.edition_keys("us", "2026-10-21", directory=tmp))
            self.assertIn("2026/92", sweep.edition_keys("ie", "2026-10-21", directory=tmp))
        finally:
            shutil.rmtree(tmp)


class CanadaTests(Base):
    def test_bills_introduced_in_the_window_and_questions_as_own_items(self):
        client = FakeClient([("legisinfo/en/bills/json", _fix("day-sweep-more",
                                                              "ca-legisinfo-45-1.json.gz"))])
        conn = scratch()
        with mock.patch.object(sources, "run_questions", lambda *a, **k: 0):
            n = sources.CA.collect(conn, client, "2026-10-18", "2026-10-21", **QUIET)
        self.assertEqual(n, 2)                        # S-252 and C-293
        self.assertEqual(len(client.calls), 1)
        conn.row_factory = sqlite3.Row
        from src.editions import ca as ca_edition
        news = [it for it in ca_edition.items(conn, "2026-10-18", "2026-10-21", {})
                if it["kind"] == "new"]
        self.assertTrue(all(it["date"] > "2026-10-18" for it in news))
        conn.execute("INSERT INTO ca_questions (question_id, kind, date, title, asker, areas, tier) "
                     "VALUES ('45-1/q-900', 'written', '2026-10-20', 'With regard to abortion', "
                     "'A Member', '[1]', 1)")
        got = sources.CA.extra_items(conn, "2026-10-18", "2026-10-21", {})
        self.assertEqual([(i["kind"], i["key"]) for i in got], [("question", "45-1/q-900")])


class UnitedStatesTests(Base):
    def routes(self):
        return [("api.congress.gov/v3/bill/", _fix("day-sweep-more", "us-congress-bills.json.gz"))]

    def test_bills_introduced_in_the_window_with_the_weeklys_key(self):
        import us_rollcalls as usr
        client = FakeClient(self.routes())
        conn = scratch()
        with mock.patch.object(usr, "congress_key", lambda: "TESTKEY"):
            sources.US.collect(conn, client, "2026-10-18", "2026-10-21", **QUIET)
        cg = [c for c in client.calls if "api.congress.gov" in c]
        self.assertEqual(len(cg), 1)
        self.assertNotIn("TESTKEY", cg[0])            # a header, never in the URL
        self.assertIn({"X-Api-Key": "TESTKEY"}, client.headers)
        rows = conn.execute("SELECT bill_key, introduced FROM us_bills").fetchall()
        self.assertEqual(len(rows), 7)
        self.assertTrue(all(r[1] > "2026-10-18" for r in rows))
        self.assertTrue(all(r[0].startswith("119/") for r in rows))
        # the floor was asked (docs.house.gov), keyless
        self.assertTrue(any("docs.house.gov/billsthisweek" in c for c in client.calls))

    def test_no_key_is_a_gap_and_the_floor_still_runs(self):
        import us_rollcalls as usr
        client, said = FakeClient(self.routes()), []
        with mock.patch.object(usr, "congress_key", lambda: None):
            sources.US.collect(scratch(), client, "2026-10-18", "2026-10-21", log=said.append)
        self.assertFalse(any("api.congress.gov" in c for c in client.calls))
        self.assertTrue(any("[gap] us: no Congress.gov key" in s for s in said))
        self.assertTrue(any("docs.house.gov" in c for c in client.calls))

    def test_new_bills_and_house_floor_rows_are_the_sweeps_own_items(self):
        conn = scratch()
        conn.execute("INSERT INTO us_bills (bill_key, congress, bill_type, number, title, introduced, "
                     "areas, tier) VALUES ('119/hr/10900', 119, 'hr', 10900, 'Abortion Test Act', "
                     "'2026-10-20', '[1]', 1)")
        conn.execute("INSERT INTO us_schedule (sched_key, bill_key, chamber, kind, week_of, date, "
                     "category, text, status, own_areas) VALUES ('house-floor-2026-10-26/119/hr/10900', "
                     "'119/hr/10900', 'house', 'floor', '2026-10-26', NULL, 'suspension', "
                     "'H.R. 10900 - Abortion Test Act', 'listed', '[1]')")
        conn.row_factory = sqlite3.Row
        got = sources.US.extra_items(conn, "2026-10-18", "2026-10-21", {})
        self.assertEqual(sorted(i["kind"] for i in got), ["agenda", "new"])
        floor = [i for i in got if i["kind"] == "agenda"][0]
        self.assertEqual(floor["date"], "2026-10-26")
        self.assertIn("not a schedule", floor["takeaway"])


class IrelandTests(Base):
    def test_bills_questions_and_the_schedule(self):
        client = FakeClient([
            ("legislation?", _fix("day-sweep-more", "ie-legislation-2026-10-18.json.gz")),
            ("api.oireachtas.ie/v1/questions", _fix("ie", "questions.json.gz")),
            ("detailed-schedule", _fix("ie", "detailed-schedule.html.gz")),
        ])
        conn = scratch()
        sources.IE.collect(conn, client, "2026-09-28", "2026-10-21", **QUIET)
        q = [c for c in client.calls if "/questions?" in c]
        self.assertEqual(len(q), 1)
        self.assertIn("show_answers=false", q[0])     # the answer never lends an area
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM ie_bills").fetchone()[0], 3)
        self.assertGreater(conn.execute("SELECT COUNT(*) FROM ie_schedule").fetchone()[0], 0)
        conn.execute("UPDATE ie_bills SET areas='[1]', tier=1 WHERE bill_key='2026/99'")
        conn.row_factory = sqlite3.Row
        got = sources.IE.extra_items(conn, "2026-10-18", "2026-10-21", {})
        self.assertEqual([(i["kind"], i["key"]) for i in got], [("new", "2026/99")])


AU_LISTING = ('<a href="2026-10-14.xml">2026-10-14.xml</a>   2026-10-15 09:05\n'
              '<a href="2026-10-15.xml">2026-10-15.xml</a>   2026-10-16 09:05\n'
              '<a href="2026-09-01.xml">2026-09-01.xml</a>   2026-09-02 09:05\n')
AU_DAY = ("<publicwhip>"
          "<major-heading>BILLS</major-heading>"
          "<minor-heading>Abortion Services Test Bill 2026; First Reading</minor-heading>"
          "<bills><bill id=\"s1530\">Abortion Services Test Bill 2026</bill></bills>"
          "<minor-heading>Housing Test Bill 2026; First Reading</minor-heading>"
          "<bills><bill id=\"r7560\">Housing Test Bill 2026</bill></bills>"
          "<minor-heading>Other Test Bill 2026; Second Reading</minor-heading>"
          "<bills><bill id=\"s1529\">Other Test Bill 2026</bill></bills>"
          "</publicwhip>").encode("utf-8")


class AustraliaTests(Base):
    def test_first_readings_in_the_chamber_of_origin_only(self):
        client = FakeClient([("senate_debates/2026-10-15.xml", AU_DAY),
                             ("_debates/2026-10-14.xml", b"<publicwhip/>"),
                             ("representatives_debates/2026-10-15.xml", b"<publicwhip/>"),
                             ("_debates/", AU_LISTING.encode())])
        conn = scratch()
        n = sources.AU.collect(conn, client, "2026-10-13", "2026-10-17", **QUIET)
        # s1530 is new in the Senate; r7560 is a House bill read a first time in
        # the Senate (a stage, not news); s1529 is at second reading.
        self.assertEqual(n, 1)
        self.assertFalse(any("2026-09-01" in c for c in client.calls))   # outside the window
        self.assertTrue(any("live.reps.gov.au" in c for c in client.calls))  # HouseLive asked
        conn.execute("UPDATE au_bills SET areas='[1]', tier=1")
        conn.row_factory = sqlite3.Row
        got = sources.AU.extra_items(conn, "2026-10-13", "2026-10-17", {})
        self.assertEqual([(i["kind"], i["key"]) for i in got], [("new", "s1530")])


class HungarySweepTests(Base):
    def test_no_token_is_a_gap_and_nothing_is_asked(self):
        client = FakeClient([])
        with mock.patch.dict(os.environ, {"HU_WAPI_TOKEN": ""}):
            with self.assertRaises(ValueError):
                sources.HU.collect(scratch(), client, "2026-07-01", "2026-07-20", **QUIET)
        self.assertEqual(client.calls, [])

    def test_newest_papers_and_records_for_those_on_our_ground(self):
        client = FakeClient([("iromanyok.cgi", _fix("hu", "wapi", "iromanyok.xml")),
                             ("iromany.cgi", _fix("hu", "wapi", "iromany-324.xml"))])
        conn = scratch()
        with mock.patch.dict(os.environ, {"HU_WAPI_TOKEN": "test-token-not-real"}):
            sources.HU.collect(conn, client, "2026-07-01", "2026-07-20", **QUIET)
        self.assertTrue(all("access_token=test-token-not-real" in c for c in client.calls))
        details = [c for c in client.calls if "iromany.cgi" in c]
        self.assertLessEqual(len(details), sources.HU_DETAILS)
        got = conn.execute("SELECT submitted_on FROM hu_papers WHERE paper_key='T/324'").fetchone()
        if details:
            self.assertEqual(got[0], "2026-07-04")

    def test_newest_by_number_in_the_term(self):
        papers = [{"izon": "9"}, {"izon": "887"}, {"izon": "324"}, {"izon": None}]
        self.assertEqual([p["izon"] for p in sources.hu_newest(papers, 2)], ["887", "324"])


# --- the vote readers --------------------------------------------------------------

class VoteWiringTests(unittest.TestCase):
    def test_the_after_weekly_countries_are_daily_now(self):
        for cc in ("fr", "hu", "hr", "be", "ar", "at"):
            self.assertIn(cc, vs.DAILY)
            self.assertIn(cc, vs.READERS)
        self.assertNotIn("pt", vs.DAILY)        # no daily key the weekly shares (docstring)
        self.assertIn("hu", cvb.EDITIONS)
        self.assertIn("python3 tools/country_vote_briefs.py --country hu --send",
                      _read("jobs", "hu-weekly.sh"))

    def test_argentina_never_asks_hcdn(self):
        src = _read("src", "vote_brief_sources.py")
        block = src[src.index("class AR:"):src.index("# --- Austria")]
        self.assertNotIn("hcdn.gob.ar/", block.replace("www.hcdn.gob.ar or datos.hcdn.gob.ar", ""))
        self.assertNotIn("DATOS", block)


class FranceVoteTests(Base):
    def test_the_list_parsed_as_the_zip_shapes_it(self):
        got = vs.fr_scrutins(_fix("day-sweep-more", "fr-scrutins-p1.html.gz").decode(), 17)
        self.assertEqual(len(got), 3)
        s = got[0]
        self.assertEqual((s["number"], s["date"], s["vote_type"], s["result"]),
                         (8906, "2026-10-20", "SPO", "rejeté"))
        self.assertEqual((s["pour"], s["contre"], s["abstentions"]), (42, 82, 1))
        self.assertTrue(s["title"].startswith("l'amendement n° 3115"))

    def test_positions_by_group_with_non_voters(self):
        votes, groups = vs.fr_positions(_fix("day-sweep-more", "fr-scrutin-8906.html.gz").decode())
        counts = {}
        for _a, _n, _g, word in votes:
            counts[word] = counts.get(word, 0) + 1
        self.assertEqual(counts, {"contre": 82, "pour": 42, "abstention": 1, "nonVotant": 1})
        self.assertEqual(groups["PO840056"][0], "NI")
        self.assertTrue(all(a.startswith("PA") for a, *_ in votes))

    def test_collect_then_positions_for_the_votes_to_brief(self):
        client = FakeClient([("/scrutins?page=1", _fix("day-sweep-more", "fr-scrutins-p1.html.gz")),
                             ("/scrutins/8906", _fix("day-sweep-more", "fr-scrutin-8906.html.gz"))])
        conn = scratch()
        n = vs.FR.collect(conn, client, "2026-10-17", "2026-10-21", parents_dir=self.tmp, **QUIET)
        self.assertEqual(n, 3)
        done = vs.FR.positions(conn, client, "2026-10-21", keys={"an-17-8906"}, **QUIET)
        self.assertEqual(done, 1)
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM fr_votes").fetchone()[0], 126)
        self.assertEqual(sum(1 for c in client.calls if "/scrutins/" in c), 1)

    def test_dossiers_from_the_parents_file(self):
        conn = scratch()
        conn.execute("INSERT INTO fr_dossiers (dossier_ref, legislature, title, doc_titles, areas, "
                     "matched_terms, tier) VALUES ('DLR5L17N1', 17, 'Fin de vie', "
                     "'[\"Proposition de loi relative au droit à l''aide à mourir\", \"Rapport\"]', "
                     "'[2]', '[]', 1)")
        got = vs.FR.export(conn)
        self.assertEqual(got["dossiers"][0]["doc_titles"],
                         ["Proposition de loi relative au droit à l'aide à mourir"])
        other = scratch()
        dossiers = vs.FR.seed(other, got, "2026-10-21")
        import fr_rollcalls as frr
        index = frr.title_index(dossiers)
        s = {"dossier_ref": None, "title": "l'article 2 de la proposition de loi relative au droit "
                                          "à l'aide à mourir (deuxième lecture)."}
        self.assertEqual(frr.join_dossier(s, index), ("DLR5L17N1", "title"))


class HungaryVoteTests(Base):
    def test_votes_of_the_window_and_positions_for_those_on_our_ground(self):
        client = FakeClient([("iromanyok.cgi", _fix("hu", "wapi", "iromanyok.xml")),
                             ("szavazasok.cgi", lambda u: _fix("hu", "wapi", "szavazasok-2026.07.13.xml")
                              if "2026.07.13" in u else b"<szavazasok/>"),
                             ("szavazas.cgi", _fix("hu", "wapi", "szavazas-2026.07.13.18-19-08.xml")),
                             ("kepviselok.cgi", _fix("hu", "wapi", "kepviselok.xml"))])
        conn = scratch()
        with mock.patch.dict(os.environ, {"HU_WAPI_TOKEN": "test-token-not-real"}):
            n = vs.HU.collect(conn, client, "2026-07-12", "2026-07-14", **QUIET)
        self.assertGreater(n, 0)
        days = [c for c in client.calls if "szavazasok.cgi" in c]
        self.assertEqual(len(days), 2)                  # day by day: 13 and 14 July
        self.assertEqual(vs.HU.positions(conn, client, "2026-07-14"), 0)

    def test_a_wapi_failure_is_redacted(self):
        client = FakeClient([])
        with mock.patch.dict(os.environ, {"HU_WAPI_TOKEN": "secret-xyz"}):
            with self.assertRaises(ValueError) as ctx:
                vs.HU.collect(scratch(), client, "2026-07-12", "2026-07-14", **QUIET)
        self.assertNotIn("secret-xyz", str(ctx.exception))


class CroatiaVoteTests(Base):
    def test_the_session_from_the_parents_and_votes_not_held_by_the_weekly(self):
        with open(os.path.join(self.tmp, "hr-parents.json"), "w") as fh:
            json.dump({"sessions": [[161305, "12"]], "voted": [214147]}, fh)
        client = FakeClient([("field_plenarna_sjednica_target_id=161305",
                              _fix("hr", "agenda_11_161305.html.gz")),
                             ("rezultati-glasovanja-servis/214596", _fix("hr", "vote_214596.json.gz")),
                             ("tid=214596", _fix("hr", "item_214596_passed.html.gz"))])
        conn = scratch()
        import hr_rollcalls as hr
        real = hr.classify

        def classify(tax, title, tid, bill_key, watch_path=None):
            if tid == 214596:
                return "[9]", "[]", 1
            return real(tax, title, tid, bill_key, watch_path)
        with mock.patch.object(hr, "classify", classify):
            n = vs.HR.collect(conn, client, "2026-09-24", "2026-09-26", parents_dir=self.tmp, **QUIET)
        self.assertEqual(n, 1)
        self.assertFalse(any("pregled-dnevnih-redova?field_saziv_target_id=144982\"" in c
                             or c.endswith("field_saziv_target_id=144982") for c in client.calls))
        row = conn.execute("SELECT voted_at, yes FROM hr_divisions").fetchone()
        self.assertEqual(row, ("2026-09-25T12:22", 81))

    def test_export_names_the_sessions_and_the_votes_held(self):
        conn = scratch()
        conn.execute("INSERT INTO hr_items (tid, saziv, session_id, session_no, status_id, title) "
                     "VALUES (1, 11, 161305, '12', 8, 'x')")
        conn.execute("INSERT INTO hr_divisions (division_key, tid, saziv) VALUES ('hr-11-1', 1, 11)")
        self.assertEqual(vs.HR.export(conn), {"sessions": [[161305, "12"]], "voted": [1]})


class BelgiumVoteTests(Base):
    def test_the_newest_records_with_names_resolved(self):
        client = FakeClient([("dcricra.cfm", _fix("be", "cri_list.html.gz")),
                             ("ip143x.html", _fix("be", "criv_56_143.html.gz")),
                             ("cvlist54.cfm&legislat", _fix("be", "members_56.html.gz")),
                             ("cvlist54.cfm", _fix("be", "members_current.html.gz"))])
        conn = scratch()
        with mock.patch.object(vs, "BE_SITTINGS", 1):
            n = vs.BE.collect(conn, client, "2026-10-07", "2026-10-09", **QUIET)
        self.assertEqual(n, 5)
        self.assertGreater(conn.execute("SELECT COUNT(*) FROM be_votes WHERE member_key IS NOT NULL")
                           .fetchone()[0], 0)

    def test_a_record_before_the_window_is_not_stored(self):
        client = FakeClient([("dcricra.cfm", _fix("be", "cri_list.html.gz")),
                             ("ip143x.html", _fix("be", "criv_56_143.html.gz")),
                             ("cvlist54.cfm&legislat", _fix("be", "members_56.html.gz")),
                             ("cvlist54.cfm", _fix("be", "members_current.html.gz"))])
        with mock.patch.object(vs, "BE_SITTINGS", 1):
            self.assertEqual(vs.BE.collect(scratch(), client, "2026-10-08", "2026-10-09", **QUIET), 0)


class ArgentinaVoteTests(Base):
    def test_the_senates_actas_in_the_window(self):
        client = FakeClient([("votaciones/actas", _fix("ar", "actas_2026.html")),
                             ("detalleActa/2623", _fix("ar", "acta_2623.html")),
                             ("ExportarListadoSenadores/json", _fix("ar", "senadores.json")),
                             ("ExportarListadoSenadoresHistorico", _fix("ar", "senadores_historico.json"))])
        conn = scratch()
        n = vs.AR.collect(conn, client, "2026-02-10", "2026-02-12", **QUIET)
        self.assertEqual(n, 1)
        self.assertTrue(all("hcdn" not in c for c in client.calls))          # AR4
        self.assertGreater(conn.execute("SELECT COUNT(*) FROM ar_votes").fetchone()[0], 0)

    def test_nothing_in_the_window_asks_nothing_more(self):
        client = FakeClient([("votaciones/actas", _fix("ar", "actas_2026.html"))])
        self.assertEqual(vs.AR.collect(scratch(), client, "2026-10-18", "2026-10-21", **QUIET), 0)
        self.assertEqual(len(client.calls), 1)


AT_TERMINE = {"header": [{"label": "Bezeichnung"}],
              "rows": [[None, None, None, "103. Sitzung des Nationalrates", "/x", "Plenarsitzung",
                        None, '<a href="/dokument/XXVIII/NRSITZ/103/TO_1.html">TO</a>', None, None,
                        "Nationalrat", None, None, None, None, "2026-07-07T09:00:00"]]}
AT_TO = ("<table><tr><td>1.)</td><td>Bericht des Justizausschusses über die Regierungsvorlage "
         "(525 d.B.): Sterbeverfügungsgesetz-Novelle 2026 Berichterstatter: X</td></tr>"
         "<tr><td>2.)</td><td>Bericht über den Straßenbau (999 d.B.)</td></tr></table>")


class AustriaVoteTests(Base):
    def test_the_windows_sittings_and_the_items_on_our_ground(self):
        client = FakeClient([("data/600", AT_TERMINE),
                             ("TO_1.html", AT_TO.encode()),
                             ("/gegenstand/XXVIII/I/525", _fix("at", "detail-xxviii-i-525.json"))])
        conn = scratch()
        n = vs.AT.collect(conn, client, "2026-07-06", "2026-07-08", **QUIET)
        self.assertEqual(n, 3)                          # the three plenary stages of 7 July
        self.assertFalse(any("/I/999" in c for c in client.calls))     # not on our ground
        self.assertEqual(conn.execute("SELECT title FROM at_items").fetchone()[0],
                         "Sterbeverfügungsgesetz-Novelle 2026 – StVfG-Nov 2026")

    def test_no_sitting_no_more_requests(self):
        client = FakeClient([("data/600", {"header": [{"label": "Bezeichnung"}], "rows": []})])
        self.assertEqual(vs.AT.collect(scratch(), client, "2026-10-18", "2026-10-21", **QUIET), 0)
        self.assertEqual(len(client.calls), 1)


class DailyJobTests(unittest.TestCase):
    def test_the_job_names_the_new_readers_and_keeps_its_budget(self):
        job = _read("jobs", "vote-briefs-daily.sh")
        self.assertIn("day-sweep-more", job)
        self.assertIn("JOB_TIMEOUT 1200", job)
        self.assertIn("never\n# www.hcdn.gob.ar or datos.hcdn.gob.ar", job)


if __name__ == "__main__":
    unittest.main()
