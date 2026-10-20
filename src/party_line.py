"""The party line per vote, DERIVED from the roll call where no whip is
published, and who voted against it.

    from src import party_line as pl
    side = pl.side_for("pl")                       # 'Za' -> 'yea', 'Przeciw' -> 'nay'
    line = pl.majorities(rows, side)               # {party: 'yea' | 'nay'}
    rebels = pl.against(rows, side)                # {member key, ...}

The UK reads the whips' instructions per division (tools/annotate_whips.py,
division_whip) and names the members who voted against them. No other
parliament we monitor publishes a whip line except Brazil's Câmara
(orientação de bancada, br_orientations, shown as published). Everywhere
else the nearest honest analogue is arithmetic on the roll call itself
(19 October 2026, branch country-member-records): a party's line on a vote
is the side most of its members who voted Yes or No took, and a member
whose recorded Yes or No went the other way voted against their party's
majority. It is the rule the vote pages already apply
(src/country_votes.rebels, "against their group's majority"), moved here so
the member profiles (src/member_profiles.py) and the Irish, Australian and
US member pages (src/ie_profiles.py, src/au_profiles.py, src/us_profiles.py)
count it the same way.

WHAT IS NEVER COUNTED (the #80 rules):
  * a member with no group line to break: no party, non-attached,
    independents (country_edition.no_group_line);
  * a party with fewer than MIN_GROUP Yes/No votes on the division (a group
    of two has no majority to break from), and a tied party;
  * an abstention, an absence or any other answer: only a Yes against a No
    majority, or a No against a Yes majority, is "against";
  * a party claim that is not the party at the vote (as listed, X6; or a
    group's derived vote, X5) is left out by the CALLER: country_votes and
    member_profiles pass only rows whose party is the party at the vote.

It is DERIVED, and every page says so: a free vote, a split the party
allowed, or a member paired or told to abstain looks the same here as a
rebellion. Nothing here is a whip, and nothing is a verdict on the member.
"""

from __future__ import annotations

import re

MIN_GROUP = 3

# The record's own words for Yes and No, folded, where a country has no
# side() of its own (src/country5ca.py's Specs and the reader adapters'
# READINGS have one each).
YES = {"yes", "yea", "aye", "ja", "dafur", "za", "si", "sim", "oui", "pour", "afirmativo",
       "ta", "content", "y", "for", "voor", "igen", "favor", "a favor", "positivo"}
NO = {"no", "nay", "nein", "dagegen", "przeciw", "nao", "non", "contre", "negativo", "nil",
      "not content", "n", "against", "tegen", "nem", "proti", "en contra"}


def fold(text):
    from src.noise import fold as _fold
    return re.sub(r"\s+", " ", _fold(text or "")).strip()


def generic_side(word):
    w = fold(word)
    if w in YES:
        return "yea"
    if w in NO:
        return "nay"
    return None


def side_for(cc):
    """fn(word) -> 'yea' | 'nay' | None: the country's own reading of its
    record's words where it has one, else the generic list above."""
    try:
        from src import country_votes as cv
        own = cv.side_of
    except ImportError:            # pragma: no cover
        own = None

    def side(word):
        got = None
        if own is not None:
            try:
                got = own(cc, word)
            except (KeyError, TypeError, AttributeError):
                got = None
        return got or generic_side(word)
    return side


def no_line(party):
    from src import country_edition as ce
    return not party or ce.no_group_line(party)


def majorities(rows, side, min_group=MIN_GROUP):
    """{party: 'yea' | 'nay'} from (key, party, word) rows of ONE division:
    the side most of the party's Yes/No votes took; tied or small parties,
    and members with no group line, have none."""
    counts = {}
    for _key, party, word in rows:
        if no_line(party):
            continue
        s = side(word)
        if s in ("yea", "nay"):
            c = counts.setdefault(party, [0, 0])
            c[0 if s == "yea" else 1] += 1
    return {p: ("yea" if c[0] > c[1] else "nay") for p, c in counts.items()
            if sum(c) >= min_group and c[0] != c[1]}


def against(rows, side, min_group=MIN_GROUP, line=None):
    """Keys whose recorded Yes or No went against their party's majority."""
    line = majorities(rows, side, min_group) if line is None else line
    out = set()
    for key, party, word in rows:
        s = side(word)
        if party in line and s in ("yea", "nay") and s != line[party]:
            out.add(key)
    return out


def counts(votes):
    """{'with': n, 'against': n} over the votes that carry a derived line."""
    out = {}
    for v in votes:
        k = v.get("derived_line")
        if k in ("with", "against"):
            out[k] = out.get(k, 0) + 1
    return out


# --- with us or against us (20 October 2026, src/vote_verdicts.py) -------------------------
#
# A party's DERIVED line on a vote set beside the vote's verdict: a signed
# reading, or an AUTOMATIC verdict from our settled positions
# (config/settled_positions.yaml), which every page labels as automatic.
# The line is still arithmetic on the roll call, never a whip.

def with_us_line(line, verdict):
    """{party: 'with' | 'against'} from majorities() and one vote's verdict
    ({'side': 'yes' | 'no', ...}); {} without a verdict."""
    if not verdict or verdict.get("side") not in ("yes", "no"):
        return {}
    ours = "yea" if verdict["side"] == "yes" else "nay"
    return {p: ("with" if s == ours else "against") for p, s in line.items()}


def with_us_counts(votes):
    """{'with': n, 'against': n, 'automatic': n} over vote dicts carrying
    `with_us` ('with' | 'against') and `verdict_automatic`."""
    out = {}
    for v in votes:
        k = v.get("with_us")
        if k in ("with", "against"):
            out[k] = out.get(k, 0) + 1
            if v.get("verdict_automatic"):
                out["automatic"] = out.get("automatic", 0) + 1
    return out
