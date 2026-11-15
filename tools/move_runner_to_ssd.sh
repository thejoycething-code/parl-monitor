#!/bin/bash
# Move the Mac Mini's runner (~/runner) onto the external SSD (14 November
# 2026, Chris: "Move all of ~/runner to it"). The internal disk had 15 GB
# free; the SSD ("M6 Mini SSD", APFS, 1 TB, on the Satechi dock) writes at
# about 1 GB/s and keeps APFS clones cheap as long as EVERYTHING the lanes
# clone from is on it too, so all of ~/runner moves, not parts of it.
#
#   tools/move_runner_to_ssd.sh check              what would happen (default)
#   tools/move_runner_to_ssd.sh go                 copy, verify, switch
#   tools/move_runner_to_ssd.sh back               switch ~/runner back to the
#                                                  internal copy (if kept)
#
# BEFORE `go`: every job paused (tools/mini_pause.sh pause; this refuses to
# run otherwise). Run it from OUTSIDE ~/runner: the internal disk's copy of
# this script, e.g. cp ~/runner/parl-monitor/tools/move_runner_to_ssd.sh
# ~/move_runner_to_ssd.sh && bash ~/move_runner_to_ssd.sh go
#
# What `go` does:
#   1. copies ~/runner to "$SSD/runner" with ditto (owners, modes, symlinks,
#      extended attributes), leaving out the clones that rebuild themselves
#      on their next run (lane-*, judge, readonly) to save time and space;
#   2. compares file counts of what it copied, and the store's sha;
#   3. renames ~/runner to ~/runner.internal (KEPT: nothing is deleted) and
#      makes a NEW internal ~/runner whose entries are symlinks to
#      "$SSD/runner", all but logs/, which stays a real internal folder:
#      launchd opens each job's log itself, before bash starts, and macOS
#      refuses launchd an external volume (15 November 2026: every slot
#      failed with exit 78 while ~/runner was one link to the SSD). The
#      SSD's own logs/ then links back to the internal one. Every path in
#      the plists, ~/runner/env and the venv stays the same. The lanes'
#      folders are made on the SSD first, so they rebuild there, where APFS
#      can clone the store;
#   4. installs the SSD watch on the internal disk (tools/ssd_watch.py, its
#      DM token, ~/Library/Application Support/parl-monitor) and prints the
#      one launchctl line to load it, which must be typed at the Mini;
#   5. tells Spotlight not to index the runner (.metadata_never_index).
# Then: bash ~/mini_pause.sh resume. Delete ~/runner.internal only after a
# day of clean runs, and only with Chris's go.
#
# ONCE, at the Mini, before `go` (System Settings > Privacy & Security >
# Full Disk Access, +, Cmd-Shift-G): /bin/bash, /bin/zsh, /usr/bin/perl and
# /Library/Frameworks/Python.framework/Versions/3.14/bin/python3.14. Without
# it macOS refuses launchd's bash the SSD, and every job waits for its lock
# in silence until LOCK_WAIT (15 November 2026).
set -euo pipefail
SSD="${SSD:-/Volumes/M6 Mini SSD}"
HOME_RUNNER="$HOME/runner"
OLD="$HOME/runner.internal"
DEST="$SSD/runner"
SUPPORT="$HOME/Library/Application Support/parl-monitor"
# The judge clone is copied: plists run its own mini_run.sh.
SKIP="lane-collect-1 lane-collect-2 lane-collect-3 lane-backfill-1 lane-backfill-2 lane-backfill-3 readonly"
LANES="lane-collect-1 lane-collect-2 lane-backfill-1 lane-backfill-2 readonly"

mode=${1:-check}
say() { echo "move: $*"; }

if [ "$mode" = back ]; then
  [ -d "$OLD" ] || { say "no $OLD to switch back to"; exit 1; }
  if [ -L "$HOME_RUNNER" ]; then
    rm "$HOME_RUNNER"
  elif [ -L "$HOME_RUNNER/parl-monitor" ]; then
    # The split layout: keep its internal logs beside the old copy.
    mv "$HOME_RUNNER" "$HOME/runner.split-$(date +%Y%m%d%H%M%S)"
  else
    say "~/runner is neither the link nor the split layout; nothing to switch back"; exit 1
  fi
  mv "$OLD" "$HOME_RUNNER"
  say "~/runner is the internal copy again (what jobs wrote on the SSD since stays in $DEST)"
  exit 0
fi

[ -d "$SSD" ] || { say "the SSD is not mounted at $SSD"; exit 1; }
[ "$(diskutil info "$SSD" 2>/dev/null | awk -F: '/Type \(Bundle\)/ {gsub(/ /,"",$2); print $2}')" = apfs ] \
  || { say "$SSD is not APFS: clones would not work there"; exit 1; }
[ -L "$HOME_RUNNER" ] && { say "~/runner is a symlink to $(readlink "$HOME_RUNNER"): the old layout; see docs/mac-mini.md"; exit 1; }
[ -L "$HOME_RUNNER/parl-monitor" ] && { say "~/runner already links to the SSD ($(readlink "$HOME_RUNNER/parl-monitor"))"; exit 0; }
[ -d "$HOME_RUNNER" ] || { say "no ~/runner"; exit 1; }
case "$(cd "$(dirname "$0")" && pwd -P)" in
  "$HOME_RUNNER"*) say "run this from a copy outside ~/runner (see the header)"; exit 1 ;;
esac

size_kb=0
for d in "$HOME_RUNNER"/* "$HOME_RUNNER"/.[!.]*; do
  [ -e "$d" ] || continue
  case " $SKIP " in *" ${d##*/} "*) continue ;; esac
  size_kb=$(( size_kb + $(du -sk "$d" | cut -f1) ))
done
free_kb=$(df -Pk "$SSD" | awk 'NR==2 {print $4}')
say "to copy: $(( size_kb / 1048576 )) GB (lanes, judge and read-only clones left to rebuild); SSD free: $(( free_kb / 1048576 )) GB"
[ "$free_kb" -gt $(( size_kb * 2 )) ] || { say "not enough room on the SSD"; exit 1; }

pause_pid=$(cat "$HOME_RUNNER/locks/pause.pid" 2>/dev/null || true)
paused=1
[ -n "$pause_pid" ] && kill -0 "$pause_pid" 2>/dev/null || paused=
if [ -n "$paused" ]; then
  for l in "$HOME_RUNNER"/locks/state "$HOME_RUNNER"/locks/state-*; do
    [ -d "$l" ] || continue
    [ "$(cat "$l/pid" 2>/dev/null)" = "$pause_pid" ] || { paused=; say "lock ${l##*/} is not the pause's ($(cat "$l/job" 2>/dev/null))"; }
  done
fi
if [ "$mode" = check ]; then
  say "paused: ${paused:-no (run tools/mini_pause.sh pause first)}"
  say "would copy to $DEST, keep ~/runner as $OLD, and make ~/runner an internal folder (logs/ real) linking to $DEST"
  exit 0
fi
[ "$mode" = go ] || { say "usage: $0 check | go | back"; exit 2; }
[ -n "$paused" ] || { say "jobs are not paused: run tools/mini_pause.sh pause first"; exit 1; }
[ -e "$DEST" ] && { say "$DEST already exists; move it aside first"; exit 1; }

say "1. copying (ditto) ..."
mkdir -p "$DEST"
touch "$DEST/.metadata_never_index"
started=$(date +%s)
for d in "$HOME_RUNNER"/* "$HOME_RUNNER"/.[!.]*; do
  [ -e "$d" ] || continue
  name=${d##*/}
  case " $SKIP " in *" $name "*) say "   $name: left to rebuild"; continue ;; esac
  ditto "$d" "$DEST/$name"
done
say "   copied in $(( $(date +%s) - started ))s"

say "2. verifying ..."
for d in "$HOME_RUNNER"/*; do
  name=${d##*/}
  case " $SKIP " in *" $name "*) continue ;; esac
  [ -d "$d" ] || continue
  a=$(find "$d" | wc -l | tr -d ' '); b=$(find "$DEST/$name" | wc -l | tr -d ' ')
  [ "$a" = "$b" ] || { say "   $name: $a entries here, $b on the SSD; STOPPING (nothing switched)"; exit 1; }
done
db=parl-monitor/data/parl-monitor.db
if [ -f "$HOME_RUNNER/$db" ]; then
  [ "$(shasum -a 256 < "$HOME_RUNNER/$db")" = "$(shasum -a 256 < "$DEST/$db")" ] \
    || { say "   the store differs; STOPPING (nothing switched)"; exit 1; }
fi
say "   entries and the store match"

say "3. switching ~/runner to the SSD ..."
for name in $LANES; do mkdir -p "$DEST/$name"; done
mv "$HOME_RUNNER" "$OLD"
mkdir "$HOME_RUNNER"
for d in "$DEST"/* "$DEST"/.[!.]*; do
  [ -e "$d" ] || continue
  name=${d##*/}
  [ "$name" = logs ] || [ "$name" = .metadata_never_index ] && continue
  ln -s "$d" "$HOME_RUNNER/$name"
done
mkdir -p "$HOME_RUNNER/logs"
[ -d "$DEST/logs" ] && ditto "$DEST/logs" "$HOME_RUNNER/logs" \
  && mv "$DEST/logs" "$DEST/logs.moved-$(date +%Y%m%d%H%M%S)"
ln -s "$HOME_RUNNER/logs" "$DEST/logs"
[ -f "$HOME_RUNNER/parl-monitor/tools/mini_run.sh" ] \
  || { say "   the runner is not readable through the links; switch back with: $0 back"; exit 1; }
say "   ~/runner is internal (logs/ real), every other entry links into $DEST"
say "   (the internal copy is kept as $OLD)"

say "4. installing the SSD watch on the internal disk ..."
mkdir -p "$SUPPORT"
cp "$DEST/parl-monitor/tools/ssd_watch.py" "$SUPPORT/ssd_watch.py"
python3 - "$DEST/parl-monitor/config/secrets.yaml" "$SUPPORT/ssd-watch.env" <<'PY'
import os, re, sys
src, dest = sys.argv[1], sys.argv[2]
vals = {}
try:
    for line in open(src, encoding="utf-8"):
        m = re.match(r"\s*(slack_bot_token|slack_dm_user_id)\s*:\s*\"?([^\"#\s]+)", line)
        if m:
            vals[m.group(1)] = m.group(2)
except OSError:
    pass
with open(dest, "w") as h:
    h.write("SLACK_BOT_TOKEN={0}\nSLACK_DM_USER_ID={1}\n".format(
        vals.get("slack_bot_token", ""), vals.get("slack_dm_user_id", "")))
os.chmod(dest, 0o600)
print("move:    DM token copied" if vals.get("slack_bot_token") else "move:    NO token found: the watch will log, not DM")
PY
cp "$DEST/parl-monitor/ops/launchd/net.citizengo.parlmonitor.ssd-watch.plist" "$HOME/Library/LaunchAgents/"
python3 "$SUPPORT/ssd_watch.py" --dry-run
say "   to load the watch, type at the Mini:"
say "   launchctl bootstrap gui/\$(id -u) ~/Library/LaunchAgents/net.citizengo.parlmonitor.ssd-watch.plist"

say "done. Now: bash ~/mini_pause.sh resume (the copy outside ~/runner)"
