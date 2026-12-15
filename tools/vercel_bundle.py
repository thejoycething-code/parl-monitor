#!/usr/bin/env python3
"""Assemble the one Vercel deployment that carries the staff website and the
staff connector (15 December 2026, Chris: "I want to merge also for
efficiency so the one project houses everything").

    python3 tools/vercel_bundle.py partner_site OUT_DIR

OUT_DIR gets:
  - every file of the built website (hard links where the disk allows, so the
    45,000-file site costs seconds, not a copy), with the website's functions
    (api/*.js, ES modules) renamed api/*.mjs;
  - the connector (mcp_server/): api/mcp.js, api/allies.js, api/oauth/**,
    api/staff/**, lib/, mcp/ as CommonJS, and its page as /connector.html
    (middleware.js shows it at the connector's /);
  - one package.json: the website's dependencies, no "type", so .js is
    CommonJS (the connector) and .mjs is ESM (the website's functions).

The website's vercel.json already carries the connector's rewrites
(src/partner.py connector_routes). A path both sides claim fails the bundle
rather than letting one overwrite the other. Never deploys anything: the
caller (jobs/deploy-tracker.sh) deploys OUT_DIR.
"""
from __future__ import annotations

import json
import os
import shutil
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MCP = os.path.join(ROOT, "mcp_server")
# What the connector contributes; scripts/ and sql/ are operator tools, never served.
MCP_PARTS = ("api", "lib", "mcp")


def _place(src, dst):
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    try:
        os.link(src, dst)
    except OSError:
        shutil.copy2(src, dst)


def bundle(site_dir, out_dir):
    site_dir, out_dir = os.path.abspath(site_dir), os.path.abspath(out_dir)
    if os.path.exists(out_dir):
        shutil.rmtree(out_dir)
    os.makedirs(out_dir)
    n = 0
    for dirpath, dirnames, filenames in os.walk(site_dir):
        dirnames[:] = [d for d in dirnames if d not in (".vercel", "node_modules")]
        rel_dir = os.path.relpath(dirpath, site_dir)
        for name in filenames:
            rel = os.path.normpath(os.path.join(rel_dir, name))
            if rel == "package.json":
                continue
            if rel_dir == "api" and name.endswith(".js"):
                rel = rel[:-3] + ".mjs"
            _place(os.path.join(dirpath, name), os.path.join(out_dir, rel))
            n += 1

    claimed = []
    for part in MCP_PARTS:
        base = os.path.join(MCP, part)
        for dirpath, _, filenames in os.walk(base):
            for name in filenames:
                src = os.path.join(dirpath, name)
                rel = os.path.relpath(src, MCP)
                dst = os.path.join(out_dir, rel)
                stem = os.path.splitext(dst)[0]
                if os.path.exists(dst) or os.path.exists(stem + ".mjs") or os.path.exists(stem + ".js"):
                    claimed.append(rel)
                    continue
                _place(src, dst)
                n += 1
    if os.path.exists(os.path.join(out_dir, "connector.html")):
        claimed.append("connector.html")
    if claimed:
        raise SystemExit("vercel_bundle: the website and the connector both claim: " + ", ".join(sorted(claimed)))
    _place(os.path.join(MCP, "index.html"), os.path.join(out_dir, "connector.html"))

    with open(os.path.join(site_dir, "package.json"), encoding="utf-8") as handle:
        site_pkg = json.load(handle)
    with open(os.path.join(MCP, "package.json"), encoding="utf-8") as handle:
        mcp_pkg = json.load(handle)
    deps = dict(mcp_pkg.get("dependencies", {}))
    for name, ver in site_pkg.get("dependencies", {}).items():
        if deps.get(name, ver) != ver:
            raise SystemExit(f"vercel_bundle: {name} is pinned differently ({deps[name]} vs {ver})")
        deps[name] = ver
    pkg = {
        "name": "cgo-political-monitor",
        "private": True,
        "description": "The Political Monitor: the staff website (partner_site/) and the staff "
                       "connector (mcp_server/) in one deployment (tools/vercel_bundle.py).",
        "engines": mcp_pkg.get("engines", {"node": ">=20"}),
        "dependencies": deps,
    }
    with open(os.path.join(out_dir, "package.json"), "w", encoding="utf-8") as handle:
        json.dump(pkg, handle, indent=2)
        handle.write("\n")
    return n + 2


def main(argv):
    if len(argv) != 3:
        print(__doc__.strip().splitlines()[3].strip(), file=sys.stderr)
        return 2
    n = bundle(argv[1], argv[2])
    print(f"vercel bundle: {n} files in {argv[2]} (website + connector)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
