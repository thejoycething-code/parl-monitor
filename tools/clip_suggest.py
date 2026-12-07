#!/usr/bin/env python3
"""The content engine's clip suggestions by hand (src/clip_suggest.py), 6 December 2026.

    python3 tools/clip_suggest.py list [--days 10] [--team pl]   # what the lane would offer the engine now
    python3 tools/clip_suggest.py demo <n|id> [--out DIR]       # approve one and cut it, with the engine stood in

`demo` runs what the clip lane does when a suggestion is approved in the desk (tools/live_clip.py
engine_approved): the request in words is found by the chamber's own reader, fetched and cut in that country's
house style, every shape. The engine is not touched: what would be sent to it (each shape, the draft text) is
written to DIR instead (default data/live/clip-demo). Reads the store read-only, like the lane.
"""

import argparse
import datetime
import importlib.util
import json
import os
import shutil
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import clip_suggest as cs  # noqa: E402


def live_clip():
    spec = importlib.util.spec_from_file_location("live_clip", os.path.join(ROOT, "tools", "live_clip.py"))
    lc = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(lc)
    return lc


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=("list", "demo"))
    ap.add_argument("which", nargs="?", default="1")
    ap.add_argument("--days", type=int, default=cs.DAYS)
    ap.add_argument("--team")
    ap.add_argument("--out", default=os.path.join(ROOT, "data", "live", "clip-demo"))
    args = ap.parse_args(argv)
    lc = live_clip()
    conn = lc.store()
    if conn is None:
        raise SystemExit("no store at data/parl-monitor.db")
    cs.DAYS = args.days
    got = [s for s in cs.suggestions(conn, log=print) if not args.team or s["team"] == args.team]
    if args.cmd == "list":
        for i, s in enumerate(got, 1):
            print("%2d. [%s] %s %s, %s (%s, %s): %s" % (i, s["team"], s["score"], s["side"], s["issue"], s["place"],
                                                      s["dated"], s["ask"]))
        print(json.dumps(got, ensure_ascii=False, indent=1) if os.environ.get("JSON") else "%d suggestions" % len(got))
        return 0
    pick = next((s for i, s in enumerate(got, 1) if args.which in (str(i), s["id"])), None)
    if not pick:
        raise SystemExit("no suggestion %s (see: tools/clip_suggest.py list)" % args.which)
    os.makedirs(args.out, exist_ok=True)
    r = dict(pick, id="sug-" + pick["id"], kind="suggestion")
    print("approved: %s\n  %s" % (r["why"], r["ask"]))
    sent = []

    def engine(*a):
        sent.append(a)
        if a[0] == "upload":
            shutil.copy(a[4], os.path.join(args.out, "%s-%s.mp4" % (r["id"], a[3])))
        elif a[0] == "deliver":
            shutil.copy(a[3], os.path.join(args.out, "%s-draft.json" % r["id"]))
        print("  engine <- %s" % " ".join(str(x) for x in a[:4]))
        return {"ok": True}
    yt, ff = lc.tools()
    lc.engine_approved(r, {"id": "eng-demo-" + datetime.datetime.now().strftime("%H%M%S")}, lc.settings("uk"), yt, ff,
                       conn, engine, lc.cut_request)
    draft = json.load(open(os.path.join(args.out, "%s-draft.json" % r["id"])))
    print("\nshapes and draft in %s\n\nFacebook:\n%s\n\nX:\n%s" % (args.out, draft["facebook"], draft["x"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
