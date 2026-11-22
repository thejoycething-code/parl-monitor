"""The groups on our issues, both sides, by name (G2, G4, G6; 22 November 2026).

    from src import issue_orgs
    orgs = issue_orgs.load()             # [{"name", "side", "names"}]
    issue_orgs.match(text, orgs)         # [(name, side)] named in the text

Two lists the repo already keeps: config/opposition.yaml (the other side,
with the names a member would use) and the watchlist's `organisations`
(both sides; a name not in opposition.yaml is ours). A short all-capitals
name (CARE, SPUC, BPAS) matches only in capitals, and the watchlist's
entity_vetoes apply: "CARE" next to "pension scheme" is the pension.

Used to say which donors, which meetings with ministers and which lobbyists'
clients are groups on our issues. A match is a name in the text, nothing
more: the pages that show one link to the record it came from.
"""

from __future__ import annotations

import fnmatch
import os
import re

import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _read(path):
    try:
        with open(path, encoding="utf-8") as handle:
            return yaml.safe_load(handle) or {}
    except (OSError, yaml.YAMLError):
        return {}


def load(root=ROOT):
    opp = _read(os.path.join(root, "config", "opposition.yaml"))
    wl = _read(os.path.join(root, "config", "watchlist.yaml"))
    out, seen = [], set()
    for o in opp.get("orgs") or []:
        names = [n for n in (o.get("names") or [o.get("name")]) if n]
        out.append({"name": o.get("name") or names[0], "side": "other", "names": names})
        seen.update(n.lower() for n in names + [o.get("name") or ""])
    for n in wl.get("organisations") or []:
        if str(n).lower() not in seen:
            out.append({"name": str(n), "side": "ours", "names": [str(n)]})
            seen.add(str(n).lower())
    vetoes = {k: list(v or []) for k, v in (wl.get("entity_vetoes") or {}).items()}
    for o in out:
        o["vetoes"] = [p for n in o["names"] for p in vetoes.get(n, [])]
    return out


def _pattern(name):
    flags = 0 if (name.isupper() and len(name) <= 6) else re.I
    return re.compile(r"(?<![\w])" + re.escape(name) + r"(?![\w])", flags)


def _vetoed(text, vetoes):
    low = text.lower()
    for v in vetoes:
        v = v.lower()
        if ("*" in v and any(fnmatch.fnmatch(w, v.split()[-1]) for w in re.findall(r"[\w-]+", low))
                and (len(v.split()) == 1 or " ".join(v.split()[:-1]) in low)) or ("*" not in v and v in low):
            return True
    return False


def match(text, orgs):
    """[(name, side)] of the groups named in text, each once."""
    text = text or ""
    got = []
    for o in orgs:
        if any(_pattern(n).search(text) for n in o["names"]) and not _vetoed(text, o.get("vetoes") or []):
            got.append((o["name"], o["side"]))
    return got
