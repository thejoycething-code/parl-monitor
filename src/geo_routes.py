"""In-country routes for public parliamentary hosts behind a country-only block.

Chris, 10 December 2026 (project instructions): "geographic (country-only)
blocks on public parliamentary sites may be routed around with a VPN or proxy
in that country ... This does not extend to bot checks or CAPTCHAs." So:

  * A host is listed in config/geo_routes.yaml only after tools/geo_probe.py
    found it "geo": our UK connection and a UK Tor exit both fail, and an exit
    in the host's own country gets a real page with no challenge.
  * The route is an HTTP CONNECT proxy per country, named by the environment:
    GEO_PROXY_<CC>=127.0.0.1:<port> (a Tor instance with ExitNodes {<cc>} and
    an HTTPTunnelPort, docs/geo-routes.md). No proxy set: the host is asked
    directly, as before, and fails as before.
  * Everything else stays the same through the route: the honest User-Agent,
    the per-host throttle, the raw archive. A challenge page through the route
    is a refusal like any other (src/http.py rejection_page): nothing is solved.

Both http:// and https:// go through CONNECT (Tor's tunnel port speaks only
CONNECT), so TLS is end to end and verified against the real host.
"""
import http.client
import os
import urllib.parse
import urllib.request

ROUTES_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                           "config", "geo_routes.yaml")
_cache = {}
# The local proxy is spoken to in the clear (CONNECT); the site itself is still
# reached over TLS through the tunnel. Not a plain-HTTP source.
_PROXY = "http"


def load(path=None):
    """{host: country} from config/geo_routes.yaml (hosts lower-case)."""
    path = path or ROUTES_PATH
    try:
        mtime = os.path.getmtime(path)
    except OSError:
        return {}
    hit = _cache.get(path)
    if hit and hit[0] == mtime:
        return hit[1]
    import yaml
    with open(path, encoding="utf-8") as fh:
        data = yaml.safe_load(fh) or {}
    routes = {}
    for row in data.get("routes") or []:
        routes[str(row["host"]).lower()] = str(row["country"]).lower()
    _cache[path] = (mtime, routes)
    return routes


def country_for(url, routes=None):
    """The country a URL's host is routed through, or None. A listed host
    covers its subdomains (gaceta.diputados.gob.mx under diputados.gob.mx)."""
    host = (urllib.parse.urlsplit(url).hostname or "").lower()
    routes = load() if routes is None else routes
    while host:
        if host in routes:
            return routes[host]
        host = host.partition(".")[2]
    return None


def proxy_for(url, env=None, routes=None):
    """(host, port) of the country's CONNECT proxy for this URL, or None."""
    cc = country_for(url, routes)
    if not cc:
        return None
    value = (os.environ if env is None else env).get("GEO_PROXY_" + cc.upper(), "").strip()
    if not value:
        return None
    value = value.split("://", 1)[-1].rstrip("/")
    auth = None
    if "@" in value:
        # A paid in-country proxy (Chris's go needed to buy one): user:pass@host:port,
        # kept in ~/runner/env from Pass, never in the repo.
        auth, _, value = value.rpartition("@")
        auth = urllib.parse.unquote(auth)
    host, _, port = value.rpartition(":")
    if auth:
        return (host or "127.0.0.1", int(port), auth)
    return (host or "127.0.0.1", int(port))


def _tunnel_headers(proxy):
    if len(proxy) > 2 and proxy[2]:
        import base64
        return {"Proxy-Authorization": "Basic " + base64.b64encode(proxy[2].encode()).decode()}
    return None


def child_env(url, base=None, env=None, routes=None):
    """Environment for a child (ffmpeg, curl, yt-dlp) fetching this URL: the
    route's proxy as http_proxy/https_proxy when the host is routed."""
    out = dict(os.environ if base is None else base)
    proxy = proxy_for(url, env=env if env is not None else out, routes=routes)
    if proxy:
        p = "{0}://{1}:{2}".format(_PROXY, *proxy[:2])
        if len(proxy) > 2:
            p = "{0}://{1}@{2}:{3}".format(_PROXY, urllib.parse.quote(proxy[2], safe=":"), *proxy[:2])
        for k in ("http_proxy", "https_proxy", "HTTP_PROXY", "HTTPS_PROXY"):
            out[k] = p
    return out


def _split_hostport(netloc, default):
    host, sep, port = netloc.rpartition(":")
    if sep and port.isdigit() and "]" not in port:
        return host.strip("[]"), int(port)
    return netloc.strip("[]"), default


class TunnelHTTPHandler(urllib.request.HTTPHandler):
    """Plain http:// through a CONNECT tunnel."""

    def __init__(self, proxy):
        super().__init__()
        self.proxy = proxy

    def http_open(self, req):
        target = _split_hostport(req.host, 80)
        phost, pport = self.proxy[:2]
        hdrs = _tunnel_headers(self.proxy)

        def factory(_host, **kw):
            conn = http.client.HTTPConnection(phost, pport, **kw)
            conn.set_tunnel(*target, headers=hdrs)
            return conn
        return self.do_open(factory, req)


class TunnelHTTPSHandler(urllib.request.HTTPSHandler):
    """https:// through a CONNECT tunnel; TLS (and SNI) to the real host."""

    def __init__(self, proxy, context=None):
        super().__init__(context=context)
        self.proxy = proxy
        self._ctx = context

    def https_open(self, req):
        target = _split_hostport(req.host, 443)
        phost, pport = self.proxy[:2]
        hdrs = _tunnel_headers(self.proxy)
        ctx = self._ctx

        def factory(_host, **kw):
            kw.pop("context", None)
            conn = http.client.HTTPSConnection(phost, pport, context=ctx, **kw)
            conn.set_tunnel(*target, headers=hdrs)
            return conn
        return self.do_open(factory, req, context=ctx)


def handlers(proxy, context=None):
    return [TunnelHTTPHandler(proxy), TunnelHTTPSHandler(proxy, context=context)]


def curl_args(url, env=None):
    """curl's proxy arguments for this URL (empty when it is not routed)."""
    proxy = proxy_for(url, env=env)
    if not proxy:
        return []
    if len(proxy) > 2:
        return ["-x", "{0}://{1}:{2}".format(_PROXY, *proxy[:2]), "--proxy-user", proxy[2]]
    return ["-x", "{0}://{1}:{2}".format(_PROXY, *proxy)]


if __name__ == "__main__":
    # python3 -m src.geo_routes curl-args URL   (for the job scripts' reachability checks)
    import sys
    if len(sys.argv) == 3 and sys.argv[1] == "curl-args":
        print(" ".join(curl_args(sys.argv[2])))
    else:
        sys.exit("usage: python3 -m src.geo_routes curl-args URL")
