import os
import socket
import threading
import unittest
import tempfile

from src import geo_routes
from src.http import ffmpeg_env


class RoutesTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.path = os.path.join(self.dir, "routes.yaml")
        with open(self.path, "w") as fh:
            fh.write("routes:\n  - host: diputados.gob.mx\n    country: MX\n"
                     "  - host: ilga.gov\n    country: us\n")
        self.routes = geo_routes.load(self.path)

    def test_load_lowercases(self):
        self.assertEqual(self.routes, {"diputados.gob.mx": "mx", "ilga.gov": "us"})

    def test_subdomain_matches(self):
        self.assertEqual(geo_routes.country_for("https://gaceta.diputados.gob.mx/x", self.routes), "mx")
        self.assertEqual(geo_routes.country_for("https://www.ilga.gov/", self.routes), "us")
        self.assertIsNone(geo_routes.country_for("https://notilga.gov/", self.routes))
        self.assertIsNone(geo_routes.country_for("https://www.parliament.uk/", self.routes))

    def test_proxy_needs_env(self):
        url = "https://sitl.diputados.gob.mx/"
        self.assertIsNone(geo_routes.proxy_for(url, env={}, routes=self.routes))
        self.assertEqual(geo_routes.proxy_for(url, env={"GEO_PROXY_MX": "127.0.0.1:9252"},
                                              routes=self.routes), ("127.0.0.1", 9252))
        self.assertEqual(geo_routes.proxy_for(url, env={"GEO_PROXY_MX": "http://10.0.0.2:8080/"},
                                              routes=self.routes), ("10.0.0.2", 8080))
        self.assertEqual(geo_routes.proxy_for(url, env={"GEO_PROXY_MX": "http://u%40x:p@gw.example:7000"},
                                              routes=self.routes), ("gw.example", 7000, "u@x:p"))

    def test_child_env(self):
        env = geo_routes.child_env("https://ilga.gov/v.mp4", base={"GEO_PROXY_US": "127.0.0.1:9251"},
                                   routes=self.routes)
        self.assertEqual(env["https_proxy"], "http://127.0.0.1:9251")
        env = geo_routes.child_env("https://example.org/", base={"GEO_PROXY_US": "127.0.0.1:9251"},
                                   routes=self.routes)
        self.assertNotIn("https_proxy", env)

    def test_repo_file_loads(self):
        self.assertIsInstance(geo_routes.load(), dict)


class TunnelTest(unittest.TestCase):
    """A plain http:// fetch goes through CONNECT to the target host."""

    def test_http_through_connect(self):
        seen = {}
        srv = socket.socket()
        srv.bind(("127.0.0.1", 0))
        srv.listen(1)
        port = srv.getsockname()[1]

        def serve():
            conn, _ = srv.accept()
            f = conn.makefile("rb")
            seen["connect"] = f.readline().decode()
            while f.readline() not in (b"\r\n", b""):
                pass
            conn.sendall(b"HTTP/1.1 200 Connection established\r\n\r\n")
            seen["get"] = f.readline().decode()
            while f.readline() not in (b"\r\n", b""):
                pass
            conn.sendall(b"HTTP/1.1 200 OK\r\nContent-Length: 2\r\nConnection: close\r\n\r\nok")
            conn.close()
        t = threading.Thread(target=serve, daemon=True)
        t.start()
        import urllib.request
        op = urllib.request.build_opener(*geo_routes.handlers(("127.0.0.1", port)))
        body = op.open("http://www.tsj.gob.ve/page", timeout=5).read()
        t.join(5)
        srv.close()
        self.assertEqual(body, b"ok")
        self.assertTrue(seen["connect"].startswith("CONNECT www.tsj.gob.ve:80 "))
        self.assertTrue(seen["get"].startswith("GET /page "))

    def test_paid_proxy_sends_auth(self):
        self.assertEqual(geo_routes._tunnel_headers(("h", 1, "u:p")),
                         {"Proxy-Authorization": "Basic dTpw"})
        self.assertIsNone(geo_routes._tunnel_headers(("h", 1)))


class FfmpegEnvTest(unittest.TestCase):
    def test_unrouted_url_unchanged(self):
        env = ffmpeg_env(base={"PATH": "/bin"}, url="https://example.org/x.m3u8")
        self.assertNotIn("https_proxy", env)


class InjectedOpenerTest(unittest.TestCase):
    """10 December 2026: the Mexican collectors inject their own opener (the
    Chamber's missing intermediates); with route_context their routed hosts
    still go through the proxy, with that TLS context."""

    def _client(self, **kw):
        import urllib.request
        from src.http import HttpClient

        class Injected:
            def open(self, request, timeout=None):
                return "direct"
        return HttpClient(tempfile.mkdtemp(), opener=Injected(), **kw), urllib.request.Request(
            "https://sitl.diputados.gob.mx/LXVI_leg/x")

    def test_route_context_routes_an_injected_opener(self):
        from unittest import mock
        import ssl
        ctx = ssl.create_default_context()
        client, req = self._client(route_context=ctx)
        seen = {}

        class Routed:
            def open(self, request, timeout=None):
                return "routed"

        def handlers(proxy, context=None):
            seen["proxy"], seen["context"] = proxy, context
            return []
        with mock.patch.object(geo_routes, "proxy_for", return_value=("127.0.0.1", 9252)), \
                mock.patch.object(geo_routes, "handlers", side_effect=handlers), \
                mock.patch("src.http.urllib.request.build_opener", return_value=Routed()):
            self.assertEqual(client._open(req, 5), "routed")
        self.assertEqual(seen["proxy"], ("127.0.0.1", 9252))
        self.assertIs(seen["context"], ctx)

    def test_injected_opener_without_route_context_stays_direct(self):
        from unittest import mock
        client, req = self._client()
        with mock.patch.object(geo_routes, "proxy_for", return_value=("127.0.0.1", 9252)):
            self.assertEqual(client._open(req, 5), "direct")

    def test_mexican_collectors_pass_their_context(self):
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        for name in ("mx_rollcalls.py", "mx_gaceta.py", "mx_probe.py"):
            with open(os.path.join(root, "tools", name)) as fh:
                self.assertIn("route_context=ctx", fh.read(), name)


if __name__ == "__main__":
    unittest.main()
