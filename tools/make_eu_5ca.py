"""The EU Five Columns Analysis: verdicts x roll calls x groups.

    python3 tools/make_eu_5ca.py
    python3 tools/make_eu_5ca.py --db /tmp/copy.db --out /tmp/eu-5ca.csv
    python3 tools/make_eu_5ca.py --signoff-doc       # write docs/5ca-eu-readings.md
    python3 tools/make_eu_5ca.py --sign-from-doc     # apply its ticked boxes

Westminster's 5CA grid built from EP data. Placement is over SIGNED-OFF
divisions only -- with none signed, the tool says so and produces nothing,
because a grid built on unsigned meanings is the Lords inversion with a
spreadsheet. Since 28 October 2026 it places through readings5ca.place()
(Chris, "move first, then sign"), no longer by tally:

  ++  every signed vote they cast was with us (every signed EU reading is
      decisive, so one is enough), capped at + by the absence rule
  +   a mixed record where most signed votes were with us
  0   no signed division attended, or abstained throughout
  -   a mixed record where most signed votes were against us
  0   (also) a mixed record split evenly
  --  every signed vote they cast was against us
  Automatic verdicts and speech readings (below) place only at + or -.

A record with votes on both sides is flagged "MIXED RECORD" at the head of
Comments, with the votes each way: read the acts, not the column.

Group cohesion rides in the Comments column: the EP has no whip, so "one
of 41 EPP voting against the group's 140" is the pressure-map fact a
campaigner needs. Output: briefs/eu-5ca.csv in the Brief template's
column shape (Decision-Maker | Country | Group | Column | Comments).

THE ABSENCE RULE (Westminster, 21 September 2026; the EU from 9 October
2026). A member at ++ who was in the chamber on the day of the latest signed
division -- they cast a vote on something that sitting day -- but cast no
favour or against on it (absent from that roll call, or abstaining) is capped
at +, with the reason in Comments. ++ means "will vote with us"; a member who
sat that day and did not is the contact list. Every signed EU reading counts
as decisive: the EU file has no weaker +1/-1 scale. A member absent the whole
day is not capped -- the EP records no reason, and a mission or sick day is
not a choice.

Drafts: config/eu_divisions.yaml also holds DRAFT readings (`draft: true`,
`signed_off: false`) written by Claude for Christopher to sign. They place
nobody: only signed_off counts. The sign-off guide is docs/5ca-eu-readings.md
(src/eureadings.py).

AUTOMATIC VERDICTS (21 October 2026, branch `parity-verdicts`; Christopher,
20 October 2026: "Apply scores for me based on our settled positions. No
human check needed."). src/vote_verdicts.py now covers the EP (country code
"eu"): every roll call on our ground without a signed verdict gets an
automatic one where the rules or the free session judge can read it from
config/settled_positions.yaml. They count here as they do in every other
5CA, and never like a signed one:
  * an MEP's SIGNED record decides the column exactly as before; automatic
    verdicts are used only for an MEP with no signed division attended;
  * from them alone an MEP is at + (with us on every one attended) or -
    (against us on any), never ++ or --, and is never capped or capping;
  * such a row says "AUTOMATIC (n with, m against), not signed off" first
    in Comments and carries [AUTOMATIC] after the name.
With neither signed nor automatic verdicts the grid is still not built.

Reads only; never writes the store.
"""

from __future__ import annotations

import argparse
import csv
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db, eureadings
from src import readings5ca as r5
from src import stance
from src import stance_pass as sp

OUT = os.path.join(ROOT, "briefs", "eu-5ca.csv")
CONFIG = os.path.join(ROOT, "config", "eu_divisions.yaml")
DOC = os.path.join(ROOT, "docs", "5ca-eu-readings.md")


def signed_divisions(conn, path=None):
    cfg = eureadings.load(path or CONFIG)
    out = []
    for vote_id, c in cfg.items():
        if not (c.get("signed_off") and c.get("our_side")):
            continue
        row = conn.execute("SELECT * FROM eu_divisions WHERE vote_id = ?",
                           (vote_id,)).fetchone()
        if row:
            out.append({"vote_id": vote_id, "short": c.get("short"),
                        "our_side": c["our_side"], "date": row["date"]})
    out.sort(key=lambda d: (d["date"] or "", d["vote_id"]))
    return out


def automatic_divisions(conn):
    """[{vote_id, short, our_side, date}] of the EP's AUTOMATIC verdicts
    (src/vote_verdicts.py), oldest first; [] without the table."""
    out = []
    for vote_id, v in r5.automatic_verdicts(conn, "eu").items():
        row = conn.execute("SELECT date, label FROM eu_divisions WHERE vote_id = ?",
                           (vote_id,)).fetchone()
        if row:
            out.append({"vote_id": vote_id, "short": r5.clip(row["label"], 90),
                        "our_side": "favor" if v["side"] == "yes" else "against",
                        "date": row["date"], "automatic": True})
    out.sort(key=lambda d: (d["date"] or "", d["vote_id"]))
    return out


def present_on(conn, date):
    """Members who cast any vote (favour, against or abstention) on any roll
    call that sitting day: in the chamber, by the only record the EP keeps."""
    return {r[0] for r in conn.execute(
        "SELECT DISTINCT v.person_id FROM eu_votes v JOIN eu_divisions d "
        "ON d.vote_id = v.vote_id WHERE d.date = ?", (date,))}


# THE PLACEMENT (28 October 2026; Chris, "move first, then sign",
# config/decisions-eu.yaml grid-placement). The grid was a tally: one signed
# vote against us anywhere made an MEP "-", so with the drafts signed almost
# every MEP would be mixed. It now places through readings5ca.place(): the
# most directional signed act, then the most recent, never averaged. Every
# signed EU reading is decisive (+2 or -2: the file has no weaker scale), so
# one signed vote with us is ++ and one against is --. The absence rule caps
# ++ as before.
#
# A MIXED RECORD IS + OR -, NEVER ++ OR -- (Chris, 28 October 2026: "Mixed
# records + or -. Also I don't like the Westminster rule remove it."). The
# majority of signed votes gives the direction (13 November 2026: "A
# compilation of votes should determine the score not just the most recent"),
# an even split is 0; ++ and -- mean every signed vote went that way. The plain rule, where the most recent vote decides
# outright, put 140 MEPs with a vote against us at ++ on the store of 27
# October, and is not used.
SIGNED_VALUE = 2
WEIGHTS = {"vote": 2}


def placements(conn, divisions, automatic=(), reads=None):
    """`reads` (23 October 2026: Chris, "Do whatever else is possible for
    parity"; src/stance_pass.py): {MEP id: [(stance, date, line, kind)]},
    the free judge's AUTOMATIC readings of their own speeches and questions
    on our ground. They place an MEP only where no signed division does, and
    before any automatic verdict (Canada's rule), labelled [SPEECH READING]."""
    reads = reads or {}
    meps = {r["person_id"]: dict(r) for r in
            conn.execute("SELECT * FROM eu_meps").fetchall()}
    votes = {}
    for r in conn.execute("SELECT * FROM eu_votes").fetchall():
        votes.setdefault(r["person_id"], {})[r["vote_id"]] = r["position"]
    group_split = {}   # (vote_id, group) -> {favor, against}
    for pid, vv in votes.items():
        g = (meps.get(pid) or {}).get("group_label") or "Unknown"
        for vote_id, pos in vv.items():
            k = (vote_id, g)
            group_split.setdefault(k, {"favor": 0, "against": 0,
                                       "abstention": 0})
            group_split[k][pos] += 1
    latest = divisions[-1] if divisions else None
    present = present_on(conn, latest["date"]) if latest else set()
    rows = []
    for pid, m in meps.items():
        withs = againsts = 0
        notes = []
        scored = []                     # (value, date, line, kind) for readings5ca.place()
        for i, d in enumerate(divisions):
            pos = (votes.get(pid) or {}).get(d["vote_id"])
            if pos in (None, "abstention"):
                continue
            with_us = (pos == "favor") == (d["our_side"] == "favor")
            # The date carries the division's place in the sitting order
            # (divisions are sorted by date, then vote id), so of two votes
            # on one day the later decides, not the first.
            scored.append((SIGNED_VALUE if with_us else -SIGNED_VALUE,
                           "{0} {1:05d}".format(d["date"] or "", i), d["short"], "vote"))
            g = m.get("group_label") or "Unknown"
            split = group_split.get((d["vote_id"], g),
                                    {"favor": 0, "against": 0})
            mine = split[pos]
            other = split["against" if pos == "favor" else "favor"]
            if with_us:
                withs += 1
                if mine < other:
                    notes.append("with us AGAINST their group on {0} "
                                 "({1} of {2} {3})".format(
                                     d["short"], mine, mine + other, g))
            else:
                againsts += 1
                if mine < other:
                    notes.append("against us, defying their group, on {0}"
                                 .format(d["short"]))
        col, conflict, decided = r5.place(scored, WEIGHTS)
        if conflict:
            col = {"++": "+", "--": "-"}.get(col, col)
        # ++ is a champion (Chris, 14 November 2026; stance.champion_cap):
        # three speech readings of their own with us, besides the votes.
        col, champ = stance.champion_cap(col, (reads or {}).get(pid) or [])
        champ = champ or stance.opponent_tag(col, (reads or {}).get(pid) or [])
        shift = stance.shift_note(stance._votes_of(scored))
        if shift:
            notes.insert(0, shift)
        if champ:
            notes.insert(0, champ)
        if col == "++":
            got = (votes.get(pid) or {}).get(latest["vote_id"]) if latest else None
            if pid in present and got in (None, "abstention"):
                col = "+"
                notes.insert(0, "CAPPED at +: in the chamber on {0} but {1} on the "
                                "latest signed division ({2}, {3})".format(
                                    latest["date"], "abstained" if got else "cast no vote",
                                    latest["short"], latest["vote_id"]))
        if conflict:
            notes.insert(0, "MIXED RECORD: with us on {0}; against us on {1}. {2}: read the "
                            "acts, not the column".format(
                                ", ".join(s[2] for s in scored if s[0] > 0),
                                ", ".join(s[2] for s in scored if s[0] < 0),
                                # 13 November 2026 (Chris: "mixed (0) is also a
                                # score"): an even split is 0 (stance.mixed_record).
                                "Split evenly, so 0" if col == "0" else
                                "Placed by the majority of votes; latest on that side {0} ({1})".format(
                                    decided[2], decided[1][:10])))
        name = m.get("name")
        read = reads.get(pid) or []
        rcol = None
        if col == "0" and not withs and not againsts and read:
            rcol, decided, conf = sp.read_column(read)
            if rcol is not None and not any(s[0] for s in read) and automatic:
                rcol = None             # a neutral reading never outranks an automatic verdict
        if rcol is not None:
            col = rcol
            name = "{0}{1}".format(name, sp.READ_TAG)
            notes.insert(0, "SPEECH READING: placed by {0}, {1}; {2}. {3}".format(
                sp.READ_LABEL[decided[3]], decided[1] or "?", conf,
                "; ".join(s[2] for s in sorted(read, key=lambda s: s[1] or "", reverse=True)[:3])))
        elif col == "0" and automatic:
            aw = aa = 0
            for d in automatic:
                pos = (votes.get(pid) or {}).get(d["vote_id"])
                if pos in (None, "abstention"):
                    continue
                if (pos == "favor") == (d["our_side"] == "favor"):
                    aw += 1
                else:
                    aa += 1
            if aw or aa:
                col = "-" if aa else "+"
                name = "{0} [AUTOMATIC]".format(name)
                notes.insert(0, "AUTOMATIC ({0} with, {1} against), not signed off: placed by "
                                "automatic verdicts from our settled positions only, at + or - "
                                "only".format(aw, aa))
        rows.append({"name": name, "country": m.get("country"),
                     "group": m.get("group_label"), "column": col,
                     "comments": "; ".join(notes)})
    order = {"++": 0, "+": 1, "0": 2, "-": 3, "--": 4}
    rows.sort(key=lambda r: (order[r["column"]], r["group"] or "~",
                             r["name"] or "~"))
    return rows


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--out", default=OUT)
    ap.add_argument("--config", default=CONFIG)
    ap.add_argument("--signoff-doc", nargs="?", const=DOC, metavar="PATH",
                    help="write the sign-off guide (default docs/5ca-eu-readings.md) and stop")
    ap.add_argument("--sign-from-doc", nargs="?", const=DOC, metavar="PATH",
                    help="sign the readings ticked in the sign-off guide, then stop")
    args = ap.parse_args(argv)
    if args.sign_from_doc:
        eureadings.sign_from_doc(args.config, args.sign_from_doc)
        return 0
    entries = eureadings.load(args.config)
    if args.signoff_doc:
        with open(args.signoff_doc, "w", encoding="utf-8") as h:
            h.write(eureadings.signoff_markdown(entries))
        print("wrote {0}: {1} EU readings ({draft} drafted, {unread} with no direction, "
              "{confirmed} signed, {unplaceable} signed evidence-only)".format(
                  args.signoff_doc, len(entries), **eureadings.counts(entries)))
        return 0
    conn = db.connect(args.db)
    divisions = signed_divisions(conn, args.config)
    automatic = automatic_divisions(conn)
    reads = {}
    for area in sorted(sp.areas_read(conn, "eu")):
        for pid, got in sp.member_reads(conn, "eu", area).items():
            have = reads.setdefault(pid, [])
            have.extend(g for g in got if g not in have)   # an item on two areas counts once
    if not divisions and not automatic and not reads:
        print("eu-5ca: NO signed-off divisions - the grid is deliberately "
              "not built. Sign verdicts in config/eu_divisions.yaml first; "
              "a grid on unsigned meanings is the Lords inversion with a "
              "spreadsheet.")
        return 0
    rows = placements(conn, divisions, automatic, reads)
    out = args.out
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    with open(out, "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["Decision-Maker", "Country", "Group", "Column",
                    "Comments", "Evidence: " + "; ".join(
                        "{0} ({1})".format(d["short"], d["date"])
                        for d in divisions)
                    + ("; plus {0} AUTOMATIC verdict(s), not signed off".format(len(automatic))
                       if automatic else "")])
        for r in rows:
            w.writerow([r["name"], r["country"], r["group"], r["column"],
                        r["comments"], ""])
    tally = {}
    for r in rows:
        tally[r["column"]] = tally.get(r["column"], 0) + 1
    print("eu-5ca: {0} MEPs placed over {1} signed division(s) and {2} automatic verdict(s) "
          "-> {3}".format(len(rows), len(divisions), len(automatic), out))
    print("  {0} placed by automatic verdicts only (at + or -)".format(
        sum(1 for r in rows if (r["name"] or "").endswith("[AUTOMATIC]"))))
    print("  {0} placed by speech and question readings (stance pass, automatic)".format(
        sum(1 for r in rows if (r["name"] or "").endswith(sp.READ_TAG.strip()))))
    print("  " + "  ".join("{0} x{1}".format(c, tally.get(c, 0))
                           for c in ("++", "+", "0", "-", "--")))
    capped = sum(1 for r in rows if r["comments"].startswith("CAPPED"))
    if divisions:
        print("  {0} capped at + by the absence rule (latest signed: {1})".format(
            capped, divisions[-1]["vote_id"]))
    print("  config: {confirmed} signed, {unplaceable} signed evidence-only, {draft} DRAFT "
          "(unsigned), {unread} with no direction. Drafts place nobody; sign in "
          "docs/5ca-eu-readings.md, then --sign-from-doc.".format(**eureadings.counts(entries)))
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
