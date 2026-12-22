#!/bin/bash
# Opus 5.6 pilot (22 Dec 2026): judge the same 276 already-judged votes with
# Haiku and with claude-opus-5-6 on this machine's plan allowance. Writes only
# under pilot-opus56/out/; never touches the store.
#     bash pilot-opus56/run.sh            # both models
#     MODELS=claude-opus-5-6 bash pilot-opus56/run.sh
set -u
cd "$(dirname "$0")"; HERE="$PWD"
unset ANTHROPIC_API_KEY ANTHROPIC_AUTH_TOKEN
MODELS="${MODELS:-claude-opus-5-6 haiku}"
WORKERS="${WORKERS:-4}"
PROMPT="$(cat prompt.txt)"
for M in $MODELS; do
  OUT="$HERE/out/$M"; mkdir -p "$OUT"
  python3 -I -c "
import sys; sys.path.insert(0, '$HERE/..')
from src.session_queue import split_queue_file
split_queue_file('$HERE/queue.md', 12, '$OUT')"
  for d in "$OUT"/*/; do
    [ -s "$d/done" ] && continue
    while [ "$(jobs -rp | wc -l)" -ge "$WORKERS" ]; do sleep 5; done
    ( cd "$d" && claude -p --model "$M" --tools Read,Edit --allowedTools Read,Edit \
        --permission-mode acceptEdits --strict-mcp-config --no-session-persistence \
        --output-format json "$PROMPT" > claude.json 2> claude.err; echo $? > done ) &
  done
  wait
  python3 -I -c "
import json, glob, collections
c = collections.Counter()
for f in glob.glob('$OUT/*/claude.json'):
    try: c.update(json.load(open(f)).get('modelUsage', {}).keys())
    except Exception as e: c['unreadable'] += 1
print('$M ran as:', dict(c))" | tee "$OUT/models.txt"
done
