"""Move every UK debate pack's Drive files into the Parliamentary Monitor
Shared Drive, one folder per debate, under Parliamentary Monitor in the Automated Briefs
shared drive (Christopher, 20 October 2026).

    python3 tools/move_packs_to_shared_drive.py [--dry-run]

Packs already on Drive (the old "Debate footage" folder in the same Automated
Briefs shared drive) are MOVED into Parliamentary Monitor/<debate>/ -- nothing
is downloaded, and each file keeps its id. Then each pack's own files on this machine are published as usual
(src/drivepack.py), which skips anything already there at the same size and
adds the report as a Google Doc.
"""

from __future__ import annotations

import argparse
import glob
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src import debate_packs, drivepack  # noqa: E402


def copy_across(api, token, drive_id, pack_dir, dry_run=False, log=print):
    state = json.load(open(os.path.join(pack_dir, "pack.json")))
    old = state.get("drive") or {}
    if not old.get("files") or old.get("root") == drivepack.DRIVE_NAME:
        return 0
    name = drivepack.folder_name(state)
    if dry_run:
        log("  would move %d file(s) into '%s'" % (len(old["files"]), name))
        return len(old["files"])
    folder_id, _made = drivepack.find_or_create_folder(api, token, drivepack.home_folder(api, token, drive_id), name, drive_id)
    have = drivepack.existing_files(api, token, folder_id, drive_id)
    n = 0
    for f in old["files"]:
        if f["name"] in have:
            continue
        # Same shared drive: move it (no copy, no download), keeping its id.
        meta = api(token, "https://www.googleapis.com/drive/v3/files/%s?supportsAllDrives=true&fields=parents" % f["id"])
        old_parents = ",".join(meta.get("parents") or [])
        api(token, "https://www.googleapis.com/drive/v3/files/%s?supportsAllDrives=true&addParents=%s&removeParents=%s"
            % (f["id"], folder_id, old_parents), {}, method="PATCH")
        n += 1
        log("  moved %s" % f["name"])
    return n


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args(argv)
    token, drive_id, api = drivepack._token()          # stops here, saying what to do, until the drive exists
    for pack_dir in sorted(glob.glob(os.path.join(debate_packs.PACKS, "*", ""))):
        if not debate_packs.UK_DIR.match(os.path.basename(pack_dir.rstrip(os.sep))):
            continue
        print(os.path.basename(pack_dir.rstrip(os.sep)))
        copy_across(api, token, drive_id, pack_dir, args.dry_run)
        url, done = drivepack.publish(pack_dir, dry_run=args.dry_run, api=api, token=token, drive_id=drive_id)
        print("  -> %s (%d file(s))" % (url, len(done)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
