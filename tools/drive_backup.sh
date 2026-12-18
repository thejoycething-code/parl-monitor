#!/usr/bin/env bash
# Back up the laptop-only video work to Google Drive (Drive for desktop), and
# keep the backup folder under a cap by removing the OLDEST pack clips there.
#
#   tools/drive_backup.sh             copy new and changed files, then trim
#   tools/drive_backup.sh --dry-run   say what it would copy and trim
#
# What, and why here: the debate packs' clips (data/packs/<pack>/clips/,
# gitignored, made on the laptop; the Mini holds the packs without clips) and
# ~/Projects/video-studio (a local git repo with no remote: Blender scenes,
# assets, renders). Neither exists anywhere else.
#
# Copies only: a file deleted on the laptop stays in the backup, so clearing
# old clips locally to free disk loses nothing. Trimming removes whole pack
# folders from the backup, oldest pack date first, until the backup is under
# DRIVE_BACKUP_CAP_GB (default 700, decimal GB); video-studio is never trimmed.
# Removed files go to Drive's trash, which still counts against the quota for
# 30 days unless emptied.
#
# Settings (environment): DRIVE_ROOT (default: the one Drive for desktop
# mount under ~/Library/CloudStorage), DRIVE_BACKUP_DIR (default
# "Air backup"), DRIVE_BACKUP_CAP_GB, VIDEO_STUDIO (default
# ~/Projects/video-studio).
set -euo pipefail
cd "$(dirname "$0")/.."

DRY=""; [ "${1:-}" = "--dry-run" ] && DRY="--dry-run"
CAP_GB="${DRIVE_BACKUP_CAP_GB:-700}"
STUDIO="${VIDEO_STUDIO:-$HOME/Projects/video-studio}"

if [ -z "${DRIVE_ROOT:-}" ]; then
  mounts=("$HOME"/Library/CloudStorage/GoogleDrive-*)
  [ "${#mounts[@]}" -eq 1 ] && [ -d "${mounts[0]}/My Drive" ] \
    || { echo "set DRIVE_ROOT: found ${#mounts[@]} Google Drive mounts (or none running)" >&2; exit 1; }
  DRIVE_ROOT="${mounts[0]}/My Drive"
fi
DEST="$DRIVE_ROOT/${DRIVE_BACKUP_DIR:-Air backup}"
mkdir -p "$DEST/pack-clips"

# rsync -rt: Drive's file system keeps no owners or modes; size+mtime decide.
for clips in data/packs/*/clips; do
  [ -d "$clips" ] || continue
  pack=$(basename "$(dirname "$clips")")
  echo "== pack-clips/$pack"
  rsync -rt $DRY --stats "$clips/" "$DEST/pack-clips/$pack/" | grep -E 'files transferred|total transferred' || true
done

if [ -d "$STUDIO" ]; then
  echo "== video-studio"
  rsync -rt $DRY --stats --exclude '.DS_Store' "$STUDIO/" "$DEST/video-studio/" | grep -E 'files transferred|total transferred' || true
fi

# Logical sizes (stat), not du: cloud-only files take no local blocks.
bytes_of() { find "$1" -type f -print0 2>/dev/null | xargs -0 stat -f%z 2>/dev/null | awk '{s+=$1} END {print s+0}'; }
cap=$((CAP_GB * 1000000000))
total=$(bytes_of "$DEST")
echo "backup holds $((total / 1000000000)) GB (cap $CAP_GB GB)"

# Oldest pack first: folder names start with the sitting date.
for old in $(ls "$DEST/pack-clips" | sort); do
  [ "$total" -le "$cap" ] && break
  size=$(bytes_of "$DEST/pack-clips/$old")
  if [ -n "$DRY" ]; then echo "would remove pack-clips/$old ($((size / 1000000000)) GB)"
  else rm -rf "${DEST:?}/pack-clips/$old"; echo "removed pack-clips/$old ($((size / 1000000000)) GB)"; fi
  total=$((total - size))
done
