"""Brazil's Ministers page (29 October 2026): src/br_ministers.py (parse,
match, store, read), tools/pull_br_ministers.py (a refusal keeps the rows)
and src/country_ministers_page.py, on the Planalto's page as read from the
Mac Mini on 29 October 2026 (tests/fixtures/br_ministers/). No network."""

import datetime
import gzip
import os
import sqlite3
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src import br_ministers as bm, br_store, country_ministers_page as cmp, db  # noqa: E402
from src.http import FetchError  # noqa: E402
import pull_br_ministers as pull  # noqa: E402

FIX = os.path.join(ROOT, "tests", "fixtures", "br_ministers", "ministros-1.html.gz")
STAMP = "2026-10-29T11:00:00+00:00"
LATER = "2026-11-05T11:00:00+00:00"
TODAY = datetime.date(2026, 10, 29)


def page():
    with gzip.open(FIX, "rt", encoding="utf-8") as fh:
        return fh.read()


class Client:
    def __init__(self, refuse=False, body=None):
        self.refuse, self.body, self.asked = refuse, body, []

    def get_text(self, url, feed, slug, **_kw):
        self.asked.append(url)
        if self.refuse:
            raise FetchError(url, feed, slug, 1, "HTTP Error 403: Forbidden")
        return self.body if self.body is not None else page()


def store():
    conn = db.init_db(sqlite3.connect(":memory:"))
    br_store.ensure_schema(conn)
    # (key, name, party, uf, in_office, as_of), as the Mini's members on 29 October 2026
    rows = [("camara-220639", "Guilherme Boulos", "PSOL", "SP", 0, "2025-10-15"),
            ("camara-141470", "José Guimarães", "PT", "CE", 0, "2026-04-08"),
            ("camara-204503", "Alexandre Padilha", "PT", "SP", 0, "2022-12-21"),
            ("camara-74471", "André de Paula", "PSD", "PE", 0, "2022-12-21"),
            ("camara-74439", "Wolney Queiroz", "PDT", "PE", 0, "2022-12-21"),
            ("senado-5016", "Wellington Dias", "PT", "PI", 0, "2026-04-29"),
            ("senado-4610", "Alexandre Silveira", "PSD", "MG", 0, "2022-12-20"),
            # namesakes who are not ministers: sitting, of an old legislature, or not the name's start or end
            ("camara-141555", "Vinicius Carvalho", "PL", "SP", 1, "2026-10-24"),
            ("senado-5002", "Luiz Henrique", "MDB", "SC", 0, "2014-12-10"),
            ("senado-916", "João Ribeiro", "PL", "TO", 0, "2013-12-17"),
            ("camara-235800", "Jorge Araújo", "PP", "BA", 0, "2026-10-10"),
            ("camara-220542", "Alexandre Guimarães", "MDB", "TO", 1, "2026-10-20"),
            ("camara-150418", "Márcio Marinho", "REPUBLICANOS", "BA", 1, "2026-10-20")]
    conn.executemany("INSERT INTO br_members (member_key, chamber, source_id, name, party, uf, in_office, as_of, "
                     "last_seen) VALUES (?,?,?,?,?,?,?,?,'2026-10-23')",
                     [(k, k.split("-")[0], k.split("-")[1], n, p, u, i, a) for k, n, p, u, i, a in rows])
    return conn


class ParseTest(unittest.TestCase):
    def test_the_planaltos_list(self):
        got = bm.parse(page())
        self.assertEqual(got["updated"], "2026-05-05")
        posts = got["posts"]
        self.assertEqual(len(posts), 38)
        self.assertEqual(posts[0]["name"], "Miriam Belchior")
        self.assertEqual(posts[0]["portfolio"], "Casa Civil da Presidência da República")
        self.assertEqual(posts[0]["gender"], "f")
        groups = [p["group"] for p in posts]
        self.assertEqual((groups.count(bm.PRESIDENCY), groups.count(bm.STATUS), groups.count(bm.MINISTRY)), (5, 2, 31))
        agu = next(p for p in posts if p["title"] == "Advocacia-Geral da União")
        self.assertEqual((agu["name"], agu["portfolio"]), ("Jorge Rodrigo Araújo Messias", "Advocacia-Geral da União"))
        gsi = next(p for p in posts if "Segurança Institucional" in p["title"])
        self.assertEqual(gsi["portfolio"], "Gabinete de Segurança Institucional da Presidência da República")
        self.assertEqual(posts[-1]["name"], "Gustavo Costa Feliciano")

    def test_not_the_list(self):
        with self.assertRaises(bm.Unreadable):
            bm.parse("<html><title>Just a moment...</title></html>")
        with self.assertRaises(bm.Unreadable):
            bm.parse('<div id="parent-fieldname-text"><p><strong>Ministro</strong></p><p>X</p></div>')


class MatchTest(unittest.TestCase):
    def test_names(self):
        self.assertTrue(bm.names_match("Alexandre Padilha", "Alexandre Rocha Santos Padilha"))
        self.assertTrue(bm.names_match("Wellington Dias", "José Wellington Barroso de Araujo Dias"))
        self.assertTrue(bm.names_match("André de Paula", "André Carlos Alves de Paula Filho"))
        self.assertTrue(bm.names_match("Alexandre Silveira", "Alexandre Silveira de Oliveira"))
        self.assertFalse(bm.names_match("Alexandre Guimarães", "José Nobre Guimarães"))
        self.assertFalse(bm.names_match("Márcio Marinho", "Luiz Marinho"))
        self.assertTrue(bm.names_match("Wolney Queiroz", "Wolney Queiroz Maciel"))
        self.assertFalse(bm.names_match("Jorge Araújo", "Jorge Rodrigo Araújo Messias"))
        self.assertFalse(bm.names_match("João Ribeiro", "João Paulo Ribeiro Capobianco"))
        self.assertFalse(bm.names_match("Marinho", "Luiz Marinho"))          # one word is never enough

    def test_ambiguous_is_no_match(self):
        members = [("camara-1", "Luiz Marinho", "2026-10", 0, "2026-01-01"), ("senado-2", "Luiz Marinho", "2025-10", 0, "2025-01-01")]
        self.assertEqual(bm.match(members, "Luiz Marinho", TODAY), "camara-1")     # one person, two chambers: the latest
        members.append(("camara-3", "Luiz Marinho Silva", "2026-10", 0, "2026-01-01"))
        self.assertIsNone(bm.match(members, "Luiz Marinho Silva Santos", TODAY))   # two different names fit
        self.assertIsNone(bm.match([("camara-4", "Ana Souza", "2026-10", 1, "2026-01-01")], "Ana Souza", TODAY))  # sitting
        self.assertIsNone(bm.match([("senado-5", "Ana Souza", "2026-10", 0, "2014-01-01")], "Ana Souza", TODAY))  # old


class StoreTest(unittest.TestCase):
    def test_run_and_changes(self):
        conn = store()
        self.assertEqual(pull.run(conn, Client(), STAMP, log=lambda *_: None), [])
        cur = bm.current(conn)
        self.assertEqual(len(cur), 38)
        joined = {p["name"]: p["member_key"] for p in cur if p["member_key"]}
        self.assertEqual(joined, {"Guilherme Castro Boulos": "camara-220639", "José Nobre Guimarães": "camara-141470",
                                  "Alexandre Rocha Santos Padilha": "camara-204503",
                                  "André Carlos Alves de Paula Filho": "camara-74471",
                                  "José Wellington Barroso de Araujo Dias": "senado-5016",
                                  "Alexandre Silveira de Oliveira": "senado-4610",
                                  "Wolney Queiroz Maciel": "camara-74439"})
        self.assertEqual(bm.recent(conn, TODAY, 120), [])                    # the first read is the baseline
        # a week later the Planalto names a new Minister of Tourism
        changed = page().replace("Gustavo Costa Feliciano", "Fulana de Tal")
        self.assertEqual(pull.run(conn, Client(body=changed), LATER, log=lambda *_: None), [])
        rec = bm.recent(conn, datetime.date(2026, 11, 5), 120)
        self.assertEqual([(r[0], r[1], r[3]) for r in rec],
                         [("2026-11-05", "listed", "Fulana de Tal"), ("2026-11-05", "gone", "Gustavo Costa Feliciano")])
        self.assertEqual(len(bm.current(conn)), 38)

    def test_refusal_and_short_read_keep_rows(self):
        conn = store()
        pull.run(conn, Client(), STAMP, log=lambda *_: None)
        gaps = pull.run(conn, Client(refuse=True), LATER, log=lambda *_: None)
        self.assertEqual(len(gaps), 1)
        self.assertEqual(len(bm.current(conn)), 38)
        parsed = bm.parse(page())
        parsed["posts"] = parsed["posts"][:12]                               # a read cut short
        n, _matched, gone = bm.store(conn, parsed, LATER)
        self.assertEqual((n, gone), (12, None))                               # nobody marked gone
        self.assertEqual(len(bm.current(conn)), 38)
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM gaps WHERE feed = 'br-ministers'").fetchone()[0], 1)


class PageTest(unittest.TestCase):
    def test_sections(self):
        conn = store()
        pull.run(conn, Client(), STAMP, log=lambda *_: None)
        sections, seen, foot = cmp.br_sections(conn, "br", TODAY)
        self.assertEqual([s[0] for s in sections], ["presidency", "ministries", "recent"])
        self.assertEqual(seen, STAMP)
        html = sections[0][3] + sections[1][3]
        self.assertIn("Miriam Belchior", html)
        self.assertIn("Federal deputy for SP (Guilherme Boulos)", html)
        self.assertIn("Senator for PI", html)
        self.assertIn("5 May 2026", html)
        self.assertIn("no shadow cabinet", sections[2][3])
        self.assertIn("Planalto", foot)

    def test_write(self):
        import tempfile
        conn = store()
        pull.run(conn, Client(), STAMP, log=lambda *_: None)
        with tempfile.TemporaryDirectory() as tmp:
            paths = cmp.write(tmp, "br", "Brazil", conn, {}, TODAY)
            self.assertEqual(len(paths), 1)
            with open(paths[0], encoding="utf-8") as fh:
                text = fh.read()
            self.assertIn("Ministers of the Presidency", text)
            self.assertEqual(text.count('class="mn-p"'), 38)


if __name__ == "__main__":
    unittest.main()
