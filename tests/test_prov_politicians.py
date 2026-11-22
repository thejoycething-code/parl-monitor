"""Canada's provincial legislators on the Politician Profiles design
(src/prov_politicians.py, 19 November 2026). No network: a store in memory."""

import datetime
import re
import os
import shutil
import sys
import tempfile
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import country_pages, country_politicians as cpol, db, politicians, prov_politicians as provp  # noqa: E402
from tools import wrap_site  # noqa: E402

OLD = """# Ann Ally

- **Status:** sitting
- **Source id:** `ann-ally`

## 5CA placement

- Abortion (Ontario): **+**: a vote, 2 years ago.

## Votes on our ground (1)

- old line
"""


def store():
    conn = db.init_db(db.connect(":memory:"))
    from src import prov_store
    prov_store.init(conn) if hasattr(prov_store, "init") else None
    for key, name, party, riding, sitting in (("ann-ally", "Ann Ally", "PC", "Ottawa South", 1),
                                              ("bob-gone", "Bob Gone", "LIB", "York", 0),
                                              ("cy-quiet", "Cy Quiet", "NDP", "Essex", 0)):
        conn.execute("INSERT INTO prov_members (prov, member_key, name, surname, riding, party, sitting) "
                     "VALUES ('on', ?, ?, ?, ?, ?, ?)", (key, name, name.split()[-1], riding, party, sitting))
    conn.execute("INSERT INTO prov_member_terms (prov, member_key, legislature, party, riding, start, end, source) "
                 "VALUES ('on', 'ann-ally', 43, 'PC', 'Ottawa South', '2022-08-08', NULL, 'hansard-cover')")
    conn.execute("INSERT INTO prov_divisions (division_key, prov, legislature, session, date, seq, kind, question, "
                 "stage, result, yeas, nays, source_url, areas, positions_ok) VALUES "
                 "('on-43-1-2022-11-03-1', 'on', 43, 1, '2022-11-03', '1', 'recorded', 'Bill 28 Third Reading', "
                 "'Third Reading', 'Carried', 74, 34, 'https://example.org/v', '[6]', 1)")
    for key, pos in (("ann-ally", "Yea"), ("bob-gone", "Nay")):
        conn.execute("INSERT INTO prov_votes (division_key, position, ordinal, raw_label, member_key) "
                     "VALUES ('on-43-1-2022-11-03-1', ?, 0, ?, ?)", (pos, key, key))
    conn.execute("INSERT INTO prov_speeches (speech_id, prov, sitting_key, date, subject, member_key, areas, "
                 "excerpt, seq, source_url) VALUES ('s1', 'on', 'k', '2023-03-23', 'Abortion images', 'bob-gone', "
                 "'[1]', 'My question', 1, 'https://example.org/s')")
    conn.commit()
    return conn


class Provinces(unittest.TestCase):
    def setUp(self):
        self.top = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.top, True)
        os.makedirs(os.path.join(self.top, "profiles", "ca-prov", "on"))
        with open(os.path.join(self.top, "profiles", "ca-prov", "on", "ann-ally-ann-ally.md"), "w", encoding="utf-8") as h:
            h.write(OLD)
        self.site = os.path.join(self.top, "site")
        os.makedirs(os.path.join(self.site, "ca", "members", "on"))
        for n in ("ann-ally-ann-ally", "index"):
            with open(os.path.join(self.site, "ca", "members", "on", n + ".html"), "w", encoding="utf-8") as h:
                h.write("<p>old</p>")
        with open(os.path.join(self.site, "ca", "members", "provinces.html"), "w", encoding="utf-8") as h:
            h.write("<p>old</p>")
        cpol._OLD.clear()
        self.addCleanup(cpol._OLD.clear)
        patch = mock.patch.object(cpol, "PROFILES_DIR", os.path.join(self.top, "profiles"))
        patch.start()
        self.addCleanup(patch.stop)

    def test_pages_index_and_the_old_pages_retire(self):
        moved = {}
        done = provp.write(self.site, store(), datetime.date(2026, 11, 19), moved=moved, provs=("on",))
        self.assertEqual(done, {"on": 2})                   # Ann sits; Bob has a record; Cy has neither
        ann = politicians.read_page(os.path.join(self.site, "ca", "politicians", "prov-on", cpol.page_name("ann-ally") + ".html"))
        self.assertIn("5CA placement", ann)
        self.assertIn("a vote, 2 years ago", ann)
        self.assertIn("Bill 28 Third Reading", ann)
        self.assertNotIn("with us", re.sub(r"<script.*?</script>", "", ann, flags=re.S))      # shown as cast
        self.assertIn("43th Legislature", ann)
        bob = politicians.read_page(os.path.join(self.site, "ca", "politicians", "prov-on", cpol.page_name("bob-gone") + ".html"))
        self.assertIn("Spoke in: Abortion images", bob)
        index = open(os.path.join(self.site, "ca", "provincial-politicians.html"), encoding="utf-8").read()
        self.assertIn("Ann Ally", index)
        self.assertNotIn("Bob Gone", index)                 # the index lists sitting members
        self.assertEqual(moved["/ca/members/on/ann-ally-ann-ally.html"],
                         "/ca/politicians/prov-on/{0}.html".format(cpol.page_name("ann-ally")))
        removed, _m = country_pages.retire_member_pages(self.site, moved, set(),
                                                        also=("/ca/members/on/", "/ca/members/provinces.html"))
        self.assertEqual(removed, 3)
        page = os.path.join(self.site, "ca", "5ca.html")
        with open(page, "w", encoding="utf-8") as h:
            h.write('<a href="/ca/members/on/ann-ally-ann-ally.html">Ann</a> <a href="/ca/members/provinces.html">all</a>')
        wrap_site.fix_member_links(self.site)
        got = open(page, encoding="utf-8").read()
        self.assertIn('href="/ca/politicians/prov-on/', got)
        self.assertIn('href="/ca/provincial-politicians.html"', got)

    def test_chips_from_the_old_placement(self):
        self.assertEqual(provp.chips(OLD), [["Abortion", "+"]])
        self.assertEqual(provp.chips("# X\n"), [])


if __name__ == "__main__":
    unittest.main()
