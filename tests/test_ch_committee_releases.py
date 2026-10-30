"""Switzerland: the committees' press releases (tools/ch_committee_releases.py)
and their cards on the Committees page (src/country_committees_page.py)."""

import datetime
import gzip
import json
import os
import sqlite3
import sys
import tempfile
import unittest
import urllib.error

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import ch_store, db, member_intel  # noqa: E402
from src import country_committees_page as ccp  # noqa: E402
from src.http import FetchError  # noqa: E402
from tools import ch_committee_releases as rel  # noqa: E402

FIXTURE = os.path.join(ROOT, "tests", "fixtures", "ch_committee_release_rk_s.html.gz")
TODAY = datetime.date(2026, 10, 29)
KEY = "mm-rk-s-2026-10-20"


def page():
    with gzip.open(FIXTURE, "rt", encoding="utf-8") as fh:
        return fh.read()


def store():
    conn = ch_store.ensure_schema(db.init_db(sqlite3.connect(":memory:")))
    member_intel.ensure(conn)
    return conn


SITEMAP = """<urlset>
  <url><loc>https://www.parlament.ch:443/press-releases/Pages/newsletter-erd-4-2026.aspx</loc><lastmod>2026-10-06T09:24:26Z</lastmod></url>
  <url><loc>https://www.parlament.ch:443/press-releases/Pages/mm-int-2026-10-05.aspx</loc><lastmod>2026-10-05T15:01:17Z</lastmod></url>
  <url><loc>https://www.parlament.ch:443/press-releases/Pages/mm-rk-s-2026-10-20.aspx</loc><lastmod>2026-10-20T16:00:00Z</lastmod></url>
  <url><loc>https://www.parlament.ch:443/press-releases/Pages/mm-sgk-n-2022-05-03.aspx</loc><lastmod>2022-05-03T16:00:00Z</lastmod></url>
</urlset>"""
CDX = ("https://www.parlament.ch/press-releases/Pages/mm-sgk-n-2025-01-10.aspx\n"
       "https://www.parlament.ch/press-releases/Pages/mm-sgk-n-2025-01-10.aspx?lang=1036\n"
       "https://www.parlament.ch/press-releases/Pages/mm-int-del-a-2025-02-01.aspx\n")


class Client:
    """Answers the sitemap, the Wayback index and the release pages."""

    def __init__(self, pages):
        self.pages, self.asked = pages, []

    def get_text(self, url, feed, slug, **_kw):
        self.asked.append(url)
        if url == rel.SITEMAP:
            return SITEMAP
        if url.startswith("https://web.archive.org/cdx/"):
            return CDX
        for key, answer in self.pages.items():
            if "/{0}.aspx".format(key) in url:
                if isinstance(answer, int):
                    raise FetchError(url, feed, slug, 1, urllib.error.HTTPError(url, answer, "x", {}, None))
                return answer
        raise AssertionError("unexpected fetch " + url)


class Parsing(unittest.TestCase):
    def test_numbers_are_business_numbers_never_dates(self):
        self.assertEqual(rel.numbers("am 21.08.2026 die Motion (26.4067) und 19.320, Art. 5 Abs. 8"),
                         ["26.4067", "19.320"])
        self.assertEqual(rel.business_id("26.4067", TODAY), 20264067)
        self.assertEqual(rel.business_id("19.320", TODAY), 20190320)
        self.assertEqual(rel.business_id("98.015", TODAY), 19980015)

    def test_keys(self):
        self.assertEqual(rel.parse_key("mm-sgk-n-2026-08-21"), ("SGK-N", "N", "2026-08-21"))
        self.assertEqual(rel.parse_key("mm-sik-s-2026-10-27"), ("SiK-S", "S", "2026-10-27"))
        self.assertEqual(rel.parse_key("mm-gpk-ns-2026-01-27-2"), ("GPK-NS", "NS", "2026-01-27"))
        self.assertIsNone(rel.parse_key("mm-int-2026-10-05"))
        self.assertEqual(sorted(rel.sitemap_keys(SITEMAP)), ["mm-rk-s-2026-10-20", "mm-sgk-n-2022-05-03"])
        self.assertEqual(ch_store.committee_name("SGK-N"), "Kommission für soziale Sicherheit und Gesundheit Nationalrat")

    def test_release_sections_and_decisions(self):
        got = rel.parse(page())
        self.assertEqual(got["date"], "2026-10-20")
        self.assertTrue(got["title"].startswith("Für eine wirksame Bekämpfung der Schusswaffengewalt"))
        heads = [s["heading"] for s in got["sections"]]
        # The first section sits under the release's own title, with its lead;
        # zero-width spaces in the published headings are gone.
        self.assertEqual(heads[1:], ["Punktuelle Anpassungen im Bereich der Landesverweisung", "Weitere Beschlüsse"])
        text = json.dumps(got, ensure_ascii=False)
        # Never the contacts box, never the closing 'Die Kommission hat am ... getagt'.
        self.assertNotIn("+41", text)
        self.assertNotIn("getagt", text)
        rows = rel.decisions(got["sections"])
        by = {(seq, n): t for seq, n, _h, t in rows}
        # 'Weitere Beschlüsse' is one decision per business, with the item citing it.
        self.assertIn("häuslicher Gewalt", by[(2, "25.4556")])
        self.assertNotIn("Singapur", by[(2, "25.4556")])
        self.assertIn("Menschenhandels", by[(2, "20.3630")])

    def test_classified_per_decision_in_german(self):
        rows = {n: rel.classify(h, t, n) for _s, n, h, t in rel.decisions(rel.parse(page())["sections"])}
        self.assertEqual(rows["20.3630"][0], [12])
        self.assertEqual(rows["26.061"][0], [])
        self.assertEqual(rows["25.4556"][0], [])

    def test_ivg_is_masked_outside_abortion_context(self):
        self.assertIn("Invalidenversicherungsgesetz", rel.mask("Die Änderung des IVG (Art. 42)."))
        self.assertIn("IVG", rel.mask("IVG und Schwangerschaftsabbruch"))


class Pull(unittest.TestCase):
    def test_sitemap_archive_and_missing(self):
        conn = store()
        client = Client({KEY: page(), "mm-sgk-n-2025-01-10": 404})
        s = rel.pull(conn, client, TODAY.isoformat(), log=lambda *_: None)
        self.assertEqual((s["sitemap"], s["archive"], s["read"], s["missing"], s["gaps"]), (1, 1, 1, 1, 0))
        got = dict(conn.execute("SELECT release_key, status || '/' || found_by FROM ch_committee_releases"))
        self.assertEqual(got, {KEY: "read/sitemap", "mm-sgk-n-2025-01-10": "missing/archive"})
        r = conn.execute("SELECT committee, council, date, areas FROM ch_committee_releases WHERE release_key = ?",
                         (KEY,)).fetchone()
        self.assertEqual(r, ("RK-S", "S", "2026-10-20", "[12]"))
        # Pages are asked in German; the 2022 release is before the legislature.
        self.assertTrue(any(u.endswith(KEY + ".aspx?lang=1031") for u in client.asked))
        self.assertFalse(any("2022" in u for u in client.asked))
        # A second run reads nothing: same lastmod, the Wayback index already asked.
        client.asked = []
        s = rel.pull(conn, client, TODAY.isoformat(), log=lambda *_: None)
        self.assertEqual((s["read"], s["archive"]), (0, 0))
        self.assertEqual(client.asked, [rel.SITEMAP])

    def test_a_refusal_stops_the_run(self):
        conn = store()
        s = rel.pull(conn, Client({KEY: 403, "mm-sgk-n-2025-01-10": page()}), TODAY.isoformat(),
                     log=lambda *_: None)
        self.assertEqual((s["stopped"], s["read"], s["gaps"]), ("refused", 0, 1))
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM ch_committee_releases WHERE status = 'queued'").fetchone()[0], 1)


class Page(unittest.TestCase):
    def ch(self):
        conn = store()
        rel.pull(conn, Client({KEY: page(), "mm-sgk-n-2025-01-10": 404}), TODAY.isoformat(), log=lambda *_: None)
        conn.executemany("INSERT INTO ch_businesses (business_id, short_number, business_type, title_de, status, "
                         "status_date, areas) VALUES (?,?,?,?,?,?,?)", [
                             (20203630, "20.3630", "Mo.", "Menschenhandel bekämpfen", "In Kommission des Ständerats",
                              "2026-06-01", "[12]"),
                             (20254556, "25.4556", "Mo.", "Rahmengesetz für den Schutz vor häuslicher Gewalt",
                              "Erledigt", "2026-10-01", "[12]"),
                             (20260061, "26.061", "BRG", "Rechtshilfe Singapur", "Eingereicht", None, "[11]")])
        conn.executemany("INSERT INTO mi_groups (cc, source, kind, group_key, group_name, name, role, last_seen) "
                         "VALUES ('ch', 'ch-committees', 'committee', ?, ?, ?, ?, '2026-10-29')", [
                             ("5", "Kommission für Rechtsfragen Ständerat", "Andrea Caroni", "Präsident/in"),
                             ("5", "Kommission für Rechtsfragen Ständerat", "Anna Muster", "Mitglied")])
        conn.commit()
        return conn

    def test_a_card_per_business_with_each_decision(self):
        got, order = ccp.legs(self.ch(), "ch", {12: "Family"}, TODAY)
        self.assertEqual([label for _s, label in order], ["Ständerat"])
        leg = got["st-nderat"]
        cards = {c["t"]: c for c in leg["cards"]}
        # Ours by the decision's text (20.3630) or by the stored business (25.4556);
        # migration only (26.061) and off-ground decisions are left out.
        self.assertEqual(sorted(cards), ["20.3630 Menschenhandel bekämpfen",
                                         "24.4432 Weitere Beschlüsse", "24.4438 Weitere Beschlüsse",
                                         "25.4556 Rahmengesetz für den Schutz vor häuslicher Gewalt"])
        mo = cards["20.3630 Menschenhandel bekämpfen"]
        self.assertEqual((mo["ty"], mo["st"], mo["c"]),
                         ("Mo.", "open", "Kommission für Rechtsfragen Ständerat (RK-S)"))
        line = mo["s"][0]
        self.assertEqual((line["d"], line["loc"]), ("2026-10-20", "RK-S"))
        self.assertTrue(line["u"].endswith("/press-releases/Pages/mm-rk-s-2026-10-20.aspx"))
        self.assertTrue(line["b"].startswith("Weitere Beschlüsse: In der gemeinsamen Beratung der Motion Streiff"))
        self.assertEqual(mo["p"][0]["u"], ccp.CH_CURIA.format(20203630))
        self.assertEqual(cards["25.4556 Rahmengesetz für den Schutz vor häuslicher Gewalt"]["st"], "closed")
        self.assertEqual(leg["committees"], [["Kommission für Rechtsfragen Ständerat (RK-S) · 2 seats · president "
                                              "Andrea Caroni · latest decisions 20 October 2026", None]])
        self.assertIn("confidential by law (Art. 47 ParlG)", leg["about"])

    def test_page_says_meetings_are_confidential(self):
        with tempfile.TemporaryDirectory() as site:
            paths = ccp.write(site, "ch", "Switzerland", self.ch(), {"12": "Family"}, TODAY)
            with open(paths[0], encoding="utf-8") as h:
                html = h.read()
        self.assertIn("Committee meetings of the Federal Assembly are confidential", html)
        self.assertIn("businesses still before Parliament", html)
        self.assertIn("Menschenhandel bekämpfen", html)


if __name__ == "__main__":
    unittest.main()
