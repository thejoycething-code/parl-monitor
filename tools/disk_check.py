#!/usr/bin/env python3
"""The Mac Mini's free disk (14 November 2026: free disk fell from 27 GB to
8 GB in an afternoon and nothing said so).

  python3 tools/disk_check.py              print the line the health DM shows
  python3 tools/disk_check.py --alert      DM when free disk is under the
                                           floor, naming the largest folders
                                           under ~/runner; at most once in
                                           DISK_ALERT_EVERY_H hours (6)

tools/mini_run.sh runs --alert in the background at the start of every job,
so a falling disk is said within the hour; the 07:30 health DM carries the
line every day. Reads only: it deletes nothing (what to clear is Chris's
call; docs/mac-mini.md "Disk").

DISK_WARN_GB (default 20) is the floor. Folder sizes come from du, which
counts an APFS clone in full, so lane stores look larger than the disk they
really take.
"""

import os
import shutil
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RUNNER = os.environ.get("RUNNER_HOME") or os.path.join(os.path.expanduser("~"), "runner")
WARN_GB = float(os.environ.get("DISK_WARN_GB") or 20)
# The internal disk (logs, /tmp, the system), when ~/runner's data is on the
# SSD: on 15 December 2026 it filled up and eight jobs stopped, while this
# check, which read only the SSD, saw 661 GB free.
INTERNAL_WARN_GB = float(os.environ.get("DISK_WARN_INTERNAL_GB") or 12)
EVERY_H = float(os.environ.get("DISK_ALERT_EVERY_H") or 6)
STAMP = os.path.join(RUNNER, "locks", "disk-alerted")
# Outside ~/runner, the caches that filled the disk before (12 November 2026:
# uv 16 GB, pip).
EXTRA = ("~/.cache", "~/Library/Caches")


def data_path(runner=RUNNER):
    """Where the runner's data is: the writers' clone, through its link to
    the SSD (15 November 2026: ~/runner stays an internal folder holding the
    logs, and every other entry links to the SSD)."""
    clone = os.path.join(runner, "parl-monitor")
    return clone if os.path.exists(clone) else runner


def free_gb(path=None):
    path = path or data_path()
    try:
        usage = shutil.disk_usage(path if os.path.exists(path) else os.path.expanduser("~"))
    except OSError:
        return None, None
    return usage.free / 1e9, usage.total / 1e9


def internal_free(runner=RUNNER):
    """(free, total) GB of the disk ~/runner's logs are on, or (None, None)
    when the data is on that same disk and free_gb has already measured it."""
    logs = os.path.join(runner, "logs")
    try:
        if not os.path.isdir(logs) or os.stat(logs).st_dev == os.stat(data_path(runner)).st_dev:
            return None, None
    except OSError:
        return None, None
    return free_gb(logs)


def biggest(runner=RUNNER, n=6, timeout=120):
    """[(GB, path)] for the largest folders under ~/runner and the caches,
    largest first. du's own errors (a file a job just removed) are ignored."""
    paths = []
    try:
        # A folder linked to the SSD is measured through its link (the
        # trailing separator makes du follow it).
        paths = [os.path.join(runner, name) + (os.sep if os.path.islink(os.path.join(runner, name)) else "")
                 for name in sorted(os.listdir(runner))
                 if os.path.isdir(os.path.join(runner, name))]
    except OSError:
        pass
    paths += [p for p in (os.path.expanduser(e) for e in EXTRA) if os.path.isdir(p)]
    if not paths:
        return []
    try:
        out = subprocess.run(["du", "-sk"] + paths, capture_output=True, text=True,
                             timeout=timeout).stdout
    except (OSError, subprocess.TimeoutExpired):
        return []
    sizes = []
    for line in out.splitlines():
        kb, _, path = line.partition("\t")
        if kb.strip().isdigit():
            sizes.append((int(kb) * 1024 / 1e9, path))
    sizes.sort(reverse=True)
    return sizes[:n]


def short(path):
    home = os.path.expanduser("~")
    path = path.rstrip(os.sep) or path
    return "~" + path[len(home):] if path.startswith(home + os.sep) else path


def health_line(free=None, total=None):
    """The health DM's line, or None when the disk cannot be read."""
    if free is None:
        free, total = free_gb()
    if free is None:
        return None
    inner, _ = internal_free()
    if inner is not None and inner < INTERNAL_WARN_GB:
        return ("• :warning: Mini internal disk: {0:.0f} GB free, under {1:.0f} GB "
                "(data disk: {2:.0f} GB free; docs/mac-mini.md \"Disk\")").format(
                    inner, INTERNAL_WARN_GB, free)
    if free < WARN_GB:
        return ("• :warning: Mini disk: {0:.0f} GB free of {1:.0f} GB, under {2:.0f} GB "
                "(lanes collect under the lock below 15 GB; docs/mac-mini.md \"Disk\")").format(
                    free, total, WARN_GB)
    return "• Mini disk: {0:.0f} GB free of {1:.0f} GB".format(free, total)


def alert_text(free, total, folders):
    lines = [":warning: Mac Mini disk: {0:.1f} GB free of {1:.0f} GB (under {2:.0f} GB). "
             "Nothing was deleted.".format(free, total, WARN_GB)]
    if folders:
        lines.append("Largest folders (du; a lane's cloned store counts in full):")
        lines += ["• {0}: {1:.1f} GB".format(short(p), gb) for gb, p in folders]
    lines.append("What is safe to clear: docs/mac-mini.md \"Disk\".")
    return "\n".join(lines)


def due(stamp=None, every_h=None, now=None):
    try:
        return ((now or time.time()) - os.path.getmtime(stamp or STAMP)
                >= (every_h or EVERY_H) * 3600)
    except OSError:
        return True


def alert(send=None, now=None):
    free, total = free_gb()
    inner, inner_total = internal_free()
    low_inside = inner is not None and inner < INTERNAL_WARN_GB
    if not low_inside and (free is None or free >= WARN_GB):
        return 0
    if not due(now=now):
        return 0
    try:
        os.makedirs(os.path.dirname(STAMP), exist_ok=True)
        with open(STAMP, "w") as handle:
            handle.write("{0:.1f}\n".format(inner if low_inside else free))
    except OSError:
        pass
    if low_inside:
        text = (":warning: Mac Mini internal disk: {0:.1f} GB free of {1:.0f} GB (under {2:.0f} GB). "
                "Nothing was deleted. It holds /tmp, the logs and any folder made straight in ~/runner; "
                "the jobs' data is on the SSD.".format(inner, inner_total, INTERNAL_WARN_GB))
    else:
        text = alert_text(free, total, biggest())
    print(text)
    if send is None:
        sys.path.insert(0, ROOT)
        from src import publish
        send = lambda t: publish.slack_dm(publish.load_secrets(), t)  # noqa: E731
    try:
        result = send(text) or {}
    except Exception as exc:                                    # noqa: BLE001
        result = {"error": str(exc)}
    print("DM: {0}".format(result.get("error") or result.get("skipped") or "sent"))
    return 0


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if "--alert" in argv:
        return alert()
    print(health_line() or "disk: unreadable")
    return 0


if __name__ == "__main__":
    sys.exit(main())
