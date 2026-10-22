"""The signing page for division weights: how much each signed division counts.

    python3 tools/division_readings.py                          # write docs/division-readings.md
    python3 tools/division_readings.py --sign-from-doc --by Chris

Every signed division on config/vote_tracker.yaml gets one checkbox, those that
decide the most 5CA placements first. Each line shows a drafted weight (2 or 1,
src/divweights.propose) and why. Tick a line to sign the weight shown; to sign
the other weight, change the digit, then tick. Signing writes
config/division_weights.yaml; the next tracker ledger run
(tools/ledger_tracker_divisions.py) rescales the lobby stances, and the next 5CA
build places on them. Unticked lines keep weight 2, as before.

Reads the store read-only when it is here, for titles and placement counts; it
writes nothing to it.
"""

from __future__ import annotations

import argparse
import collections
import datetime
import os
import sqlite3
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

from src import divweights, trackerledger as tl  # noqa: E402

STORE = os.path.join(ROOT, "data", "parl-monitor.db")


def store_facts(path=STORE):
    """({base ref: title}, {base ref: current members it decides}) from the store, or empty."""
    if not os.path.exists(path):
        return {}, {}
    conn = sqlite3.connect("file:%s?mode=ro" % path, uri=True)
    try:
        titles = {}
        for ref, line in conn.execute(
                "SELECT ref, MIN(line) FROM mp_events WHERE kind = 'vote' GROUP BY ref"):
            titles.setdefault(ref.rsplit(":", 1)[0], (line or "").split(": ", 1)[-1])
        placed = collections.Counter()
        for (ref,) in conn.execute(
                "SELECT s.decided_ref FROM ca_member_state s JOIN members m ON m.id = s.member_id "
                "WHERE s.decided_ref LIKE 'div:%' AND (m.current_mp = 1 OR m.current_peer = 1)"):
            placed[ref.rsplit(":", 1)[0]] += 1
        return titles, placed
    finally:
        conn.close()


def rows(cfg, weights, titles, placed):
    out = []
    for d in cfg.get("divisions") or []:
        side = str(d.get("our_side") or "").lower()
        if not d.get("signed_off") or side not in ("aye", "no") or not d.get("id"):
            continue
        prefix = tl.prefix_for(tl.division_key(d))
        k = divweights.key(prefix, d["id"])
        base = "div:" + k
        title = titles.get(base) or d.get("bill") or d.get("short") or ""
        signed = weights.get(k) or {}
        if signed.get("signed_by"):
            w, why = signed["weight"], "signed by %s, %s" % (signed["signed_by"], signed.get("signed_on") or "?")
        else:
            w, why = divweights.propose(d, title)
            why = "draft: " + why
        out.append({"key": k, "weight": w, "why": why, "signed": bool(signed.get("signed_by")),
                    "title": " ".join(title.split()), "issue": d.get("issue") or "", "side": side,
                    "placed": placed.get(base, 0), "landmark": bool(d.get("landmark"))})
    out.sort(key=lambda r: (-r["placed"], r["key"]))
    return out


def render(items, today=None):
    today = today or datetime.date.today().isoformat()
    todo = [r for r in items if not r["signed"]]
    lines = [
        "# Division readings: how much each vote counts",
        "",
        "*Generated %s by tools/division_readings.py. %d signed divisions, %d weights still to sign.*" % (
            today, len(items), len(todo)),
        "",
        "Every division here is already signed on the vote tracker: our side is settled. "
        "What is asked is how much it counts in a 5CA placement. **2** is a vote on the question "
        "itself (a Bill's Second or Third Reading, a Ten Minute Rule or Opposition Day motion, "
        "a landmark clause). **1** is a narrower vote (a statutory instrument, an amendment, a Lords-"
        "amendment motion). A member placed only on weight-1 votes sits at + or -, not ++ or --.",
        "",
        "Tick a line to sign the weight shown. To sign the other weight, change the digit, then tick. "
        "Then run `python3 tools/division_readings.py --sign-from-doc --by <name>`. "
        "Unticked lines keep weight 2, as today. \"Places\" counts sitting members whose current "
        "placement this division decides.",
        "",
    ]
    for heading, group in (("To sign", todo), ("Signed", [r for r in items if r["signed"]])):
        if not group:
            continue
        lines += ["## " + heading, ""]
        for r in group:
            lines.append("- [%s] **%s** weight %d · places %d · %s · our side %s · %s (%s)" % (
                "x" if r["signed"] else " ", r["key"], r["weight"], r["placed"], r["title"] or "(no title)",
                r["side"].upper(), r["issue"], r["why"]))
        lines.append("")
    return "\n".join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--sign-from-doc", action="store_true")
    ap.add_argument("--by")
    args = ap.parse_args(argv)
    import make_vote_tracker
    cfg = make_vote_tracker.load_config()
    weights = divweights.load()
    if args.sign_from_doc:
        with open(divweights.DOC, encoding="utf-8") as handle:
            ticked = divweights.parse_doc(handle.read())
        known = {divweights.key(tl.prefix_for(tl.division_key(d)), d["id"])
                 for d in cfg.get("divisions") or [] if d.get("id") and d.get("signed_off")}
        unknown = [k for k, _w in ticked if k not in known]
        if unknown:
            raise SystemExit("not a signed tracker division: %s" % ", ".join(unknown))
        changed = divweights.sign(weights, ticked, args.by)
        divweights.save(weights)
        for k, old, new in changed:
            print("  %s: weight %s -> %d" % (k, old if old is not None else "2 (unsigned)", new))
        print("%d weight(s) signed. Run tools/ledger_tracker_divisions.py to apply them." % len(changed))
    titles, placed = store_facts()
    with open(divweights.DOC, "w", encoding="utf-8") as handle:
        handle.write(render(rows(cfg, weights, titles, placed)))
    print("wrote %s" % os.path.relpath(divweights.DOC, ROOT))


if __name__ == "__main__":
    main()
