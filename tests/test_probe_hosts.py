"""tools/probe_hosts.py: --grep reads a one-line page element by element (8 November 2026)."""

import importlib.util
import os
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
spec = importlib.util.spec_from_file_location("probe_hosts", os.path.join(ROOT, "tools", "probe_hosts.py"))
ph = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ph)


class GrepLinesTests(unittest.TestCase):
    def test_short_lines_are_kept_as_they_are(self):
        self.assertEqual(ph.grep_lines("a\n<td>b</td>"), ["a", "<td>b</td>"])

    def test_a_long_line_is_cut_before_each_block_tag(self):
        page = "<div class='doc'>" + "x" * 2100 + "<h5 class='divisionHeader'>Ayes (74)</h5>" \
               "<table class='votesList'><tr><td>Ford</td><td>Lecce</td></tr></table></div>"
        got = ph.grep_lines(page)
        self.assertIn("<h5 class='divisionHeader'>Ayes (74)</h5>", got)
        self.assertIn("<td>Ford</td>", got)
        self.assertTrue(all(len(x) < 2200 for x in got))


if __name__ == "__main__":
    unittest.main()


def test_grep_hits_long_line_prints_each_match_in_context():
    import re
    p = ph
    line = "a" * 5000 + '"/api/search/record"' + "b" * 5000 + '"/api/norms"'
    hits = p.grep_hits(re.compile(r"/api/[a-z/]+"), line, 120)
    assert len(hits) == 2
    assert "/api/search/record" in hits[0] and len(hits[0]) < 140
    assert p.grep_hits(re.compile("zzz"), line, 120) == []
    assert p.grep_hits(re.compile("short"), "a short line", 120) == ["a short line"]


def test_links_include_script_src():
    p = ph
    body = b'<script src="main.abc.js"></script><a href="/x">x</a>'
    got = p.links("https://legispan.example/", body)
    assert "https://legispan.example/main.abc.js" in got
