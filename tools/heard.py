"""The hearer for sittings queued by the clip lane (src/heard.py): `python3 tools/heard.py run` hears every
queued sitting, one at a time, then exits. Started by the lane itself, in its own session; a second start
while one is at work exits at once (a lock in the words folder)."""

import fcntl
import os
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from src import heard  # noqa: E402


def main(argv):
    if argv[1:2] != ["run"]:
        print("usage: tools/heard.py run")
        return 2
    os.makedirs(heard.FOLDER, exist_ok=True)
    lock = open(os.path.join(heard.FOLDER, "hearer.lock"), "w")
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        return 0                     # a hearer is already at work: it takes the new job in turn
    ffmpeg = shutil.which("ffmpeg") or "/opt/homebrew/bin/ffmpeg"
    heard.run(ffmpeg)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
