"""Disqualifying votes on core issues, for every parliament's 5CA (27 October
2026; config/core_votes.yaml).

    from src import core_votes as cv
    rules = cv.load()
    rule = cv.match(rules, "pl", 1, key="pl-10-15-9", entry=entry)
    if rule and value < 0:
        cv.hit(hits, rule, label)
    column, note = cv.apply(column, hits)

Chris's two rules, stated about any member and applied at Westminster since
the summer (config/stance_overrides.yaml):

  * abortion-decriminalisation, area 1: a member who voted to decriminalise
    abortion is FIXED at --, whatever else is on the record (a floor);
  * assisted-suicide, area 2: a member who voted in favour of assisted
    suicide is never ++ (a cap at +).

A rule names the votes it covers, by division key or by bill (the bill's
whole-text, final, reject and inverted votes). The builders pass each scored
vote through `match`; a hit is the member's OWN vote in the lobby the reading
scores against us (value < 0). Group votes derived for X5 never hit.
"""

from __future__ import annotations

import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PATH = os.path.join(ROOT, "config", "core_votes.yaml")
FINAL_KINDS = ("final", "reject", "inverted")
ORDER = ["++", "+", "0", "-", "--"]

_cache = {}


def load(path=None):
    """[rule], each with `divisions` {cc: {key}} and `bills` {cc: {key}}."""
    path = path or PATH
    if path in _cache:
        return _cache[path]
    import yaml
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8") as handle:
        raw = yaml.safe_load(handle) or {}
    rules = []
    for r in raw.get("rules") or []:
        rule = dict(r)
        for part in ("divisions", "bills"):
            rule[part] = {str(cc): {str(x["key"]) for x in items or []}
                          for cc, items in (r.get(part) or {}).items()}
        rules.append(rule)
    _cache[path] = rules
    return rules


def _bill_of(entry):
    """The bill a country stance entry votes on: its watched key, else the key
    its why line names ("Voted Za on 10/176 (...")."""
    if not entry:
        return None
    w = entry.get("watched")
    if w is not None:
        return str(w)
    why = str(entry.get("why_yea") or entry.get("why_ja") or "")
    if " on " in why and " (" in why:
        return why.split(" on ", 1)[1].split(" (", 1)[0].strip()
    return None


def match(rules, cc, area, key=None, entry=None):
    """The rule (or None) that covers this vote on this area."""
    for rule in rules or []:
        if int(rule.get("area") or 0) != int(area):
            continue
        if key is not None and str(key) in rule["divisions"].get(cc, ()):
            return rule
        bills = rule["bills"].get(cc)
        if bills and entry:
            kind = str(entry.get("vote_kind") or "")
            if kind in FINAL_KINDS and _bill_of(entry) in bills:
                return rule
    return None


def hit(hits, rule, label):
    """Record that a member's vote (`label`, the sheet's evidence line) hits."""
    hits.setdefault(rule["id"], (rule, []))[1].append(label)


def apply(column, hits):
    """(column, note or None) after the rules: a floor fixes the column; a cap
    lowers a column above it. The floor comes first."""
    if not hits:
        return column, None
    floors = [h for h in hits.values() if h[0].get("effect") == "floor"]
    caps = [h for h in hits.values() if h[0].get("effect") == "cap"]
    for rule, labels in floors:
        if column != rule["column"]:
            return rule["column"], _note(rule, labels)
        return column, None
    for rule, labels in caps:
        if column in ORDER and ORDER.index(column) < ORDER.index(rule["column"]):
            return rule["column"], _note(rule, labels)
    return column, None


def _note(rule, labels):
    return "{0} ({1}). Rule: \"{2}\" ({3}).".format(
        rule["note"], "; ".join(str(x)[:90] for x in labels[:2]), rule["quote"], rule["source"])
