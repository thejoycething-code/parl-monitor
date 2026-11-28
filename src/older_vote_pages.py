"""Germany, the US, Ireland and Australia on the shared vote page
(templates/country-votes.html, src/country_votes.py).

    from src import older_vote_pages as ovp
    data = ovp.build(conn, "us", today)        # "de", "ie", "au" likewise
    page = country_votes.render_page(data)

    python3 tools/make_country_votes.py --country us     # the shared builder

MOVED ONTO THE SHARED TEMPLATE (23 October 2026: Chris, 'Move them onto the
shared template'). Until this date these four editions had vote pages of
their own: tools/make_de_votes.py, make_us_votes.py, make_ie_votes.py and
make_au_votes.py, each with its own template (templates/de-votes.html,
us-votes.html, ie-votes.html, au-votes.html). PR #391 moved Westminster, the
devolved chambers and the EU onto the template every other country uses
(src/uk_vote_pages.py); this module does the same for the last four, in the
same way: it reads what the old builders read and gives it in
src/country_votes.build's shape, plus the template's generic optional
sections (below), so no field the old pages showed is lost. The addresses
are unchanged (/de-votes.html, /us-votes.html, /ie-votes.html,
/au-votes.html), now written by tools/make_country_votes.py; the docs/
copies the old US, Irish and Australian builders also wrote are gone.

WHAT IS READ is exactly what the old pages read:
  * the US, Ireland, Australia: src/us_profiles.build, ie_profiles.build and
    au_profiles.build (the divisions on our ground, positions, tallies, party
    splits, the derived party line, sponsorships and cosponsorships,
    questions, speeches, motions and notices, US House financial disclosures,
    US caucus and committee seats, Ireland's register of interests, length of
    service) with the 5CA placements tools/us_5ca.py, ie_5ca.py and au_5ca.py
    compute from SIGNED readings only;
  * Germany: the Bundestag divisions on our ground (a reading in
    config/de_stance.yaml, or a triage score of 2 or more), each member's vote
    attached to the SITTING member through tools/de_5ca.py's bridge (votes
    from earlier terms included), and each reading's state: confirmed,
    never placeable (with its reason), draft or unread.

VERDICTS. A signed reading's values first (a Yes and a No each scored -2..2;
a reading that values one lobby only marks that lobby only, as the German
page did); else the AUTOMATIC verdict from config/settled_positions.yaml
(src/vote_verdicts.page_automatic), labelled "AUTOMATIC VERDICT, NOT SIGNED
OFF" wherever it shows, as on every country's page. A reading signed as
evidence only, or never placeable, carries no verdict at all.

THE GENERIC SECTIONS (templates/country-votes.html; any country's data may
carry them, all optional):
  ids            member ids aligned with "members": #m=<id> opens a member,
                 and the old addresses' #member/<id> and #mdb-<id> still do
  regions        a filter value per member (a US state), with region_label
  vote_kinds     [[value, filter label, member-record heading]] and each
                 division's "vk" (Ireland's plenary and committee divisions,
                 filtered and kept apart on a member's record)
  x / xt / xc    a division's detail lines [[label, text, url, on the member
                 record]], extra tally counts [[label, n]] and extra chips
  ab_label       the chamber's word for an abstention (Staon, Enthaltung)
  reading.note   a line under the reading (why a division is never placeable)
  cards[i].ln    card lines [[label, text, url]] (Bioguide, PHID, profiles)
  sections/msec  member sections: definitions [{id, h, note, empty, empty_ch,
                 before}] and, per member index, {id: {n, h, note, items}}
                 with items {d, t, u, s, b, tg, tc} or {r: xrefs index}
  heading/intro/extra_notes   the page's own heading, introduction and notes

Read-only on the store and the config; fetches nothing; no AI call.
"""

from __future__ import annotations

import datetime
import importlib.util
import json
import os
import re
import sqlite3

from src import run_cache  # noqa: E402
from src import country_edition as ce
from src import country_votes as cv
from src import member_profiles as mp

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONFIG = os.path.join(ROOT, "config")
ADAPTED = ("de", "us", "ie", "au")
SHOW = 12

PARTY_US = {"R": "Republican", "D": "Democrat", "I": "Independent", "ID": "Independent Democrat",
            "L": "Libertarian"}
STATES = {"AL": "Alabama", "AK": "Alaska", "AZ": "Arizona", "AR": "Arkansas", "CA": "California",
          "CO": "Colorado", "CT": "Connecticut", "DE": "Delaware", "FL": "Florida", "GA": "Georgia",
          "HI": "Hawaii", "ID": "Idaho", "IL": "Illinois", "IN": "Indiana", "IA": "Iowa",
          "KS": "Kansas", "KY": "Kentucky", "LA": "Louisiana", "ME": "Maine", "MD": "Maryland",
          "MA": "Massachusetts", "MI": "Michigan", "MN": "Minnesota", "MS": "Mississippi",
          "MO": "Missouri", "MT": "Montana", "NE": "Nebraska", "NV": "Nevada",
          "NH": "New Hampshire", "NJ": "New Jersey", "NM": "New Mexico", "NY": "New York",
          "NC": "North Carolina", "ND": "North Dakota", "OH": "Ohio", "OK": "Oklahoma",
          "OR": "Oregon", "PA": "Pennsylvania", "RI": "Rhode Island", "SC": "South Carolina",
          "SD": "South Dakota", "TN": "Tennessee", "TX": "Texas", "UT": "Utah", "VT": "Vermont",
          "VA": "Virginia", "WA": "Washington", "WV": "West Virginia", "WI": "Wisconsin",
          "WY": "Wyoming", "DC": "District of Columbia", "PR": "Puerto Rico", "GU": "Guam",
          "VI": "US Virgin Islands", "AS": "American Samoa", "MP": "Northern Mariana Islands",
          "XX": "Delegate (territory)"}

# One character per member per division in the old pages' compact votes, to
# the record's own word. 'O' was "any other recorded answer" (a name in a
# Speaker election): shown as recorded, never read as a Yes or a No.
WORDS = {
    "us": {"Y": "Yea", "N": "Nay", "P": "Present", "V": "Not Voting", "O": "Other answer"},
    "ie": {"Y": "Tá", "N": "Níl", "A": "Staon", "O": "Other answer"},
    "au": {"Y": "Aye", "N": "No", "P": "Paired (side not published)", "O": "Other answer"},
    "de": {"J": "Ja", "N": "Nein", "E": "Enthaltung", "X": "No vote recorded"},
}
SIDE = {"Y": "yea", "N": "nay", "J": "yea"}
LABELS = {"us": ("Yea", "Nay"), "ie": ("Tá", "Níl"), "au": ("Aye", "No"), "de": ("Ja", "Nein")}
CHAMBER = {"us": {"house": "House", "senate": "Senate"},
           "ie": {"dail": "Dáil", "seanad": "Seanad"},
           "au": {"house": "House", "senate": "Senate"}}
FCA_TOOL = {"us": "us_5ca", "ie": "ie_5ca", "au": "au_5ca"}
FCA_CHAMBERS = {"us": ("house", "senate"), "ie": ("dail", "seanad"), "au": ("house", "senate")}

NEVER_PLACEABLE = "never placeable"
DRAFT = "draft"
UNREAD = "unread"


def page_name(cc):
    return "{0}-votes.html".format(cc)


def _tool(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(ROOT, "tools", name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _clean(text):
    return ce.clean(text) or None


def _stance(cc, config_dir=None):
    return os.path.join(config_dir or CONFIG, "{0}_stance.yaml".format(cc))


def _area_names():
    from src import intel
    return intel.area_names(os.path.join(ROOT, "config", "taxonomy.yaml"))


# --- the old builders' data (moved here from tools/make_*_votes.py) ------------------

def placements(conn, cc, entries, bill_entries, areas, today=None):
    """{member id: {area: {column, based_on, chamber, capped, mixed}}} from SIGNED
    readings, by tools/<cc>_5ca.build_rows (which places nobody on a draft); {}
    when nothing is signed. Was tools/make_us_votes.placements and the Irish and
    Australian copies."""
    from src import readings5ca as r5
    sections = (entries, bill_entries) if bill_entries is not None else (entries,)
    if not r5.file_counts(*sections)["confirmed"]:
        return {}
    fca = _tool(FCA_TOOL[cc])
    out = {}
    for chamber in FCA_CHAMBERS[cc]:
        for area in areas:
            if bill_entries is None:
                rows, _d, _l = fca.build_rows(conn, area, chamber, entries, today=today)
            else:
                rows, _d, _l = fca.build_rows(conn, area, chamber, entries, bill_entries, today=today)
            for row in rows:
                if row["based_on"] in ("no signed reading", "no evidence"):
                    continue
                out.setdefault(row["person_id"], {})[area] = {
                    "column": row["column"], "based_on": row["based_on"], "chamber": chamber,
                    "capped": row["capped"], "mixed": row["conflict"]}
    return out


def older_data(conn, cc, today, config_dir=None, stance_path=None):
    """The data the old page was built from (tools/make_<cc>_votes.build_data).
    `stance_path` overrides config/<cc>_stance.yaml (tests)."""
    from src import readings5ca as r5
    names = _area_names()
    if cc == "de":
        return de_data(conn, config_dir, names, today, stance_path)
    path = stance_path or _stance(cc, config_dir)
    entries = r5.load_stance(path, "divisions")
    bill_entries = None if cc == "au" else r5.load_stance(path, "bills")
    excluded = r5.excluded_areas(ROOT)
    five_ca = sorted(a for a in names if a not in excluded)
    placed = placements(conn, cc, entries, bill_entries, five_ca, today=today)
    if cc == "us":
        from src import us_profiles as prof
        data = prof.build(conn, entries, bill_entries, names, placements=placed, today=today)
    elif cc == "ie":
        from src import ie_profiles as prof
        data = prof.build(conn, entries, bill_entries, names, placements=placed, today=today)
    else:
        from src import au_profiles as prof
        data = prof.build(conn, entries, names, placements=placed, today=today)
    data["five_ca_areas"] = five_ca
    data["_entries"] = entries
    return data


DE_HIDDEN = (11,)             # migration: collated, never campaigned
DE_MIN_SCORE = 2
DE_TERMS = {"67": "16th Bundestag, 2005-2009", "83": "17th Bundestag, 2009-2013",
            "97": "18th Bundestag, 2013-2017", "111": "19th Bundestag, 2017-2021",
            "132": "20th Bundestag, 2021-2025", "161": "21st Bundestag, 2025-2029"}
DE_POS = {"yes": "J", "no": "N", "abstain": "E", "no_show": "X"}


def _de_party(text):
    return (text or "").replace("\xad", "").strip() or "?"


def _de_reading(entry, de5):
    """One reading of a German division: values only when signed (was
    tools/make_de_votes.reading_of)."""
    st = de5.status(entry)
    out = {"area": entry.get("area"), "status": st}
    if st == "confirmed":
        out.update({"ja": entry.get("ja"), "nein": entry.get("nein"),
                    "why_ja": entry.get("why_ja") or "", "why_nein": entry.get("why_nein") or "",
                    "free_vote": bool(entry.get("free_vote")),
                    "by": _clean(entry.get("scored_by")), "on": entry.get("dated")})
    elif st == "unplaceable":
        out["reason"] = entry.get("reason") or ""
    return out


def de_data(conn, config_dir, names, today, stance_path=None):
    """The Bundestag divisions on our ground and the sitting members' votes,
    including votes from earlier terms attached by tools/de_5ca.py's bridge
    (was tools/make_de_votes.build_data). None when the roster was never
    checked (tools/de_profiles.py --roster)."""
    de5 = _tool("de_5ca")
    conn.row_factory = sqlite3.Row
    sitting = de5.roster(conn)
    if sitting is None:
        return None
    bridge = de5.Bridge(sitting)
    members_all = {r["person_id"]: r for r in conn.execute(
        "SELECT person_id, name, party, legislature FROM de_members")}

    def resolve(pid):
        if pid in sitting:
            return pid
        m = members_all.get(pid)
        return bridge.find(m["name"], m["party"]) if m else None

    cfg = de5.load_yaml(stance_path or (_stance("de", config_dir) if config_dir else de5.STANCE_PATH))
    by_key = {}
    for e in cfg.get("divisions") or []:
        by_key.setdefault(str(e["key"]), []).append(e)
    from src import vote_verdicts as vv
    automatic = vv.page_automatic(conn, "de")
    conn.row_factory = sqlite3.Row
    divisions, votes = [], {}
    counts = {"signed": 0, "unplaceable": 0, "draft": 0, "unread": 0}
    for r in conn.execute("SELECT * FROM de_divisions WHERE parliament = '5' "
                          "ORDER BY date DESC, vote_id DESC"):
        areas = [a for a in cv.area_list(r["areas"]) if a not in DE_HIDDEN]
        entries = [e for e in by_key.get(str(r["vote_id"]), []) if e.get("area") not in DE_HIDDEN]
        if not areas and not entries:
            continue
        score = r["triage_score"]
        if not entries and score is not None and score < DE_MIN_SCORE:
            continue
        readings = [_de_reading(e, de5) for e in entries]
        split, positions = {}, []
        for v in conn.execute("SELECT person_id, position FROM de_votes WHERE vote_id = ?",
                              (r["vote_id"],)):
            m = members_all.get(v["person_id"])
            party = _de_party(m["party"] if m else None)
            code = DE_POS.get(v["position"], "X")
            t = split.setdefault(party, {"J": 0, "N": 0, "E": 0, "X": 0})
            t[code] += 1
            pid = resolve(v["person_id"])
            if pid is not None:
                votes.setdefault(pid, {})[r["vote_id"]] = code
                positions.append((pid, party, code))
        signed = [x for x in readings if x["status"] == "confirmed"]
        unplaceable = any(x["status"] == "unplaceable" for x in readings)
        if signed:
            counts["signed"] += 1
        elif unplaceable:
            counts["unplaceable"] += 1
        elif any(x["status"] == "draft" for x in readings):
            counts["draft"] += 1
        else:
            counts["unread"] += 1
        title = next((e.get("title") for e in entries if e.get("title")), None)
        divisions.append({
            "id": str(r["vote_id"]), "date": r["date"], "label": r["label"] or "",
            "title": title or r["label"] or "",
            "term": DE_TERMS.get(str(r["legislature"]), "Bundestag"),
            "current": str(r["legislature"]) == de5.CURRENT,
            "yes": r["yes"], "no": r["no"], "abstain": r["abstain"], "absent": r["absent"],
            "accepted": r["accepted"], "doc": r["document_url"] or "",
            "why": r["why_it_matters"] or "",
            "areas": sorted(set(areas) | {x["area"] for x in readings
                                          if isinstance(x["area"], int)}),
            "readings": readings,
            "automatic": (automatic.get(str(r["vote_id"])) if not signed and not unplaceable
                          else None),
            "split": split, "positions": positions,
        })
    members = []
    for pid, r in sitting.items():
        members.append({"id": pid, "name": r["name"], "party": _de_party(r["party"]),
                        "seat": de5.seat_of(r), "constituency": r["mandate_won"] == "constituency",
                        "profile": r["profile_url"] or ""})
    members.sort(key=lambda m: m["name"])
    return {"members": members, "divisions": divisions, "counts": counts,
            "votes": {pid: v for pid, v in votes.items() if pid in sitting},
            "built": today, "areas": {str(k): v for k, v in names.items()}}


# --- the shared shape -------------------------------------------------------------------

class _Builder:
    """Indexes and counts for one page, in src/country_votes.build's shape."""

    def __init__(self, cc):
        self.cc = cc
        self.words, self.groups, self.bases = cv._Index(), cv._Index(), cv._Index()
        self.counts = {"recorded": 0, "derived": 0, "as_listed": 0, "awaiting": 0,
                       "confirmed": 0, "verdict_auto": 0, "verdict_signed": 0}


def _marks(rows, values):
    """([with us], [against us]) member indexes: a recorded Yes or No whose
    lobby a signed reading (or an automatic verdict) values above or below
    zero. `rows` (member index, side 'yea'|'nay'|None); `values` (yea, nay)."""
    wu, wa = [], []
    for mi, side in rows:
        v = values[0] if side == "yea" else values[1] if side == "nay" else None
        if v is None or v == 0:
            continue
        (wu if v > 0 else wa).append(mi)
    return sorted(wu), sorted(wa)


def _party_lines(rows, side, groups):
    from src import party_line as pl
    if side not in ("yes", "no"):
        return [], []
    line = pl.with_us_line(pl.majorities([(mi, g, w) for mi, g, w in rows if g],
                                         lambda c: SIDE.get(c), cv.REBEL_MIN_GROUP),
                           {"side": side})
    return (sorted(groups(g) for g, x in line.items() if x == "with"),
            sorted(groups(g) for g, x in line.items() if x == "against"))


def _side_of(yea, nay):
    if (yea or 0) > (nay or 0):
        return "yes"
    if (nay or 0) > (yea or 0):
        return "no"
    return None


def _verdict(b, direction, automatic, reading_state):
    """(v, values): the page's verdict and the lobby values that mark members."""
    if direction is not None:
        side = _side_of(direction.get("yea"), direction.get("nay"))
        if side is None:
            return None, None
        return ({"s": side, "auto": False, "basis": "signed reading", "conf": None, "why": None},
                (direction.get("yea"), direction.get("nay")))
    if automatic and reading_state not in (cv.EVIDENCE_ONLY, NEVER_PLACEABLE):
        side = "yes" if automatic.get("ours") == "Yea" else "no"
        return ({"s": side, "auto": True, "basis": automatic.get("basis"),
                 "conf": automatic.get("conf"), "why": _clean(automatic.get("why"))},
                (1, -1) if side == "yes" else (-1, 1))
    return None, None


def _item(b, cc, members_n, *, key, date, title, group, takeaway, url, chamber, areas, y, n, ab,
          result, codes, against, reading, direction, automatic, x, xt, xc, vk=None):
    """One division in the shared shape. `codes`: [(member index, code, party)]."""
    words = WORDS[cc]
    pos, mark_rows, line_rows = [], [], []
    for mi, code, party in codes:
        word = words.get(code, words.get("O", code))
        pos.append([mi, b.words(word), b.groups(party or ""), b.bases(mp.AT_VOTE)])
        b.counts["recorded"] += 1
        mark_rows.append((mi, SIDE.get(code)))
        line_rows.append((mi, party or "", code))
    v, values = _verdict(b, direction, automatic, reading["state"])
    wu, wa = _marks(mark_rows, values) if values else ([], [])
    pw, pa = _party_lines(line_rows, v["s"] if v else None, b.groups)
    if v:
        b.counts["verdict_auto" if v["auto"] else "verdict_signed"] += 1
    if reading["state"] == "confirmed":
        b.counts["confirmed"] += 1
    elif reading["state"] in (cv.AWAITING, DRAFT, UNREAD):
        b.counts["awaiting"] += 1
    out = {"k": str(key), "d": (date or "")[:10] or None, "t": title or str(key), "g": group,
           "tk": takeaway, "u": url, "c": chamber, "a": [a for a in areas if a not in ce.HIDDEN_AREAS],
           "w": False, "tier": None, "y": cv._int(y), "n": cv._int(n), "ab": cv._int(ab),
           "r": _clean(result), "p": pos, "rb": sorted(against or []), "reading": reading, "v": v,
           "wu": wu, "wa": wa, "pw": pw, "pa": pa}
    if x:
        out["x"] = x
    if xt:
        out["xt"] = [[label, n] for label, n in xt if n]
    if xc:
        out["xc"] = xc
    if vk:
        out["vk"] = vk
    return out


def _reading_us(cc, reading, direction, entry):
    """The shared reading of a US, Irish or Australian division."""
    if reading == "signed" and direction is not None:
        signed = str(direction.get("signed") or "")
        on = signed[:10] if re.match(r"\d{4}-\d{2}-\d{2}", signed) else None
        return {"state": "confirmed",
                "by": "the signed reading in config/{0}_stance.yaml{1}".format(
                    cc, " ({0})".format(signed) if signed and not on else ""),
                "on": on, "yea": direction.get("yea"), "nay": direction.get("nay")}
    if reading == "signed: evidence only":
        return {"state": cv.EVIDENCE_ONLY}
    if not entry:
        return {"state": cv.NOT_DRAFTED}
    return {"state": cv.AWAITING}


def _signed_lines(direction, labels):
    """Detail lines of a signed reading: what a Yes meant and why each lobby
    was for or against our side, as the old pages printed them."""
    out = []
    if direction is None:
        return out
    if _side_of(direction.get("yea"), direction.get("nay")) is None:
        out.append(["Signed reading", "not directional", None, True])
    if direction.get("aye_means"):
        out.append(["What a {0} meant".format(labels[0]), direction["aye_means"], None, False])
    for lab, key in ((labels[0], "why_yea"), (labels[1], "why_nay")):
        if direction.get(key):
            out.append(["A {0} vote (signed)".format(lab), direction[key], None, True])
    return out


def _five_ca_section(place, five_ca, area_name):
    rows = []
    for a in five_ca:
        p = (place or {}).get(str(a))
        if not p:
            continue
        extra = "".join(x for x in (" · capped (missed the latest decisive vote)" if p.get("capped")
                                    else "", " · mixed record" if p.get("mixed") else ""))
        rows.append({"b": area_name(a), "t": p["column"], "s": (p.get("based_on") or "") + extra})
    return {"n": len(rows), "items": rows}


FCA_SECTION = {"id": "fca", "h": "5CA placement by area", "count": False,
               "note": "Placed only from signed readings of votes{0}. An area not listed here awaits "
                       "sign-off, which is not a judgement either way.",
               "empty": "No area placed yet: every area awaits a signed reading.", "before": True}


def _sections_fca(bills):
    s = dict(FCA_SECTION)
    s["note"] = s["note"].format(" and bills" if bills else "")
    return s


def _cards(conn, cc, ids, names, today):
    from src import member_cards as mc
    try:
        got = mc.fields(conn, cc, list(zip(ids, names)), today)
    except Exception:                                       # noqa: BLE001
        got = {}
    finally:
        conn.row_factory = sqlite3.Row
    return {str(i): dict(got[str(k)]) for i, k in enumerate(ids) if str(k) in got}


def _service_since(lines):
    first = (lines or [""])[0]
    got = re.search(r"Serving since:\*\*\s*([^(]+)", first)
    return "Serving since " + got.group(1).strip() if got else None


# --- per country ----------------------------------------------------------------------

def _us_like(conn, cc, today, config_dir, stance_path=None):
    old = older_data(conn, cc, today, config_dir, stance_path)
    entries = old.pop("_entries", {})
    names = old["areas"]
    area_name = lambda a: names.get(str(a)) or "area {0}".format(a)          # noqa: E731
    b = _Builder(cc)
    labels = LABELS[cc]
    ms = old["members"]
    party = (lambda p: PARTY_US.get(p, p)) if cc == "us" else (lambda p: p)
    chamber_of = CHAMBER[cc]
    # --- members --------------------------------------------------------------------
    members, regions, ids = [], [], []
    for m in ms:
        if cc == "us":
            ch = chamber_of.get(m.get("chamber"), "")
            if m.get("delegate"):
                seat = "Delegate"
            else:
                seat = STATES.get(m.get("state"), m.get("state") or "")
                if m.get("chamber") == "house" and m.get("district"):
                    seat += ", district {0}".format(m["district"])
            region = STATES.get(m.get("state"), m.get("state") or "")
        elif cc == "ie":
            ch, seat = chamber_of.get(m.get("house"), m.get("house") or ""), m.get("where") or ""
            region = seat
        else:
            ch, seat = chamber_of.get(m.get("chamber"), m.get("chamber") or ""), m.get("where") or ""
            region = seat
        svc = (old.get("service") or {}).get(m["id"])
        members.append([m.get("name") or m["id"], party(m.get("party")) or "", ch, seat,
                        bool(m.get("in_office")), False, _service_since(svc) if svc else None])
        regions.append(region)
        ids.append(m["id"])
    # --- divisions ------------------------------------------------------------------
    divisions = []
    for d in old["divisions"]:
        # The party is the one the record names at the vote (us_votes,
        # ie_votes, au_votes), as the old pages' split and party line read it;
        # the member list's only where the vote row names none.
        at_vote = _vote_parties(conn, cc, d["key"])
        codes = [(i, c, party(at_vote.get(ms[i]["id"]) or ms[i].get("party")) or "")
                 for i, c in enumerate(d["pos"]) if c != "."]
        direction = d.get("direction")
        reading = _reading_us(cc, d["reading"], direction, entries.get(d["key"]))
        x, xt, xc, vk, group = _signed_lines(direction, labels), [], [], None, None
        if cc == "us":
            title = (d["bill_label"] + (" · " + d["bill_title"] if d.get("bill_title") else "")
                     if d.get("bill_label") else d.get("question")) or d["key"]
            chamber = chamber_of.get(d["chamber"])
            x = [["Question", " · ".join(t for t in (d.get("question"), d.get("amendment")) if t),
                  None, True]] + ([["Motion", d["motion"], None, True]] if d.get("motion") else []) \
                + [["Roll call", "{0} roll call {1} ({2}th Congress, session {3})".format(
                    chamber, d["roll"], d["congress"], d["session"]), d.get("url"), False]] \
                + ([["Bill", d["bill_label"], d["bill_url"], False]] if d.get("bill_url") else []) + x
            xt = [["present", d.get("present")], ["not voting", d.get("not_voting")]]
            y, n, ab, result, url = d.get("yeas"), d.get("nays"), None, d.get("result"), d.get("url")
        elif cc == "ie":
            title = d.get("title") or d.get("subject") or d["key"]
            house = chamber_of.get(d.get("house"), d.get("house") or "")
            chamber = house if not d.get("committee") else "{0} committee".format(house)
            group = d.get("subject")
            if d.get("committee"):
                xc = ["COMMITTEE"]
                x = [["Committee", "{0} (committee of the {1})".format(d["committee"], house), None,
                      True]] + x
            if d.get("amendment"):
                x = [["Amendment", d["amendment"], None, True]] + x
            if d.get("bill_url"):
                x.append(["Bill", d.get("bill_label") or d.get("bill_title") or "bill",
                          d["bill_url"], False])
            vk = "committee" if d.get("committee") else "plenary"
            y, n, ab, result, url = d.get("ta"), d.get("nil"), d.get("staon"), d.get("outcome"), d.get("url")
        else:
            title = d.get("title") or d.get("question") or d["key"]
            chamber = chamber_of.get(d["chamber"])
            x = ([["Question", d["question"], None, True]] if d.get("question") else []) \
                + ([["Motion", d["motion"], None, True]] if d.get("motion") else []) \
                + [["Division", "{0} division {1}".format(chamber, d.get("number")), d.get("url"),
                    False]] \
                + [["Bill", (bl.get("title") or bl["id"]), bl.get("url"), False]
                   for bl in d.get("bills") or []] + x
            xt = [["pairs", d.get("pairs")]]
            y, n, ab, result, url = d.get("ayes"), d.get("noes"), None, None, d.get("url")
        split = "; ".join("{0}: {1}".format(party(p) if p != "?" else "party not recorded",
                                            ", ".join("{0} {1}".format(c[k], WORDS[cc][k])
                                                      for k in c if c[k]))
                          for p, c in sorted((d.get("parties") or {}).items(),
                                             key=lambda pc: -sum(pc[1].values())))
        if split:
            # The party split as the record counts it, every member of the
            # chamber included (the table under it counts the members listed).
            x.append(["How the parties divided (the record)", split, None, False])
        divisions.append(_item(
            b, cc, len(members), key=d["key"], date=d["date"], title=title, group=group,
            takeaway=None, url=url, chamber=chamber, areas=d.get("areas") or [], y=y, n=n, ab=ab,
            result=result, codes=codes, against=d.get("against"), reading=reading,
            direction=direction, automatic=d.get("automatic"), x=x, xt=xt, xc=xc, vk=vk))
    # --- cards, sections ----------------------------------------------------------------
    cards = _cards(conn, cc, ids, [m[0] for m in members], today)
    five_ca = old.get("five_ca_areas") or []
    sections, msec, xrefs = [_sections_fca(cc != "au")], {}, []
    for i, m in enumerate(ms):
        mid = m["id"]
        c = cards.setdefault(str(i), {})
        sec = {}
        place = (old.get("placements") or {}).get(mid) or {}
        fca = _five_ca_section(place, five_ca, area_name)
        if fca["n"]:
            sec["fca"] = fca
            if not c.get("fca"):
                c["fca"] = [[it["b"], it["t"]] for it in fca["items"]]
        if not m.get("in_office"):
            c["stt"] = {"us": "not in office", "ie": "not sitting",
                        "au": "not a current member"}[cc]
        if cc == "us":
            c["ln"] = [["Bioguide", mid, "https://bioguide.congress.gov/search/bio/{0}".format(mid)]]
        elif cc == "ie":
            c["ln"] = [["Oireachtas profile", m.get("name") or mid,
                        "https://www.oireachtas.ie/en/members/member/{0}/".format(mid)]]
        elif m.get("phid"):
            c["ln"] = [["PHID", m["phid"],
                        "https://www.aph.gov.au/Senators_and_Members/Parliamentarian?MPID={0}".format(
                            m["phid"])]]
        if sec:
            msec[str(i)] = sec
    extra_notes = []
    if cc == "us":
        _us_sections(old, ms, cards, sections, msec, xrefs)
        heading, intro = ("How did your member of Congress vote?",
                          "Recorded votes in the House and the Senate on the issues we track, from "
                          "the Clerk's and the Senate's own roll calls, with each member's bills, "
                          "floor speeches, financial disclosures, caucus and committee seats on the "
                          "same ground. Find a member by name or state, or filter by chamber, state "
                          "and party.")
        store_note = ("Built from the Clerk of the House's and the Senate's roll-call records, "
                      "Congress.gov's bill status files (sponsors and cosponsors), GovInfo's "
                      "Congressional Record, the House Members' financial disclosure reports, the "
                      "Committee on House Administration's list of Congressional Member "
                      "Organizations and congress-legislators. The party split in each roll call's "
                      "details is the record's own count, every member included.")
        party_note = ("The party the Clerk's or the Senate's roll call names at the vote. "
                      "Independents (I) have no party line to break.")
    elif cc == "ie":
        _ie_sections(old, ms, cards, sections, msec, xrefs)
        heading, intro = ("How did your TD or senator vote?",
                          "Recorded divisions in the Dáil, the Seanad and their committees on the "
                          "issues we track, from the Oireachtas's own records, with each member's "
                          "Private Members' bills, parliamentary questions, declared interests and "
                          "speeches on the same ground. Find a member by name or constituency, or "
                          "filter by House, party, constituency and plenary or committee.")
        store_note = ("Built from the Houses of the Oireachtas Open Data (divisions, members, bills "
                      "and sponsors, parliamentary questions and debates) and the Register of "
                      "Members' Interests.")
        party_note = "The party the Oireachtas division record names at the vote."
        extra_notes.append(["Committee divisions", "Taken among a committee's members only, usually "
                            "on amendments at committee stage: a member with no position on one was "
                            "not on that committee. They are tagged COMMITTEE, can be filtered, and "
                            "are kept apart on a member's record."])
    else:
        _au_sections(old, ms, cards, sections, msec, xrefs)
        heading, intro = ("How did your MP or senator vote?",
                          "Recorded divisions in the House of Representatives and the Senate on the "
                          "issues we track, from Hansard, with each member's speeches, motions and "
                          "notices on the same ground. Find a member by name, electorate or state, "
                          "or filter by chamber, party and electorate or state.")
        store_note = ("Built from Hansard as OpenAustralia publishes it (divisions, speeches), the "
                      "Parliamentary Handbook (PHIDs) and the APH's bill pages.")
        party_note = "The party Hansard's division list names at the vote."
        extra_notes.append(["Pairs", "A pair is shown as a pair (Paired, side not published): "
                            "Hansard lists who was paired but not which side each partner was on, so "
                            "a pair is in no lobby, no tally and no verdict."])
    rd = old.get("readings") or {}
    file_counts = rd.get("file") or {}
    data = _page(cc, today, b, members, divisions, cards, extra={
        "ids": ids, "regions": regions,
        "region_label": {"us": "STATE", "ie": "CONSTITUENCY OR PANEL",
                         "au": "ELECTORATE OR STATE"}[cc],
        "sections": sections, "msec": msec, "xrefs": xrefs,
        "heading": heading, "intro": intro, "extra_notes": extra_notes,
        "store_note": store_note, "party_note": party_note,
        "readings": {k: file_counts.get(k, 0) for k in ("confirmed", "draft", "unread", "unplaceable")},
    })
    if cc == "ie":
        data["vote_kinds"] = [["plenary", "Plenary only", "Recorded votes on our ground (Dáil and Seanad)"],
                              ["committee", "Committee only", "Committee divisions on our ground"]]
        data["vote_kind_label"] = "WHERE"
    if cc == "us" and old.get("fd_notice"):
        data["fd_notice"] = old["fd_notice"]
    return data


VOTE_PARTY = {"us": "SELECT bioguide, party FROM us_votes WHERE division_key = ?",
              "ie": "SELECT member_code, party FROM ie_votes WHERE division_key = ?",
              "au": "SELECT person_id, party FROM au_votes WHERE division_key = ?"}


def _vote_parties(conn, cc, key):
    try:
        return {str(r[0]): r[1] for r in conn.execute(VOTE_PARTY[cc], (key,)) if r[1]}
    except sqlite3.OperationalError:
        return {}


def _us_sections(old, ms, cards, sections, msec, xrefs):
    sections += [
        {"id": "service", "h": "Length of service", "count": False, "before": True, "empty": None},
        {"id": "bills", "h": "Bills on our ground", "note":
            "Bills whose text or record matched an issue we track, newest first. A withdrawn "
            "cosponsorship is a public reversal and is shown as such.", "empty": "None."},
        {"id": "speeches", "h": "Floor speeches on our ground", "note":
            "The latest, from the Congressional Record. Speeches show activity, never direction.",
         "empty": "None recorded on our ground."},
        {"id": "fd", "h": "Financial disclosure", "note": old.get("fd_notice") or "", "strong": True,
         "empty": "No House annual report read for this Member yet.",
         "empty_ch": {"Senate": "Senators' reports are not read: the Senate's site requires accepting "
                                "its terms of use every session, which is not automated."}},
        {"id": "caucus", "h": "Caucus officer seats", "note":
            "From the Committee on House Administration's list of Congressional Member "
            "Organizations, which names each caucus's chairs and co-chairs, never its other "
            "members. A caucus is marked on our ground by its name only (our approved list), never "
            "by how its members vote: membership is not a stance.",
         "empty": "None listed: not a chair or co-chair of a caucus on the current CMO list.",
         "empty_ch": {"Senate": "None listed: the CMO list is the House's, and names a senator only "
                                "where one co-chairs a caucus."}},
        {"id": "committees", "h": "Committee and subcommittee seats", "note":
            "From congress-legislators. A committee is marked on our ground by its name only.",
         "empty": "None in the store for this member."},
    ]
    bill_ref = {}
    for bi, bl in enumerate(old.get("bills") or []):
        bill_ref[bi] = len(xrefs)
        xrefs.append({"t": "{0} {1}".format(bl["label"], bl.get("title") or "").strip(),
                      "u": bl.get("url"), "s": bl.get("law") or None})
    areas = old["areas"]
    for i, m in enumerate(ms):
        mid, sec = m["id"], msec.get(str(i), {})
        svc = (old.get("service") or {}).get(mid)
        if svc:
            sec["service"] = {"n": len(svc), "items": [{"t": re.sub(r"\*\*", "", ln)} for ln in svc]}
        rows = (old.get("member_bills") or {}).get(mid) or []
        if rows:
            items = []
            for bi, kind, date, wd in rows:
                bl = old["bills"][bi]
                it = {"r": bill_ref[bi], "d": date or None, "b": "Sponsored" if kind == "S" else "Cosponsored"}
                tags = []
                if wd:
                    tags.append(["WITHDREW " + wd, "warn"])
                dirn = bl.get("direction")
                if dirn:
                    v = dirn.get("sponsored") if kind == "S" else dirn.get("cosponsored")
                    if not wd and v:
                        tags.append(["FOR OUR SIDE (signed)" if v > 0 else "AGAINST OUR SIDE (signed)",
                                     "good" if v > 0 else "bad"])
                if tags:
                    it["tg"] = tags
                items.append(it)
            n_s = sum(1 for r in rows if r[1] == "S")
            n_w = sum(1 for r in rows if r[3])
            sec["bills"] = {"n": len(rows), "items": items,
                            "h": "Bills on our ground: {0} sponsored, {1} cosponsored{2}".format(
                                n_s, len(rows) - n_s, ", {0} withdrawn".format(n_w) if n_w else "")}
        sp = (old.get("speeches") or {}).get(mid)
        if sp:
            sec["speeches"] = {"n": sp["count"], "items": [
                {"d": s["date"], "t": s["title"], "u": s.get("url")} for s in sp["latest"]],
                "note": "The latest {0} of {1}, from the Congressional Record. Speeches show activity, "
                        "never direction.".format(len(sp["latest"]), sp["count"])}
        fd = (old.get("disclosures") or {}).get(mid)
        if fd:
            note = ("From the Member's annual report for {0}, filed with the Clerk of the House {1}: "
                    "the Member's own entries, verbatim (spouse's, dependent child's and joint "
                    "entries are never stored; transactions are not read).{2}".format(
                        fd.get("year") or "", fd.get("filed") or "",
                        " " + fd["note"] + "." if fd.get("note") else ""))
            sec["fd"] = {"n": len(fd["items"]), "note": note, "link": fd.get("url"),
                         "link_text": "The report (PDF)",
                         "items": [{"b": cat, "t": text, "s": detail or None}
                                   for cat, text, detail in fd["items"]]}
            c = cards.setdefault(str(i), {})
            if not c.get("int"):
                c["int"] = [len(fd["items"]), fd.get("url")]
        grp = (old.get("groups") or {}).get(mid)
        if grp:
            for slot, key in (("caucus", "caucus"), ("committees", "committees")):
                lst = grp.get(key) or []
                if not lst:
                    continue
                sec[slot] = {"n": len(lst), "items": [_group_item(g, areas) for g in lst]}
            c = cards.setdefault(str(i), {})
            if not c.get("com") and grp.get("committees"):
                c["com"] = [g[0] for g in grp["committees"]]
            if not c.get("grp") and grp.get("caucus"):
                c["grp"] = [g[0] for g in grp["caucus"]]
        if sec:
            msec[str(i)] = sec


def _group_item(g, areas):
    name, role, flag = g
    it = {"t": name, "s": role or None}
    if flag:
        it["b"] = name
        it["t"] = ""
        it["tg"] = [["ON OUR GROUND", "good"]]
        it["s"] = "{0}{1}: {2}".format(("(" + role + ") ") if role else "",
                                        ", ".join(areas.get(str(a), str(a)) for a in flag[0]), flag[1])
    return it


def _ie_sections(old, ms, cards, sections, msec, xrefs):
    sections += [
        {"id": "bills", "h": "Private Members' bills on our ground", "note":
            "Bills the member sponsored whose text or record matched an issue we track, newest "
            "first. Government bills are sponsored by a minister's office and are not listed.",
         "empty": "None."},
        {"id": "questions", "h": "Parliamentary questions on our ground", "note":
            "The latest: the subject, the office asked and a one-line takeaway. The question and "
            "answer are on the Oireachtas record.", "empty": "None recorded on our ground."},
        {"id": "interests", "h": "Declared interests", "note":
            "From the Register of Members' Interests (Ethics in Public Office Acts): the member's "
            "own entries, verbatim. Entries naming a spouse or relative are never stored.",
         "empty": "Nothing declared, or not matched to this member, in the latest register read."},
        {"id": "speeches", "h": "Speeches on our ground", "note":
            "The latest, from the Oireachtas debates. Speeches show activity, never direction.",
         "empty": "None recorded on our ground."},
    ]
    bill_ref = {}
    for bi, bl in enumerate(old.get("bills") or []):
        bill_ref[bi] = len(xrefs)
        xrefs.append({"t": bl.get("title") or bl["label"], "u": bl.get("url"),
                      "s": ", ".join(x for x in (bl["label"], bl.get("act") or bl.get("stage")) if x)})
    for i, m in enumerate(ms):
        mid, sec = m["id"], msec.get(str(i), {})
        rows = (old.get("member_bills") or {}).get(mid) or []
        if rows:
            items = []
            for bi, kind, date in rows:
                bl = old["bills"][bi]
                it = {"r": bill_ref[bi], "d": date or None,
                      "b": "Sponsored" if kind == "P" else "Co-sponsored"}
                dirn = bl.get("direction")
                if dirn and dirn.get("sponsored"):
                    v = dirn["sponsored"]
                    it["tg"] = [["FOR OUR SIDE (signed)" if v > 0 else "AGAINST OUR SIDE (signed)",
                                 "good" if v > 0 else "bad"]]
                items.append(it)
            sec["bills"] = {"n": len(rows), "items": items}
        qs = (old.get("questions") or {}).get(mid)
        if qs:
            sec["questions"] = {"n": qs["count"], "note": "The latest {0} of {1}: the subject, the office "
                                "asked and a one-line takeaway. The question and answer are on the "
                                "Oireachtas record.".format(len(qs["latest"]), qs["count"]),
                                "items": [{"d": q["date"], "t": q.get("heading") or q.get("ref") or "Question",
                                           "u": q.get("url"),
                                           "s": " · ".join(x for x in (
                                               q.get("type"), "to the " + q["to"] if q.get("to") else None,
                                               q.get("takeaway")) if x) or None}
                                          for q in qs["latest"]]}
        ints = (old.get("interests") or {}).get(mid)
        if ints:
            period = (ints.get("period") or [None])[0]
            sec["interests"] = {"n": len(ints["items"]), "link": ints.get("url"), "link_text": "The register",
                                "note": "From the Register of Members' Interests for {0} (Ethics in Public "
                                        "Office Acts), published {1}: the member's own entries, verbatim. "
                                        "Entries naming a spouse or relative are never stored.".format(
                                            (period or "")[:4] or "the year", ints.get("declared") or "?"),
                                "items": [{"b": cat, "t": text, "s": note or None}
                                          for cat, text, note in ints["items"]]}
            c = cards.setdefault(str(i), {})
            if not c.get("int"):
                c["int"] = [len(ints["items"]), ints.get("url")]
        sp = (old.get("speeches") or {}).get(mid)
        if sp:
            sec["speeches"] = {"n": sp["count"], "note": "The latest {0} of {1}, from the Oireachtas "
                               "debates. Speeches show activity, never direction.".format(
                                   len(sp["latest"]), sp["count"]),
                               "items": [{"d": s["date"], "t": s["title"], "u": s.get("url"),
                                          "s": s.get("where")} for s in sp["latest"]]}
        if sec:
            msec[str(i)] = sec


AU_KIND = {"speech": "speeches", "motion": "motions moved", "notice": "notices given"}


def _au_sections(old, ms, cards, sections, msec, xrefs):
    sections.append({"id": "speeches", "h": "Speeches, motions and notices on our ground", "note":
                     "From Hansard. They show activity, never direction.",
                     "empty": "None recorded on our ground."})
    for i, m in enumerate(ms):
        sp = (old.get("speeches") or {}).get(m["id"])
        if not sp:
            continue
        kinds = ", ".join("{0}: {1}".format(AU_KIND.get(k, k), n) for k, n in sp["kinds"].items())
        msec.setdefault(str(i), {})["speeches"] = {
            "n": sp["count"], "note": "{0}. The latest {1}, from Hansard. They show activity, never "
                                      "direction.".format(kinds, len(sp["latest"])),
            "items": [{"d": s["date"], "t": s["title"], "u": s.get("url"),
                       "s": "{0} · {1}".format(s.get("kind") or "", CHAMBER["au"].get(s.get("chamber"), ""))}
                      for s in sp["latest"]]}


def _de(conn, today, config_dir, stance_path=None):
    old = de_data(conn, config_dir, _area_names(), today, stance_path)
    if old is None:
        raise RuntimeError("de-votes: the Bundestag roster has never been checked "
                           "(tools/de_profiles.py --roster)")
    b = _Builder("de")
    ms = old["members"]
    index = {m["id"]: i for i, m in enumerate(ms)}
    members = [[m["name"], m["party"], "Bundestag",
                ("Wahlkreis " if m["constituency"] else "") + (m["seat"] or "") if m["seat"] else "",
                True, False, None] for m in ms]
    ids = [str(m["id"]) for m in ms]
    divisions = []
    for d in old["divisions"]:
        codes = [(index[pid], code, party) for pid, party, code in d["positions"] if pid in index]
        signed = [r for r in d["readings"] if r["status"] == "confirmed"]
        unpl = [r for r in d["readings"] if r["status"] == "unplaceable"]
        if signed:
            r0 = next((r for r in signed if _side_of(r.get("ja"), r.get("nein"))), signed[0])
            reading = {"state": "confirmed", "by": r0.get("by") or "the reading in config/de_stance.yaml",
                       "on": str(r0["on"]) if r0.get("on") else None, "yea": r0.get("ja"),
                       "nay": r0.get("nein")}
            direction = {"yea": r0.get("ja"), "nay": r0.get("nein")}
        elif unpl:
            reading = {"state": NEVER_PLACEABLE, "note": unpl[0].get("reason") or None}
            direction = None
        elif any(r["status"] == "draft" for r in d["readings"]):
            reading, direction = {"state": DRAFT}, None
        else:
            reading, direction = {"state": UNREAD}, None
        x, xc = [], []
        if any(r.get("free_vote") for r in signed):
            xc.append("FREE VOTE")
        xc.append(d["term"].upper())
        area_names = old["areas"]
        for r in signed:
            area = area_names.get(str(r["area"]), str(r["area"]))
            col = lambda v: {2: "++", 1: "+", 0: "0", -1: "-", -2: "--"}.get(v)    # noqa: E731
            x.append(["Signed reading, " + area, "Ja {0} · Nein {1}{2}".format(
                col(r.get("ja")) or "no direction", col(r.get("nein")) or "no direction",
                " · free vote" if r.get("free_vote") else ""), None, False])
            for lab, key in (("Ja", "why_ja"), ("Nein", "why_nein")):
                if r.get(key):
                    x.append(["A {0} vote ({1})".format(lab, area), r[key], None, True])
        if unpl:
            x.append(["No direction", unpl[0].get("reason") or "never placeable", None, True])
        if d["doc"]:
            x.append(["Drucksache", d["label"] or "the printed paper", d["doc"], False])
        split = "; ".join("{0}: {1}".format(p, ", ".join("{0} {1}".format(c[k], WORDS["de"][k])
                                                       for k in ("J", "N", "E", "X") if c[k]))
                          for p, c in sorted(d["split"].items(), key=lambda pc: -sum(pc[1].values())))
        if split:
            x.append(["How the Fraktionen divided (every member, the record)", split, None, False])
        result = {1: "Accepted", 0: "Rejected"}.get(d["accepted"])
        divisions.append(_item(
            b, "de", len(members), key=d["id"], date=d["date"], title=d["title"],
            group=d["label"] if d["label"] and d["label"] != d["title"] else None,
            takeaway=_clean(d["why"]), url=d["doc"] or None, chamber="Bundestag", areas=d["areas"],
            y=d["yes"], n=d["no"], ab=d["abstain"], result=result, codes=codes,
            against=[], reading=reading, direction=direction, automatic=d.get("automatic"),
            x=x, xt=[["not voting", d["absent"]]], xc=xc))
    cards = _cards(conn, "de", ids, [m[0] for m in members], today)
    for i, m in enumerate(ms):
        if m.get("profile"):
            cards.setdefault(str(i), {})["ln"] = [["abgeordnetenwatch profile", m["name"], m["profile"]]]
    c = old["counts"]
    return _page("de", today, b, members, divisions, cards, extra={
        "ids": ids, "ab_label": "Enthaltung",
        "heading": "How did your MdB vote?",
        "intro": "Recorded votes (namentliche Abstimmungen) in the Bundestag on the issues we track, "
                 "for every sitting member of the 21st Bundestag, including votes they cast in "
                 "earlier terms. Bundestag votes are usually whipped by the Fraktion; a free vote is "
                 "marked. Find a member by name, Fraktion or Wahlkreis.",
        "store_note": "Built from abgeordnetenwatch.de's record of the Bundestag's roll-call votes. "
                      "Titles are the Bundestag's own, in German.",
        "party_note": "The Fraktion of the mandate the vote was cast under. Votes from earlier "
                      "terms are matched to the sitting member by name and party family "
                      "(tools/de_5ca.py's bridge), as on the 5CA sheets.",
        "extra_notes": [["Reading states", "Each division's reading is confirmed (signed in "
                         "config/de_stance.yaml), never placeable (signed as placing nobody, with its "
                         "reason), draft (written, not signed) or unread. Only a confirmed reading "
                         "values a lobby; one that values one lobby only marks that lobby only. This "
                         "week: {0} confirmed, {1} never placeable, {2} draft, {3} unread.".format(
                             c["signed"], c["unplaceable"], c["draft"], c["unread"])],
                        ["Whipped votes", "A whipped vote is the Fraktion's line as much as the "
                         "member's."]],
        "readings": {"confirmed": c["signed"], "draft": c["draft"], "unread": c["unread"],
                     "unplaceable": c["unplaceable"]},
        "de_states": c,
    })


def _page(cc, today, b, members, divisions, cards, extra):
    labels = LABELS[cc]
    data = {
        "cc": cc, "name": mp.country_name(cc), "today": today, "basis": "at_vote",
        "party_note": "", "store_note": "", "labels": list(labels),
        "members": members, "words": b.words.items, "groups": b.groups.items,
        "bases": b.bases.items, "bases_short": [mp.short_basis(x) for x in b.bases.items],
        "derived_bases": [], "service_note": None, "divisions": divisions,
        "total": len(divisions), "shown": len(divisions), "counts": b.counts, "watched_total": 0,
        "latest": max((d["d"] or "" for d in divisions), default="") or None,
        "chambers": sorted({d["c"] for d in divisions if d["c"]}),
        "watchlist_size": 0, "area_labels": {str(k): v for k, v in ce.AREA_LABELS.items()},
        "attribution": None, "cards": {k: v for k, v in cards.items() if v},
    }
    data.update(extra)
    data["_keys"] = data.get("ids") or []
    # Each member card opens the member's Politician Profile (9 November 2026:
    # Chris, src/country_politicians.py), as on every other country's page.
    try:
        from src import country_politicians as cpol
        cards = data["cards"]
        for i, key in enumerate(data["_keys"]):
            row = members[i] if i < len(members) else None
            if row and not row[5]:
                cards.setdefault(str(i), {})["pf"] = cpol.profile_url(cc, row[2], key)
    except Exception:                                       # noqa: BLE001
        pass
    return data


@run_cache.cached("older_vote_pages.build", row_factory=sqlite3.Row)
def build(conn, cc, today, config_dir=None, stance_path=None):
    """One older edition's vote page data, in src/country_votes.build's shape
    plus the template's generic sections. Read-only."""
    if cc not in ADAPTED:
        raise ValueError("no adapted vote page for: " + cc)
    conn.row_factory = sqlite3.Row
    today = today or datetime.date.today().isoformat()
    if cc == "de":
        return _de(conn, today, config_dir, stance_path)
    return _us_like(conn, cc, today, config_dir, stance_path)


def field_inventory(data):
    """{field: count} of what a built page carries, for the build log and the
    per-country tests: every field the old pages showed has a name here."""
    msec = data.get("msec") or {}
    sec = {}
    for per in msec.values():
        for k, v in per.items():
            sec[k] = sec.get(k, 0) + 1
    cards = data.get("cards") or {}
    return {
        "members": len(data["members"]), "divisions": len(data["divisions"]),
        "positions": sum(len(d["p"]) for d in data["divisions"]),
        "verdicts": sum(1 for d in data["divisions"] if d.get("v")),
        "detail_lines": sum(len(d.get("x") or []) for d in data["divisions"]),
        "card_lines": sum(1 for c in cards.values() if c.get("ln")),
        **{"section_" + k: n for k, n in sorted(sec.items())},
    }
