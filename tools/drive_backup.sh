#!/usr/bin/env bash
# The big video files live on the NAS, with an off-site copy in the work
# Google Drive. Run on a laptop after making clips or renders.
#
#   tools/drive_backup.sh             settle on the NAS, then back up to Drive
#   tools/drive_backup.sh --dry-run   say what it would do; change nothing
#
# 1. Settle: any pack clips folder (data/packs/<pack>/clips/, gitignored)
#    that is still a real folder on this laptop is copied to the NAS, checked
#    (same file count and bytes), removed here and replaced by a link to the
#    NAS copy, so the pack tools keep their paths.
#    video-studio stays a real folder here (the working copy: it holds
#    symlinks, a Python venv and node_modules, which the NAS share cannot
#    store) and is copied to the NAS without them (copy only, never a link).
# 2. Back up: the NAS copies go to the work Drive's backup folder (copy only:
#    a file deleted on the NAS stays in the backup).
# 3. Trim: while the backup is over DRIVE_BACKUP_CAP_GB (default 700, decimal
#    GB), the oldest pack's clips are removed from the backup (never from the
#    NAS); video-studio is never trimmed. Removed files sit in Drive's trash,
#    still counting against the quota, for 30 days.
#
# Settings (environment): NAS_ROOT (default
# /Volumes/personal_folder/CitizenGO), DRIVE_ROOT (default the work account's
# Drive for desktop "My Drive"), DRIVE_BACKUP_DIR (default "Video backup"),
# DRIVE_BACKUP_CAP_GB, VIDEO_STUDIO (default ~/Projects/video-studio).
# docs/mac-mini.md, "Where files live".
set -euo pipefail
cd "$(dirname "$0")/.."

DRY=""; [ "${1:-}" = "--dry-run" ] && DRY="--dry-run"
NAS="${NAS_ROOT:-/Volumes/personal_folder/CitizenGO}"
STUDIO="${VIDEO_STUDIO:-$HOME/Projects/video-studio}"
CAP_GB="${DRIVE_BACKUP_CAP_GB:-700}"

[ -d "$NAS" ] || { echo "NAS not mounted ($NAS): connect to it in Finder first" >&2; exit 1; }
if [ -z "${DRIVE_ROOT:-}" ]; then
  mounts=("$HOME"/Library/CloudStorage/GoogleDrive-*@citizengo.net)
  [ -d "${mounts[0]}/My Drive" ] || { echo "work Google Drive not running; set DRIVE_ROOT" >&2; exit 1; }
  DRIVE_ROOT="${mounts[0]}/My Drive"
fi
DEST="$DRIVE_ROOT/${DRIVE_BACKUP_DIR:-Video backup}"

count_bytes() { find "$1/" -type f -print0 2>/dev/null | xargs -0 stat -f%z 2>/dev/null | awk '{n++; s+=$1} END {print n+0, s+0}'; }

# Move a real local folder to the NAS and leave a link behind.
settle() {  # settle LOCAL NAS_COPY
  local here=$1 there=$2
  [ -d "$here" ] && [ ! -L "$here" ] || return 0
  echo "== settle $here -> $there"
  [ -n "$DRY" ] && return 0
  mkdir -p "$there"
  rsync -rlt --delete "$here/" "$there/"   # mirror: drop leftovers of a dropped copy
  if [ "$(count_bytes "$here")" != "$(count_bytes "$there")" ]; then
    echo "   copy differs from $here; left it in place" >&2; return 1
  fi
  rm -rf "$here" && ln -s "$there" "$here"
}

for clips in data/packs/*/clips; do
  settle "$clips" "$NAS/pack-clips/$(basename "$(dirname "$clips")")"
done
# video-studio: copy (never move) to the NAS, without what the share cannot
# hold or what can be rebuilt.
STUDIO_EXCLUDES=(--exclude '.DS_Store' --exclude '.venv*' --exclude 'node_modules' --exclude '.claude/skills')
if [ -d "$STUDIO" ] && [ ! -L "$STUDIO" ]; then
  echo "== copy $STUDIO -> $NAS/video-studio"
  rsync -rt $DRY --stats "${STUDIO_EXCLUDES[@]}" "$STUDIO/" "$NAS/video-studio/" | grep -E 'files transferred' || true
fi

[ -n "$DRY" ] || mkdir -p "$DEST/pack-clips"
for pack in "$NAS"/pack-clips/*/; do
  pack=$(basename "$pack")
  echo "== backup pack-clips/$pack"
  rsync -rt $DRY --stats "$NAS/pack-clips/$pack/" "$DEST/pack-clips/$pack/" | grep -E 'files transferred' || true
done
echo "== backup video-studio"
rsync -rt $DRY --stats "${STUDIO_EXCLUDES[@]}" "$NAS/video-studio/" "$DEST/video-studio/" | grep -E 'files transferred' || true

[ -d "$DEST" ] || exit 0
bytes_of() { count_bytes "$1" | awk '{print $2}'; }  # logical sizes: cloud-only files take no local blocks
cap=$((CAP_GB * 1000000000))
total=$(bytes_of "$DEST")
echo "backup holds $((total / 1000000000)) GB (cap $CAP_GB GB)"
for old in $(ls "$DEST/pack-clips" | sort); do  # oldest first: names start with the sitting date
  [ "$total" -le "$cap" ] && break
  size=$(bytes_of "$DEST/pack-clips/$old")
  if [ -n "$DRY" ]; then echo "would remove pack-clips/$old ($((size / 1000000000)) GB)"
  else rm -rf "${DEST:?}/pack-clips/$old"; echo "removed pack-clips/$old ($((size / 1000000000)) GB)"; fi
  total=$((total - size))
done
