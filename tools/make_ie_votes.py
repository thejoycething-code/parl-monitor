#!/usr/bin/env python3
"""Build "How did your TD or senator vote?" -- the Oireachtas vote tracker and
member profiles, one page.

    python3 tools/make_ie_votes.py
    python3 tools/make_ie_votes.py --db /tmp/ie.db --out /tmp/ie-votes.html

The US tracker (tools/make_us_votes.py) on the Oireachtas: the divisions on
our ground with tallies, party splits and every member's Ta, Nil or Staon,
filterable by House, party and constituency, committee divisions flagged and
filterable; and a profile per member (#member/<memberCode>) holding their
record on our ground (divisions, Private Members' bills sponsored,
parliamentary questions, speeches) and their 5CA placement per area.

Data: src/ie_profiles.py. Directions come ONLY from SIGNED readings in
config/ie_stance.yaml: an unsigned division ships with no direction fields at
all and the page says its reading is awaiting sign-off. 5CA placements are
computed with tools/ie_5ca.build_rows, which places nobody on a draft.

Reads the store and config; writes partner_site/ie-votes.html and
docs/ie-votes.html. Never writes the store; fetches nothing; offline, seconds.
Run by jobs/ie-weekly.sh after the 5CA step.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db, ie_profiles, ie_store, intel  # noqa: E402
from src import readings5ca as r5  # noqa: E402

TEMPLATE = os.path.join(ROOT, "templates", "ie-votes.html")
OUT = [os.path.join(ROOT, "partner_site", "ie-votes.html"),
       os.path.join(ROOT, "docs", "ie-votes.html")]
STANCE_PATH = os.path.join(ROOT, "config", "ie_stance.yaml")


def _ie_5ca():
    spec = importlib.util.spec_from_file_location("ie_5ca", os.path.join(ROOT, "tools", "ie_5ca.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def placements(conn, entries, bill_entries, areas, today=None):
    """{memberCode: {area: {column, based_on, chamber, capped, mixed}}} from
    SIGNED readings. tools/ie_5ca.build_rows applies only signed entries; a
    row with no signed evidence is left out. Nothing signed: nothing to do."""
    if not r5.file_counts(entries, bill_entries)["confirmed"]:
        return {}
    fca = _ie_5ca()
    out = {}
    for chamber in ("dail", "seanad"):
        for area in areas:
            rows, _divs, _latest = fca.build_rows(conn, area, chamber, entries, bill_entries,
                                                  today=today)
            for row in rows:
                if row["based_on"] in ("no signed reading", "no evidence"):
                    continue
                out.setdefault(row["person_id"], {})[area] = {
                    "column": row["column"], "based_on": row["based_on"],
                    "chamber": chamber, "capped": row["capped"], "mixed": row["conflict"]}
    return out


def build_data(conn, stance_path=STANCE_PATH, today=None):
    entries = r5.load_stance(stance_path, "divisions")
    bill_entries = r5.load_stance(stance_path, "bills")
    names = intel.area_names(os.path.join(ROOT, "config", "taxonomy.yaml"))
    excluded = r5.excluded_areas(ROOT)
    five_ca = sorted(a for a in names if a not in excluded)
    placed = placements(conn, entries, bill_entries, five_ca, today=today)
    data = ie_profiles.build(conn, entries, bill_entries, names, placements=placed, today=today)
    data["five_ca_areas"] = five_ca
    return data


def render(data, template=TEMPLATE):
    with open(template, encoding="utf-8") as fh:
        page = fh.read()
    # </script> inside a string would close the page's script early.
    blob = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    from src import member_cards  # the shared member card (22 October 2026)
    return member_cards.inject(page).replace("/*__DATA__*/{}", blob)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--stance", default=STANCE_PATH)
    ap.add_argument("--out", action="append", help="output path (repeatable); "
                    "default partner_site/ and docs/")
    args = ap.parse_args(argv)
    conn = ie_store.ensure_schema(db.connect(args.db))
    data = build_data(conn, args.stance)
    from src import member_cards
    member_cards.attach(data, conn, "ie", "members")     # the shared member card
    page = render(data)
    for out in args.out or OUT:
        with open(out, "w", encoding="utf-8") as fh:
            fh.write(page)
        print("  -> {0} ({1:,} bytes)".format(out, len(page.encode("utf-8"))))
    rd = data["readings"]
    sitting = sum(1 for m in data["members"] if m["in_office"])
    by = {c: sum(1 for d in data["divisions"] if d["chamber"] == c)
          for c in ("dail", "seanad", "committee")}
    print("ie-votes: {0} members ({1} sitting), {2} divisions on our ground (Dail {3}, "
          "Seanad {4}, committee {5}); {6} signed, {7} awaiting sign-off; {8} members with "
          "Private Members' bills on our ground, {9} with questions, {10} with speeches, "
          "{11} placed by signed readings.".format(
              len(data["members"]), sitting, len(data["divisions"]), by["dail"], by["seanad"],
              by["committee"], rd["divisions_signed"], rd["divisions_awaiting"],
              len(data["member_bills"]), len(data["questions"]), len(data["speeches"]),
              len(data["placements"])))
    if not rd["file"]["confirmed"]:
        print("NO SIGNED READINGS in config/ie_stance.yaml: the page shows the record and "
              "labels nobody.")
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
