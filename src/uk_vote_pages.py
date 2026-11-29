"""Westminster and the devolved chambers on the shared vote page
(templates/country-votes.html, src/country_votes.py).

    from src import uk_vote_pages as uvp
    data = uvp.build(conn, "uk", today)       # Commons and Lords
    data = uvp.build(conn, "sp", today)       # Holyrood ("sd" the Senedd, "ni" the Assembly)
    page = country_votes.render_page(data)

THE OLD PARTNER VOTE TRACKERS ARE GONE (23 October 2026: Chris, "Remove the
partner vote trackers. The old pages should fall away."). mp-votes.html
(tools/make_vote_tracker.py), msp-votes.html (tools/make_msp_votes.py),
ms-votes.html and mla-votes.html (tools/make_devolved_votes.py) and the old
eu-votes.html (tools/make_eu_tracker.py) printed verdicts only from signed
readings. Each UK chamber now has a page on the template every country uses,
with the Mac Mini's AUTOMATIC verdicts as the fallback for an unsigned vote,
labelled "AUTOMATIC VERDICT, NOT SIGNED OFF" wherever they show (src/
vote_verdicts.py, PR #385). The EU's page is built by src/country_votes.build
like every other country's. The removed addresses are not redirected: they
404 (the coordinator's instruction of the same day).

  uk-votes.html   Westminster: every Commons and Lords division in the ledger
                  (mp_events, kind 'vote', ref div:<c|l|h><id>:<aye|no>) on an
                  area of our ground (migration, area 11, hidden as everywhere).
                  The party shown is the member's party on the day from the
                  Members API's dated party spells (member_party), else the
                  member list's, labelled as listed (X6). Tallies are the
                  recorded positions counted (the ledger holds no tally row),
                  and the page says so.
  sp-votes.html   Holyrood: sp_divisions and sp_votes (the party is the one
                  the API stamps on the vote row: at the vote).
  sd-votes.html   the Senedd: sd_divisions and sd_votes (party as listed in
                  sd_members, matched by name, X6).
  ni-votes.html   the NI Assembly: ni_divisions and ni_votes (party as listed
                  in ni_members, X6).

Divisions and positions for the devolved chambers come from the same reader
the verdicts use (vote_verdicts.devolved_sources), so a page and its verdicts
can never disagree on what a division is. READINGS: a devolved division is
CONFIRMED by its votes file (signed_off with our_side) or its stance file, as
vote_verdicts.DevolvedSource.status reads them; a Westminster division by
config/vote_tracker.yaml (signed_off with our_side). Meaning lines written by
hand (meaning_aye / meaning_no, meaning_for / meaning_against) are shown as
the vote's takeaway.

Read-only on the store and the config; fetches nothing; no AI call.
"""

from __future__ import annotations

import json
import os
import re
import sqlite3

from src import country_edition as ce
from src import country_votes as cv
from src import member_profiles as mp

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONFIG = os.path.join(ROOT, "config")
CODES = ("uk", "sp", "sd", "ni")
NAMES = {"uk": "Westminster", "sp": "the Scottish Parliament", "sd": "the Senedd",
         "ni": "the Northern Ireland Assembly"}
LABELS = {"uk": ("Aye", "No"), "sp": ("Yes", "No"), "sd": ("For", "Against"), "ni": ("Aye", "No")}
ATTRIBUTION = {
    "uk": "Contains Parliamentary information licensed under the Open Parliament Licence v3.0.",
    "sp": "Contains information from the Scottish Parliament, licensed under the Scottish "
          "Parliament Copyright Licence (Open Government Licence terms).",
    "sd": "Contains Senedd information licensed under the Open Government Licence v3.0.",
    "ni": "Contains Northern Ireland Assembly information licensed under the Open Government "
          "Licence v3.0.",
}
# The meaning lines a person wrote, per chamber: (file, section, key field, Yes line, No line).
MEANINGS = {
    "sp": ("holyrood_votes.yaml", "key", "meaning_for", "meaning_against"),
    "sd": ("senedd_votes.yaml", "key", "meaning_for", "meaning_against"),
    "ni": ("nia_votes.yaml", "key", "meaning_aye", "meaning_no"),
}
UK_WORDS = {("c", "aye"): "Aye", ("c", "no"): "No", ("h", "aye"): "Aye", ("h", "no"): "No",
            ("l", "aye"): "Content", ("l", "no"): "Not content"}
UK_SIDE = {"aye": "yea", "content": "yea", "no": "nay", "not content": "nay"}
UK_CHAMBER = {"c": "House of Commons", "h": "House of Commons", "l": "House of Lords"}
UK_URL = {"c": "https://votes.parliament.uk/Votes/Commons/Division/{0}",
          "l": "https://votes.parliament.uk/Votes/Lords/Division/{0}"}
_UK_REF = re.compile(r"^div:([clh])(\d+):(aye|no)$")


def page_name(code):
    return "{0}-votes.html".format(code)


def _yaml(path):
    try:
        import yaml
        with open(path, encoding="utf-8") as handle:
            return yaml.safe_load(handle) or {}
    except (OSError, ValueError):
        return {}
    except Exception:              # a malformed file names nothing
        return {}


def _areas(raw):
    return [a for a in ce.areas_of(raw) if a not in ce.HIDDEN_AREAS]


def _rows(conn, sql, params=()):
    try:
        return [dict(r) for r in conn.execute(sql, params)]
    except sqlite3.OperationalError:
        return []


# --- Westminster ---------------------------------------------------------------------

def uk_key(entry):
    """The ledger key of a config/vote_tracker.yaml division: 'c1877',
    'l2390', 'h1591' (src/trackerledger.division_key)."""
    from src.trackerledger import division_key
    house = division_key(entry)
    return "{0}{1}".format({"hansard": "h", "lords": "l"}.get(house, "c"), entry.get("id"))


def uk_config(config_dir=None):
    """{ledger key: entry} of config/vote_tracker.yaml's divisions."""
    got = _yaml(os.path.join(config_dir or CONFIG, "vote_tracker.yaml"))
    out = {}
    for d in got.get("divisions") or []:
        if isinstance(d, dict) and d.get("id") is not None:
            if "meaning_no" not in d and False in d:
                d["meaning_no"] = d.pop(False)
            out[uk_key(d)] = d
    return out


def _uk_divisions(conn):
    """[{key, house, id, date, title, areas, positions: [(member_id, word)]}] from mp_events."""
    divs = {}
    for r in _rows(conn, "SELECT member_id, date, ref, line, areas FROM mp_events WHERE kind = 'vote'"):
        m = _UK_REF.match(str(r.get("ref") or ""))
        if not m:
            continue
        house, num, lobby = m.groups()
        key = house + num
        d = divs.setdefault(key, {"key": key, "house": house, "id": num, "date": None,
                                  "title": None, "areas": set(), "positions": {}})
        if r.get("date") and (d["date"] is None or r["date"] < d["date"]):
            d["date"] = str(r["date"])[:10]
        if not d["title"] and r.get("line"):
            d["title"] = re.sub(r"^Voted (Aye|No|Content|Not content):\s*", "", ce.clean(r["line"]) or "")
        d["areas"].update(ce.areas_of(r.get("areas")))
        d["positions"][str(r["member_id"])] = UK_WORDS[(house, lobby)]
    out = []
    for d in divs.values():
        d["areas"] = sorted(a for a in d["areas"] if a not in ce.HIDDEN_AREAS)
        if d["areas"]:
            out.append(d)
    return out


def _uk_members(conn):
    rows = _rows(conn, "SELECT id, name, party, seat, house, current_mp, current_peer FROM members")
    members = {}
    for r in rows:
        current = r.get("current_mp") if r.get("house") == "Commons" else r.get("current_peer")
        members[str(r["id"])] = mp.Member(str(r["id"]), ce.clean(r.get("name")) or str(r["id"]),
                                          party=ce.clean(r.get("party")) or None,
                                          chamber=ce.clean(r.get("house")) or None,
                                          region=ce.clean(r.get("seat")) or None,
                                          current=None if current is None else bool(current))
    spells = {}
    for r in _rows(conn, "SELECT member_id, party, started, ended FROM member_party"):
        spells.setdefault(str(r["member_id"]), []).append(
            (ce.clean(r["party"]), str(r["started"])[:10], str(r["ended"])[:10] if r.get("ended") else None))
    return members, spells


def _party_on(spells, member, date):
    """(party, basis): the dated spell covering the day, else the list's party (X6)."""
    for party, start, end in spells.get(member.key, ()):
        if date and start <= date and (end is None or date <= end):
            return party, mp.SPELL_ON_DAY
    return member.party, mp.AS_LISTED if member.party else None


# --- the devolved chambers -------------------------------------------------------------

def _devolved_members(conn, code):
    sql = {
        # "Dunbar, Jackie" with preferred name "Jackie": the member is Jackie Dunbar
        # (23 October 2026: the page and the profiles printed "Jackie" alone).
        "sp": "SELECT person_id, CASE WHEN instr(name, ', ') > 0 THEN COALESCE(preferred_name, substr(name, instr(name, ', ') + 2)) "
              "|| ' ' || substr(name, 1, instr(name, ', ') - 1) ELSE COALESCE(preferred_name, name) END, party, constituency, "
              "is_current FROM sp_members",
        "sd": "SELECT person_id, name, party, post, CASE WHEN end_date IS NULL THEN 1 ELSE 0 END FROM sd_members",
        "ni": "SELECT person_id, COALESCE(display_name, name), party, constituency, NULL FROM ni_members",
    }[code]
    chamber = NAMES[code].replace("the ", "", 1)
    out = []
    for r in _rows(conn, sql):
        r = list(r.values())
        out.append(mp.Member(str(r[0]), ce.clean(r[1]) or str(r[0]), party=ce.clean(r[2]) or None,
                             chamber=chamber, region=ce.clean(r[3]) or None,
                             current=None if r[4] is None else bool(r[4])))
    return out


def _meanings(code, config_dir=None):
    if code == "uk":
        return {k: (e.get("meaning_aye"), e.get("meaning_no")) for k, e in uk_config(config_dir).items()}
    fname, field, yes, no = MEANINGS[code]
    got = _yaml(os.path.join(config_dir or CONFIG, fname))
    out = {}
    for d in got.get("divisions") or []:
        if not isinstance(d, dict) or not d.get(field):
            continue
        if no == "meaning_no" and no not in d and False in d:
            d[no] = d.pop(False)
        out[str(d[field])] = (d.get(yes), d.get(no))
    return out


def _takeaway(code, pair):
    yes, no = (ce.clean(x) or None for x in (pair or (None, None)))
    if not (yes or no):
        return None
    lab = LABELS[code]
    return " ".join(x for x in ("{0}: {1}".format(lab[0], yes) if yes else "",
                                "{0}: {1}".format(lab[1], no) if no else "") if x)


# --- the page's data ------------------------------------------------------------------

def _verdicts(conn, code, config_dir=None):
    from src import vote_verdicts as vv
    try:
        return vv.uk_combined(conn) if code == "uk" else vv.combined(conn, code, config_dir)
    except Exception:              # a verdict problem never costs a vote page
        return {}


def _uk_reading(entry):
    if not entry:
        return {"state": cv.NOT_DRAFTED}
    side = str(entry.get("our_side") or "").lower()
    if entry.get("signed_off") and side in ("aye", "no"):
        return {"state": "confirmed", "by": "the sign-off in config/vote_tracker.yaml", "on": None,
                "yea": 2 if side == "aye" else -2, "nay": -2 if side == "aye" else 2}
    if entry.get("signed_off") and side == "unscored":      # followed, never scored
        return {"state": cv.EVIDENCE_ONLY}
    return {"state": cv.AWAITING}


def _devolved_reading(src, entry):
    st = src.status(entry) if entry else "none"
    if st == "none":
        return {"state": cv.NOT_DRAFTED}
    if st == "unplaceable":
        return {"state": cv.EVIDENCE_ONLY}
    if st != "confirmed":
        return {"state": cv.AWAITING}
    by = ce.clean(entry.get("confirmed_by")) or (
        "the sign-off in config/{0}".format(src.votes_file) if entry.get("_from") == "votes"
        else "the stance file config/{0}".format(src.stance_file))
    yea, nay = src.values(entry)
    return {"state": "confirmed", "by": by, "on": str(entry["confirmed_on"]) if entry.get("confirmed_on")
            else None, "yea": yea, "nay": nay}


def build(conn, code, today, config_dir=None, max_divisions=cv.MAX_DIVISIONS):
    """One chamber's vote page data, in src/country_votes.build's shape. Read-only."""
    from src import vote_verdicts as vv
    if code not in CODES:
        raise ValueError("no UK vote page for: " + code)
    conn.row_factory = sqlite3.Row
    meanings = _meanings(code, config_dir)
    verdicts = _verdicts(conn, code, config_dir)
    if code == "uk":
        members, spells = _uk_members(conn)
        ros = mp.Roster(list(members.values()))
        divs = _uk_divisions(conn)
        cfg = uk_config(config_dir)
        side = lambda w: UK_SIDE.get((w or "").strip().lower())          # noqa: E731
        entries = cfg
        readings = {"confirmed": sum(1 for e in cfg.values() if _uk_reading(e)["state"] == "confirmed"),
                    "draft": 0, "unread": sum(1 for e in cfg.values() if _uk_reading(e)["state"] == cv.AWAITING),
                    "unplaceable": 0}
        src = None
    else:
        src = vv.devolved_sources()[code]
        src.prepare(conn)
        ros = mp.Roster(_devolved_members(conn, code))
        spells = {}
        entries = src.entries(config_dir)
        divs = []
        for r in src.divisions(conn):
            areas = _areas(r.get("areas"))
            e = entries.get(str(r["key"])) or {}
            if e.get("_from") == "votes" and e.get("placeable") is False:
                continue           # `not_ours` in the votes file strikes it from the page, as before
            if areas:
                divs.append(dict(r, areas=areas, title=ce.clean(r.get("question") or r.get("subject"))))
        side = src.side
        readings = {k: sum(1 for e in entries.values() if src.status(e) == k)
                    for k in ("confirmed", "draft", "unread", "unplaceable")}
    divs.sort(key=lambda d: (d.get("date") or "", str(d["key"])), reverse=True)
    total = len(divs)
    tallies = uk_tallies() if code == "uk" else {}
    idx_members, words, groups, bases = cv._Index(), cv._Index(), cv._Index(), cv._Index()
    member_rows, divisions = {}, []
    counts = {"recorded": 0, "derived": 0, "as_listed": 0, "awaiting": 0, "confirmed": 0,
              "verdict_auto": 0, "verdict_signed": 0}
    for d in divs[:max_divisions]:
        key = str(d["key"])
        if code == "uk":
            raw = [{"member_id": mid, "name": None, "party": None, "position": w}
                   for mid, w in sorted(d["positions"].items())]
        else:
            raw = src.positions(conn, key)
        pos, rows = [], []
        for p in raw:
            m = ros.resolve(p.get("member_id"), p.get("name"))
            if m is None:
                continue
            if code == "uk":
                party, basis = _party_on(spells, m, d["date"])
            elif code == "sp" and p.get("party"):      # stamped on the vote row by the API
                party, basis = ce.clean(p["party"]), mp.AT_VOTE
            else:
                party, basis = m.party, (mp.AS_LISTED if m.party else None)
            word = ce.clean(p.get("position")) or "(no position recorded)"
            if m.key not in member_rows:
                member_rows[m.key] = idx_members(m.key)
            mi = member_rows[m.key]
            counts["recorded" if cv.at_vote_basis(basis) else "as_listed"] += 1
            pos.append([mi, words(word), groups(party or ""), bases(basis or "")])
            rows.append((mi, party or "", word, basis))
        if code == "uk":
            reading = _uk_reading(entries.get(key))
            house = d["house"]
            url = UK_URL[house].format(d["id"]) if house in UK_URL else None
            chamber = UK_CHAMBER[house]
            y, n = tallies.get(key, (None, None))
            ab = None
            result = None if y is None or n is None else ("Passed" if y > n else "Rejected")
        else:
            reading = _devolved_reading(src, entries.get(key))
            url, chamber = None, d.get("chamber")
            y, n, ab, result = (cv._int(d.get("yes")), cv._int(d.get("no")), cv._int(d.get("abstain")),
                                ce.clean(d.get("result")) or None)
        verdict = cv.verdict_of(verdicts.get(key))
        wu, wa, pw, pa = cv.with_us_marks(code, rows, verdicts.get(key), groups, side=side)
        if verdict:
            counts["verdict_auto" if verdict["auto"] else "verdict_signed"] += 1
        if reading["state"] == "confirmed":
            counts["confirmed"] += 1
        elif reading["state"] == cv.AWAITING:
            counts["awaiting"] += 1
        divisions.append({
            "k": key, "d": d.get("date"), "t": d.get("title") or key, "g": None,
            "tk": _takeaway(code, meanings.get(key) or meanings.get(str(d.get("reference") or ""))),
            "u": url, "c": chamber, "a": d["areas"], "w": False, "tier": cv._int(d.get("tier")),
            "y": y, "n": n, "ab": ab, "r": result, "p": pos, "rb": cv.rebels(code, rows, side=side),
            "reading": reading, "v": verdict, "wu": wu, "wa": wa, "pw": pw, "pa": pa})
    by_key = {v: k for k, v in member_rows.items()}
    member_list = []
    for i in range(len(idx_members.items)):
        m = ros.by_key[by_key[i]]
        member_list.append([m.shown, m.party or "", m.chamber or "", m.region or "",
                            None if m.current is None else bool(m.current), bool(m.stub), None])
    party_note = {
        "uk": "The party shown at a vote is the member's party on that day, from the Members "
              "API's dated party history; where the history does not cover the day, the party "
              "the member list gives today, as listed, not party at the vote (X6).",
        "sp": "The party the Scottish Parliament's own vote record stamps on each MSP's vote: "
              "party at the vote.",
        "sd": "The Senedd's Record names no party at a vote: the party shown is the member's "
              "party as listed, not party at the vote (X6).",
        "ni": "The Assembly's division lists name no party: the party shown is the member's party "
              "as listed, not party at the vote (X6).",
    }[code]
    store_note = {
        "uk": "Every Commons and Lords division in the monitor's ledger on an area of our ground, "
              "newest first. The ledger holds each member's lobby, not the House's tally row, so "
              "the tally shown is the recorded positions counted (tellers are not in the ledger). "
              "A Lords member's vote is Content or Not content.",
    }.get(code, "Every division in the store on an area of our ground, newest first, with the "
                "chamber's own tally and result where it publishes them.")
    return {
        "cc": code, "name": NAMES[code], "today": today,
        "basis": "at_vote" if code == "sp" else "as_listed",
        "party_note": party_note, "store_note": store_note, "labels": list(LABELS[code]),
        "members": member_list, "words": words.items, "groups": groups.items,
        "bases": bases.items, "bases_short": [mp.short_basis(b) for b in bases.items],
        "derived_bases": [], "service_note": None, "divisions": divisions,
        "total": total, "shown": len(divisions), "counts": counts, "watched_total": 0,
        "latest": divs[0].get("date") if divs else None,
        "chambers": sorted({d["c"] for d in divisions if d["c"]}),
        "readings": readings, "watchlist_size": 0,
        "area_labels": ce.page_area_labels("uk"),
        "attribution": ATTRIBUTION[code],
        # The devolved members' cards carry their photos (23 October 2026: Chris,
        # 'Find me profile images for MLAs, MSs and MSPs'): src/member_photos.py
        # collects them under the page's own code ('sp', 'sd', 'ni') by the
        # store's person_id, the key this page's members carry.
        "cards": {} if code == "uk" else _devolved_cards(conn, code, by_key, ros, today),
        "photo_credit": None if code == "uk" else _photo_credit(code),
        # The member keys (store ids), aligned with "members", for the Politician
        # Profiles (src/politicians.py, 23 October 2026); never rendered
        # (render_page drops every "_" key).
        "_keys": [by_key[i] for i in range(len(idx_members.items))],
    }


def _division_paths(raw_dir, patterns):
    """{pattern: sorted paths of data/raw/<day>/<pattern>} from one listing of
    each day folder (glob listed every folder again for each pattern)."""
    import fnmatch
    out = {p: [] for p in patterns}
    try:
        days = sorted(d for d in os.listdir(raw_dir) if not d.startswith("."))
    except OSError:
        return out
    for day in days:
        folder = os.path.join(raw_dir, day)
        try:
            names = os.listdir(folder)
        except OSError:
            continue
        for name in names:
            if name.startswith("."):
                continue
            for p in patterns:
                if fnmatch.fnmatchcase(name, p):
                    out[p].append(os.path.join(folder, name))
    for p in patterns:
        out[p].sort()
    return out


_TALLIES = ("division_cdetail-*.json.gz", "c", "DivisionId", "AyeCount", "NoCount"), \
    ("division_ldetail-*.json.gz", "l", "divisionId", "authoritativeContentCount", "authoritativeNotContentCount"), \
    ("hansard-division_hdetail-*.json.gz", "h", "Id", "AyesCount", "NoesCount")
_TELLERS = {
    "division_cdetail-*.json.gz": (("AyeTellers", "MemberId", "Aye"), ("NoTellers", "MemberId", "No")),
    "division_ldetail-*.json.gz": (("contentTellers", "memberId", "Content"),
                                   ("notContentTellers", "memberId", "Not content")),
}
# ONE READ OF THE DIVISION FILES PER PROCESS (29 November 2026, Chris: "Do all
# five" of the deploy speed-ups): the tallies and the tellers each globbed
# every day folder of the raw archive, five listings of about a million files,
# and read the Commons and Lords files twice, 44 s of the profiles' build; the
# four chamber pages asked again. Kept per archive folder while its division
# files (names, sizes, times) are unchanged.
_FACTS = {}


def _division_facts(raw_dir):
    import gzip
    raw_dir = os.path.abspath(raw_dir)
    paths = _division_paths(raw_dir, [t[0] for t in _TALLIES])
    sig = []
    for p in sorted(paths):
        for path in paths[p]:
            try:
                st = os.stat(path)
            except OSError:
                continue
            sig.append((path, st.st_size, st.st_mtime_ns))
    sig = tuple(sig)
    hit = _FACTS.get(raw_dir)
    if hit and hit[0] == sig:
        return hit[1], hit[2]
    tallies, tellers = {}, {}
    for pattern, prefix, id_key, aye_key, no_key in _TALLIES:
        sides = _TELLERS.get(pattern)
        for path in paths[pattern]:
            try:
                with gzip.open(path, "rb") as handle:
                    got = json.loads(handle.read().decode("utf-8"))
            except Exception:                               # noqa: BLE001
                continue
            if got.get(id_key) and got.get(aye_key) is not None and got.get(no_key) is not None:
                tallies["{0}{1}".format(prefix, got[id_key])] = (int(got[aye_key]), int(got[no_key]))
            if sides and got.get(id_key):
                told = {}
                for field, mid_key, word in sides:
                    for m in got.get(field) or []:
                        if m.get(mid_key):
                            told[str(m[mid_key])] = word
                tellers["{0}{1}".format(prefix, got[id_key])] = told
    _FACTS[raw_dir] = (sig, tallies, tellers)
    return tallies, tellers


def uk_tallies(raw_dir=None):
    """{division key: (ayes, noes)} from the House's own counts in the raw
    archive (data/raw/<day>/): division_cdetail (Commons, "c<id>"),
    division_ldetail (Lords, "l<id>", the authoritative content counts) and
    hansard-division_hdetail (Commons before 9 March 2016, "h<id>"). The
    ledger holds lobbies only, so without these the page could print only the
    recorded positions counted, tellers left out (24 October 2026: the old
    MP page's "270 to 286" had gone missing). Newest file per id wins."""
    raw_dir = raw_dir or os.path.join(ROOT, "data", "raw")
    return dict(_division_facts(raw_dir)[0])


def uk_tellers(raw_dir=None):
    """{division key: {member id: word}} for the tellers, from the raw archive's
    Commons and Lords division files. Tellers are counted in neither lobby and
    the ledger leaves them out, so a profile would otherwise show no vote for a
    member who told (the old MP page's teller marks, restored 24 October 2026)."""
    raw_dir = raw_dir or os.path.join(ROOT, "data", "raw")
    return {k: dict(v) for k, v in _division_facts(raw_dir)[1].items()}


def _devolved_cards(conn, code, by_key, ros, today):
    """{member index: card facts} for a devolved chamber's page: the shared
    card's facts (src/member_cards.fields through country_votes._cards), the
    photo among them; {} on any failure, so a card never stops a page."""
    keys = [by_key[i] for i in range(len(by_key))]
    try:
        return cv._cards(conn, code, keys, [ros.by_key[k] for k in keys], str(today))
    except Exception:                                       # noqa: BLE001
        return {}
    finally:
        conn.row_factory = sqlite3.Row


def _photo_credit(code):
    """{credit, terms, own} for the page's photos: the official route's credit
    line and terms (shown under an official photo on the card and in the
    notes), and whether Wikimedia Commons photos (each with its own credit,
    'phc') can show. None when no route of the chamber is fetched."""
    try:
        from src import member_photos as mph
    except ImportError:
        return None
    routes = [r for r in mph.ROUTES.get(code, []) if r.usable]
    official = [r for r in routes if not r.per_photo]
    if not routes:
        return None
    return {"credit": official[0].credit if official else None,
            "terms": official[0].terms_url if official else None,
            "own": any(r.per_photo for r in routes)}


def build_all(conn, today, out_dir, sample=False, config_dir=None, codes=CODES):
    """Write each chamber's page into `out_dir`; {code: (path, data) or None on failure}."""
    import traceback
    got = {}
    for code in codes:
        try:
            data = build(conn, code, today, config_dir)
        except Exception:          # one chamber's failure never costs the others
            traceback.print_exc()
            print("  [gap] uk-votes {0}: failed; last week's page stands".format(code))
            got[code] = None
            continue
        path = os.path.join(out_dir, page_name(code))
        text = cv.render_page(data, sample=sample)
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(text)
        c = data["counts"]
        print("uk-votes {0}: {1} vote(s) on our ground, {2} listed, {3} member(s); verdicts {4} "
              "signed, {5} automatic; readings {6} confirmed -> {7} ({8:,} bytes)".format(
                  code, data["total"], data["shown"], len(data["members"]), c["verdict_signed"],
                  c["verdict_auto"], c["confirmed"], path, len(text.encode("utf-8"))))
        got[code] = (path, data)
    return got

