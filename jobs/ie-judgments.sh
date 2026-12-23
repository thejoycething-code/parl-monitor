#!/bin/bash
# Ireland's judgments from the Courts Service's own site (23 December 2026):
# tools/ie_judgments.py, src/court_sources/ie_official.py. Once a day, from the
# Mac Mini only, ten seconds a request: the Supreme Court, Court of Appeal and
# High Court lists, then each new judgment's page and summary.
#
# SWITCHED OFF until Conor O'Reilly (Courts Service) confirms in writing; off,
# it exits 0 before touching the store or the network. Hand-run until then
# (coverage.ON_DEMAND); on switch-on it gets a daily plist in ops/launchd/ and
# moves to coverage.PIPELINES (docs/ie-judgments-reader.md).
set -eo pipefail
cd "$(dirname "$0")/.."
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-IE judgments daily}"
export PYTHONUNBUFFERED=1
if ! python3 -c "import sys; sys.path.insert(0, '.'); from src.court_sources import ie_official as m; sys.exit(0 if m.switch() is None else 1)"; then
  python3 tools/ie_judgments.py --status
  exit 0
fi
rc=0
python3 tools/ie_judgments.py || rc=$?
[ "$rc" = 0 ] || [ "$rc" = 3 ] || exit "$rc"
python3 tools/raw_state.py --push || RAW_PUSH_FAILED=1
python3 tools/db_state.py --push
[ -z "${RAW_PUSH_FAILED:-}" ] || exit 1
