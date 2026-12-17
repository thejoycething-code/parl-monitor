"""Build a pack for every flagged sitting, chamber or not (17 December 2026).

Chris's Asana task, 17 December 2026: packs only covered the debates the evening task packed from Hansard, so a
committee's evidence session (Bridget Phillipson's to the Joint Committee on the draft Conversion Practices Bill,
14 December) got none, and Westminster Hall debates, statements, urgent questions and Grand Committee business fell
under the evening task's fifteen-speaker floor.

This runs on the Mini with the day sweep (jobs/day-sweep.sh), morning and evening. It reads config/debate_watch.yaml
for the last `DAYS` days and, for each watch without a pack:

  * a committee's oral evidence (house Joint, or a note naming "Oral evidence"): src/evidencepack.py, once the
    transcript is out (a day to three weeks after the session);
  * anything else (the chamber, Westminster Hall, Grand Committee, a public bill committee, a statement or an urgent
    question): Hansard's sections for the day, every one whose title the watch's phrase names, built by
    tools/debate_pack.py once it has `floor(watch)` speakers.

A Hansard pack from the last `RECENT` days is built again, so a debate Hansard publishes in tranches fills in.
No paid AI: the build runs with --no-read; direction is left to the session route.
"""

from __future__ import annotations

import datetime
import glob
import json
import os
import re
import subprocess
import sys

from src import debatepack as dp

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DAYS = 21               # a committee's transcript can take three weeks
RECENT = 2              # Hansard revises and adds for a couple of days
DEFAULT_FLOOR = 6       # debatetoday.MIN_SPEAKERS: fewer is an exchange, not a debate
FLOORS = (              # by the watch's note (debatewatch.auto_flag writes the What's On category there)
    (re.compile(r"Westminster Hall", re.I), 4),
    (re.compile(r"\b(statement|urgent question)", re.I), 4),
)


def kind(w):
    return "evidence" if (w.get("house") == "Joint" or re.search(r"oral evidence", w.get("note") or "", re.I)) else "hansard"


def floor(w):
    if w.get("min_speakers"):
        return int(w["min_speakers"])
    for pattern, n in FLOORS:
        if pattern.search(w.get("note") or ""):
            return n
    return DEFAULT_FLOOR


def due(watches, today, days=DAYS):
    first = (today - datetime.timedelta(days=days)).isoformat()
    return [w for w in watches if first <= w["date"] <= today.isoformat()]


def _norm(text):
    text = re.sub(r"\s+[-–—]\s+.*$|:\s.*$", "", text or "")         # "Health Bill - committee stage (day 9)", "...: Second Reading"
    text = re.sub(r"\s*\((?:joint committee|day \d+|\w+ sitting)\)\s*$", "", text, flags=re.I)
    return " ".join(text.lower().split())


def names(term, title):
    """Does the watch's phrase name this Hansard section title?"""
    a, b = _norm(term), _norm(title)
    return bool(a and b) and (a in b or b in a)


def packs_on(root, date):
    """{folder: pack.json} of the packs dated `date`."""
    out = {}
    for f in glob.glob(os.path.join(root, date + "-*", "pack.json")):
        try:
            out[os.path.dirname(f)] = json.load(open(f, encoding="utf-8"))
        except (OSError, ValueError):
            pass
    return out


def has_pack(root, w):
    for meta in packs_on(root, w["date"]).values():
        if kind(w) == "evidence" and meta.get("kind") == "evidence" and names(w["term"], meta.get("committee") or ""):
            return True
        if kind(w) == "hansard" and meta.get("kind") != "evidence" and names(w["term"], meta.get("title") or ""):
            return True
    return False


def hansard_sections(client, w):
    """[(title, ext_id)] of the day's sections in the watch's House that its phrase names."""
    return [(t, e) for t, _s, e in dp._find_debate_once(client, w["date"], "", w.get("house") or "Commons")
            if names(w["term"], (t or "").strip())]


def build_pack(date, ext_id, house, run=subprocess.run, log=print):
    out = run([sys.executable, os.path.join(ROOT, "tools", "debate_pack.py"), "--date", date, "--debate", ext_id,
               "--house", house, "--no-read"], capture_output=True, text=True, cwd=ROOT)
    pack = next((line.split("pack: ", 1)[1].strip() for line in (out.stdout or "").splitlines() if line.startswith("pack: ")), None)
    if out.returncode != 0 or not pack:
        log("  [gap] debate_pack %s %s: %s" % (date, ext_id, ((out.stderr or "") + (out.stdout or "")).strip()[-300:]))
    return pack


def run(watches, client, today=None, root=None, conn=None, log=print, build=build_pack, evidence=None):
    """Build what is due. Returns [(watch, what happened)]."""
    from src import evidencepack as ep
    today = today or datetime.date.today()
    root = root or dp.PACKS
    evidence = evidence or (lambda w: ep.build(w["date"], w["term"], client, conn=conn, root=root, area=w.get("area"), log=log))
    done, built = [], set()
    for w in due(watches, today):
        recent = w["date"] >= (today - datetime.timedelta(days=RECENT)).isoformat()
        if has_pack(root, w) and not (recent and kind(w) == "hansard"):
            continue
        try:
            if kind(w) == "evidence":
                folders = evidence(w)
                done.append((w, "evidence pack: %d" % len(folders) if folders else "waiting for the transcript"))
                continue
            found = hansard_sections(client, w)
            if not found:
                done.append((w, "not in Hansard yet"))
                continue
            for title, ext_id in found:
                if ext_id in built:
                    continue
                built.add(ext_id)
                n = len(dp.speakers(dp.contributions(dp.fetch_debate(client, ext_id) or {}, w["date"])))
                if n < floor(w):
                    done.append((w, "%s: %d speaker(s), under %d" % (title.strip(), n, floor(w))))
                    continue
                pack = build(w["date"], ext_id, w.get("house") or "Commons", log=log)
                done.append((w, "pack: %s" % pack if pack else "build failed"))
        except Exception as exc:                            # noqa: BLE001
            log("  [gap] %s %s: %s" % (w["date"], w["term"], exc))
            done.append((w, "failed: %s" % exc))
    return done
