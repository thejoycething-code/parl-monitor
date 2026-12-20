"""EU adopted texts, phase 2c: resolutions taxonomy-matched, and the
dossier watchlist's auto-proposal feed. Proposal, never addition: a
candidate must be a matched text whose parsed procedure id RESOLVES in
the procedures API and is not already watched; a human edits the config.
"""

import importlib.util
import json
import os
import sqlite3
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src import db, eudoc
from src.http import FetchError


def _load():
    spec = importlib.util.spec_from_file_location(
        "eu_texts", os.path.join(ROOT, "tools", "eu_texts.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


eut = _load()

TEXTS = {"data": [
    {"identifier": "TA-10-2026-0250", "document_date": "2026-07-09",
     "title_dcterms": {"en": "Ongoing persecution of Christians in Nigeria"},
     "inverse_decided_on_a_realization_of":
         ["eli/dl/event/2025-2248-DEC-DCPL-2026-07-09"]},
    {"identifier": "TA-10-2026-0100", "document_date": "2026-07-01",
     "title_dcterms": {"en": "Common agricultural policy transition rules"},
     "inverse_decided_on_a_realization_of":
         ["eli/dl/event/2025-0001-DEC-DCPL-2026-07-01"]},
    {"identifier": "TA-10-2026-0001", "document_date": "2026-01-05",
     "title_dcterms": {"en": "An old one outside the sixty-day window "
                             "about abortion"},
     "inverse_decided_on_a_realization_of": []},
]}


class FakeClient:
    def __init__(self, verify_ok=True):
        self.verify_ok = verify_ok

    def get_json(self, url, feed, slug, archive=True):
        if "adopted-texts" in url:
            return TEXTS
        if "/procedures/" in url:
            if not self.verify_ok:
                raise FetchError(url, feed, slug, 1, "HTTP Error 404")
            return {"data": [{"label": "2025/2248(INI)"}]}
        raise AssertionError(url)


def store():
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    db.init_db(conn)
    return conn


class PagedClient(FakeClient):
    """500 texts on the first page, one on the second, then 204 (no body)."""
    def __init__(self):
        super().__init__()
        self.offsets = []

    def get_json(self, url, feed, slug, archive=True):
        if "adopted-texts" in url:
            off = int(url.split("offset=")[1].split("&")[0])
            self.offsets.append(off)
            if off == 0:
                return {"data": [dict(TEXTS["data"][-1], identifier="TA-10-2026-{0:04d}".format(i))
                                 for i in range(500)]}
            if off == 500:
                return {"data": [TEXTS["data"][0]]}
            raise ValueError("no JSON")
        return super().get_json(url, feed, slug, archive)


class TextsTests(unittest.TestCase):
    def test_window_matching_and_procedure_parsing(self):
        conn = store()
        total, ours = eut.pull(conn, FakeClient(), "2026-09-01",
                               log=lambda *a: None)
        # the 1 July and January texts both fall outside the 60-day window
        # (cutoff 3 July on 1 September)
        self.assertEqual((total, ours), (1, 1))
        row = conn.execute("SELECT * FROM eu_texts WHERE identifier = "
                           "'TA-10-2026-0250'").fetchone()
        self.assertEqual(json.loads(row["areas"]), [8])
        self.assertEqual(row["procedure"], "2025-2248")

    def test_a_verified_unwatched_procedure_is_proposed(self):
        conn = store()
        eut.pull(conn, FakeClient(), "2026-09-01", log=lambda *a: None)
        cands = eut.watchlist_candidates(conn, FakeClient(),
                                         log=lambda *a: None, watched=set())
        self.assertEqual([c["process_id"] for c in cands], ["2025-2248"])
        self.assertEqual(cands[0]["label"], "2025/2248(INI)")

    def test_a_watched_procedure_is_never_proposed_again(self):
        """The fixture's dossier IS on the real watchlist since 2026-09-06
        (Christopher: "Add it"), so against the real file it must be
        excluded. This test used to assert the opposite by reading the
        live config -- a unit test that failed the day a human did the
        thing the tool exists to prompt."""
        conn = store()
        eut.pull(conn, FakeClient(), "2026-09-01", log=lambda *a: None)
        cands = eut.watchlist_candidates(conn, FakeClient(),
                                         log=lambda *a: None)
        self.assertEqual([c["process_id"] for c in cands], [])
        import yaml
        real = yaml.safe_load(open(os.path.join(ROOT, "config",
                                                "eu_watchlist.yaml"),
                                   encoding="utf-8"))
        self.assertIn("2025-2248", {d["process_id"] for d in real["dossiers"]})

    def test_an_unverifiable_procedure_is_never_proposed(self):
        conn = store()
        eut.pull(conn, FakeClient(), "2026-09-01", log=lambda *a: None)
        cands = eut.watchlist_candidates(conn, FakeClient(verify_ok=False),
                                         log=lambda *a: None)
        self.assertEqual(cands, [])

    def test_the_tool_writes_eu_texts_only(self):
        src = open(os.path.join(ROOT, "tools", "eu_texts.py"),
                   encoding="utf-8").read()
        self.assertNotIn("INSERT INTO items", src)
        self.assertNotIn("INTO mp_events", src)
        self.assertNotIn("eu_watchlist.yaml\", \"w", src.replace("'", '"'))

    def test_a_full_page_asks_for_the_next(self):
        conn = store()
        client = PagedClient()
        total, _ours = eut.pull(conn, client, "2026-09-01", log=lambda *a: None)
        self.assertEqual(client.offsets, [0, 500])
        self.assertGreaterEqual(total, 1)


    def test_a_past_year_is_read_whole_and_dated_today(self):
        # --year (15 December 2026): only the sitting year was ever read, so
        # 2019-25's texts were missing and their roll calls inherited nothing.
        conn = store()
        client = FakeClient()
        urls = []
        get = client.get_json
        client.get_json = lambda url, *a, **k: (urls.append(url), get(url, *a, **k))[1]
        total, ours = eut.pull(conn, client, "2027-03-01", log=lambda *a: None, year=2026)
        self.assertTrue(urls[0].startswith(eut.TEXTS.format(2026, 0)[:80]))
        self.assertTrue(all("year=2026" in u for u in urls if "adopted-texts" in u))
        self.assertEqual(total, 3)          # January's text is in the year, not the window
        row = conn.execute("SELECT first_seen FROM eu_texts WHERE identifier = "
                           "'TA-10-2026-0001'").fetchone()
        self.assertEqual(row["first_seen"], "2027-03-01")

    def test_an_older_text_is_read_from_its_own_shelf(self):
        self.assertEqual(eudoc.older_url_for("TA-9-2022-0243"),
                         "https://data.europarl.europa.eu/distribution/reds_iPlTa_Itm/"
                         "TA-9-2022-0243/TA-9-2022-0243-FNL_en.docx")
        self.assertIsNone(eudoc.older_url_for("A-9-2022-0001"))


    def test_an_8th_term_text_with_no_docx_is_read_from_its_html(self):
        # 2014-16 adopted texts carry .doc, .html, .pdf and .xml, no .docx.
        with open(os.path.join(ROOT, "tests", "fixtures", "eu", "ta8_text.html"), "rb") as fh:
            page = fh.read()
        body = eudoc.body_text(page, html=True)
        self.assertIn("safe and legal abortion", body)
        with self.assertRaises(ValueError):          # a bot-wall page is never a text
            eudoc.body_text(b"<html><body>Request blocked</body></html>", html=True)

        class Client:
            asked = []

            def get_bytes(self, url, feed, slug):
                self.asked.append(url)
                if url.endswith(".html"):
                    return page
                raise FetchError(url, feed, slug, 1, "HTTP Error 404")

        conn = store()
        conn.execute("INSERT INTO eu_texts (identifier, date, title, areas, first_seen, last_seen) "
                     "VALUES ('TA-8-2015-0034', '2015-02-11', 'Sexual and reproductive health "
                     "and rights', '[]', '2026-12-20', '2026-12-20')")
        client = Client()
        read, gained, failed = eut.read_bodies(conn, client, "2026-12-20", log=lambda *a: None)
        self.assertEqual((read, failed), (1, 0))
        self.assertTrue(client.asked[-1].endswith("TA-8-2015-0034-FNL_en.html"))
        areas = json.loads(conn.execute("SELECT areas FROM eu_texts").fetchone()[0])
        self.assertTrue(areas)


if __name__ == "__main__":
    unittest.main()
