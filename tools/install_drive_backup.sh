#!/usr/bin/env bash
# Set up the weekly video backup on a laptop (Sundays 19:00; docs/mac-mini.md,
# "Where files live"). Builds ~/Applications/Drive Backup.app, which runs
# tools/drive_backup.sh, and loads ops/laptop/net.citizengo.drive-backup.plist.
# macOS lets a background job read the NAS only once you allow it: on the
# first run, click Allow on "Drive Backup would like to access files on a
# network volume" (or System Settings > Privacy & Security > Files & Folders).
set -euo pipefail
cd "$(dirname "$0")/.."
REPO=$(pwd)
APP="$HOME/Applications/Drive Backup.app"
mkdir -p "$HOME/Applications" "$HOME/Library/LaunchAgents" "$HOME/Library/Logs"
osacompile -o "$APP" -e "do shell script \"/bin/bash -lc '$REPO/tools/drive_backup.sh' >> \$HOME/Library/Logs/drive-backup.log 2>&1\""
/usr/libexec/PlistBuddy -c 'Add :LSUIElement bool true' "$APP/Contents/Info.plist" 2>/dev/null || true
/usr/libexec/PlistBuddy -c 'Set :CFBundleIdentifier net.citizengo.drive-backup-app' "$APP/Contents/Info.plist" 2>/dev/null \
  || /usr/libexec/PlistBuddy -c 'Add :CFBundleIdentifier string net.citizengo.drive-backup-app' "$APP/Contents/Info.plist"
codesign --force -s - "$APP"
P="$HOME/Library/LaunchAgents/net.citizengo.drive-backup.plist"
sed "s|/Users/chrisjoyce|$HOME|g" ops/laptop/net.citizengo.drive-backup.plist > "$P"
launchctl bootout "gui/$(id -u)/net.citizengo.drive-backup" 2>/dev/null || true
launchctl bootstrap "gui/$(id -u)" "$P"
echo "installed: $APP, runs Sundays 19:00; test now with"
echo "  launchctl kickstart gui/\$(id -u)/net.citizengo.drive-backup"
