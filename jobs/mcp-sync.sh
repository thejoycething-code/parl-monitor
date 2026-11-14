#!/bin/bash
# The MCP's nightly copy on the Mac Mini (tools/mini_run.sh mcp-sync, daily
# 06:00 London): the published store, the latest 5CA sheets, the member
# profiles and the editions into the Parliamentary Monitor MCP's Supabase
# database (tools/mcp_sync.py, docs/mcp-server.md).
#
# Mini only: no GitHub workflow and no backup. It reads the store mini_run.sh
# pulled and never publishes it, and writes nothing in the repo, so there is
# nothing for mini_run to commit. A missed night leaves the MCP a day behind,
# and the MCP says how old its copy is.
#
# Needs PM_SYNC_DSN (the pm_sync role's pooler URL) in ~/runner/env and
# psycopg in ~/runner/venv. The first copy moves ~3 GB; run it by hand with a
# longer limit: JOB_TIMEOUT=14400 tools/mini_run.sh mcp-sync
# mini_run: read-only
set -eo pipefail
cd "$(dirname "$0")/.."
export PYTHONUNBUFFERED=1
# The UK, devolved, US, Irish and Australian member profiles (13 November
# 2026, src/mcp_profiles.py): rendered from the store into data/mcp-profiles/
# for the sync to read. Never fatal: without them the MCP keeps last night's.
python3 tools/mcp_profiles.py || echo "  [gap] mcp-profiles not rebuilt; the MCP keeps the last copy"
python3 tools/mcp_sync.py
