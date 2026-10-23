"""Cross-issue matrix: where every member stands across all our issues at once.

    python3 tools/make_5ca_matrix.py

Writes partner_site/5ca-matrix.html and docs/5ca-matrix.html.

One row per member, one column per campaign area, plus a total across all
issues (Christopher, 2026-08-07). This answers the question a single-area
sheet cannot: Naz Shah is a strong ally on assisted dying and against us on
abortion and free speech, and no per-issue sheet shows both halves.

One honesty point drives the whole design. In a single-area sheet a member
with no evidence sits at "0", which reads as neutral. Across ten areas that
would print 3,874 zeros against 232 genuinely neutral placements -- so a
member with nothing recorded shows a dash here, never a zero, and contributes
nothing to their total. Absence of evidence is not evidence of neutrality.
"""

from __future__ import annotations

import datetime
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import brand, db, intel, parties, stance

PEERS_OUTPUTS = (os.path.join(ROOT, "partner_site", "5ca-peers-matrix.html"),
                 os.path.join(ROOT, "docs", "5ca-peers-matrix.html"))
OUTPUTS = (os.path.join(ROOT, "partner_site", "5ca-matrix.html"),
           os.path.join(ROOT, "docs", "5ca-matrix.html"))

RANK = {"++": 2, "+": 1, "0": 0, "-": -1, "--": -2}

BANNER_PARTNER = (
    "<strong>CitizenGO staff edition.</strong> Every placement is derived from a member's "
    "own votes, speeches, motions and questions in the public record. The gradient is "
    "CitizenGO's campaign assessment, not the member's stated position, and is a working "
    "draft. Please do not circulate.")
BANNER_INTERNAL = (
    "<strong>Internal.</strong> CitizenGO's own placements for named parliamentarians, "
    "derived from the evidence ledger. Suggestions for a campaigner to confirm.")

# The page itself (Christopher, 20 October 2026): question tabs (Everyone,
# allies on everything, opponents, mixed records, no record) over member
# cards, a focus issue, and a Cards / Table switch; issues in alphabetical
# order throughout. Agreed mockup: docs/cgo-5ca-matrix-cards.html, option 3.
TEMPLATE = os.path.join(ROOT, "templates", "fca_matrix.html")


def main():
    conn = db.init_db(db.connect(os.path.join(ROOT, "data", "parl-monitor.db")))
    cfg = stance.load_overrides(os.path.join(ROOT, "config", "stance_overrides.yaml"))
    names = intel.area_names(os.path.join(ROOT, "config", "taxonomy.yaml"))
    excluded = set(cfg.get("excluded_from_5ca") or [])
    cols = list(stance.COLUMNS)

    areas = [a for a in sorted(names) if a not in excluded]
    made = []
    for house, outputs, title in (("Commons", OUTPUTS, "Cross-issue matrix"),
                                  ("Lords", PEERS_OUTPUTS, "Cross-issue matrix - Peers")):
      members = {}
      for index, area in enumerate(areas):
        for r in stance.suggest_rows(conn, area, full_roster=True, overrides_cfg=cfg,
                                     house=house):
            mid = r["member_id"]
            if mid not in members:
                # The first " (" opens the detail: rindex split "Alex Norris
                # (Labour (Co-op), Nottingham North)" inside the party's own
                # parenthesis, so 43 Labour (Co-op) MPs read "Alex Norris (Labour"
                # with a "Co-op)" party (fixed 20 October 2026).
                name, party, seat = r["decision_maker"], "", ""
                if " (" in name and name.endswith(")"):
                    name, detail = name[:name.index(" (")], name[name.index(" (") + 2:-1]
                    party, _, seat = detail.partition(", ")
                members[mid] = {"i": mid, "n": name, "p": party or "Unknown",
                                "s": seat or "-", "c": [None] * len(areas),
                                "f": [None] * len(areas), "e": 0}
            # A member with no evidence on an area gets a dash, never a zero:
            # absence of evidence is not evidence of neutrality.
            if r["n_events"]:
                members[mid]["c"][index] = cols.index(r["column"])
                members[mid]["f"][index] = (["strong", "moderate", "thin"]
                                            .index(r["confidence"])
                                            if r["confidence"] else None)
                members[mid]["e"] += r["n_events"]
      for m in members.values():
          placed = [cols[v] for v in m["c"] if v is not None]
          m["t"] = sum(RANK[p] for p in placed)
          m["w"] = sum(1 for p in placed if RANK[p] > 0)
          m["a"] = sum(1 for p in placed if RANK[p] < 0)

      ordered = sorted(members.values(), key=lambda m: -m["t"])
      # Confidence is internal-only (Christopher, 2026-08-11): the partner
      # build ships the same member shape with the tier array blanked.
      dataset_internal = json.dumps({"areas": [names[a] for a in areas],
                                     "members": ordered}, separators=(",", ":"))
      bare = [dict(m, f=[None] * len(m["f"])) for m in ordered]
      dataset_partner = json.dumps({"areas": [names[a] for a in areas],
                                    "members": bare}, separators=(",", ":"))
      for path, banner, dataset in ((outputs[0], BANNER_PARTNER, dataset_partner),
                                    (outputs[1], BANNER_INTERNAL, dataset_internal)):
          os.makedirs(os.path.dirname(path), exist_ok=True)
          with open(TEMPLATE, encoding="utf-8") as handle:
              template = handle.read()
          page = (brand.inject(parties.inject(template)).replace("__BANNER__", banner)
                      .replace("__TITLE__", title)
                      .replace("__HOUSE_LABEL__", "House of Commons" if house == "Commons" else "House of Lords")
                      .replace("__WHO__", "MPs" if house == "Commons" else "peers")
                      # Westminster's vote page, by name, for MPs and peers alike
                      # (23 October 2026: mp-votes.html removed; Chris, "Remove the
                      # partner vote trackers").
                      .replace("__PROFILE_PREFIX__", "/uk-votes.html#m=")
                      .replace("__STAMP__", datetime.date.today().isoformat())
                      .replace("__DATASET__", dataset.replace("</", "<\\/")))
          with open(path, "w", encoding="utf-8") as handle:
              handle.write(page)
      made.append("{0}: {1} areas x {2} members".format(house, len(areas), len(members)))
    conn.close()
    print("; ".join(made) + " -> " + ", ".join(OUTPUTS + PEERS_OUTPUTS))
    return 0


if __name__ == "__main__":
    sys.exit(main())
