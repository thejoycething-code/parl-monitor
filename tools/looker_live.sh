#!/bin/bash
# Live EN GB campaign figures from Looker into the store, for RF#1
# (Christopher, 19 October 2026: "always use live figures when Looker is
# reachable"). Mac Mini, or any machine where Claude Code is signed in to
# claude.ai with the CitizenGO Looker connector.
#
#     tools/looker_live.sh [--db PATH]
#
# 1. tools/looker_live.py --queue-out writes queries.md to a fresh temp folder;
# 2. `claude -p`, with the Looker query tool and Write only, runs the queries
#    and saves each result verbatim beside it;
# 3. tools/looker_live.py --queue-in checks every result against Looker's own
#    row count and column total and stores them, or refuses and stores nothing.
#
# EXIT 0 = live figures stored. EXIT 3 = A GAP: claude missing or not signed
# in, so Looker is unreachable from here. EXIT 4 = the pull ran but was
# refused (Looker error, truncated or inconsistent results). The caller falls
# back to the stored figures and says so; nothing is half-written.
# ANTHROPIC_API_KEY and ANTHROPIC_AUTH_TOKEN are removed from claude's
# environment, so this never becomes API spend.
set -u
DB_ARGS=("$@")
MODEL="${CLAUDE_MODEL:-sonnet}"
TIMEOUT="${LOOKER_LIVE_TIMEOUT:-600}"
unset ANTHROPIC_API_KEY ANTHROPIC_AUTH_TOKEN
HERE="$(cd "$(dirname "$0")" && pwd)"

if ! command -v claude >/dev/null 2>&1; then
  echo "[gap] looker live: the claude CLI is not installed here; stored figures stand"
  exit 3
fi
AUTH=$(claude auth status --json 2>/dev/null | python3 -c '
import json, sys
try:
    d = json.load(sys.stdin)
except ValueError:
    print("unreadable"); sys.exit()
print("ok" if d.get("loggedIn") and d.get("authMethod") == "claude.ai" else
      "{0}/{1}".format("signed in" if d.get("loggedIn") else "not signed in", d.get("authMethod")))')
if [ "$AUTH" != "ok" ]; then
  echo "[gap] looker live: claude is not signed in to a claude.ai account ($AUTH);" \
       "stored figures stand"
  exit 3
fi

TOOLS="Read,Write,mcp__claude_ai_CitizenGO_Looker__query"
FLAGS=(-p --model "$MODEL" --tools Read,Write --allowedTools "$TOOLS"
       --permission-mode acceptEdits --no-session-persistence)

TMP=$(mktemp -d "${TMPDIR:-/tmp}/looker-live.XXXXXX")
trap 'rm -rf "$TMP"' EXIT
python3 "$HERE/looker_live.py" --queue-out "$TMP" || exit 4
PROMPT='Follow the instructions in queries.md in this folder. Read it first.'
( cd "$TMP" && printf '%s' "$PROMPT" | perl -e 'alarm shift; exec @ARGV' "$TIMEOUT" \
    claude "${FLAGS[@]}" ) > "$TMP/claude.log" 2>&1
crc=$?
[ "$crc" -eq 0 ] || echo "  [gap] claude exited $crc: $(tail -c 300 "$TMP/claude.log" | tr '\n' ' ')"
# LOOKER_LIVE_KEEP=DIR keeps a copy of the queries and results (debugging).
[ -n "${LOOKER_LIVE_KEEP:-}" ] && mkdir -p "$LOOKER_LIVE_KEEP" && cp "$TMP"/* "$LOOKER_LIVE_KEEP"/
python3 "$HERE/looker_live.py" "${DB_ARGS[@]+"${DB_ARGS[@]}"}" --queue-in "$TMP"
