"""Access requests awaiting an answer, for the Data health pages (Chris,
2 December 2026: mark the Argentine Chamber and Tasmania "access pending"
rather than plain gaps).

config/access-requests.yaml lists each request: what it would let the monitor
read, the hosts, the gaps-table feeds it explains, when it went out and was
chased. Nothing here fetches anything.

    load(path=None) -> [request dicts]
    for_cc(requests, ccs) -> the requests of those countries (None: all)
    tag(gaps, requests) -> gaps, each matching one given "pending": its id
"""

from __future__ import annotations

import datetime
import os
import re

import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PATH = os.path.join(ROOT, "config", "access-requests.yaml")


def _day(v):
    return v.isoformat() if isinstance(v, datetime.date) else (str(v) if v else "")


def load(path=None):
    try:
        with open(path or PATH, encoding="utf-8") as handle:
            raw = yaml.safe_load(handle) or []
    except FileNotFoundError:
        return []
    out = []
    for r in raw:
        chased = sorted(_day(d) for d in (r.get("chased") or []))
        out.append({"id": r["id"], "cc": r["cc"], "what": r["what"], "hosts": list(r.get("hosts") or []),
                    "feeds": list(r.get("feeds") or []), "match": r.get("match") or "",
                    "asked": _day(r.get("asked")), "chased": chased,
                    "last": max([_day(r.get("asked"))] + chased), "with": r.get("with") or "",
                    "note": r.get("note") or ""})
    return out


def for_cc(requests, ccs=None):
    return [r for r in requests if ccs is None or r["cc"] in ccs]


def tag(gaps, requests):
    for g in gaps:
        for r in requests:
            if g["f"] not in r["feeds"]:
                continue
            if r["match"] and not any(re.search(r["match"], x, re.I) for x in g["ex"]):
                continue
            g["pending"] = r["id"]
            break
    return gaps
