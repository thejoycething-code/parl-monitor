"""How much a signed division counts: weight 2 or 1, set by a person (22 October 2026).

Why. A signed tracker division scored every voter +2 or -2 (trackerledger.
apply_signed_stances), whatever the vote was: the Second Reading of a Bill and a
narrow amendment to it weighed the same, and a 5CA placement takes the member's
strongest item, so one amendment could put a member at -- alone. On the 19 October
sheets 248 of the 507 abortion "--" rested on two Crime and Policing Bill clauses,
and the Abortion (Northern Ireland) regulations placed 255 members at -- although
Christopher had ruled on 5 August 2026 that they must not brand a member a strong
opponent by themselves. The stance_overrides rule that said so (aye -1) was
overwritten every Monday by the sign-off's -2.

The rule now: config/division_weights.yaml holds a weight per signed division,
with who signed it and when. A signed weight is the size of the lobby stances the
sign-off writes (+-2 or +-1, the sign from `our_side` as before). A division with
no signed weight keeps 2, so nothing moves until a person signs. The proposal
below is a draft for the signer, never applied by itself:

  * 2: a vote on the Bill itself (Second or Third Reading), a Ten Minute Rule or
    Opposition Day motion, or a division the tracker marks `landmark`;
  * 1: statutory instruments (Regulations) and other amendments, clauses and
    Lords-amendment motions.

docs/division-readings.md is the signing page (tools/division_readings.py): one
checkbox per signed division that places anyone, ticked to sign the weight shown
(edit the digit first to sign the other one), then `--sign-from-doc --by NAME`.
"""

from __future__ import annotations

import datetime
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WEIGHTS = os.path.join(ROOT, "config", "division_weights.yaml")
DOC = os.path.join(ROOT, "docs", "division-readings.md")
DEFAULT = 2

_HEADER = """# How much each signed division counts in a 5CA placement: 2 or 1.
#
# Written by tools/division_readings.py --sign-from-doc (src/divweights.py has the
# why). Keyed "<prefix><id>": c = Commons Votes API, l = Lords, h = Commons before
# March 2016 from Hansard, as in the ledger's div: refs. A division not listed
# here counts 2. Edit by signing docs/division-readings.md, not by hand, so every
# weight carries who set it and when.

"""


def key(prefix, division_id):
    return "%s%d" % (prefix, int(division_id))


def load(path=WEIGHTS):
    """{key: {"weight", "signed_by", "signed_on", "note"?}} or {} with no file."""
    import yaml
    if not os.path.exists(path):
        return {}
    with open(path, encoding="utf-8") as handle:
        data = yaml.safe_load(handle) or {}
    return data.get("weights") or {}


def weight(weights, prefix, division_id):
    """The signed weight for a division, DEFAULT when unsigned or malformed."""
    row = (weights or {}).get(key(prefix, division_id)) or {}
    if row.get("signed_by") and row.get("weight") in (1, 2):
        return row["weight"]
    return DEFAULT


def propose(entry, title=""):
    """(weight, reason) drafted for one tracker entry; a person signs or changes it."""
    stage = " ".join(str(entry.get(k) or "") for k in ("stage", "stage_group", "short")).lower()
    low = (title or "").lower()
    if "regulations" in low or "approval motion" in stage:
        return 1, "a statutory instrument"
    if "second reading" in stage or "third reading" in stage:
        return 2, "a vote on the Bill itself"
    if any(t in stage or t in low for t in ("ten minute rule", "ten-minute rule", "opposition day")):
        return 2, "a motion on the question itself"
    if entry.get("landmark"):
        return 2, "marked landmark on the tracker"
    return 1, "an amendment, clause or Lords-amendment motion"


def save(weights, path=WEIGHTS):
    import yaml
    body = yaml.safe_dump({"weights": dict(sorted(weights.items()))}, sort_keys=False,
                          allow_unicode=True, width=100)
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(_HEADER + body)


_LINE = re.compile(r"^- \[(?P<tick>[ xX])\] \*\*(?P<key>[clh]\d+)\*\* weight (?P<w>[12])\b")


def parse_doc(text):
    """[(key, weight)] for every ticked line of the signing page."""
    out = []
    for line in text.splitlines():
        m = _LINE.match(line.strip())
        if m and m.group("tick").lower() == "x":
            out.append((m.group("key"), int(m.group("w"))))
    return out


def sign(weights, ticked, by, on=None):
    """Fold ticked lines into weights. Returns [(key, old, new)] for what changed."""
    if not (by or "").strip():
        raise ValueError("a weight needs the signer's name (--by)")
    on = on or datetime.date.today().isoformat()
    changed = []
    for k, w in ticked:
        have = weights.get(k) or {}
        if have.get("signed_by") and have.get("weight") == w:
            continue
        weights[k] = {"weight": w, "signed_by": by.strip(), "signed_on": on}
        if have.get("note"):
            weights[k]["note"] = have["note"]
        changed.append((k, have.get("weight"), w))
    return changed
