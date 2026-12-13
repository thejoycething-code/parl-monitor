"""Has the Mac Mini's public address moved off a site's exception list?

    python3 tools/ip_watch.py          # print the lines (empty: all well)

Some sites let the Mini past their CAPTCHA or bot challenge only because
their staff put its address on an exception list (config/ip_allowlists.yaml).
The Mini is on home broadband, whose address changes now and then; when it
does, those sites answer with the challenge again. Hungary went dark from
about 7 December 2026 that way, and only the logs' CAPTCHA gaps said so.
This finds it the same morning, for the 07:30 health DM (tools/health_summary.py).

It only reads our own address (two plain lookups) and the config. It never
retries a challenged site from elsewhere: the fix is an email with the new
address, which Chris sends.
"""

from __future__ import annotations

import ipaddress
import os
import sys
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONFIG = os.path.join(ROOT, "config", "ip_allowlists.yaml")
LOOKUPS = ("https://api.ipify.org", "https://icanhazip.com")


def load(path=CONFIG):
    import yaml
    try:
        with open(path, encoding="utf-8") as handle:
            data = yaml.safe_load(handle) or {}
    except OSError:
        return []
    return [e for e in data.get("allowlists") or [] if e.get("address")]


def public_address(lookups=LOOKUPS, opener=None):
    """Our public IPv4 address, or None when no lookup answers sensibly."""
    opener = opener or (lambda url: urllib.request.urlopen(url, timeout=15).read())
    for url in lookups:
        try:
            text = opener(url).decode("ascii", "replace").strip()
            return str(ipaddress.IPv4Address(text))
        except Exception:                                   # noqa: BLE001
            continue
    return None


def lines(current, entries):
    """The health DM lines: one per allowlist whose address is not ours."""
    if not entries:
        return []
    if current is None:
        return ["• :grey_question: the Mini's public address could not be read, so the "
                "{0} site exception list(s) were not checked (tools/ip_watch.py)".format(len(entries))]
    out = []
    for e in entries:
        if str(e["address"]) == current:
            continue
        if str(e.get("pending") or "") == current:
            out.append("• :hourglass: {0}: new address {1} sent to {2}, awaiting their "
                       "confirmation (then set address in config/ip_allowlists.yaml)".format(
                           e["name"], current, e.get("contact", "?")))
            continue
        out.append("• :warning: {0}: the Mini's address is now {1}, but they allowlisted {2}; "
                   "their challenge is back until we email the new address to {3}".format(
                       e["name"], current, e["address"], e.get("contact", "?")))
    return out


def watch_lines(path=CONFIG, opener=None):
    entries = load(path)
    if not entries:
        return []
    return lines(public_address(opener=opener), entries)


def main(argv=None):
    for line in watch_lines():
        print(line)
    return 0


if __name__ == "__main__":
    sys.exit(main())
