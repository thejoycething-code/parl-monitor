"""Tell a geographic block from a bot check, WAF or IP block (10 December 2026).

Chris, 10 December 2026: a country-only block on a public parliamentary site
may be reached through a connection in that country. Bot checks, CAPTCHAs,
WAF challenges and logins stay off limits. This probe asks each host in
config/geo_probe_hosts.tsv once from three places:

  direct  our own connection (the UK);
  gb      a Tor circuit that exits in the UK (control: same country, other IP);
  home    a Tor circuit that exits in the host's own country.

Verdict: "geo" only when direct and gb both fail and home answers a real page
with no challenge markers. A host the gb exit reaches but direct does not is
an IP block on our network: not worked around. A challenge page anywhere is
"challenge": left alone. Read-only, one GET per host per route, honest UA.

Needs Tor instances listening as SOCKS on 127.0.0.1 (see docs/geo-routes.md):
GEO_SOCKS_<CC>=host:port, e.g. GEO_SOCKS_US=127.0.0.1:9151, GEO_SOCKS_GB=...
Usage: python3 tools/geo_probe.py [--only us,mx] > probe.tsv
"""
import os
import re
import subprocess
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from src.http import DEFAULT_CONTACT, USER_AGENT_TEMPLATE  # noqa: E402

UA = USER_AGENT_TEMPLATE.format(contact=DEFAULT_CONTACT)
HOSTS = os.path.join(os.path.dirname(__file__), "..", "config", "geo_probe_hosts.tsv")
CHALLENGE = re.compile(
    r"just a moment|cf-chl|challenge-platform|captcha|attention required|"
    r"sucuri website firewall|incapsula|_incapsula_|px-captcha|ddos-guard|"
    r"verify you are human|access denied|request rejected|web application firewall",
    re.I)
GEO = re.compile(
    r"desde tu ubicaci|your (country|region|location)|not available in your|"
    r"geo.?block|country.?block|solo admite conexiones", re.I)


def fetch(url, socks=None, timeout=25):
    cmd = ["curl", "-sS", "-L", "--max-redirs", "4", "-m", str(timeout),
           "-A", UA, "-o", "-", "-w", "\n__META__ %{http_code} %{size_download} %{remote_ip}",
           "-D", "/dev/stderr", url]
    if socks:
        cmd[1:1] = ["--socks5-hostname", socks]
    t0 = time.time()
    p = subprocess.run(cmd, capture_output=True, timeout=timeout + 10)
    out = p.stdout.decode("utf-8", "replace")
    head = p.stderr.decode("utf-8", "replace")
    body, _, meta = out.rpartition("\n__META__ ")
    code = meta.split()[0] if meta else "000"
    title = re.search(r"<title[^>]*>(.*?)</title>", body, re.I | re.S)
    server = re.findall(r"(?im)^server:\s*(.+)$", head)
    return {
        "code": code,
        "secs": round(time.time() - t0, 1),
        "bytes": len(body),
        "title": (title.group(1).strip()[:60] if title else "").replace("\t", " "),
        "server": (server[-1].strip() if server else ""),
        "cf": "cf-ray" in head.lower(),
        "challenge": bool(CHALLENGE.search(body[:20000])) or "cf-mitigated" in head.lower(),
        "geo": bool(GEO.search(body[:20000])),
        "err": (head.strip().splitlines() or [""])[-1][:80] if p.returncode else "",
    }


def ok(r):
    return r["code"].startswith(("2", "3")) and not r["challenge"] and not r["geo"] and r["bytes"] > 200


def verdict(d, g, h):
    if h is None:
        return "no-route"
    if any(r and r["challenge"] for r in (d, g, h)):
        return "challenge"
    if ok(d):
        return "open"
    if g and ok(g):
        return "ip-block"
    if ok(h):
        return "geo"
    return "down-everywhere"


def show(r):
    if r is None:
        return "-"
    bits = [r["code"], f'{r["secs"]}s', f'{r["bytes"]}B', r["server"], r["title"]]
    if r["challenge"]:
        bits.append("CHALLENGE")
    if r["geo"]:
        bits.append("GEO-PAGE")
    if r["err"]:
        bits.append(r["err"])
    return " | ".join(b for b in bits if b)


def main(argv):
    only = None
    if "--only" in argv:
        only = set(argv[argv.index("--only") + 1].split(","))
    gb = os.environ.get("GEO_SOCKS_GB")
    print("country\turl\tverdict\tdirect\tgb_exit\thome_exit\tnote")
    for line in open(HOSTS, encoding="utf-8"):
        if not line.strip() or line.startswith("#"):
            continue
        cc, url, note = (line.rstrip("\n").split("\t") + ["", ""])[:3]
        if only and cc not in only:
            continue
        home = os.environ.get(f"GEO_SOCKS_{cc.upper()}")
        d = fetch(url)
        g = fetch(url, gb) if gb else None
        h = fetch(url, home) if home else None
        print("\t".join([cc, url, verdict(d, g, h), show(d), show(g), show(h), note]), flush=True)
        time.sleep(2)


if __name__ == "__main__":
    main(sys.argv[1:])
