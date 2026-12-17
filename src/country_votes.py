"""Vote pages, a vote tracker and bill timelines for the new countries
(UK feature parity, 11 October 2026).

    from src import country_votes as cv
    data = cv.build(conn, "pl", today)          # one country's vote page data
    rows = cv.tracker_rows([data, ...])         # the multi-country tracker
    tl = cv.timelines(conn, "pl", today)        # watched bills, dated events

    python3 tools/make_country_votes.py         # the weekly step

What the UK, Germany, the US, Ireland and Australia had on the partner site
(their own builders until October 2026; all on this template since 23
October 2026), for every new country whose store holds
member-level or party-group votes: Italy, Switzerland, France, the
Netherlands, Belgium, Austria, Portugal, Poland, Slovakia, Croatia, Spain,
Hungary, Brazil, Argentina, Mexico, Chile, Peru, Ecuador, the Dominican
Republic, El Salvador, Guatemala and Colombia. Three outputs, all in
partner_site/ behind the partner passphrase (src/partner.py's middleware,
fail-closed, as every UK vote page):

  <cc>-votes.html        the votes on our ground, newest first: the tally and
                         result as the chamber records them, the split by
                         party or group, who voted against their group's
                         majority, and every member's position, verbatim;
                         a member search gives one member's record.
  votes-countries.html   the tracker: one row per country (votes on our
                         ground, the latest, members, what party means
                         there, readings confirmed and awaiting sign-off),
                         and the latest votes across all of them.
  bill-timelines.html    every watched bill the store holds, with its dated
                         events: introduced, the stages the store keeps,
                         each agenda slot (src/agenda.py's country_agenda),
                         each recorded vote on it, and its end where known.

ON OUR GROUND IS THE EDITION'S, not a second classification: the vote list
is src/member_profiles.vote_items, the country's own edition adapter over the
whole store with its noise rules, mutes and session-judge scores. A vote the
edition would leave out is not on a page.

MEMBERS AND PARTIES come from src/member_profiles.py's Specs (the same SQL
the profiles read) and its party_of(): every position line carries what the
party claim rests on.
  * at the vote   the record names the party or group;
  * X6, as listed the record names none: the party shown is the member
                  list's, labelled "as listed, not party at the vote";
                  sourced history (Chile's BCN and militancias, Croatia's
                  transcripts) says so where it covers the day;
  * X5, DERIVED   party-group countries (AT, PT, NL show of hands): each
                  member's position is the group's vote, labelled DERIVED,
                  never counted as a recorded position.
"Against their group's majority" is arithmetic on RECORDED positions whose
party is the party at the vote (the record's, or a sourced history on the
day). Members with no group line to break (no group, non-attached,
independents, mixed groups: country_edition.no_group_line, #80) are never
counted, nor is anyone whose party is as listed (X6) or derived (X5).

LENGTH OF SERVICE (additive, 11 October 2026, src/member_service.py): where
the store holds service rows, each member card says "serving since" (or the
terms the source names) and nothing more, and the party-group countries'
DERIVED positions are given only for a day the member sat, by their group on
that day (src/member_profiles.positions_of, the same correction the profiles
make).

TALLIES AND RESULTS are the store's (src/country5ca.py's division SQL), in
the chamber's own words; where the store has no tally the page counts the
stored positions and says so.

NO VERDICTS BEFORE SIGN-OFF. Which way a vote cut for CitizenGO is a signed
human judgement (config/<cc>_stance.yaml, src/country5ca.py). A division
whose reading is not CONFIRMED (status confirmed, confirmed_by and
confirmed_on, readings5ca.status) ships with NO direction fields at all and
the page says "awaiting sign-off". A confirmed reading is shown as what it
is: who confirmed it, when, and the -2..2 values of a Yes and a No. No page
places a member in a 5CA column; that stays with the 5CA pages
(tools/make_country_5ca_web.py), gated on confirmed placements.

AUTOMATIC VERDICTS (20 October 2026, src/vote_verdicts.py; Christopher:
"Apply scores for me based on our settled positions. No human check
needed."). Beside the reading, each vote carries `v`, its verdict: a signed
reading's side, or an AUTOMATIC one read from config/settled_positions.yaml
by rules or by the free session judge, which the page labels "automatic,
not signed off" wherever it shows, with its basis and reason. With a verdict
the page marks each member's RECORDED Yes or No as with us or against us
(`wu`, `wa`: a DERIVED group vote, X5, is never counted), gives each party's
derived line against it (`pw`, `pa`: src/party_line.with_us_line over the
majorities `rebels` uses), and tallies them on the member view. A vote with
neither a signed reading nor an automatic verdict shows the record only.

CANADA (additive, 16 October 2026): Canada's 5CA predates
src/country5ca.py (tools/ca_5ca.py, config/ca_stance.yaml in its own
format), so it has no country5ca Spec, and adding one would let the new
countries' drafter write to its stance file. Its reader adapter
(src/editions/ca.py) carries `READINGS` instead: the store's divisions with
tallies, the stance entries (read with src/readings5ca.py), the status
reader, who signed, the position words, the labels and the chambers.
`own_readings(cc)` returns it for any country whose adapter has one; every
country with a country5ca Spec reads exactly as before. A Canadian reading
is CONFIRMED only when readings5ca.status says so; one signed as evidence
only (placeable: false) shows "evidence only", with no direction.

THE OLDER EDITIONS AND ARGENTINA (additive, 21 October 2026; UK-parity
work package 7). Germany, the US, Ireland and Australia's vote pages are now
built on this template too (ADAPTED, src/older_vote_pages.py; 23 October
2026: Chris, 'Move them onto the shared template'; the EU's own tracker was
removed the same day and its page is built here), and their bills join bill-timelines.html and the tracker
sidecar (OLDER, beside timelines(): watched, on our ground in the current
parliament's bill table, or voted on in a vote on our ground; with their own
schedules and the edition's votes). The page lists at most PAGE_MAX_BILLS a
country, the most recently active. Argentina keeps ar-votes.html with no vote
on our ground (KEEP_EMPTY): the page says what the Senate record holds and
why none of it shows, so its staff-site sidebar has a vote page to link.

PORTRAITS AND PARTY COLOURS (additive, 12 October 2026, src/portraits.py):
build() also returns "_keys" (the member keys, aligned with "members"; never
rendered). tools/make_country_votes.py passes the data to portraits.attach,
which adds "colours" (party label -> chip colour, config/party-colours.yaml)
and, only for a country whose photo licence is OK
(docs/portraits-logos-licences.md), "portraits" and "portrait_credit": the
member card shows the thumbnail with the licence line. No party logo is used.

Read-only on the store and the config; fetches nothing; no AI call.
"""

from __future__ import annotations

import datetime
import html
import importlib
import json
import os
import re
import sqlite3

from src import run_cache  # noqa: E402
from src import country5ca as c5
from src import country_edition as ce
from src import member_profiles as mp
from src import readings5ca as r5

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Every country with member-level or party-group votes (Uruguay's profiles
# hold questions only: no votes we can reach).
# Germany's vote page is built by src/older_vote_pages.py (ADAPTED below; it
# had its own tool, tools/make_de_votes.py, from September 2026 until 23
# October 2026), which keeps the sitting-member bridge and the reading states;
# its profile spec (16 October 2026) must not make a second page under the
# same name (OWN_PAGE, additive).
OWN_PAGE = ("de",)
COUNTRIES = tuple(cc for cc, s in mp.SPECS.items() if s.positions is not None
                  and cc not in OWN_PAGE)
# A country whose edition has no other vote page keeps its page even with no
# vote on our ground (21 October 2026): the page says what the store holds and
# why none of it is on our ground, and the country's staff-site sidebar links
# it (src/country_site.VOTE_PAGES). Argentina: the Senate's roll calls are
# collected, none so far is on our ground, and Diputados roll calls cannot be
# reached. It joins the tracker page only once it has a vote.
KEEP_EMPTY = ("ar",)

# Size: France has over 1,200 votes on our ground by 577 deputies. A page
# lists the latest MAX_DIVISIONS, with every member's position on each; the
# count of earlier ones is stated, and they stay in the store, the profiles
# and the editions. 300 by 577 is about 2 MB of page.
MAX_DIVISIONS = 300
TRACKER_DAYS = 90
TRACKER_MAX = 80
REBEL_MIN_GROUP = 3            # a group of two has no majority to break from
SAMPLE_MARK = "SAMPLE PAGE"

AWAITING = "awaiting sign-off"
NOT_DRAFTED = "no reading drafted"
EVIDENCE_ONLY = "evidence only"


def own_readings(cc):
    """The READINGS of a country whose 5CA is its own (Canada), from its
    reader adapter; None for every country with a country5ca Spec."""
    if cc in c5.SPECS or not os.path.exists(mp.edition_module(cc)):
        return None
    return getattr(importlib.import_module("src.editions.{0}".format(cc)), "READINGS", None)


def page_name(cc):
    return "{0}-votes.html".format(cc)


def _chamber_label(cc, code):
    code = ce.clean(code) or ""
    if cc in c5.SPECS and code in c5.SPECS[cc].chambers:
        return c5.SPECS[cc].chambers[code]
    own = own_readings(cc)
    if own and code in own["chambers"]:
        return own["chambers"][code]
    return mp.CHAMBERS.get(cc, {}).get(code, code) or None


def at_vote_basis(basis):
    """True when a party claim is the party at the vote: the record's own, or
    a sourced party history covering the day (Chile)."""
    b = basis or ""
    return b == mp.AT_VOTE or b.startswith("on the day")


def side_of(cc, word):
    """'yea', 'nay', 'abstain' or None for a stored position (country5ca's
    lists of what each chamber records as a Yes, a No, an abstention)."""
    if cc not in c5.SPECS:
        own = own_readings(cc)
        return own["side"](word) if own else None
    return c5.SPECS[cc].side(word)


def reading_of(entry, own=None):
    """What a page may say about CitizenGO's reading of a division.

    Confirmed: {state, by, on, yea, nay}. Anything else: {state} only, with
    no direction fields at all, so an unsigned call can never reach a page.
    `own` (a country's READINGS, Canada): its status reader and signer; a
    reading signed as evidence only is {state: "evidence only"}."""
    if not entry:
        return {"state": NOT_DRAFTED}
    if own is not None:
        st = own["status"](entry)
        if st == "unplaceable":
            return {"state": EVIDENCE_ONLY}
        if st != "confirmed":
            return {"state": AWAITING}
        by, on = own["signed"](entry)
        return {"state": "confirmed", "by": by, "on": on, "yea": entry.get("yea"),
                "nay": entry.get("nay")}
    if r5.status(entry) != "confirmed":
        return {"state": AWAITING}
    return {"state": "confirmed", "by": ce.clean(entry.get("confirmed_by")),
            "on": str(entry.get("confirmed_on")), "yea": entry.get("yea"),
            "nay": entry.get("nay")}


def _verdicts(conn, cc, config_dir=None):
    """{division key: verdict} from src/vote_verdicts.combined: a signed
    reading, else an AUTOMATIC verdict from our settled positions; {} for a
    country it does not cover, or on any failure (the page stands without)."""
    from src import vote_verdicts as vv
    if cc not in vv.countries():
        return {}
    try:
        return vv.combined(conn, cc, config_dir)
    except Exception:              # a verdict problem never costs a vote page
        return {}


def verdict_of(v):
    """What a page may say about a vote's verdict: {s: 'yes'|'no', auto,
    basis, conf, why} or None. `auto` True is an AUTOMATIC verdict from our
    settled positions, never signed off; the page says so wherever it shows."""
    if not v:
        return None
    return {"s": v["side"], "auto": bool(v["automatic"]), "basis": v["basis"],
            "conf": v.get("confidence"), "why": ce.clean(v.get("reason")) or None}


def with_us_marks(cc, rows, verdict, groups, side=None):
    """([member indexes with us], [against us], [group indexes whose derived
    line was with us], [against]) for one division with a verdict: RECORDED
    Yes and No only (a DERIVED group vote, X5, is never counted); a party's
    line is src/party_line.py's majority over members whose party is the
    party at the vote."""
    if not verdict:
        return [], [], [], []
    # `side` (23 October 2026): a chamber with no country5ca Spec or reader
    # adapter (src/uk_vote_pages.py: Westminster and the devolved chambers)
    # passes its own reader of a stored position.
    side = side or (lambda w: side_of(cc, w))
    from src import party_line as pl
    from src import vote_verdicts as vv
    wu, wa = [], []
    for mi, _party, word, basis in rows:
        if basis is None:
            continue
        w = vv.with_us(verdict, side(word))
        if w == "with":
            wu.append(mi)
        elif w == "against":
            wa.append(mi)
    counted = [(mi, g, w) for mi, g, w, basis in rows if g and at_vote_basis(basis)]
    line = pl.with_us_line(pl.majorities(counted, side, REBEL_MIN_GROUP), verdict)
    pw = sorted(groups(g) for g, x in line.items() if x == "with")
    pa = sorted(groups(g) for g, x in line.items() if x == "against")
    return sorted(wu), sorted(wa), pw, pa


def _int(v):
    try:
        return int(v)
    except (TypeError, ValueError):
        return None


class _Index:
    """Values to small integers, for a compact page."""

    def __init__(self):
        self.items, self._at = [], {}

    def __call__(self, value):
        if value not in self._at:
            self._at[value] = len(self.items)
            self.items.append(value)
        return self._at[value]


def rebels(cc, rows, side=None):
    """Member indexes whose recorded Yes or No went against their group's
    Yes/No majority. `rows` are (member index, group, word, basis) for one
    division. Left out: derived (X5) and as-listed (X6) parties, members with
    no group line to break (#80), groups under REBEL_MIN_GROUP, ties. The
    arithmetic is src/party_line.py's, shared with the member profiles."""
    from src import party_line as pl
    counted = [(mi, g, w) for mi, g, w, basis in rows if g and at_vote_basis(basis)]
    return sorted(pl.against(counted, side or (lambda w: side_of(cc, w)), REBEL_MIN_GROUP))


@run_cache.cached("country_votes.build", row_factory=sqlite3.Row)
def build(conn, cc, today, config_dir=None, max_divisions=MAX_DIVISIONS):
    """One country's vote page data. Read-only."""
    spec = mp.SPECS[cc]
    conn.row_factory = sqlite3.Row
    ros = mp.roster(conn, spec)
    labels = ({str(a): b for a, b in mp._rows(conn, spec.group_labels)}
              if spec.group_labels else {})
    service = mp.service_context(conn, cc, ros)
    ctx = {"history": spec.history(conn) if spec.history else {}, "labels": labels,
           "service": service["by_member"]}
    for m in ros.by_key.values():
        if m.party:
            m.party = labels.get(str(m.party), m.party)
        m.service = service["by_member"].get(m.key)
    items = mp.vote_items(conn, cc, today, config_dir)
    conn.row_factory = sqlite3.Row
    own = own_readings(cc)
    if own:
        store_divs = {r["key"]: r for r in own["divisions"](conn)}
        entries = own["entries"](config_dir)
    else:
        store_divs = {r["key"]: r for r in c5.divisions(conn, cc)} if cc in c5.SPECS else {}
        entries = c5.load(cc, config_dir)[0] if cc in c5.SPECS else {}
    status_of = own["status"] if own else r5.status
    verdicts = _verdicts(conn, cc, config_dir)
    seen, ordered = set(), []
    for it in sorted(items, key=lambda i: (i["date"] or "", str(i["key"])), reverse=True):
        div = str(it.get("division") or it["key"])
        if div not in seen:
            seen.add(div)
            ordered.append((div, it))
    total = len(ordered)
    members, words, groups, bases = _Index(), _Index(), _Index(), _Index()
    member_rows = {}
    divisions = []
    counts = {"recorded": 0, "derived": 0, "as_listed": 0, "awaiting": 0, "confirmed": 0,
              "verdict_auto": 0, "verdict_signed": 0}
    for div, it in ordered[:max_divisions]:
        pos, rows = [], []
        for p in mp.positions_of(conn, spec, div, service):
            m = ros.resolve(p.get("member_id"), p.get("name"))
            if m is None:
                continue
            recorded = labels.get(str(p.get("party")), p.get("party"))
            party, basis = mp.party_of(spec, ctx, m, it["date"], ce.clean(recorded) or None,
                                       p.get("derived"), p.get("basis"))
            word = mp.spelt(spec, ce.clean(p.get("position")) or "(no position recorded)")
            if m.key not in member_rows:
                member_rows[m.key] = members(m.key)
            mi = member_rows[m.key]
            derived = bool(p.get("derived")) or basis in (mp.DERIVED, mp.DERIVED_DAY)
            counts["derived" if derived else ("recorded" if at_vote_basis(basis)
                                              else "as_listed")] += 1
            pos.append([mi, words(word), groups(ce.clean(party) or ""), bases(basis or "")])
            rows.append((mi, ce.clean(party) or "", ce.clean(p.get("position")) or "",
                         None if derived else basis))
        conn.row_factory = sqlite3.Row
        sd = store_divs.get(div) or {}
        reading = reading_of(entries.get(div), own)
        verdict = verdict_of(verdicts.get(div))
        wu, wa, pw, pa = with_us_marks(cc, rows, verdicts.get(div), groups)
        if verdict:
            counts["verdict_auto" if verdict["auto"] else "verdict_signed"] += 1
        if reading["state"] == "confirmed":
            counts["confirmed"] += 1
        elif reading["state"] == AWAITING:
            counts["awaiting"] += 1
        divisions.append({
            "k": div, "d": it["date"], "t": ce.clean(it["title"]),
            "g": ce.clean(it.get("group_title")) or None,
            "tk": ce.clean(it.get("takeaway")) or None, "u": it.get("url"),
            "c": _chamber_label(cc, sd.get("chamber")),
            "a": [a for a in (it.get("areas") or []) if a not in ce.HIDDEN_AREAS],
            "w": bool(it.get("watched")), "tier": _int(it.get("tier")),
            "y": _int(sd.get("yes")), "n": _int(sd.get("no")), "ab": _int(sd.get("abstain")),
            "r": ce.clean(sd.get("result")) or None,
            "p": pos, "rb": rebels(cc, rows), "reading": reading,
            "v": verdict, "wu": wu, "wa": wa, "pw": pw, "pa": pa})
    by_key = {v: k for k, v in member_rows.items()}
    member_list = []
    for i in range(len(members.items)):
        m = ros.by_key[by_key[i]]
        # The name as SHOWN (a senator's 'Paula Simons', member_profiles.
        # senator_display); the card below is matched on the stored name.
        member_list.append([m.shown, m.party or "", m.chamber or "", m.region or "",
                            None if m.current is None else bool(m.current), bool(m.stub),
                            _service_text(cc, m, service, today)])
    yes_label, no_label = labels_of(cc)
    wl = mp.watchlist(cc, config_dir)
    return {
        "cc": cc, "name": mp.country_name(cc), "today": today,
        "basis": spec.basis, "party_note": mp.party_note({"spec": spec, "service": service}),
        "store_note": c5.SPECS[cc].note if cc in c5.SPECS else (own["note"] if own else ""),
        "labels": [yes_label, no_label],
        "members": member_list, "words": words.items, "groups": groups.items,
        "bases": bases.items, "bases_short": [mp.short_basis(b) for b in bases.items],
        "derived_bases": [i for i, b in enumerate(bases.items)
                          if b in (mp.DERIVED, mp.DERIVED_DAY)],
        "service_note": _service_note(service, spec),
        "divisions": divisions,
        "total": total, "shown": len(divisions), "counts": counts,
        "watched_total": sum(1 for _d, it in ordered if it.get("watched")),
        "latest": ordered[0][1]["date"] if ordered else None,
        "chambers": sorted({d["c"] for d in divisions if d["c"]}),
        "readings": {k: sum(1 for e in entries.values() if status_of(e) == k)
                     for k in ("confirmed", "draft", "unread", "unplaceable")},
        "watchlist_size": len(wl), "area_labels": ce.page_area_labels(cc),
        "attribution": mp.attribution(conn, cc),
        # The member card's facts (src/member_cards.py, 22 October 2026), by
        # member index: interests, committees, 5CA chips, profile, photo.
        "cards": _cards(conn, cc, [by_key[i] for i in range(len(members.items))],
                        [ros.by_key[by_key[i]] for i in range(len(members.items))], today),
        # The member keys, aligned with "members", for src/portraits.attach;
        # never rendered (render_page drops every "_" key).
        "_keys": [by_key[i] for i in range(len(members.items))],
    }


def _cards(conn, cc, keys, members, today):
    """{member index: card facts} (src/member_cards.fields); {} on any failure,
    so a card never stops a page. Matched on each member's STORED name (the
    profile file is named from it); a member with a courtesy style (a
    Canadian senator's "The Honourable", member_profiles.CA_SENATOR_STYLE)
    gets it as "st", which the card prints before the name as the UK card
    prints a member's title."""
    from src import member_cards as mc
    try:
        got = mc.fields(conn, cc, [(k, m.name) for k, m in zip(keys, members)], today)
    except Exception:                                       # noqa: BLE001
        got = {}
    finally:
        conn.row_factory = sqlite3.Row
    out = {str(i): got[str(k)] for i, k in enumerate(keys) if str(k) in got}
    for i, m in enumerate(members):
        if getattr(m, "style", None):
            out.setdefault(str(i), {})["st"] = m.style
    # The card's profile link is the member's Politician Profile (the UK's
    # design, src/country_politicians.py; Chris, 9 November 2026), which the
    # deploy builds for every member this page shows.
    try:
        from src import country_politicians as cpol
        for i, (k, m) in enumerate(zip(keys, members)):
            url = cpol.profile_url(cc, m.chamber, k)
            if url and not getattr(m, "stub", False):
                out.setdefault(str(i), {})["pf"] = url
    except Exception:                                       # noqa: BLE001
        pass
    return out


def labels_of(cc):
    """The chamber's words for a Yes and a No ('Yea', 'Nay' in Canada)."""
    if cc in c5.SPECS:
        return c5.SPECS[cc].labels
    own = own_readings(cc)
    return own["labels"] if own else ("Yes", "No")


def _service_text(cc, m, service, today):
    """The member card's service line (src/member_service.short), or None."""
    if m.service is None:
        return None
    from src import member_service as ms
    return ms.short(cc, m.service, service["covers"], today, m.current)


def _service_note(service, spec):
    """The page's line on where the service lines come from, or None."""
    if not service.get("runs"):
        return None
    from src import member_service as ms
    own = [r for r in service["runs"] if r["source"] not in ms.DERIVED_SERVICE]
    der = [r for r in service["runs"] if r["source"] in ms.DERIVED_SERVICE]
    text = ("Service: the parliament's own record of each member's periods ({0}); 'serving "
            "since' is the start of the current unbroken run, and a source that names terms "
            "only gives no date.".format("; ".join(r["covers"] or r["source"]
                                                   for r in own))) if own else "Service:"
    if der:
        # Canada while the House refuses us (22 October 2026): what the
        # store itself records, said to be derived (src/ca_member_derived.py).
        text += (" 'In our records since' (derived) where the parliament's record is not read: "
                 "{0}.".format("; ".join(r["covers"] or r["source"] for r in der)))
    full = sorted({ms.FULL_HISTORY[r["source"]] for r in service["runs"]
                   if r["source"] in ms.FULL_HISTORY})
    if full:
        text += (" Where the record holds every term from {0}, the card adds the year first "
                 "elected, the terms served and the years of service the mandates add up "
                 "to.".format(full[0]))
    if spec.basis == "derived":
        text += (" DERIVED positions are given only for a day the member sat, by their group "
                 "that day where the parliament dates it ({0} left out).".format(
                     service.get("dropped", 0)))
    return text


def empty_note(conn, cc, today, config_dir=None):
    """For a KEEP_EMPTY country with no vote on our ground: what the store
    holds and why none of it shows, in one paragraph. Read-only."""
    divs = c5.divisions(conn, cc) if cc in c5.SPECS else []
    conn.row_factory = sqlite3.Row
    dates = sorted(d["date"] for d in divs if d.get("date"))
    dropped = []
    if os.path.exists(mp.edition_module(cc)):
        ce.gather(conn, ce.adapter(cc), mp.ALL_TIME, today, config_dir, dropped=dropped)
    conn.row_factory = sqlite3.Row
    left = [d for d in dropped if d.get("kind") == "vote"]
    reasons = {}
    for d in left:
        why = d.get("reason") or d.get("dropped") or "left out"
        reasons[why] = reasons.get(why, 0) + 1
    text = ("No vote on our ground yet. The store holds {0}{1}; none is on our ground as "
            "the {2} edition reads it").format(
                plural(len(divs), "recorded vote", "recorded votes"),
                " ({0} to {1})".format(_date(dates[0]), _date(dates[-1])) if dates else "",
                mp.country_name(cc))
    if left:
        text += (" ({0} tagged with an issue area {1} left out by the edition's noise rules: "
                 "{2})".format(
                     len(left), "was" if len(left) == 1 else "were",
                     "; ".join("{0}: {1}".format(k, n) for k, n in sorted(reasons.items()))))
    return text + ". The page fills itself when one is."


# --- the page -----------------------------------------------------------------------

TEMPLATE = os.path.join(ROOT, "templates", "country-votes.html")


def render_page(data, sample=False, template=TEMPLATE):
    with open(template, encoding="utf-8") as fh:
        page = fh.read()
    data = {k: v for k, v in data.items() if not k.startswith("_")}
    data["sample"] = SAMPLE_MARK if sample else None
    # </script> inside a string would close the page's script early.
    blob = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    title = "{0}: votes on our ground".format(data["name"])
    from src import member_cards as mc
    return (mc.inject(page).replace("/*__DATA__*/{}", blob)
            .replace("__TITLE__", html.escape(title)).replace(TOPNAV_UK, topnav(data.get("cc"))))


# The page's top links pointed at the UK's tracker and "Partner edition"
# (/edition.html) on every country's page (22 October 2026, found on the
# Canada page): they now open the country's own edition on the staff site,
# its home and this week's edition (src/country_site.py; Latin America's
# countries share /latam/).
UK_CODES = ("uk", "sp", "sd", "ni")
TOPNAV_UK = '<a href="/">Tracker</a> | <a href="/edition.html">Partner edition</a>'


def topnav(cc):
    from src import country_site
    if not cc:
        return TOPNAV_UK
    if cc in UK_CODES:
        # Westminster and the devolved chambers (src/uk_vote_pages.py, 23 October
        # 2026): the UK edition is the site's root.
        return '<a href="/">Tracker</a> | <a href="/edition.html">This week\'s edition</a>'
    base = "/latam/" if cc in country_site.LATAM else "/{0}/".format(cc)
    return '<a href="{0}">Tracker</a> | <a href="{0}edition.html">This week\'s edition</a>'.format(base)


# --- the tracker ----------------------------------------------------------------------

BASIS_WORDS = {
    "at_vote": "recorded per member, party at the vote",
    "as_listed": "recorded per member, party as listed (X6)",
    "derived": "group votes, member positions DERIVED (X5)",
}


def tracker_rows(datas):
    """One summary row per country, from build() outputs."""
    out = []
    for d in datas:
        out.append({
            "cc": d["cc"], "name": d["name"], "page": page_name(d["cc"]),
            "total": d["total"], "shown": d["shown"], "watched": d["watched_total"],
            "latest": d["latest"], "chambers": d["chambers"],
            "members": len(d["members"]), "basis": BASIS_WORDS.get(d["basis"], d["basis"]),
            "confirmed": d["readings"]["confirmed"],
            "awaiting": d["readings"]["draft"] + d["readings"]["unread"],
        })
    return sorted(out, key=lambda r: r["name"])


def latest_votes(datas, today, days=TRACKER_DAYS, limit=TRACKER_MAX):
    since = (datetime.date.fromisoformat(today) - datetime.timedelta(days=days)).isoformat()
    rows = []
    for d in datas:
        for v in d["divisions"]:
            if (v["d"] or "") >= since:
                rows.append(dict(v, cc=d["cc"], country=d["name"], labels=d["labels"]))
    rows.sort(key=lambda v: (v["d"] or "", v["country"], v["k"]), reverse=True)
    return rows[:limit]


def plural(n, one, many):
    return "{0} {1}".format(n, one if n == 1 else many)


def _e(text):
    return html.escape(str(text or ""), quote=True)


def _date(iso):
    try:
        return ce.long_date(ce.day(iso))
    except (TypeError, ValueError):
        return iso or "date not recorded"


def tally_text(v, labels):
    if v.get("y") is None and v.get("n") is None:
        return "tally not in the store"
    bits = ["{0} {1}".format(labels[0], v["y"] if v.get("y") is not None else "?"),
            "{0} {1}".format(labels[1], v["n"] if v.get("n") is not None else "?")]
    if v.get("ab") is not None:
        bits.append("abstentions {0}".format(v["ab"]))
    return ", ".join(bits)


PAGE_HEAD = """<!DOCTYPE html>
<html lang="en-GB"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex, nofollow">
<title>{title} · CitizenGO</title>
<link href="https://fonts.googleapis.com/css2?family=Roboto:wght@400;500;700;900&display=swap" rel="stylesheet">
<style>
body{{font:15px/1.55 Roboto,system-ui,sans-serif;color:#52575C;max-width:64rem;margin:0 auto;padding:1rem 1.4rem 3rem}}
a{{color:#4285f4;text-decoration:none}} a:hover{{text-decoration:underline}}
h1{{color:#20242a;font-size:1.6rem;border-bottom:4px solid #4285f4;padding-bottom:.4rem}}
h2{{color:#20242a;font-size:1.2rem;margin-top:2rem}} h3{{color:#20242a;font-size:1.02rem;margin:.2rem 0}}
.note{{background:#f6f7f9;border:1px solid #e2e5e9;border-radius:8px;padding:.7rem 1rem;font-size:.9em}}
.sample{{background:#FFEBAD;border-left:4px solid #DB544F;padding:.6rem 1rem;font-weight:700}}
table{{border-collapse:collapse;width:100%;font-size:.88em;margin:.6rem 0}}
th,td{{border-bottom:1px solid #EEEEEE;padding:.35rem .5rem;text-align:left;vertical-align:top}}
th{{color:#20242a;font-weight:500}}
.tag{{display:inline-block;font-size:.72em;font-weight:700;border-radius:4px;padding:.05em .45em;margin-right:.3em;background:#EAF1FE;color:#2f6fe0}}
.tag.w{{background:#4285f4;color:#fff}}
.bill{{border:1px solid #eef0f3;border-radius:10px;padding:.8rem 1rem;margin:.8rem 0}}
.ev{{font-size:.9em;margin:.25rem 0}} .ev .d{{font-weight:700;margin-right:.4rem;white-space:nowrap}}
.kind{{font-size:.7em;font-weight:700;border-radius:999px;padding:.05em .5em;background:#4285f4;color:#fff;margin-right:.35em}}
.kind.agenda{{background:#55B159}} .kind.vote{{background:#2f6fe0}} .kind.end{{background:#52575C}}
.kind.stage{{background:#8a6d1f}}
small{{color:#8a9097}}
</style></head><body>
<p><a href="/">Tracker</a> | <a href="/edition.html">Partner edition</a> | <a href="/votes-countries.html">Votes in other countries</a> | <a href="/bill-timelines.html">Bill timelines</a></p>
"""


def render_tracker(datas, today, sample=False):
    rows = tracker_rows(datas)
    out = [PAGE_HEAD.format(title="Votes in other countries")]
    out.append("<h1>Votes on our ground in other countries</h1>")
    if sample:
        out.append('<p class="sample">{0}: built from scoping stores, never published.</p>'.format(
            SAMPLE_MARK))
    out.append(
        '<p class="note">How parliamentarians in {0} voted on our issues, from the '
        "parliamentary monitor's store as read on {1}. Every position is the record's own word; "
        "titles are verbatim. <b>No page says which way a vote cut for CitizenGO</b>: each "
        "reading is a signed judgement, and until a named person confirms it the page says "
        "\"awaiting sign-off\". Party-group countries show member positions DERIVED from the "
        "group's vote (X5); where the record names no party, the party shown is as listed, "
        "not party at the vote (X6).</p>".format(plural(len(rows), "country", "countries"),
                                                 _e(_date(today))))
    out.append("<table><tr><th>Country</th><th>Votes on our ground</th><th>Latest</th>"
               "<th>Chambers</th><th>Members</th><th>Member positions</th>"
               "<th>Readings</th></tr>")
    for r in rows:
        shown = (" ({0} latest listed)".format(r["shown"]) if r["shown"] < r["total"] else "")
        out.append(
            '<tr><td><a href="/{page}">{name}</a></td><td>{total}{shown}{w}</td><td>{latest}</td>'
            "<td>{ch}</td><td>{members}</td><td>{basis}</td><td>{conf} confirmed, {aw} awaiting "
            "sign-off</td></tr>".format(
                page=_e(r["page"]), name=_e(r["name"]), total=r["total"], shown=shown,
                w=", {0} watched".format(r["watched"]) if r["watched"] else "",
                latest=_e(_date(r["latest"])) if r["latest"] else "none",
                ch=_e(", ".join(r["chambers"])), members=r["members"], basis=_e(r["basis"]),
                conf=r["confirmed"], aw=r["awaiting"]))
    out.append("</table>")
    latest = latest_votes(datas, today)
    out.append("<h2>The latest votes, all countries ({0} days)</h2>".format(TRACKER_DAYS))
    if not latest:
        out.append("<p>No vote on our ground in the last {0} days.</p>".format(TRACKER_DAYS))
    else:
        out.append("<table><tr><th>Date</th><th>Country</th><th>Vote</th><th>Tally</th>"
                   "<th>Result</th><th>Reading</th></tr>")
        for v in latest:
            out.append(
                '<tr><td>{d}</td><td>{country}</td><td>{w}<a href="/{page}#v={k}"><i>{t}</i></a>'
                "</td><td>{tally}</td><td>{r}</td><td>{reading}</td></tr>".format(
                    d=_e(_date(v["d"])), country=_e(v["country"]),
                    w='<span class="tag w">watched</span>' if v["w"] else "",
                    page=_e(page_name(v["cc"])), k=_e(v["k"]), t=_e(ce.clip(v["t"], 160)),
                    tally=_e(tally_text(v, v["labels"])), r=_e(v.get("r") or ""),
                    reading=_e(reading_words(v["reading"]))))
        out.append("</table>")
    out.append("<p><small>Generated by tools/make_country_votes.py from the store each week; "
               "do not edit by hand.</small></p></body></html>")
    return "\n".join(out) + "\n"


def reading_words(reading):
    if reading.get("state") == "confirmed":
        if not reading.get("on"):           # Canada's file signs in batches (src/editions/ca.py)
            return "confirmed by {0}".format(reading["by"])
        return "confirmed by {0} on {1}".format(reading["by"], reading["on"])
    if reading.get("state") == EVIDENCE_ONLY:
        return "signed as evidence only"
    return reading.get("state") or AWAITING


# --- bill timelines ----------------------------------------------------------------------
#
# What each store keeps about a bill: its key, title, introduction date, the
# latest stage in the source's own words and its date, and its end (a law,
# a promulgation, a closure) where recorded. Columns, in order: key, title,
# introduced, stage, stage_date, end_date, end_label. A country without a
# bill table (Ecuador, El Salvador's piezas carry no stage) has none: its
# timelines hold agenda slots and votes only.

BILLS = {
    "it": "SELECT bill_key, COALESCE(short_title, title), presented, status, status_date, "
          "NULL, CASE WHEN law IS NOT NULL THEN 'Law ' || law END FROM it_bills",
    "ch": "SELECT short_number, COALESCE(title_de, title_fr, title_it), submission_date, status, "
          "status_date, NULL, NULL FROM ch_businesses WHERE short_number IS NOT NULL",
    "fr": "SELECT dossier_ref, title, NULL, last_act_label, last_act_at, promulgated_at, "
          "'Promulgated' FROM fr_dossiers",
    "nl": "SELECT zaak_nummer, COALESCE(titel, onderwerp), gestart, soort, NULL, NULL, "
          "CASE WHEN afgedaan THEN 'Afgedaan' END FROM nl_zaken",
    "be": "SELECT dossier_key, COALESCE(title_fr, title_nl), deposited, status, NULL, NULL, "
          "NULL FROM be_dossiers",
    "pl": "SELECT process_key, title, start_date, last_stage, last_stage_date, closure_date, "
          "'Closed' FROM pl_processes",
    "hr": "SELECT bill_key, title, NULL, vote_state, NULL, NULL, NULL FROM hr_items "
          "WHERE bill_key IS NOT NULL",
    "sk": "SELECT bill_key, title, delivered, type_name, NULL, NULL, NULL FROM sk_bills",
    "es": "SELECT initiative_key, objeto, presentada, situacion, NULL, NULL, resultado "
          "FROM es_initiatives",
    "br": "SELECT bill_key, ementa, presented, status, NULL, NULL, NULL FROM br_bills",
    "ar": "SELECT exp_key, title, published, NULL, NULL, NULL, "
          "CASE WHEN law IS NOT NULL THEN 'Law ' || law END FROM ar_bills",
    "mx": "SELECT ini_key, title, presented, status, NULL, NULL, NULL FROM mx_iniciativas",
    "hu": "SELECT paper_key, title, submitted_on, status, NULL, promulgated_on, 'Promulgated' "
          "FROM hu_papers",
    "at": "SELECT item_key, title, introduced, NULL, last_date, NULL, NULL FROM at_items",
    "pt": "SELECT ini_key, title, entered, latest_phase, latest_phase_at, NULL, NULL "
          "FROM pt_initiatives",
    "cl": "SELECT boletin, title, introduced, TRIM(COALESCE(stage, '') || CASE WHEN status "
          "IS NOT NULL THEN ' (' || status || ')' ELSE '' END), NULL, NULL, "
          "CASE WHEN law_number IS NOT NULL THEN 'Law ' || law_number END FROM cl_bills",
    "pe": "SELECT bill_key, title, presented, status, NULL, NULL, NULL FROM pe_bills",
    "do": "SELECT bill_key, title, deposited, status, last_change, promulgated, 'Promulgated' "
          "FROM do_bills",
    "gt": "SELECT numero, resumen, NULL, NULL, NULL, NULL, NULL FROM gt_initiatives",
    "co": "SELECT bill_key, COALESCE(nickname, title), filed_at, status, NULL, NULL, NULL "
          "FROM co_bills",
    # Canada (16 October 2026): LEGISinfo's own stage words and dates.
    "ca": "SELECT bill_key, COALESCE(short_title, long_title), introduced_at, last_stage, "
          "last_stage_at, royal_assent_at, 'Royal Assent' FROM ca_bills",
    # The older editions (21 October 2026, OLDER below). The US end date is
    # the latest action's once a public law is recorded (Congress.gov's last
    # action on an enacted bill is "Became Public Law"); an Irish bill ends
    # when enacted (its last stage is "Enacted", dated) or lapsed and not
    # restored since.
    "us": "SELECT bill_key, title, introduced, latest_action, latest_action_at, "
          "CASE WHEN law IS NOT NULL THEN latest_action_at END, law FROM us_bills",
    "ie": "SELECT bill_key, title, introduced, last_stage || CASE WHEN last_stage_house LIKE "
          "'dail%' THEN ' (Dáil)' WHEN last_stage_house LIKE 'seanad%' THEN ' (Seanad)' "
          "ELSE '' END, last_stage_at, "
          "CASE WHEN act IS NOT NULL THEN last_stage_at WHEN lapsed_at IS NOT NULL AND "
          "(restored_at IS NULL OR restored_at < lapsed_at) THEN lapsed_at END, "
          "CASE WHEN act IS NOT NULL THEN act ELSE 'Lapsed' END FROM ie_bills",
    "au": "SELECT bill_id, title, first_date, last_stage || CASE last_stage_chamber WHEN "
          "'house' THEN ' (House)' WHEN 'senate' THEN ' (Senate)' ELSE '' END, last_stage_date, "
          "assent_date, CASE WHEN act_name IS NOT NULL THEN 'Assent: ' || act_name "
          "ELSE 'Assent' END FROM au_bills",
    "de": "SELECT vorgang_id, titel, datum, stand, moved_date, CASE WHEN stand LIKE "
          "'Verkündet%' OR stand LIKE 'Erledigt%' OR stand LIKE '%abgelehnt%' "
          "OR stand LIKE 'Abgelehnt%' THEN moved_date END, stand FROM de_vorgaenge "
          "WHERE vorgangstyp = 'Gesetzgebung'",
    "eu": "SELECT process_id, COALESCE(label || ': ', '') || title, NULL, stage, moved_date, "
          "NULL, NULL FROM eu_dossiers",
}

_ES_STEP = re.compile(r"([^\n]+?)\s*\n\s*([^\n]+?)\s*\n\s*desde (\d{2}/\d{2}/\d{4})"
                      r"(?: hasta (\d{2}/\d{2}/\d{4}))?")


def _dmy(text):
    d, m, y = text.split("/")
    return "{0}-{1}-{2}".format(y, m, d)


def es_history(conn, key):
    """Spain: the Congreso's procedural history (es_initiatives.tramitacion),
    as printed: 'Comisión de Igualdad / Enmiendas / desde .. hasta ..'."""
    got = mp._rows(conn, "SELECT tramitacion FROM es_initiatives WHERE initiative_key = ?",
                   (key,))
    text = (got[0][0] if got else None) or ""
    out = []
    for body, stage, start, end in _ES_STEP.findall(text):
        label = "{0}: {1}".format(ce.clean(body), ce.clean(stage))
        if end:
            label += " (until {0})".format(_date(_dmy(end)))
        out.append((_dmy(start), "stage", label))
    return out


HISTORY = {"es": es_history}


# Slovakia (21 October 2026, parity package 17). sk_bills keeps no stage, and
# since 20 October 2026 www.nrsr.sk refuses automated reading (a bot check,
# never worked around). tools/sk_slovlex.py reads the bills' stage at the
# Národná rada from Slov-Lex, the Ministry of Justice's legislative portal,
# into sk_slovlex. Its rows lay their stage over the print's row (keyed
# '9/<tlač>' when the Slov-Lex title names the print, else by Slov-Lex's own
# number, 'LP/2026/326'), and every row on our ground joins the timelines as
# the older editions' ground bills do (OLDER below). Each stage says it is
# Slov-Lex's record; a promulgation is the bill's end, with its Collection of
# Laws number. An MP's bill's row is the government's opinion on it (§ 70(2)),
# so its stage says so and it never ends the bill (src/sk_store.py's note).
def sk_slovlex(conn, bills, wl):
    """Lay Slov-Lex's stages over Slovakia's bill rows, in place; returns
    {key: areas} for the rows on our ground (or watched)."""
    from src import sk_store
    ground = {}
    for r in reversed(sk_store.slovlex_rows(conn)):          # oldest first: the newest wins
        key = r["bill_key"] or r["lp"]
        old = bills.get(key) or (None, None, None, None, None, None)
        stage, since = "{0}, per {1}".format(sk_store.slovlex_stage_text(r),
                                            sk_store.SLOVLEX_SHORT), r["stage_since"]
        end_date, end_label = old[4], old[5]
        end = sk_store.slovlex_end(r)             # never for an MP's bill: its row is the opinion
        if end == "law":
            end_date, end_label = since, "Promulgated{0}, per {1}".format(
                ": " + ", ".join(r["promulgated"]) if r["promulgated"] else "",
                sk_store.SLOVLEX_SHORT)
        elif end == "ended":
            end_date, end_label = since, "Process ended{0}, per {1}".format(
                " (" + ce.clean(r["nrsr_result"]) + ")" if r["nrsr_result"] else "",
                sk_store.SLOVLEX_SHORT)
        if end_date and end_date == since:
            stage = old[2]                       # the end says it; no second event that day
            since = old[3]
        bills[key] = (old[0] or r["print_title"] or r["title"], old[1], stage, since,
                      end_date, end_label)
        areas = [a for a in r["areas"] if a not in ce.HIDDEN_AREAS]
        if areas or (r["bill_key"] and r["bill_key"] in wl):
            ground[key] = areas
    return ground


# --- the older editions (21 October 2026) ----------------------------------------------
#
# Germany, the US, Ireland, Australia and the EU had vote pages of their
# own from before this module (their own tools until 23 October 2026, when
# all moved onto this template: ADAPTED below), so they are not in
# COUNTRIES and, until this date, their bills were in no bill timeline: the
# UK-parity audit found them on tracker item pages only, and the country
# trackers (src/country_site.py) fell back to the edition's own bills table.
# They now join bill-timelines.html and the tracker sidecar, and nothing else
# here changes for them (no second vote page, no row in the tracker).
#
# WHICH BILLS. Their watchlists are short on purpose (Germany's is empty:
# the taxonomy does the work), so a watchlist-only timeline would leave out
# almost everything their editions show. A bill joins when it is
#   * watched (config/watchlist-<cc>.yaml, the EU's eu_watchlist.yaml), or
#   * on our ground in its own bill table in the current Congress,
#     Parliament or Wahlperiode (GROUND: stored areas other than migration,
#     and a triage score of 2 or more where the judge has read it), or
#   * the bill a vote on our ground was on (the edition's vote items over the
#     whole store, by their watch_key: the bill key the collector stored).
# Germany counts Gesetzgebung (bills) only; its Anträge and questions stay in
# the edition and on the tracker as items of their own.
#
# WHAT EACH CARRIES. The bill table's dates (BILLS), every agenda slot its
# own schedule names it in (AGENDA: the US floor and committee schedule, the
# Oireachtas schedule, the House of Representatives' Daily Program and Notice
# Paper; the EU's committee agendas by procedure reference), every vote the
# edition shows on it, with the tally line the edition prints, and for the EU
# each adopted text with the plenary votes on its adoption day.
OLDER = ("de", "us", "ie", "au", "eu")
# The older editions whose vote page is built on this template by their own
# data adapter, src/older_vote_pages.py (23 October 2026: Chris, 'Move them
# onto the shared template'; until then each had its own tool and template,
# tools/make_de_votes.py, make_us_votes.py, make_ie_votes.py, make_au_votes.py,
# now removed). The EU's own tracker (tools/make_eu_tracker.py) was removed
# with the other partner vote trackers the same day: its eu-votes.html is
# built here from its Spec, like every country's; its bills keep the OLDER
# timeline.
ADAPTED = ("de", "us", "ie", "au")
TIMELINE_COUNTRIES = COUNTRIES + tuple(cc for cc in OLDER if cc not in COUNTRIES)

GROUND = {
    "us": "SELECT bill_key, areas, triage_score FROM us_bills "
          "WHERE congress = (SELECT MAX(congress) FROM us_bills)",
    "ie": "SELECT bill_key, areas, triage_score FROM ie_bills",
    "au": "SELECT bill_id, areas, triage_score FROM au_bills "
          "WHERE parliament = (SELECT MAX(parliament) FROM au_bills)",
    # Canada (17 December 2026, Chris's "Known problems" list: C-41 missing
    # from the Bills page): every bill of the current session on our ground,
    # not only the watchlist's. LEGISinfo bills carry no triage score.
    "ca": "SELECT bill_key, areas, NULL FROM ca_bills "
          "WHERE parliament * 100 + session = (SELECT MAX(parliament * 100 + session) FROM ca_bills)",
    "de": "SELECT vorgang_id, areas, triage_score FROM de_vorgaenge "
          "WHERE vorgangstyp = 'Gesetzgebung' AND wahlperiode = "
          "(SELECT MAX(wahlperiode) FROM de_vorgaenge WHERE vorgangstyp = 'Gesetzgebung')",
}
GROUND_MIN_SCORE = 2

EU_STAGES = {"RDG1": "First reading", "RDG2": "Second reading", "RDG3": "Third reading"}


def area_list(raw):
    """Stored areas, JSON list or '7,9' text, as ints."""
    return [int(x) for x in re.findall(r"\d+", str(raw or ""))]


def ground_bills(conn, cc):
    """{key: [areas]} for the older edition's bills on our ground (GROUND)."""
    out = {}
    for key, areas, score in mp._rows(conn, GROUND[cc]) if cc in GROUND else []:
        shown = [a for a in area_list(areas) if a not in ce.HIDDEN_AREAS]
        if key is None or not shown or (score is not None and int(score) < GROUND_MIN_SCORE):
            continue
        out[str(key)] = shown
    return out


def _sched_text(*parts):
    return ": ".join(p for p in (ce.clean(x) for x in parts) if p)


def older_agenda(conn, cc):
    """{key: [(date, 'agenda', text, link)]} from the older edition's own
    schedule tables; {} for a country without one."""
    out = {}

    def add(key, date, text, link):
        if key and date:
            out.setdefault(str(key), []).append((ce.day(date), "agenda", ce.clip(text, 240), link))

    if cc == "us":
        for key, date, week, chamber, kind, text, url, status in mp._rows(
                conn, "SELECT bill_key, date, week_of, chamber, kind, text, doc_url, status "
                      "FROM us_schedule"):
            when = "" if date else " (week of {0})".format(_date(week))
            add(key, date or week, _sched_text("{0} {1}{2}".format(
                (chamber or "").capitalize(), kind or "", when), text)
                + (" ({0})".format(status) if status and status not in ("listed", "scheduled")
                   else ""), url)
    elif cc == "ie":
        for key, date, chamber, committee, text, url in mp._rows(
                conn, "SELECT bill_key, date, chamber, committee, text, url FROM ie_schedule "
                      "WHERE bill_key IS NOT NULL"):
            add(key, date, _sched_text(committee or {"dail": "Dáil", "seanad": "Seanad"}.get(
                chamber, chamber), text), url)
    elif cc == "au":
        for date, source, status, text, bills, url in mp._rows(
                conn, "SELECT date, source, status, text, bills, url FROM au_house_business"):
            for key in re.findall(r"[rs]\d+", bills or ""):
                add(key, date, _sched_text("House " + ("Daily Program" if source == "program"
                                                       else source or ""), status, text), url)
    elif cc == "eu":
        ids = {lab: pid for pid, lab in mp._rows(conn, "SELECT process_id, label FROM eu_dossiers")}
        for ref, date, committee, title, vote, url in mp._rows(
                conn, "SELECT procedure_ref, date, committee, title, vote, url FROM eu_cmte_agenda "
                      "WHERE dropped = 0 AND procedure_ref IS NOT NULL"):
            if ref in ids:
                add(ids[ref], date, _sched_text(committee, title) + (" (vote)" if vote else ""), url)
    return out


def eu_texts(conn):
    """{process_id: [events]}: each adopted text of a watched dossier, and the
    plenary votes on its adoption day whose label begins with its title."""
    out = {}
    for pid, ident, date, title, url in mp._rows(
            conn, "SELECT d.process_id, t.identifier, t.date, t.title, t.doc_url FROM eu_texts t "
                  "JOIN eu_dossiers d ON d.process_id = t.procedure"):
        ev = out.setdefault(str(pid), [])
        ev.append((ce.day(date), "stage", "Text adopted ({0})".format(ident), url))
        stem = (ce.clean(title) or "")[:60]
        if not stem:
            continue
        for label, yes, no, ab, outcome in mp._rows(
                conn, "SELECT label, favor, against, abstention, outcome FROM eu_divisions "
                      "WHERE date = ? AND substr(label, 1, ?) = ?", (date, len(stem), stem)):
            tally = tally_text({"y": _int(yes), "n": _int(no), "ab": _int(ab)}, ("For", "Against"))
            ev.append((ce.day(date), "vote", "{0}. {1}{2}".format(
                ce.clip(label, 200).rstrip("."), tally,
                "; " + outcome.lower() if outcome else ""), "/eu-votes.html"))
    return out


# The watched dossiers' dated history (21 October 2026, UK-parity package 14):
# tools/eu_dossiers.py keeps every activity of the EP procedure record in
# eu_dossier_events, which until then held nothing but the current stage (one
# of three watched dossiers had a dated event). Each is one timeline event in
# plain words; the committee's acronym is read off the activity id
# ('LIBE-PR-746811-DEPOT-2023-04-19', '2022-0155-DEC-ADCP-IMCO-2023-06-29').
# Amendments tabled the same day in the same committee are one event. A booked
# plenary slot (foreseen) is an agenda event unless the activity it booked is
# already held that day. Plenary votes stay stage events here: the tallies are
# eu_texts' adopted-text votes (eu_texts above).
EU_ACTIVITIES = {
    "REFERRAL": ("introduced", "Referred to committee (announced in plenary)"),
    "COMMITTEE_TABLING_REPORT": ("stage", "Draft report tabled in committee{c}"),
    "COMMITTEE_TABLING_AMENDMENT": ("stage", "Amendments tabled in committee{c}"),
    "COMMITTEE_TABLING_OPINION": ("stage", "Draft opinion tabled{c}"),
    "COMMITTEE_ADOPTING_OPINION": ("stage", "Opinion adopted{c}"),
    "COMMITTEE_ADOPTING_REPORT": ("stage", "Report adopted in committee{c}"),
    "COMMITTEE_DECISION_INTERINSTITUTIONAL_NEGOTIATIONS":
        ("stage", "Committee decision to open interinstitutional negotiations{c}"),
    "TABLING_PLENARY": ("stage", "Report tabled for plenary"),
    "PLENARY_ENDORSE_COMMITTEE_INTERINSTITUTIONAL_NEGOTIATIONS":
        ("stage", "Plenary endorsed the committee's mandate to negotiate"),
    "INTERINSTITUTIONAL_NEGOTIATION": ("stage", "Trilogue (interinstitutional negotiation)"),
    "PLENARY_DEBATE": ("stage", "Debated in plenary"),
    "PLENARY_VOTE": ("stage", "Voted in plenary"),
    "PLENARY_VOTE_RESULTS": ("stage", "Voted in plenary"),
    "PLENARY_DECISION": ("stage", "Plenary decision: Parliament's position adopted"),
}
_EU_CMTE = re.compile(r"^([A-Z]{2,5}\d{0,2})-(?:PR|AM|PA|AD|RR)-|-DEC-ADCP-([A-Z]{2,5}\d{0,2})-")


def eu_activity_text(kind, activity_id):
    """(timeline kind, plain words) for one EP activity."""
    m = _EU_CMTE.search(activity_id or "")
    cmte = (m.group(1) or m.group(2)) if m else None
    tl, words = EU_ACTIVITIES.get(kind or "", ("stage", (kind or "Activity").replace("_", " ")
                                                .capitalize()))
    return tl, words.format(c=" ({0})".format(cmte) if cmte else "")


def eu_events(conn):
    """{process_id: [events]} from eu_dossier_events; {} while the table is
    absent (a store from before 21 October 2026)."""
    out, held = {}, set()
    got = mp._rows(conn, "SELECT process_id, activity_id, date, activity_type, foreseen "
                         "FROM eu_dossier_events ORDER BY foreseen, date")
    for pid, aid, date, kind, foreseen in got:
        if not date:
            continue
        if foreseen:
            if (pid, date, kind) in held:
                continue
            what = {"PLENARY_DEBATE": "debate", "PLENARY_VOTE": "vote"}.get(kind, "item")
            out.setdefault(str(pid), []).append(
                (ce.day(date), "agenda", "Plenary agenda: {0}".format(what), None))
            continue
        held.add((pid, date, kind))
        tl, words = eu_activity_text(kind, aid)
        out.setdefault(str(pid), []).append((ce.day(date), tl, words, None))
    return out


US_TYPES = {"hr": "house-bill", "s": "senate-bill", "hres": "house-resolution",
            "sres": "senate-resolution", "hjres": "house-joint-resolution",
            "sjres": "senate-joint-resolution", "hconres": "house-concurrent-resolution",
            "sconres": "senate-concurrent-resolution"}


def bill_url(cc, key, row=None):
    """The parliament's own page for an older edition's bill, from its key;
    None elsewhere (the other countries' URLs come from their items)."""
    if cc == "us":
        m = re.match(r"^(\d+)/([a-z]+)/(\d+)$", key)
        if m and m.group(2) in US_TYPES:
            return "https://www.congress.gov/bill/{0}th-congress/{1}/{2}".format(
                m.group(1), US_TYPES[m.group(2)], m.group(3))
    elif cc == "ie" and re.match(r"^\d{4}/\d+$", key):
        return "https://www.oireachtas.ie/en/bills/bill/{0}/".format(key)
    elif cc == "au" and re.match(r"^[rs]\d+$", key):
        return ("https://www.aph.gov.au/Parliamentary_Business/Bills_Legislation/"
                "Bills_Search_Results/Result?bId={0}".format(key))
    elif cc == "de" and key.isdigit():
        return "https://dip.bundestag.de/vorgang/{0}".format(key)
    elif cc == "eu" and row and row[0] and ":" in row[0]:
        return ("https://oeil.secure.europarl.europa.eu/oeil/en/procedure-file?reference="
                + row[0].split(":", 1)[0].strip())
    return None


def vote_event(it):
    """An edition vote item as a timeline event: its title and the tally line
    the edition prints."""
    tally = next((ln[len("Tally: "):] if ln.startswith("Tally: ") else ln
                  for ln in it.get("lines") or [] if ln), "")
    text = ce.clip(it.get("title") or "", 200).rstrip(".")
    return (it["date"], "vote", text + (". " + tally if tally else ""),
            "/{0}-votes.html".format(it["cc"]))


def bill_rows(conn, cc):
    """{key: (title, introduced, stage, stage_date, end_date, end_label)}."""
    sql = BILLS.get(cc)
    out = {}
    for r in mp._rows(conn, sql) if sql else []:
        if r[0] is not None:
            out[str(r[0])] = tuple(r[1:7])
    return out


def agenda_rows(conn, cc):
    """Every stored agenda point of the country (src/agenda.py), or []."""
    from src import country_debatepack as dp
    return dp.agenda_points(conn, cc, "0000-00-00", "9999-12-31") or []


@run_cache.cached("country_votes.timelines", row_factory=sqlite3.Row)
def timelines(conn, cc, today, config_dir=None):
    """Every watched key of the country with at least one dated event, newest
    activity first: {key, title, url, areas, introduced, stage, events}.
    Events are (date, kind, text, link) with kind one of introduced, stage,
    agenda, vote, end. Read-only."""
    conn.row_factory = sqlite3.Row
    wl = mp.watchlist(cc, config_dir)
    older = cc in OLDER
    if not wl and not older:
        return []
    bills = bill_rows(conn, cc)
    agenda = agenda_rows(conn, cc)
    ground = ground_bills(conn, cc) if older else {}
    own_agenda = older_agenda(conn, cc) if older else {}
    extra = eu_texts(conn) if cc == "eu" else {}
    if cc == "sk":
        ground = sk_slovlex(conn, bills, wl)
    elif cc == "ca":
        ground = ground_bills(conn, cc)
    for key, evs in (eu_events(conn) if cc == "eu" else {}).items():
        extra.setdefault(key, []).extend(evs)
    conn.row_factory = sqlite3.Row
    items = {}
    try:
        if os.path.exists(mp.edition_module(cc)):
            got = ce.gather(conn, ce.adapter(cc), mp.ALL_TIME, today, config_dir)
        else:
            from src import latam
            got = latam.country_items(conn, cc, mp.ALL_TIME, today, ledger={"moves": []},
                                      config_dir=config_dir)
    except Exception:                                           # noqa: BLE001
        got = []
    for it in got:
        for k in {it["key"], it.get("watch_key")} - {None}:
            items.setdefault(str(k), []).append(it)
    conn.row_factory = sqlite3.Row
    labels = labels_of(cc)
    keys = [str(k) for k in wl]
    if older:
        # The older editions' bills on our ground, then the bills their votes
        # on our ground were on (OLDER's note), each once, watched first.
        voted = sorted({str(it["watch_key"]) for it in got
                        if it["kind"] == "vote" and it.get("watch_key")})
        keys += [k for k in list(ground) + voted if k not in set(keys)]
        keys = list(dict.fromkeys(keys))
    elif ground:
        # Slovakia: the bills on our ground Slov-Lex follows (sk_slovlex above);
        # Canada: the current session's bills on our ground (GROUND).
        keys = list(dict.fromkeys(keys + list(ground)))
    out = []
    for key in keys:
        row = bills.get(key)
        events = []
        title, url, areas = None, bill_url(cc, key, row), []
        if row:
            title = row[0]
            if row[1]:
                events.append((ce.day(row[1]), "introduced", "Introduced", None))
            if row[2] and row[3]:
                stage = EU_STAGES.get(row[2], row[2]) if cc == "eu" else row[2]
                events.append((ce.day(row[3]), "stage", ce.clean(stage), None))
            if row[4]:
                events.append((ce.day(row[4]), "end", ce.clean(row[5]) or "Ended", None))
            if cc == "sk" and not url and key.startswith("LP/"):
                url = "https://www.slov-lex.sk/elegislativa/legislativne-procesy/SK/" + key
        for e in (HISTORY[cc](conn, key) if cc in HISTORY else []):
            events.append(e + (None,))
        events += extra.get(key, [])
        for it in items.get(key, []):
            title = title or it["title"]
            url = url or (it.get("url") if it["key"] == key else None)
            areas = areas or [a for a in it.get("areas") or [] if a not in ce.HIDDEN_AREAS]
            if it["kind"] == "law" and it.get("date"):
                events.append((it["date"], "end", ce.clean(it.get("status")) or "Law", it.get("url")))
            if older and it["kind"] == "vote" and it.get("watch_key") == key and it.get("date"):
                events.append(vote_event(it))
        for p in agenda:
            if key in p["bill_keys"] or key in p["refs"] or key in p["watch_keys"]:
                text = "{0}: {1}".format(ce.clean(p.get("body")) or "Sitting",
                                         ce.clip(p.get("title") or "", 200))
                if p.get("status"):
                    text += " ({0})".format(ce.clean(p["status"]))
                events.append((ce.day(p["date"]), "agenda", text, p.get("url")))
        # The older edition's own schedule, where the shared agenda table has
        # no slot for the bill that day (Ireland's is in both).
        slots = {e[0] for e in events if e[1] == "agenda"}
        events += [e for e in own_agenda.get(key, []) if e[0] not in slots]
        for d in bill_divisions(conn, cc, key, wl):
            tally = tally_text({"y": _int(d.get("yes")), "n": _int(d.get("no")),
                                "ab": _int(d.get("abstain"))}, labels)
            question = ce.clip(d.get("question") or "", 200).rstrip(".")
            sep = " " if question.endswith(("…", "...")) else ". "
            text = "{0}{1}{2}{3}".format(question, sep, tally,
                                        "; " + ce.clean(d["result"]) if d.get("result") else "")
            events.append((d["date"], "vote", text, "/{0}#v={1}".format(page_name(cc), d["key"])))
            title = title or d.get("subject")
        conn.row_factory = sqlite3.Row
        dated = sorted({e for e in events if e[0]}, key=lambda e: (e[0], e[1], e[2]))
        if not dated:
            continue
        entry = wl.get(key) if isinstance(wl.get(key), dict) else {}
        stage = row[2] if row else None
        out.append({
            "key": key, "title": ce.clean(title) or key, "url": url,
            "areas": areas or [a for a in (entry.get("areas") or []) if isinstance(a, int)
                               and a not in ce.HIDDEN_AREAS] or ground.get(key, []),
            "introduced": ce.day(row[1]) if row and row[1] else next(
                (e[0] for e in dated if e[1] == "introduced"), None),
            "stage": ce.clean(EU_STAGES.get(stage, stage) if cc == "eu" else stage) or None,
            "stage_date": ce.day(row[3]) if row and row[3] else None,
            "upcoming": [e for e in dated if e[0] > today],
            "events": dated, "last": dated[-1][0]})
    if cc == "ca":
        ca_status(conn, out)
    out.sort(key=lambda b: (b["last"], b["key"]), reverse=True)
    return out


CA_DEFEATED = re.compile(r"\bdefeated\b|\bnegatived\b", re.I)


def ca_status(conn, out):
    """Canada's bills as LEGISinfo has them now (17 December 2026, Chris's
    "Known problems" list). The stage shown is LEGISinfo's current status
    ("At consideration in committee in the House of Commons"), not the last
    stage completed. A bill LEGISinfo calls defeated ends on its last recorded
    vote (else its last stage). A bill of an earlier session that never had
    Royal Assent died on the Order Paper: it ends on that session's last
    sitting in the store, so it is never shown as live."""
    rows = {str(k): (st, ls) for k, st, ls in mp._rows(conn, "SELECT bill_key, status, last_stage FROM ca_bills")}
    last_sitting = {"{0}-{1}".format(p, s): d for p, s, d in mp._rows(
        conn, "SELECT parliament, session, MAX(date) FROM ca_sittings GROUP BY parliament, session")}
    current = max(last_sitting, key=lambda k: tuple(int(x) for x in k.split("-")), default=None)
    for b in out:
        status, last_stage = rows.get(b["key"], (None, None))
        if status and not CA_DEFEATED.search(status):
            b["stage"] = ce.clean(status)
        elif last_stage and not b.get("stage"):
            b["stage"] = ce.clean(last_stage)
        ended = any(e[1] == "end" for e in b["events"])
        session = b["key"].split("/", 1)[0]
        end = None
        if not ended and status and CA_DEFEATED.search(status):
            votes = [e[0] for e in b["events"] if e[1] == "vote"]
            end = ((votes or [b.get("stage_date") or b["last"]])[-1], "end", "Defeated", None)
            b["stage"] = "Defeated"
        elif not ended and current and session != current and session in last_sitting:
            end = (ce.day(last_sitting[session]), "end",
                   "Died on the Order Paper when the session ended", None)
        if end:
            b["events"] = sorted(set(b["events"]) | {end}, key=lambda e: (e[0], e[1], e[2]))
            b["last"] = max(b["last"], end[0])


def bill_divisions(conn, cc, key, wl):
    """Every division of the store on one bill, oldest first: the debate
    packs' reader (country5ca), or for Canada its READINGS by bill key."""
    from src import country_debatepack as dp
    own = own_readings(cc)
    if own is None:
        return dp.bill_divisions(conn, cc, [key], wl)
    return [r for r in own["divisions"](conn) if r.get("bill_key") == key]


KIND_WORDS = {"introduced": "introduced", "stage": "stage", "agenda": "agenda",
              "vote": "vote", "end": "end"}


# One page for every country: the US alone has over 400 bills on our ground in
# the 119th Congress (21 October 2026), most with an introduction and one
# latest action. timelines() returns them all (the tracker sidecar keeps
# them); the page lists the most recently active.
PAGE_MAX_BILLS = 120


def render_timelines(per_country, today, sample=False):
    """per_country: [(cc, name, [timeline...])]."""
    out = [PAGE_HEAD.format(title="Bill timelines")]
    out.append("<h1>Watched bills: timelines</h1>")
    if sample:
        out.append('<p class="sample">{0}: built from scoping stores, never published.</p>'.format(
            SAMPLE_MARK))
    n = sum(len(t) for _cc, _n, t in per_country)
    out.append(
        '<p class="note">{0} watched bill(s) in {1}, from the store as read on {2}: '
        "when each was introduced, the stages the store keeps (most stores keep the latest "
        "stage only; Spain's keeps the Congreso's whole procedural history), every agenda slot "
        "collected for it, every recorded vote on it and its end where known. Titles and "
        "stages are the source's own words. Dates after today are upcoming slots on the "
        "published agenda, not predictions. For Germany, the US, Ireland, Australia and the "
        "EU, whose watchlists are short, the bills are also those on our ground in the "
        "current parliament's own bill table and those a vote on our ground was on. "
        "Slovakia's stages are Slov-Lex's record (the Ministry of Justice's legislative "
        "portal; for an MP's bill, the government's opinion on it), www.nrsr.sk having "
        "closed to automated reading on 20 October 2026, and its bills on our ground that "
        "Slov-Lex follows are listed too. A "
        "country with more than {3} lists its {3} most recently active here, and every one "
        "is on its tracker.</p>".format(
            n, plural(sum(1 for _c, _n, t in per_country if t), "country", "countries"),
            _e(_date(today)), PAGE_MAX_BILLS))
    out.append("<p>" + " | ".join('<a href="#{0}">{1}</a> ({2})'.format(cc, _e(name), len(t))
                                  for cc, name, t in per_country if t) + "</p>")
    for cc, name, tls in per_country:
        if not tls:
            continue
        out.append('<h2 id="{0}">{1}</h2>'.format(cc, _e(name)))
        if len(tls) > PAGE_MAX_BILLS:
            out.append("<p><small>The {0} most recently active of {1} bills; the other {2} "
                       "are on the country's tracker and in the store.</small></p>".format(
                           PAGE_MAX_BILLS, len(tls), len(tls) - PAGE_MAX_BILLS))
        for b in tls[:PAGE_MAX_BILLS]:
            head = '<i>{0}</i>'.format(_e(ce.clip(b["title"], 220)))
            if b.get("url"):
                head = '<a href="{0}">{1}</a>'.format(_e(b["url"]), head)
            facts = ["key {0}".format(_e(b["key"]))]
            if b.get("areas"):
                facts.append(_e(ce.area_text(b["areas"])))
            if b.get("stage"):
                facts.append("latest stage recorded: {0}{1}".format(
                    _e(b["stage"]), " ({0})".format(_e(_date(b["stage_date"])))
                    if b.get("stage_date") else ""))
            if b["upcoming"]:
                facts.append("<b>next on the agenda {0}</b>".format(_e(_date(b["upcoming"][0][0]))))
            out.append('<div class="bill" id="{0}-{1}"><h3>{2}</h3><small>{3}</small>'.format(
                cc, _e(re.sub(r"[^A-Za-z0-9]+", "-", b["key"])), head, " · ".join(facts)))
            for d, kind, text, link in b["events"]:
                body = _e(text)
                if link:
                    body = '<a href="{0}">{1}</a>'.format(_e(link), body)
                out.append('<div class="ev"><span class="d">{0}</span><span class="kind {1}">{2}'
                           "</span>{3}{4}</div>".format(
                               _e(_date(d)), kind, KIND_WORDS[kind], body,
                               " <small>(upcoming)</small>" if d > today else ""))
            out.append("</div>")
    out.append("<p><small>Generated by tools/make_country_votes.py from the store each week; "
               "do not edit by hand.</small></p></body></html>")
    return "\n".join(out) + "\n"
