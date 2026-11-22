#!/usr/bin/env python3
"""The judge's staging folder: score OUTSIDE the Mini's lock, save inside it.

14 November 2026 (Chris: "restructure the judge to score outside the lock and
then take the lock briefly to save the results"). Every job that writes the
store takes the Mini's one lock, so the judges (the stance pass, the vote
verdicts, the country session judges) queued behind the history backfills
for hours and often gave up. But only the SAVING touches the store, in
seconds; the scoring is hours of Claude time. So a judge marked
"# mini_run: score-outside-lock" runs in two phases (tools/mini_run.sh):

  1. SCORE (JUDGE_PHASE=score), in a clone of its own (~/runner/judge) under a
     lock of its own: the published store is pulled there, and
     tools/session_judge.sh scores against that copy as ever (each round is
     applied to the copy, so the next round is not offered the same items),
     and ALSO keeps each filled-in queue here, in the job's staging folder
     (~/runner/judge-stage/<job>/). Nothing is published from the copy.
  2. SAVE (JUDGE_PHASE=save), in the writers' clone under the writers' lock:
     `judge_stage.py apply` applies every staged queue to the real store with
     the tool's own --queue-in, which vets each item against that store
     (an item read, decided or signed meanwhile is refused, never doubled),
     and the job then does what it always did after its scores: sheets,
     editions, publish. Minutes, not hours.

That is how Canada's backlog was cleared on the Air on 11 November: scored
against a copy, merged into the Mini's store.

A staged queue is two files: NAME.md (the filled-in queue, written last and
atomically, so a half-written queue is never applied) and NAME.json (the tool
and its arguments). An applied queue moves to done/<day>/; one whose tool
fails three times moves to failed/, so it is never retried for ever. A
staged queue the save phase has not reached yet (its lock wait ran out, the
Mini restarted) waits for the next save: nothing scored is lost.

    judge_stage.py stage TOOL QUEUE [TOOL ARGS...]   # tools/session_judge.sh
    judge_stage.py apply [--db PATH]                 # the save phase
    judge_stage.py replay [--db PATH]                # onto a fresh copy, kept
    judge_stage.py count                             # queues waiting

The folder is $JUDGE_STAGE (--stage overrides). Exit codes: 0 done,
1 a queue failed (the rest were applied), 2 usage, 4 nothing staged.
"""

from __future__ import annotations

import argparse
import datetime
import json
import os
import re
import shutil
import subprocess
import sys
import time

TRIES = 3            # a queue whose tool fails this many times goes to failed/
KEEP_DONE_DAYS = 30  # applied queues are kept this long for a look, then pruned
SCORED = re.compile(r"session queue: (\d+) item\(s\) scored")


def stage_dir(arg=None):
    d = arg or os.environ.get("JUDGE_STAGE")
    if not d:
        sys.exit("judge_stage: no staging folder (set JUDGE_STAGE or pass --stage)")
    return d


def _strip_db(args):
    """A --db names the copy the queue was scored against; the save names its own."""
    out, skip = [], False
    for a in args:
        if skip:
            skip = False
            continue
        if a == "--db":
            skip = True
            continue
        if a.startswith("--db="):
            continue
        out.append(a)
    return out


def stage(folder, tool, queue, args, now=None):
    """Keep a filled-in queue for the save phase. Returns the staged path."""
    os.makedirs(folder, exist_ok=True)
    now = now or time.time()
    base = "{0:017d}-{1}-{2}".format(int(now * 1000000), os.getpid(),
                                    re.sub(r"[^A-Za-z0-9_.-]", "_", os.path.basename(tool)))
    meta = {"tool": tool, "args": _strip_db(args), "tries": 0,
            "staged_at": datetime.datetime.fromtimestamp(now, datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")}
    with open(os.path.join(folder, base + ".json"), "w", encoding="utf-8") as fh:
        json.dump(meta, fh, indent=1)
    tmp = os.path.join(folder, "." + base + ".md.tmp")
    shutil.copyfile(queue, tmp)
    os.replace(tmp, os.path.join(folder, base + ".md"))   # the .md is the signal: last, whole
    return os.path.join(folder, base + ".md")


def waiting(folder):
    """Staged queues, oldest first: [(md path, json path)]."""
    if not os.path.isdir(folder):
        return []
    out = []
    for name in sorted(os.listdir(folder)):
        if name.endswith(".md") and not name.startswith("."):
            meta = os.path.join(folder, name[:-3] + ".json")
            if os.path.exists(meta):
                out.append((os.path.join(folder, name), meta))
    return out


def _move(paths, dest):
    os.makedirs(dest, exist_ok=True)
    for p in paths:
        os.replace(p, os.path.join(dest, os.path.basename(p)))


def prune(folder, days=KEEP_DONE_DAYS, today=None):
    done = os.path.join(folder, "done")
    if not os.path.isdir(done):
        return
    cut = (today or datetime.date.today()) - datetime.timedelta(days=days)
    for name in os.listdir(done):
        try:
            day = datetime.date.fromisoformat(name)
        except ValueError:
            continue
        if day < cut:
            shutil.rmtree(os.path.join(done, name), ignore_errors=True)


def apply(folder, db=None, keep=False, log=print, python=sys.executable):
    """Apply every staged queue with its tool's --queue-in. keep=True (the
    replay onto a fresh copy) leaves the files where they are and counts no
    tries. Returns (files applied, items saved, files failed)."""
    files = waiting(folder)
    applied = saved = failed = 0
    for md, meta_path in files:
        try:
            with open(meta_path, encoding="utf-8") as fh:
                meta = json.load(fh)
            tool, args = meta["tool"], list(meta.get("args") or [])
        except (OSError, ValueError, KeyError) as exc:
            log("  [gap] judge stage: {0} is unreadable ({1}); moved to failed/".format(meta_path, exc))
            if not keep:
                _move([md, meta_path], os.path.join(folder, "failed"))
            failed += 1
            continue
        cmd = [python, tool] + args + (["--db", db] if db else []) + ["--queue-in", md]
        p = subprocess.run(cmd, capture_output=True, text=True)
        out = (p.stdout or "") + (p.stderr or "")
        if not keep:
            for line in out.splitlines():
                log(line)
        got = SCORED.findall(out)
        if p.returncode == 0:
            applied += 1
            saved += int(got[-1]) if got else 0
            if not keep:
                _move([md, meta_path], os.path.join(folder, "done", datetime.date.today().isoformat()))
            continue
        failed += 1
        if keep:
            continue
        meta["tries"] = int(meta.get("tries") or 0) + 1
        if meta["tries"] >= TRIES:
            log("  [gap] judge stage: {0} failed {1} times; moved to failed/".format(
                os.path.basename(md), meta["tries"]))
            with open(meta_path, "w", encoding="utf-8") as fh:
                json.dump(meta, fh, indent=1)
            _move([md, meta_path], os.path.join(folder, "failed"))
        else:
            log("  [gap] judge stage: {0} failed (exit {1}); kept for the next save".format(
                os.path.basename(md), p.returncode))
            with open(meta_path, "w", encoding="utf-8") as fh:
                json.dump(meta, fh, indent=1)
    if not keep:
        prune(folder)
    return applied, saved, failed


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv and argv[0] == "stage":
        # stage [--stage DIR] TOOL QUEUE [TOOL ARGS...]: the tool's own
        # arguments are taken whole, flags and all.
        rest = argv[1:]
        folder = None
        if rest[:1] == ["--stage"] and len(rest) > 1:
            folder, rest = rest[1], rest[2:]
        if len(rest) < 2:
            print("usage: judge_stage.py stage [--stage DIR] TOOL QUEUE [TOOL ARGS...]")
            return 2
        stage(stage_dir(folder), rest[0], rest[1], rest[2:])
        return 0
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("action", choices=("apply", "replay", "count"))
    ap.add_argument("--stage", metavar="DIR")
    ap.add_argument("--db", metavar="PATH")
    args = ap.parse_args(argv)
    folder = stage_dir(args.stage)
    n = len(waiting(folder))
    if args.action == "count":
        print(n)
        return 0 if n else 4
    if not n:
        print("judge stage: nothing staged in {0}".format(folder))
        return 4
    keep = args.action == "replay"
    applied, saved, failed = apply(folder, db=args.db, keep=keep)
    if keep:
        print("judge stage: {0} staged queue(s) not yet saved, replayed onto this copy "
              "({1} item(s)); they stay staged".format(applied, saved))
    else:
        print("judge stage: {0} queue(s) applied, {1} item(s) saved to the store; "
              "{2} failed".format(applied, saved, failed))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
