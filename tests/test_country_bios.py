"""src/country_bios.py: the Wikidata pull for the country Politician Profiles
(offline: a fake client answers the SPARQL and Wikipedia requests)."""

import os
import sys
import tempfile
import unittest
import urllib.parse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import country_bios as cb  # noqa: E402


def binding(**kw):
    return {k: {"value": v} for k, v in kw.items()}


class Queries(unittest.TestCase):
    def test_positions_query_names_the_country_and_seat_classes(self):
        q = cb.positions_query("Q29")
        self.assertIn("wd:Q29", q)
        self.assertIn("wd:Q486839", q)
        self.assertIn("wd:Q4175034", q)

    def test_facts_query_asks_for_english_and_local_articles(self):
        q = cb.facts_query(["Q1", "Q2"], "es,en")
        self.assertIn("wd:Q1 wd:Q2", q)
        self.assertIn("<https://en.wikipedia.org/>", q)
        self.assertIn("<https://es.wikipedia.org/>", q)

    def test_url_is_encoded(self):
        u = cb.url_of("SELECT ?x { }")
        self.assertTrue(u.startswith(cb.SPARQL + "?format=json&query="))
        self.assertNotIn(" ", u)


class Parse(unittest.TestCase):
    def test_parse_facts(self):
        reply = {"results": {"bindings": [binding(
            p="http://www.wikidata.org/entity/Q42", b="1970-05-02T00:00:00Z", place="Madrid",
            eds="Complutense University of Madrid|", ocs="politician|lawyer|economist",
            lwiki="https://es.wikipedia.org/wiki/Ana_P%C3%A9rez")]}}
        f = cb.parse_facts(reply)["Q42"]
        self.assertEqual(f["born"], "1970-05-02")
        self.assertEqual(f["edu"], ["Complutense University of Madrid"])
        self.assertEqual(f["jobs"], ["lawyer", "economist"])          # "politician" dropped
        self.assertEqual(f["wiki"], "https://es.wikipedia.org/wiki/Ana_P%C3%A9rez")   # local when no English

    def test_english_article_first(self):
        reply = {"results": {"bindings": [binding(p="http://www.wikidata.org/entity/Q1",
                                                  wiki="https://en.wikipedia.org/wiki/A",
                                                  lwiki="https://fr.wikipedia.org/wiki/A")]}}
        self.assertEqual(cb.parse_facts(reply)["Q1"]["wiki"], "https://en.wikipedia.org/wiki/A")

    def test_summary_url_keeps_the_language(self):
        u = cb.summary_url("https://pl.wikipedia.org/wiki/Jan_Kowalski_(polityk)")
        self.assertEqual(u, "https://pl.wikipedia.org/api/rest_v1/page/summary/Jan_Kowalski_%28polityk%29")

    def test_parse_summary_caps_at_a_sentence(self):
        got = {"extract": "One. " * 400, "title": "T", "content_urls": {"desktop": {"page": "https://x/wiki/T"}}}
        s = cb.parse_summary(got, "https://x/wiki/T")
        self.assertLessEqual(len(s["text"]), 1200)
        self.assertTrue(s["text"].endswith("."))
        self.assertEqual(s["url"], "https://x/wiki/T")
        self.assertIsNone(cb.parse_summary({"extract": ""}, "u"))


class FakeClient:
    def __init__(self, facts, summary):
        self.facts, self.summary, self.urls = facts, summary, []

    def get_json(self, url, feed, slug, timeout=None, archive=True):
        self.urls.append(url)
        if "rest_v1/page/summary" in url:
            return self.summary
        return self.facts


class Fetch(unittest.TestCase):
    def setUp(self):
        self._match = cb.match_country
        cb.match_country = lambda client, conn, cc, log=print: {"7": "Q42", "8": "Q42"} if cc == "es" else {}

    def tearDown(self):
        cb.match_country = self._match

    def client(self):
        facts = {"results": {"bindings": [binding(p="http://www.wikidata.org/entity/Q42",
                                                  wiki="https://en.wikipedia.org/wiki/Ana")]}}
        return FakeClient(facts, {"extract": "Ana is a Spanish politician.", "title": "Ana"})

    def test_keys_and_summary(self):
        c = self.client()
        out = cb.fetch(c, None, ["es", "fr"], log=lambda *_: None)
        self.assertEqual(sorted(out), ["es:7", "es:8"])
        self.assertEqual(out["es:7"]["summary"]["text"], "Ana is a Spanish politician.")
        self.assertTrue(all(urllib.parse.urlparse(u).netloc for u in c.urls))

    def test_kept_summary_is_not_fetched_again(self):
        c = self.client()
        old = {"es:7": {"wiki": "https://en.wikipedia.org/wiki/Ana", "summary": {"text": "kept"}},
               "es:8": {"wiki": "https://en.wikipedia.org/wiki/Ana", "summary": {"text": "kept"}}}
        out = cb.fetch(c, None, ["es"], old=old, log=lambda *_: None)
        self.assertEqual(out["es:7"]["summary"]["text"], "kept")
        self.assertFalse([u for u in c.urls if "summary" in u])

    def test_saved_after_each_country(self):
        seen = []
        cb.fetch(self.client(), None, ["es", "fr"], log=lambda *_: None,
                 on_country=lambda part: seen.append(sorted(part)))
        self.assertEqual(len(seen), 2)
        self.assertEqual(seen[0], ["es:7", "es:8"])

    def test_no_country_started_after_the_deadline(self):
        logs = []
        out = cb.fetch(self.client(), None, ["es"], log=logs.append, deadline=0)
        self.assertEqual(out, {})
        self.assertTrue(any("out of time" in line for line in logs))

    def test_save_and_load(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "b.json")
            cb.save({"es:7": {"qid": "Q42", "born": None}}, p)
            self.assertEqual(cb.load(p)["es:7"]["qid"], "Q42")
            self.assertEqual(cb.load(os.path.join(d, "none.json")), {})


class Configured(unittest.TestCase):
    def test_uk_chambers_left_to_the_uk_pull(self):
        ccs = {r[0] for r in cb.configured()}
        self.assertFalse(ccs & set(cb.UK_CHAMBERS))
        self.assertIn("pl", ccs)

    def test_a_chamber_without_a_route_falls_back_to_the_generic_match(self):
        # Argentina's Senate has no photo route (review on #576).
        self.assertIn("ar", cb.COUNTRY)
        for cc in {r[0] for r in cb.configured()} - {"eu"}:
            self.assertIn(cc, set(cb.COUNTRY) | set(cb.GENERIC), cc)

    def test_ireland_without_a_member_list_uses_the_vote_page(self):
        from tests import test_ie_votes as tie
        got = cb.roster_members(tie.store(), "ie")
        self.assertTrue(got)
        self.assertTrue(all(isinstance(k, str) and n for k, n, _x, _a in got))

    def test_every_country_has_a_route(self):
        from src import country_politicians as cpol
        routed = {r[0] for r in cb.configured()} | set(cb.GENERIC)
        self.assertEqual(sorted(set(cpol.countries()) - routed), [])


if __name__ == "__main__":
    unittest.main()
