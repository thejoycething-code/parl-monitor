import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src import http  # noqa: E402


class DefaultPortTests(unittest.TestCase):
    def test_the_schemes_own_port_is_dropped(self):
        self.assertEqual(http.drop_default_port(
            "https://app.parlamento.pt:443/webutils/docs/doc.txt?path=abc&fich=X.txt"),
            "https://app.parlamento.pt/webutils/docs/doc.txt?path=abc&fich=X.txt")
        self.assertEqual(http.drop_default_port("http://example.org:80/a"), "http://example.org/a")

    def test_other_ports_and_plain_urls_are_kept(self):
        for url in ("https://example.org:8443/a", "http://example.org:443/a", "https://example.org/a",
                    "/relative/path", "not a url"):
            self.assertEqual(http.drop_default_port(url), url)


if __name__ == "__main__":
    unittest.main()
