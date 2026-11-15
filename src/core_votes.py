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
    suicide is - at best (a cap at -, Chris 15 November 2026; it was + from
    12 September); one who voted for it and later against it is 0.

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


def hit(hits, rule, label, date=None, against=True):
    """Record a member's vote (`label`, the sheet's evidence line) on a vote a
    rule covers. against=True: the lobby scored against us (the hit). A rule
    with `switch_column` also takes the member's votes on OUR side of the same
    votes (against=False), with dates, so a later change of heart is seen."""
    entry = hits.setdefault(rule["id"], (rule, [], []))
    if against:
        entry[1].append(label)
    entry[2].append((str(date or ""), bool(against)))


def wants_both_sides(rule):
    """Whether a builder should also report the member's votes on our side."""
    return bool(rule and rule.get("switch_column"))


def apply(column, hits):
    """(column, note or None) after the rules: a floor fixes the column; a cap
    lowers a column above it. The floor comes first.

    A cap rule with `switch_column` (assisted suicide, Chris, 15 November
    2026): a member whose LATEST covered vote went our way after an earlier
    one against is fixed at switch_column ("a mixed vote ... despite the
    change of heart"); otherwise the cap applies.
    """
    if not hits:
        return column, None
    hits = {k: (v + ([],))[:3] for k, v in hits.items()}
    floors = [h for h in hits.values() if h[0].get("effect") == "floor" and h[1]]
    caps = [h for h in hits.values() if h[0].get("effect") == "cap" and h[1]]
    for rule, labels, _votes in floors:
        if column != rule["column"]:
            return rule["column"], _note(rule, labels)
        return column, None
    for rule, labels, votes in caps:
        switch = rule.get("switch_column")
        if switch and votes:
            latest = max(votes)
            if not latest[1] and any(v[1] for v in votes):
                if column != switch:
                    return switch, _note(rule, labels, switched=True)
                return column, None
        if column in ORDER and ORDER.index(column) < ORDER.index(rule["column"]):
            return rule["column"], _note(rule, labels)
    return column, None


def _note(rule, labels, switched=False):
    return "{0} ({1}). Rule: \"{2}\" ({3}).".format(
        rule["switch_note"] if switched else rule["note"],
        "; ".join(str(x)[:90] for x in labels[:2]), rule["quote"], rule["source"])
