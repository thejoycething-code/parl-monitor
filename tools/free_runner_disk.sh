#!/bin/bash
# Free a GitHub-hosted runner's disk before the store and the raw archive
# land (24 October 2026: mx-weekly GitHub half ran out of disk). Run
# 40116859340 died in raw_state.py --pull with "No space left on device":
# the store is ~2.9 GB uncompressed and the raw archive 7.7 GB, against the
# ~14 GB an ubuntu-latest image leaves free. deploy-tracker.yml had freed its
# own runner inline since 23 October; every workflow that pulls the store
# now calls this through .github/actions/free-disk instead.
#
# Removes toolchains no parl-monitor job uses: .NET, the Android SDK,
# Haskell (GHC and ghcup), the CodeQL bundle, and every cached Docker image.
# Python (setup-python's hostedtoolcache) and Node (npx vercel) stay.
#
# It runs `sudo rm -rf`, so it refuses anywhere but a GitHub-hosted Linux
# runner: never on the Mac Mini, a self-hosted runner or the laptop.
set -u

if [ -z "${GITHUB_ACTIONS:-}" ] || [ "${RUNNER_OS:-}" != "Linux" ] \
   || [ "${RUNNER_ENVIRONMENT:-}" != "github-hosted" ]; then
  echo "free-runner-disk: not a GitHub-hosted Linux runner; nothing removed"
  exit 0
fi

avail() { df -B1 --output=avail / | tail -1 | tr -d ' '; }

echo "free-runner-disk: before"
df -h /
before=$(avail)

# In parallel: the Android SDK alone takes a minute or more to delete.
for dir in /usr/share/dotnet /usr/local/lib/android /opt/ghc /usr/local/.ghcup \
           /opt/hostedtoolcache/CodeQL; do
  if [ -e "$dir" ]; then
    sudo rm -rf "$dir" &
  fi
done
if command -v docker >/dev/null 2>&1; then
  { sudo docker image prune --all --force >/dev/null 2>&1 || true; } &
fi
wait

echo "free-runner-disk: after"
df -h /
after=$(avail)
awk -v b="$before" -v a="$after" \
  'BEGIN { printf "free-runner-disk: freed %.1f GB (%.1f GB free now)\n", (a - b) / 1e9, a / 1e9 }'
