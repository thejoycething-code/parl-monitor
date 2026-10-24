"""Politician Profiles: one page for every sitting MP, peer, MSP, Senedd member
and MLA, with an index that has a tab for each chamber.

Christopher, 23 October 2026 (docs plan, rounds 1 and 2): "an MP profile page
with the full votes page sitting under that"; the main card is "the same as
the current votes page card, complete with contact info"; the Votes tab keeps
"a similar structure to the old votes page"; peers, MSPs, MSs and MLAs from
the start, each chamber on "their own tabs"; the area is called Politicians
and the sidebar link "Politician Profiles".

    write(site_dir, conn, today) -> {chamber: pages written}

WHAT A PROFILE HOLDS
  card       the shared member card (src/member_cards.py, templates/
             member-card.html memberCard), fed the facts the store has: for
             Westminster the contact details, current posts and committee
             seats, majority, declared interests and the 5CA chips; for the
             devolved chambers the party and seat (their stores hold no
             contact or interests yet, and the card draws nothing it lacks).
  Overview   the latest on our issues (votes, debates, questions, EDMs) and
             what they've said (the debate packs' onside quotes).
  Votes      the old "How did your MP vote?" structure: Bills still live in
             their chamber first, then the record grouped by Bill, each stage
             with how they voted and whether that was with us. The divisions,
             positions and verdicts are each chamber's vote page's own
             (src/uk_vote_pages.build), so the two can never disagree.
  Debates, Questions, EDMs   Westminster's ledger (mp_events) on our ground,
             newest first. The devolved stores hold votes only, and the tabs
             say so rather than show nothing.

Read-only on the store. No fetch, no AI call.
"""

from __future__ import annotations

import datetime
import html
import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# (slug, tab label, vote page code, chamber as the vote data names it, title, the parliament)
CHAMBERS = (
    ("mps", "MPs", "uk", "Commons", "Member of Parliament", "House of Commons"),
    ("peers", "Peers", "uk", "Lords", "Member of the House of Lords", "House of Lords"),
    ("msps", "MSPs", "sp", None, "Member of the Scottish Parliament", "Scottish Parliament"),
    ("ms", "MSs", "sd", None, "Member of the Senedd", "Senedd"),
    ("mlas", "MLAs", "ni", None, "Member of the Legislative Assembly", "Northern Ireland Assembly"),
)
VOTE_PAGE = {"uk": "/uk-votes.html", "sp": "/sp-votes.html", "sd": "/sd-votes.html", "ni": "/ni-votes.html"}
COLUMN = {0: "++", 1: "+", 2: "0", 3: "-", 4: "--"}
EVENT_KINDS = (("debate", "Debates"), ("pq", "Questions"), ("edm", "EDMs"))
BIOS = os.path.join(ROOT, "data", "bios.json")          # tools/fetch_bios.py: Wikidata facts and Wikipedia's lead
EVENT_CAP = 300
HIDDEN = {11}                                       # migration: matched, never shown


def e(text):
    return html.escape(str(text if text is not None else ""), quote=True)


def _day(iso):
    try:
        return datetime.date.fromisoformat(str(iso)[:10]).strftime("%-d %b %Y")
    except ValueError:
        return iso or ""


def _page_data(path):
    try:
        with open(path, encoding="utf-8") as handle:
            text = handle.read()
    except OSError:
        return {}
    m = re.search(r"const DATA = (\{.*?\});\n", text, re.S)
    try:
        return json.loads(m.group(1)) if m else {}
    except ValueError:
        return {}


def _areas(raw):
    try:
        got = json.loads(raw) if isinstance(raw, str) else (raw or [])
    except ValueError:
        return []
    return [a for a in got if isinstance(a, int) and a not in HIDDEN]


def bill_and_stage(title):
    """'Courts and Tribunals Bill: Third Reading' -> ('Courts and Tribunals Bill', 'Third Reading')."""
    t = (title or "").strip()
    head, tail = (t.split(": ", 1) + [""])[:2] if ": " in t else (t, "")
    # 'Courts and Tribunals Bill Report Stage: Amendment 18' is the Bill's report
    # stage, not a Bill of its own: words after "Bill" belong to the stage.
    m = re.match(r"^(.*?\bBill(?: \[HL\])?)\s+(.+)$", head.strip())
    if m:
        head, tail = m.group(1), "{0}{1}".format(m.group(2).lstrip("-–: ").strip(), ": " + tail if tail else "")
    return head.strip(), (tail.strip() or "Division")


# ---------------------------------------------------------------- Westminster facts

def westminster_facts(conn):
    """{member id: {...}} the card's facts from the Members API tables."""
    out = {}

    def at(mid):
        return out.setdefault(str(mid), {})
    for mid, kind, value in conn.execute("SELECT member_id, kind, value FROM member_contact"):
        if kind in ("email", "phone", "website"):
            at(mid).setdefault("ct", {})["web" if kind == "website" else kind] = value
        elif kind == "x":
            at(mid)["x"] = value
    for mid, kind, name in conn.execute(
            "SELECT member_id, kind, name FROM member_post WHERE ended IS NULL ORDER BY started DESC"):
        f = at(mid)
        if kind == "committee":
            f.setdefault("com", []).append(name)
        elif kind in ("government", "opposition") and "post" not in f:
            f["post"] = name
    for mid, majority, date, result, electorate, turnout in conn.execute(
            "SELECT member_id, majority, election_date, result, electorate, turnout FROM member_seat"):
        if majority:
            at(mid)["maj"] = [majority, (date or "")[:4], result or ""]
        if electorate and turnout:
            at(mid)["turn"] = [turnout, electorate]
    for mid, started, ended, seat in conn.execute(
            "SELECT member_id, started, ended, seat FROM member_service ORDER BY started"):
        at(mid).setdefault("served", []).append([started, ended, seat or ""])
    for mid, party, started, ended in conn.execute(
            "SELECT member_id, party, started, ended FROM member_party ORDER BY started"):
        spells = at(mid).setdefault("parties", [])
        if spells and spells[-1][0] == party:
            spells[-1][2] = ended                       # one party across re-elections is one spell
        else:
            spells.append([party, started, ended])
    for mid, n in conn.execute("SELECT member_id, COUNT(*) FROM member_interest GROUP BY member_id"):
        at(mid)["int"] = [n, "https://members.parliament.uk/member/{0}/registeredinterests".format(mid)]
    for mid, since in conn.execute("SELECT id, since FROM members"):
        if since:
            at(mid)["since"] = since[:4]
    # First elected, not the latest election: Jim Shannon has sat for Strangford
    # since 2010, and members.since says 2024 (his latest return).
    for mid, first in conn.execute("SELECT member_id, MIN(started) FROM member_service GROUP BY member_id"):
        if first:
            at(mid)["since"] = _day(first) or first[:4]
    # APPG offices from the register (the old MP page's APPG chips, restored
    # 24 October 2026): "Co-Chair, APPG on Dying Well".
    try:
        for mid, role, group in conn.execute(
                "SELECT member_id, role, group_name FROM appg_officers WHERE member_id IS NOT NULL ORDER BY group_name"):
            name = re.sub(r"^All-Party Parliamentary Group (on |for )?", "APPG ", group or "").strip()
            at(mid).setdefault("grp", []).append("{0}, {1}".format(role, name) if role else name)
    except Exception:                                       # noqa: BLE001
        pass
    return out


def fiveca_chips(site_dir):
    """{member id: [[area, column]]} from the 5CA matrices the site already carries."""
    out = {}
    for page in ("5ca-matrix.html", "5ca-peers-matrix.html"):
        data = _page_data(os.path.join(site_dir, page))
        areas = data.get("areas") or []
        for m in data.get("members") or []:
            chips = [[areas[k], COLUMN[c]] for k, c in enumerate(m.get("c") or []) if c is not None and k < len(areas)]
            if chips:
                out[str(m["i"])] = chips
    return out


def westminster_events(conn):
    """{member id: {kind: [(date, line, url)]}} on our ground, newest first."""
    out = {}
    house = {str(mid): h for mid, h in conn.execute("SELECT id, house FROM members")}
    for mid, date, kind, ref, line, areas, in conn.execute(
            "SELECT member_id, date, kind, ref, line, areas FROM mp_events "
            "WHERE kind IN ('debate', 'pq', 'edm', 'edm-signed') ORDER BY date DESC"):
        if not _areas(areas):
            continue
        k = "edm" if kind.startswith("edm") else kind
        url = None
        if ref and ref.startswith("hansard:"):
            url = "https://hansard.parliament.uk/{0}/{1}/debates/{2}/".format(
                "Lords" if house.get(str(mid)) == "Lords" else "Commons", date, ref.split(":", 1)[1])
        elif ref and ref.startswith("edm:"):
            url = "https://edm.parliament.uk/early-day-motion/{0}".format(ref.split(":", 1)[1])
        rows = out.setdefault(str(mid), {}).setdefault(k, [])
        if len(rows) < EVENT_CAP:
            rows.append((date, line, url))
    return out


# ---------------------------------------------------------------- photos

def _devolved_photo(code, key):
    """{src, credit} for an MSP, MS or MLA with a collected photo (src/
    member_photos.py under the vote page's code; 23 October 2026: Chris, 'Find
    me profile images for MLAs, MSs and MSPs'), else None (the card shows
    initials). The photo is the thumbnail itself (a data URI), never a link to
    the parliament's server; the credit is the photo's own (Wikimedia Commons)
    or its route's."""
    try:
        from src import member_photos as mph
        got = mph.photo(code, key)
    except Exception:                                       # noqa: BLE001
        return None
    if not got:
        return None
    return {"src": got["src"], "credit": got.get("credit")}


def _photo_src(photo):
    return photo.get("src") if isinstance(photo, dict) else photo


def photo_pack(code):
    """The site path of the chamber's packed photos (tools/member_photos.py
    pack), which the index fetches once instead of carrying every thumbnail."""
    from src import member_photos as mph
    return "/" + mph.pack_path(code)


# ---------------------------------------------------------------- gathering

ROSTER = {
    "mps": "SELECT id, name, party, seat FROM members WHERE current_mp = 1",
    "peers": "SELECT id, name, party, seat FROM members WHERE current_peer = 1",
    "msps": "SELECT person_id, CASE WHEN instr(name, ', ') > 0 THEN COALESCE(preferred_name, substr(name, instr(name, ', ') + 2)) "
            "|| ' ' || substr(name, 1, instr(name, ', ') - 1) ELSE name END, party, constituency FROM sp_members WHERE is_current = 1",
    "ms": "SELECT person_id, name, party, post FROM sd_members WHERE end_date IS NULL",
    "mlas": "SELECT person_id, COALESCE(display_name, name), party, constituency FROM ni_members",
}


def roster(conn, slug):
    """[(key, name, party, seat)]: everyone sitting in a chamber, by its member list."""
    try:
        return [(str(r[0]), r[1], r[2], r[3]) for r in conn.execute(ROSTER[slug])]
    except Exception:                                       # noqa: BLE001
        return []


def devolved_facts(conn):
    """{(chamber slug, member key): card facts} for MLAs and MSPs from
    tools/pull_devolved_profiles.py's dv_contact and dv_post (24 October 2026:
    Christopher asked for a contact box beyond Westminster). The Assembly
    publishes emails, offices, committee seats, posts and all-party groups;
    Holyrood its government posts (its committee rows name the role, not the
    committee, so they are left out); the Senedd neither, so MSs get nothing."""
    out = {}
    try:
        for nation, pid, kind, value in conn.execute(
                "SELECT nation, person_id, kind, value FROM dv_contact ORDER BY value"):
            if nation != "ni":
                continue
            f = out.setdefault(("mlas", str(pid)), {})
            if kind == "email":
                f.setdefault("ct", {})["email"] = value
            elif kind == "phone":
                f.setdefault("ct", {})["phone"] = value
            elif kind == "website":
                f.setdefault("ct", {})["web"] = value
            elif kind in ("office", "address") and not value.upper().startswith("TBC"):
                f.setdefault("office", value)
        for nation, pid, kind, name in conn.execute(
                "SELECT nation, person_id, kind, name FROM dv_post WHERE ended IS NULL ORDER BY name"):
            slug = {"ni": "mlas", "scotland": "msps"}.get(nation)
            if not slug:
                continue
            f = out.setdefault((slug, str(pid)), {})
            role, _, body = name.partition(" -- ")
            if kind == "government":
                f.setdefault("post", name.replace(" -- ", ", "))
            elif nation == "ni" and kind == "committee" and body:
                lead = role.replace("Committee ", "")
                f.setdefault("com", []).append(body if lead == "Member" else "{0}, {1}".format(lead, body))
            elif nation == "ni" and kind == "other" and body.startswith("All-Party Group"):
                lead = role.replace("Assembly Party Group ", "")
                body = body.replace("All-Party Group", "APG")
                f.setdefault("grp", []).append(body if lead == "Member" else "{0}, {1}".format(lead, body))
    except Exception:                                       # noqa: BLE001
        return out
    return out


TRACKER = os.path.join(ROOT, "config", "vote_tracker.yaml")


def tracker_notes(path=TRACKER):
    """{Westminster division key: {whip, ctx, status}} from the signed-off
    tracker config: what the old MP page printed beside each vote (restored
    24 October 2026, Christopher: profiles were "missing quite a bit of the
    detail that was there before"). whip: "Free vote" where the config or the
    issue's note says so, else None (the page says "whip not recorded");
    ctx: the division's own context line; status: the Bill's outcome."""
    try:
        import yaml
        with open(path, encoding="utf-8") as handle:
            cfg = yaml.safe_load(handle) or {}
    except (OSError, ImportError):
        return {}
    issues = {i.get("id"): i for i in cfg.get("issues") or []}
    out = {}
    for d in cfg.get("divisions") or []:
        issue = issues.get(d.get("issue")) or {}
        house = (d.get("house") or "").lower()
        key = ("l" if house == "lords" else "h" if d.get("source") == "hansard" else "c") + str(d.get("id"))
        text = " ".join(str(x or "") for x in (d.get("context"), issue.get("note"))).lower()
        free = (d.get("whip") == "free" or ("free vote" in text and "not a free vote" not in text)
                or "not a whipped vote" in text or "not whipped" in text)
        whipped = d.get("whip") == "whipped"
        out[key] = {"whip": "Free vote" if free else "Whipped" if whipped else None,
                    "ctx": (d.get("context") or "").strip(), "status": (issue.get("status") or "").strip()}
    return out


def gather(conn, today, site_dir):
    """[{chamber row, members: [person]}] for the five chambers."""
    from src import parties, uk_vote_pages as uvp
    import sqlite3
    facts, chips, events = {}, {}, {}
    try:
        conn.row_factory = None
        facts = westminster_facts(conn)
        events = westminster_events(conn)
    finally:
        conn.row_factory = sqlite3.Row
    chips = fiveca_chips(site_dir)
    try:
        from src import debate_packs
        said = debate_packs.quotes_by_member()
    except Exception:                                       # noqa: BLE001
        said = {}
    built = {}
    for code in ("uk", "sp", "sd", "ni"):
        try:
            built[code] = uvp.build(conn, code, today)
        except Exception as exc:                            # noqa: BLE001
            print("  [gap] politicians {0}: no vote data ({1})".format(code, exc))
            built[code] = None
        finally:
            conn.row_factory = sqlite3.Row
    tracker = _page_data(os.path.join(site_dir, "tracker", "index.html")).get("items") or []
    notes = tracker_notes()
    dv_facts = devolved_facts(conn)
    try:
        tellers = uvp.uk_tellers()
    except Exception:                                       # noqa: BLE001
        tellers = {}

    def told(key, voted, code, data, notes):
        """The divisions a Westminster member told in: a vote row each, marked as a teller's."""
        if code != "uk":
            return []
        out = []
        for d in data["divisions"]:
            word = (tellers.get(d["k"]) or {}).get(key)
            if not word or d["k"] in voted:
                continue
            bill, stage = bill_and_stage(d["t"])
            side = (d.get("v") or {}).get("s")
            ours = {"aye": ("Aye", "Content"), "no": ("No", "Not content")}.get(side, ())
            verdict = None if not ours else "good" if word in ours else "bad"
            out.append({"d": d["d"], "bill": bill, "stage": stage, "word": word + " (teller)", "party": "",
                        "v": verdict, "auto": bool(d.get("v") and d["v"].get("auto")) and verdict is not None,
                        "reb": False, "u": d.get("u"), "a": d.get("a") or [], "res": d.get("r"), "y": d.get("y"),
                        "n": d.get("n"), "teller": True, **notes.get(d["k"], {})})
        return out
    try:
        with open(BIOS, encoding="utf-8") as handle:
            bios = json.load(handle)
    except (OSError, ValueError):
        bios = {}
    out = []
    for slug, label, code, chamber, title, parliament in CHAMBERS:
        data = built.get(code)
        people = []

        def _person(key, name, party, seat, votes, own, slug=slug, code=code):
            f = facts.get(key, {}) if code == "uk" else dv_facts.get((slug, key), {})
            return {
                "key": key, "slug": slug, "name": name, "party": party, "seat": seat or "",
                "colour": parties.info(party)[0] if party else None,
                "votes": votes, "own": own,
                "took": len(votes), "good": sum(1 for v in votes if v["v"] == "good"),
                "bad": sum(1 for v in votes if v["v"] == "bad"), "rebels": sum(1 for v in votes if v["reb"]),
                "auto": any(v["auto"] for v in votes),
                "facts": f, "chips": chips.get(key, []) if code == "uk" else [],
                "events": events.get(key, {}) if code == "uk" else None,
                "said": said.get(key, []) if code == "uk" else [],
                "photo": ("https://members-api.parliament.uk/api/Members/{0}/Thumbnail".format(key) if key.isdigit() else None)
                         if code == "uk" else _devolved_photo(code, key),
                "bio": bios.get("{0}:{1}".format(slug, key)),
            }

        if data:
            words, groups = data["words"], data["groups"]
            keys = data.get("_keys") or []
            rows_of = {}
            for d in data["divisions"]:
                for p in d["p"]:
                    rows_of.setdefault(p[0], []).append((d, p))
            for i, m in enumerate(data["members"]):
                # Sitting members: Westminster's list says who sits; the NI Assembly's
                # store doesn't (current is None for all 91), so a devolved member is
                # in unless marked gone. A name a vote record printed but no member
                # list matched (a stub, no chamber) never gets a profile.
                if i >= len(keys) or m[5] or not m[2] or (chamber and m[2] != chamber):
                    continue
                if (code == "uk" and not m[4]) or m[4] is False:
                    continue
                key = str(keys[i])
                own = [d for d in data["divisions"] if not chamber or chamber in (d.get("c") or "")]
                rows = rows_of.get(i, [])
                votes = []
                for d, p in rows:
                    bill, stage = bill_and_stage(d["t"])
                    verdict = "good" if i in (d.get("wu") or []) else "bad" if i in (d.get("wa") or []) else None
                    votes.append({"d": d["d"], "bill": bill, "stage": stage, "word": words[p[1]] if p[1] < len(words) else "",
                                  "party": groups[p[2]] if isinstance(p[2], int) and p[2] < len(groups) else "",
                                  "v": verdict, "auto": bool(d.get("v") and d["v"].get("auto")) and verdict is not None,
                                  "reb": i in (d.get("rb") or []), "u": d.get("u"), "a": d.get("a") or [],
                                  "res": d.get("r"), "y": d.get("y"), "n": d.get("n"),
                                  **(notes.get(d["k"], {}) if code == "uk" else {})})
                votes += told(key, {d["k"] for d, _p in rows}, code, data, notes)
                votes.sort(key=lambda v: v["d"] or "", reverse=True)
                people.append(_person(key, m[0], m[1], m[3], votes, len(own)))
        # Sitting members no division we hold names (Sinn Féin's abstentionist
        # MPs, peers who rarely vote, members newly elected): a profile all the
        # same, from the member list, with an empty voting record (Christopher,
        # 23 October 2026: "What about the missing politicians. Fill the gaps").
        seen = {p["key"] for p in people}
        own = len([d for d in data["divisions"] if not chamber or chamber in (d.get("c") or "")]) if data else 0
        for key, name, party, seat in roster(conn, slug):
            if key not in seen:
                people.append(_person(key, name, party, seat, told(key, set(), code, data, notes) if data else [], own))
        people.sort(key=lambda p: (p["name"].split()[-1].lower() if p["name"] else "", p["name"]))
        out.append({"slug": slug, "label": label, "code": code, "chamber": chamber, "title": title,
                    "parliament": parliament, "people": people,
                    "live": _live_bills(tracker, parliament, today)})
    return out


LIVE_WORDS = {"House of Commons": ("commons",), "House of Lords": ("lords",), "Scottish Parliament": ("holyrood", "scottish parliament"),
              "Senedd": ("senedd",), "Northern Ireland Assembly": ("assembly", "ni assembly")}


def _live_bills(items, parliament, today):
    """Bills still moving in this parliament, from the tracker: [(next date, title, stage, url, areas)]."""
    words = LIVE_WORDS.get(parliament, ())
    out = []
    t = today.isoformat() if hasattr(today, "isoformat") else str(today)
    for it in items:
        if it.get("type") != "bill" or not (it.get("next") or "") >= t:
            continue
        where = (it.get("where") or "").lower()
        if not any(w in where for w in words):
            continue
        out.append((it["next"], it.get("title") or "", it.get("next_label") or it.get("stage") or "", it.get("url"),
                    [a for a in it.get("areas") or [] if isinstance(a, str)]))
    return sorted(out)[:6]


# ---------------------------------------------------------------- one profile

PAGE_CSS = """
.pp-tabs { display:flex; flex-wrap:wrap; gap:.15rem; border-bottom:1px solid #E3E8F0; margin:0 0 1rem; position:sticky; top:0; background:#F4F7FC; z-index:30; }
.pp-tabs button { border:0; background:none; font:700 .86rem Roboto, sans-serif; color:#5F6670; padding:.7rem .85rem; border-bottom:3px solid transparent; cursor:pointer; }
.pp-tabs button.on { color:#4285f4; border-color:#4285f4; }
.pp-tabs button em { font-style:normal; font-weight:500; color:#8A9097; margin-left:.25rem; }
.pp-panel { background:#fff; border-radius:16px; box-shadow:0 1px 3px #2B2F3314; padding:1rem 1.2rem; }
.pp-panel + .pp-panel { margin-top:1rem; }
.pp-panel h3 { font:900 1.05rem/1.2 Roboto, sans-serif; margin:0 0 .6rem; color:#20242a; display:flex; justify-content:space-between; gap:.5rem; }
.pp-panel h3 a, .pp-panel h3 button { font:700 .78rem Roboto, sans-serif; color:#2F6FE0; text-decoration:none; background:none; border:0; cursor:pointer; padding:0; }
.pp-two { display:grid; grid-template-columns:minmax(0,1.4fr) minmax(0,1fr); gap:1rem; align-items:start; }
.pp-ev { display:grid; gap:.1rem; }
.pp-ev div { display:grid; grid-template-columns:5.8rem 5.4rem minmax(0,1fr); gap:.6rem; font-size:.86rem; align-items:baseline; border-bottom:1px solid #EEF1F6; padding:.42rem 0; }
.pp-ev div:last-child { border-bottom:0; }
.pp-ev .d { font:700 .72rem "Roboto Mono", ui-monospace, monospace; color:#8A9097; }
.pp-k { font:700 .62rem/1 Roboto, sans-serif; letter-spacing:.06em; text-transform:uppercase; padding:.3rem .4rem; border-radius:5px; background:#EEF1F6; color:#5F6670; text-align:center; }
.pp-k.vote { background:#E8F0FE; color:#2F6FE0; } .pp-k.debate { background:#EFE7FB; color:#6A3FC1; } .pp-k.pq { background:#FFF3CD; color:#7A5B00; } .pp-k.edm { background:#E3F4F2; color:#0B6E63; }
.pp-q { border-left:3px solid #4285f4; padding:.1rem 0 .1rem .8rem; font-size:.9rem; line-height:1.45; margin:.6rem 0; }
.pp-q small { display:block; color:#8A9097; font-size:.76rem; margin-top:.2rem; }
.pp-live { background:#20242a; color:#fff; border-radius:16px; padding:.9rem 1rem; display:grid; gap:.55rem; margin-bottom:1rem; }
.pp-live .lh { font:700 .7rem Roboto, sans-serif; letter-spacing:.12em; text-transform:uppercase; color:#ffb4ab; }
.pp-live a.lb { display:grid; grid-template-columns:7.5rem minmax(0,1fr); gap:.8rem; align-items:center; background:#ffffff12; border-radius:10px; padding:.6rem .75rem; color:#fff; text-decoration:none; font-size:.86rem; }
.pp-live .dd { font:900 .74rem/1.25 Roboto, sans-serif; text-align:center; background:#B80000; border-radius:8px; padding:.4rem; text-transform:uppercase; }
.pp-live small { display:block; opacity:.75; }
.pp-div { display:flex; align-items:center; gap:.7rem; font:700 .7rem Roboto, sans-serif; letter-spacing:.12em; text-transform:uppercase; color:#8A9097; margin:1.1rem 0 .7rem; }
.pp-div::before, .pp-div::after { content:""; flex:1; height:1px; background:#E3E8F0; }
.pp-filt { display:flex; flex-wrap:wrap; gap:.35rem; margin-bottom:.8rem; }
.pp-filt button { font:700 .78rem Roboto, sans-serif; border:1.5px solid #D6E4FD; background:#fff; color:#4285f4; border-radius:999px; padding:.32rem .75rem; cursor:pointer; }
.pp-filt button.on { background:#4285f4; color:#fff; border-color:#4285f4; }
.pp-filt button em { font-style:normal; opacity:.75; margin-left:.25rem; }
.pp-bill { background:#fff; border-radius:14px; box-shadow:0 1px 3px #2B2F3314; overflow:hidden; margin-bottom:.8rem; }
.pp-bill .bh { display:flex; justify-content:space-between; gap:.6rem; align-items:baseline; padding:.75rem .95rem; border-bottom:1px solid #EEF1F6; }
.pp-bill .bh b { font:900 .98rem/1.3 Roboto, sans-serif; color:#20242a; }
.pp-bill .bh span { font-size:.74rem; color:#8A9097; }
.pp-st { display:grid; grid-template-columns:6.5rem minmax(0,1fr) 10rem; gap:.7rem; padding:.55rem .95rem; border-bottom:1px solid #EEF1F6; font-size:.86rem; align-items:center; }
.pp-st:last-child { border-bottom:0; }
.pp-st .d { font:700 .74rem "Roboto Mono", ui-monospace, monospace; color:#8A9097; }
.pp-st small { display:block; color:#8A9097; font-size:.74rem; }
.pp-st small.ctx { color:#5F6670; margin-top:.15rem; }
.pp-bq { padding:.5rem .95rem .5rem 1.1rem; border-left:3px solid #4285f4; margin:.4rem .95rem; font-size:.84rem; color:#20242a; }
.pp-bq small { display:block; color:#8A9097; font-size:.74rem; margin-top:.2rem; }
.pp-out { margin:0; padding:.5rem .95rem; font-size:.8rem; color:#5F6670; background:#F7F9FC; border-bottom:1px solid #EEF1F6; }
.pp-v { font:700 .74rem Roboto, sans-serif; border-radius:7px; padding:.35rem .5rem; text-align:center; background:#EEF1F6; color:#5F6670; }
.pp-v.good { background:#DFF3E5; color:#1B7F3B; } .pp-v.bad { background:#FBE1DF; color:#B80000; }
.pp-empty { color:#5F6670; font-size:.9rem; }
.pp-bio { font-size:.95rem; line-height:1.65; color:#20242a; margin:0; max-width:46rem; }
.pp-facts { display:grid; gap:.1rem; }
.pp-facts div { display:grid; grid-template-columns:7.5rem minmax(0,1fr); gap:.7rem; font-size:.88rem; border-bottom:1px solid #EEF1F6; padding:.45rem 0; }
.pp-facts .d { font:700 .7rem Roboto, sans-serif; letter-spacing:.06em; text-transform:uppercase; color:#8A9097; }
.pp-note { color:#8A9097; font-size:.78rem; margin-top:.6rem; }
@media (max-width: 900px) { .pp-two { grid-template-columns:1fr; } .pp-st { grid-template-columns:5.5rem minmax(0,1fr); } .pp-st .pp-v { grid-column:2; justify-self:start; } }
"""

PAGE_JS = r"""
(function(){
  var tabs = [].slice.call(document.querySelectorAll('.pp-tabs button')), panes = [].slice.call(document.querySelectorAll('[data-pane]'));
  function show(id){ tabs.forEach(function(t){ t.classList.toggle('on', t.dataset.tab === id); });
    panes.forEach(function(p){ p.hidden = p.dataset.pane !== id; });
    try { history.replaceState(null, '', '#' + id); } catch (e) {} }
  tabs.forEach(function(t){ t.onclick = function(){ show(t.dataset.tab); }; });
  [].forEach.call(document.querySelectorAll('[data-go]'), function(b){ b.onclick = function(ev){ ev.preventDefault(); show(b.dataset.go); window.scrollTo(0, 0); }; });
  var start = (location.hash || '').slice(1);
  show(tabs.some(function(t){ return t.dataset.tab === start; }) ? start : 'overview');
  var card = document.getElementById('pp-card');
  if (card && window.memberCard) card.innerHTML = memberCard(window.PP_CARD || {});
  var filt = document.querySelector('.pp-filt');
  if (filt) filt.addEventListener('click', function(ev){ var b = ev.target.closest('button[data-f]'); if (!b) return;
    [].forEach.call(filt.querySelectorAll('button'), function(x){ x.classList.toggle('on', x === b); });
    var f = b.dataset.f;
    [].forEach.call(document.querySelectorAll('.pp-st'), function(r){ r.hidden = f !== 'all' && (' ' + r.dataset.f + ' ').indexOf(' ' + f + ' ') < 0; });
    [].forEach.call(document.querySelectorAll('.pp-bill'), function(c){ c.hidden = !c.querySelector('.pp-st:not([hidden])'); }); });
})();
"""


def _spoke(person):
    """[debates on our ground they spoke in, latest date] for the card."""
    debates = ((person.get("events") or {}).get("debate")) or []
    distinct = {(d[0], d[1]) for d in debates}          # one debate, however many times they rose in it
    return [len(distinct), _day(max(d[0] for d in debates))] if debates else None


def card_input(person, ch):
    """The object memberCard(o) draws (templates/member-card.html)."""
    f = person["facts"]
    lines = []
    if f.get("maj"):
        lines.append("Majority <b>{0:,}</b> at the {1} general election{2}".format(
            f["maj"][0], e(f["maj"][1]), " · " + e(f["maj"][2]) if len(f["maj"]) > 2 and f["maj"][2] else ""))
    if f.get("turn"):
        t, el = f["turn"]
        lines.append("Turnout {0:,} of {1:,} ({2:.0%})".format(t, el, t / el))
    if f.get("office"):
        lines.append("Office: " + e(f["office"]))
    if f.get("x"):
        lines.append('<a href="{0}" target="_blank" rel="noopener">{1}</a> on X'.format(
            e(f["x"]), e("@" + f["x"].rstrip("/").rsplit("/", 1)[-1])))
    since = "{0} since {1}".format({"mps": "MP", "peers": "Peer"}.get(ch["slug"], ch["label"][:-1]), f["since"]) if f.get("since") else ""
    photo = person["photo"]
    credit = ('Photo: {0} (<a href="/photo-credits.html">credits</a>).'.format(e(photo["credit"]))
              if isinstance(photo, dict) and photo.get("credit") else None)
    return {"name": person["name"], "photo": _photo_src(photo), "credit": credit,
            "party": person["party"], "colour": person["colour"],
            "seat": person["seat"], "chamber": ch["parliament"], "since": since,
            "post": f.get("post") or ("Backbencher" if ch["slug"] == "mps" and f else None),
            "groups": f.get("grp") or [],
            "spoke": _spoke(person),
            "interests": f.get("int"), "committees": f.get("com"), "contact": f.get("ct"),
            "took": [person["took"], person["own"]], "good": person["good"], "bad": person["bad"],
            "auto": person["auto"], "rebels": person["rebels"], "fca": person["chips"],
            "fcaUrl": {"mps": "/5ca.html", "peers": "/5ca-peers.html"}.get(ch["slug"]),
            "lines": lines, "back": "/politicians.html#" + ch["slug"]}


def _votes_tab(person, ch):
    votes = person["votes"]
    live = "".join(
        '<a class="lb" href="{u}" {t}><span class="dd">{when}</span><span><b>{title}</b><small>{stage}{areas}</small></span></a>'.format(
            u=e(u or "#"), t='target="_blank" rel="noopener"' if u else "", when=e(_day(d)), title=e(title),
            stage=e(stage), areas=e(" · " + ", ".join(areas)) if areas else "") for d, title, stage, u, areas in ch["live"])
    live_html = ('<div class="pp-live"><span class="lh">● Live now · Bills still before the {0}</span>{1}</div>'.format(e(ch["parliament"]), live)
                 if live else "")
    groups, order = {}, []
    for v in votes:
        if v["bill"] not in groups:
            groups[v["bill"]] = []
            order.append(v["bill"])
        groups[v["bill"]].append(v)
    cards = ""
    for bill in order:
        rows = ""
        for v in groups[bill]:
            f = ["all"] + (["good"] if v["v"] == "good" else ["bad"] if v["v"] == "bad" else []) + (["reb"] if v["reb"] else [])
            badge = '{0}{1}'.format(e(v["word"]), " · with us" if v["v"] == "good" else " · against us" if v["v"] == "bad" else "")
            margin = " by {0}".format(abs(v["y"] - v["n"])) if v["y"] is not None and v["n"] is not None and v["res"] else ""
            tally = " · ".join(x for x in (((v["res"] or "") + margin), ("{0} to {1}".format(v["y"], v["n"]) if v["y"] is not None else ""),
                                           (v.get("whip") or ("Whip not recorded" if "whip" in v else ""))) if x)
            rows += ('<div class="pp-st" data-f="{f}"><span class="d">{d}</span><span>{stage}{link}<small>{tally}{party}{reb}</small>{ctx}</span>'
                     '<span class="pp-v {cls}">{badge}{auto}</span></div>').format(
                f=" ".join(f), d=e(_day(v["d"])), stage=e(v["stage"]),
                link=' <a href="{0}" target="_blank" rel="noopener">↗</a>'.format(e(v["u"])) if v.get("u") else "",
                tally=e(tally), party=e((" · " if tally else "") + "voted as " + v["party"]) if v["party"] else "",
                reb=" · against their group's majority" if v["reb"] else "", cls=v["v"] or "", badge=badge,
                ctx='<small class="ctx">{0}</small>'.format(e(v["ctx"])) if v.get("ctx") else "",
                auto="*" if v["auto"] else "")
        status = next((v["status"] for v in groups[bill] if v.get("status")), "")
        quotes = [q for q in person.get("said") or [] if q[2] and (q[2] == bill or q[2].startswith(bill) or bill.startswith(q[2]))]
        rows += "".join('<div class="pp-bq">“{0}”<small>{1}{2}</small></div>'.format(
            e(q[0]), e(_day(q[1])), ' · <a href="/debate-packs/{0}.html#quotes">Debate pack</a>'.format(e(q[3])) if q[3] else "")
            for q in quotes[:2])
        cards += '<div class="pp-bill"><div class="bh"><b>{0}</b><span>{1} vote{2}</span></div>{4}{3}</div>'.format(
            e(bill), len(groups[bill]), "" if len(groups[bill]) == 1 else "s", rows,
            '<p class="pp-out">{0}</p>'.format(e(status)) if status else "")
    years = sorted({(v["d"] or "")[:4] for v in votes if v["d"]})
    span = "" if not years else (years[0] if years[0] == years[-1] else "{0} to {1}".format(years[0], years[-1]))
    filt = ('<div class="pp-filt"><button class="on" data-f="all">All<em>{0}</em></button><button data-f="good">With us<em>{1}</em></button>'
            '<button data-f="bad">Against us<em>{2}</em></button><button data-f="reb">Against their group<em>{3}</em></button></div>').format(
        len(votes), person["good"], person["bad"], person["rebels"])
    empty = "No recorded vote on our issues in the divisions this monitor tracks."
    if person.get("slug") == "mps" and (person.get("party") or "").startswith("Sinn F"):
        empty = "Sinn Féin MPs don't take their seats at Westminster, so they never vote there."
    body = (filt + cards) if votes else '<p class="pp-empty">' + empty + '</p>'
    note = ('<p class="pp-note">The divisions, positions and verdicts are the {0} vote page\'s own (<a href="{1}">every division</a>). '
            '{2}</p>').format(e(ch["parliament"]), VOTE_PAGE[ch["code"]],
                              "* An automatic verdict from our settled positions, not signed off." if person["auto"] else "")
    return ('<section data-pane="votes">' + live_html +
            '<div class="pp-div">The record · {0} vote{1}{2}</div>'.format(len(votes), "" if len(votes) == 1 else "s", ", " + span if span else "") +
            body + note + '</section>')


def _event_tab(person, kind, label):
    ev = person["events"]
    if ev is None:
        return ('<section data-pane="{0}"><div class="pp-panel"><p class="pp-empty">Not collected for this parliament yet: its store holds '
                'votes only.</p></div></section>').format(kind)
    rows = ev.get(kind) or []
    lis = "".join('<div><span class="d">{0}</span><span class="pp-k {1}">{2}</span><span>{3}</span></div>'.format(
        e(_day(d)), kind, {"debate": "Debate", "pq": "Question", "edm": "EDM"}[kind],
        '<a href="{0}" target="_blank" rel="noopener">{1}</a>'.format(e(u), e(line)) if u else e(line)) for d, line, u in rows)
    return ('<section data-pane="{0}"><div class="pp-panel"><h3>{1} on our issues · {2}</h3>{3}</div></section>'.format(
        kind, label, len(rows), '<div class="pp-ev">' + lis + '</div>' if lis else '<p class="pp-empty">None on our issues.</p>'))


def _age(born, today=None):
    try:
        b = datetime.date.fromisoformat(born)
    except (TypeError, ValueError):
        return None
    t = today or datetime.date.today()
    return t.year - b.year - ((t.month, t.day) < (b.month, b.day))


def _history_panel(person):
    """In Parliament: each spell of service and each party, from the Members
    API's history (the old MP page's "served" and "parties", 24 October 2026)."""
    f = person.get("facts") or {}
    served, parties = f.get("served") or [], f.get("parties") or []
    if not served and not parties:
        return ""

    def span(a, b):
        return "{0} to {1}".format(_day(a), _day(b) if b else "now")
    rows = "".join('<div><span class="d">{0}</span><span>{1}</span></div>'.format(
        "Seat" if i == 0 else "", e(span(a, b) + (" · " + seat if seat else ""))) for i, (a, b, seat) in enumerate(reversed(served)))
    rows += "".join('<div><span class="d">{0}</span><span>{1}</span></div>'.format(
        "Party" if i == 0 else "", e(party + " · " + span(a, b))) for i, (party, a, b) in enumerate(reversed(parties)))
    return ('<div class="pp-panel" style="margin-top:1rem"><h3>In Parliament</h3><div class="pp-facts">{0}</div>'
            '<p class="pp-note">From the UK Parliament Members API.</p></div>').format(rows)


def _bio_tab(person):
    """Biography (Christopher, 23 October 2026: "Wikipedia and other sources can
    help greatly"): Wikidata's facts and the lead of the English Wikipedia
    article, credited under its licence wherever it shows."""
    b = person.get("bio")
    hist = _history_panel(person)
    if not b:
        return ('<section data-pane="bio"><div class="pp-panel"><p class="pp-empty">No Wikidata entry is matched to this member yet, '
                'so there is no biography to show.</p></div>' + hist + '</section>')
    facts = []
    if b.get("born"):
        age = _age(b["born"])
        facts.append(("Born", "{0}{1}{2}".format(_day(b["born"]), " (age {0})".format(age) if age else "", ", " + b["place"] if b.get("place") else "")))
    if b.get("edu"):
        facts.append(("Educated at", "; ".join(b["edu"])))
    if b.get("jobs"):
        facts.append(("Occupations", "; ".join(j[:1].upper() + j[1:] for j in b["jobs"])))
    rows = "".join('<div><span class="d">{0}</span><span>{1}</span></div>'.format(e(k), e(v)) for k, v in facts)
    summ = b.get("summary") or {}
    text = ('<p class="pp-bio">{0}</p><p class="pp-note">From the Wikipedia article <a href="{1}" target="_blank" rel="noopener">{2}</a>, '
            'licensed <a href="https://creativecommons.org/licenses/by-sa/4.0/" target="_blank" rel="noopener">CC BY-SA 4.0</a>. '
            'Read it there for the full article and its sources.</p>').format(
        e(summ["text"]), e(summ.get("url") or b.get("wiki")), e(summ.get("title") or "")) if summ.get("text") else (
        '<p class="pp-empty">No English Wikipedia article.</p>' if not b.get("wiki") else "")
    return ('<section data-pane="bio"><div class="pp-two"><div class="pp-panel"><h3>Biography</h3>{0}</div>'
            '<div class="pp-panel"><h3>Facts</h3>{1}<p class="pp-note">From <a href="https://www.wikidata.org/wiki/{2}" target="_blank" '
            'rel="noopener">Wikidata ({2})</a>, public domain.</p></div></div>{3}</section>').format(
        text, '<div class="pp-facts">' + rows + '</div>' if rows else '<p class="pp-empty">None recorded.</p>', e(b["qid"]), hist)


def profile_page(person, ch):
    from src import brand
    latest = [(v["d"], "vote", "Vote", "{0}, {1}: {2}{3}".format(v["bill"], v["stage"], v["word"],
               " · with us" if v["v"] == "good" else " · against us" if v["v"] == "bad" else ""), None) for v in person["votes"][:8]]
    for kind, _label in EVENT_KINDS:
        for d, line, u in ((person["events"] or {}).get(kind) or [])[:8]:
            latest.append((d, kind, {"debate": "Debate", "pq": "Question", "edm": "EDM"}[kind], line, u))
    latest.sort(key=lambda r: r[0] or "", reverse=True)
    ev_html = "".join('<div><span class="d">{0}</span><span class="pp-k {1}">{2}</span><span>{3}</span></div>'.format(
        e(_day(d)), k, lab, '<a href="{0}" target="_blank" rel="noopener">{1}</a>'.format(e(u), e(t)) if u else e(t))
        for d, k, lab, t, u in latest[:10])
    said = "".join('<div class="pp-q">“{0}”<small>{1} · {2} · <a href="/debate-packs/{3}.html#quotes">Debate pack</a> · '
                   '<a href="{4}" target="_blank" rel="noopener">Hansard ↗</a></small></div>'.format(
                       e(q if len(q) < 260 else q[:259].rsplit(" ", 1)[0] + "…"), e(title), e(_day(d)), e(slug), e(url))
                   for q, d, title, slug, url in person["said"][:3])
    overview = ('<section data-pane="overview"><div class="pp-two"><div class="pp-panel"><h3>Latest on our issues</h3>{0}</div>'
                '<div><div class="pp-panel"><h3>What they\'ve said{1}</h3>{2}</div>'
                '<div class="pp-panel"><h3>Votes on our issues <button data-go="votes">Full record →</button></h3>'
                '<p class="pp-empty">{3} recorded vote{4} · {5} with us · {6} against us{7}</p></div></div></div></section>').format(
        '<div class="pp-ev">' + ev_html + '</div>' if ev_html else '<p class="pp-empty">Nothing on our issues recorded yet.</p>',
        " · {0}".format(len(person["said"])) if person["said"] else "",
        said or '<p class="pp-empty">No quote from a debate pack yet.</p>', person["took"], "" if person["took"] == 1 else "s",
        person["good"], person["bad"], " (some automatic)" if person["auto"] else "")
    counts = {k: len((person["events"] or {}).get(k) or []) for k, _l in EVENT_KINDS}
    kinds = [(k, label) for k, label in EVENT_KINDS if not (k == "edm" and ch["slug"] != "mps")]      # EDMs are the Commons' alone
    tabs = [("overview", "Overview", "")] + [("votes", "Votes", len(person["votes"]))] + [
        (k, label, counts[k] if person["events"] is not None else "") for k, label in kinds] + [("bio", "Biography", "")]
    bar = '<nav class="pp-tabs" role="tablist">' + "".join(
        '<button data-tab="{0}" role="tab">{1}{2}</button>'.format(k, label, "<em>{0}</em>".format(n) if n != "" else "") for k, label, n in tabs) + '</nav>'
    body = overview + _votes_tab(person, ch) + "".join(_event_tab(person, k, label) for k, label in kinds) + _bio_tab(person)
    page = ("<!doctype html><html lang=\"en-GB\"><head><meta charset=\"utf-8\">"
            "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">"
            "<title>" + e(person["name"]) + " · Politician Profiles</title>"
            "<link href=\"https://fonts.googleapis.com/css2?family=Roboto:wght@300;400;500;700;900&family=Roboto+Mono:wght@500&display=swap\" rel=\"stylesheet\">"
            "<style>body{font-family:Roboto,-apple-system,'Segoe UI',sans-serif;color:#20242a;margin:0}/*__BRAND_CSS__*/" + PAGE_CSS + "</style>"
            "<!--__MEMBER_CARD__--></head><body>"
            '<div id="pp-card"></div>' + bar + body +
            "<script>window.PP_CARD = " + json.dumps(card_input(person, ch), ensure_ascii=False) + ";" + PAGE_JS + "</script></body></html>")
    return brand.inject(page)


# ---------------------------------------------------------------- the index

INDEX_CSS = """
.pi-tabs { display:flex; flex-wrap:wrap; gap:.15rem; border-bottom:1px solid #E3E8F0; margin:0 0 1rem; }
.pi-tabs button { border:0; background:none; font:700 .9rem Roboto, sans-serif; color:#5F6670; padding:.75rem .9rem; border-bottom:3px solid transparent; cursor:pointer; }
.pi-tabs button.on { color:#4285f4; border-color:#4285f4; }
.pi-tabs button em { font-style:normal; font-weight:500; color:#8A9097; margin-left:.25rem; }
.pi-bar { display:flex; flex-wrap:wrap; gap:.5rem; align-items:center; background:#fff; border-radius:14px; box-shadow:0 1px 3px #2B2F3314; padding:.6rem .7rem; margin-bottom:1rem; }
.pi-bar input, .pi-bar select { font:500 .86rem Roboto, sans-serif; border:1.5px solid #D6E4FD; border-radius:999px; padding:.45rem .9rem; background:#fff; color:#20242a; }
.pi-bar input { flex:1; min-width:14rem; }
.pi-bar .n { font:700 .78rem Roboto, sans-serif; color:#5F6670; }
.pi-grid { display:grid; grid-template-columns:repeat(auto-fill, minmax(17rem, 1fr)); gap:.6rem; }
.pi-c { display:grid; grid-template-columns:2.8rem minmax(0,1fr) auto; gap:.7rem; align-items:center; background:#fff; border-radius:12px; box-shadow:0 1px 3px #2B2F3314;
  padding:.6rem .7rem; color:#20242a; text-decoration:none; }
.pi-c:hover { box-shadow:0 0 0 2px #4285f4; }
.pi-av { width:2.8rem; height:2.8rem; border-radius:50%; background:#E8F0FE; color:#4285f4; font:700 .9rem Roboto, sans-serif; display:grid; place-items:center; overflow:hidden; position:relative; }
.pi-av img { position:absolute; inset:0; width:100%; height:100%; object-fit:cover; }
.pi-c b { display:block; font-size:.92rem; line-height:1.25; }
.pi-c small { display:block; color:#8A9097; font-size:.76rem; }
.pi-s { font:700 .72rem Roboto, sans-serif; text-align:right; white-space:nowrap; }
.pi-s .g { color:#1B7F3B; } .pi-s .b { color:#B80000; }
.pi-foot { color:#8A9097; font-size:.78rem; margin-top:1rem; }
"""

INDEX_JS = r"""
(function(){
  var D = window.PI_DATA, G = window.PI_GROUPS || {}, cur = null;
  var tabs = [].slice.call(document.querySelectorAll('.pi-tabs button'));
  var grid = document.getElementById('pi-grid'), q = document.getElementById('pi-q'), party = document.getElementById('pi-party'),
      who = document.getElementById('pi-who'), n = document.getElementById('pi-n');
  function esc(s){ return String(s == null ? '' : s).replace(/[&<>"]/g, function(c){ return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]; }); }
  function norm(s){ return String(s || '').toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, ''); }
  function draw(){
    var c = D[cur], qq = norm(q.value), pp = party.value, ww = who.value, set = ww ? new Set(G[ww] || []) : null;
    var rows = c.people.filter(function(p){ return (!qq || norm(p[1] + ' ' + p[3]).indexOf(qq) >= 0) && (!pp || p[2] === pp) && (!set || set.has(p[0])); });
    n.textContent = rows.length + ' of ' + c.people.length;
    grid.innerHTML = rows.map(function(p){
      var ini = p[1].split(/\s+/).filter(function(w){ return /^[A-Za-zÀ-ÿ]/.test(w) && !/^(Mr|Mrs|Ms|Miss|Dr|Sir|Dame|Lord|Lady|Baroness|Baron|Viscount|Earl|The|Rt|Hon|Professor|Prof)\.?$/i.test(w); }).slice(0, 2).map(function(w){ return w[0]; }).join('');
      return '<a class="pi-c" href="/politicians/' + cur + '/' + p[0].replace(/[^A-Za-z0-9_-]/g, '-') + '.html"><span class="pi-av">' + esc(ini) +
        (p[6] ? '<img loading="lazy" alt="" src="' + esc(p[6]) + '" onerror="this.remove()">' : '') + '</span><span><b>' + esc(p[1]) + '</b><small>' +
        (typeof ptag === 'function' ? ptag(p[2]) : esc(p[2]) + ' · ') + esc(p[3]) + '</small></span><span class="pi-s">' +
        (p[4] ? '<span class="g">' + p[4] + ' good</span><br>' : '') + (p[5] ? '<span class="b">' + p[5] + ' bad</span>' : '') + '</span></a>';
    }).join('') || '<p style="color:#5F6670">Nobody matches.</p>';
  }
  function open(slug){
    cur = slug; tabs.forEach(function(t){ t.classList.toggle('on', t.dataset.c === slug); });
    var parties = Array.from(new Set(D[slug].people.map(function(p){ return p[2]; }))).filter(Boolean).sort();
    party.innerHTML = '<option value="">All parties</option>' + parties.map(function(p){ return '<option>' + esc(p) + '</option>'; }).join('');
    who.hidden = slug !== 'mps'; who.value = '';
    document.getElementById('pi-votes').href = D[slug].votes;
    try { history.replaceState(null, '', '#' + slug); } catch (e) {}
    draw();
    // A devolved chamber's photos: its pack, fetched once (src/member_photos.py).
    var c = D[slug];
    if (c.pack && !c.packed) {
      c.packed = true;
      fetch(c.pack).then(function(r){ return r.ok ? r.json() : null; }).then(function(pk){
        if (!pk || !pk.photos) return;
        c.people.forEach(function(p){ if (!p[6] && pk.photos[p[0]]) p[6] = pk.photos[p[0]]; });
        if (cur === slug) draw();
      }).catch(function(){});
    }
  }
  tabs.forEach(function(t){ t.onclick = function(){ open(t.dataset.c); }; });
  [q, party, who].forEach(function(el){ el.addEventListener('input', draw); });
  var start = (location.hash || '').slice(1);
  open(D[start] ? start : 'mps');
})();
"""


def index_page(chambers, site_dir):
    from src import brand, parties
    data, groups = {}, (_page_data(os.path.join(site_dir, "5ca.html")).get("groups") or {})
    for ch in chambers:
        # A devolved chamber's photos are thumbnails (data URIs): the index
        # fetches its chamber's pack once (p[6] stays empty) rather than carry
        # them all; Westminster's are links to the Members API, as before.
        devolved = ch["code"] != "uk"
        data[ch["slug"]] = {"votes": VOTE_PAGE[ch["code"]], "people": [
            [p["key"], p["name"], p["party"], p["seat"], p["good"], p["bad"], None if devolved else _photo_src(p["photo"])]
            for p in ch["people"]]}
        if devolved and any(p["photo"] for p in ch["people"]):
            data[ch["slug"]]["pack"] = photo_pack(ch["code"])
    tabs = '<nav class="pi-tabs" role="tablist">' + "".join(
        '<button data-c="{0}" role="tab">{1}<em>{2}</em></button>'.format(ch["slug"], e(ch["label"]), len(ch["people"])) for ch in chambers) + '</nav>'
    bar = ('<div class="pi-bar"><input id="pi-q" type="search" placeholder="Find by name or seat" aria-label="Find a politician">'
           '<select id="pi-party" aria-label="Party"></select><select id="pi-who" aria-label="Who"><option value="">Everyone</option>'
           '<option value="cabinet">Cabinet</option><option value="shadow">Shadow Cabinet</option><option value="ministers">All ministers</option>'
           '<option value="marginal">Marginal seats</option></select><span class="n" id="pi-n"></span></div>')
    page = ("<!doctype html><html lang=\"en-GB\"><head><meta charset=\"utf-8\">"
            "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\"><title>Politician Profiles · CitizenGO staff</title>"
            "<link href=\"https://fonts.googleapis.com/css2?family=Roboto:wght@400;500;700;900&display=swap\" rel=\"stylesheet\">"
            "<style>body{font-family:Roboto,-apple-system,'Segoe UI',sans-serif;color:#20242a;margin:0}/*__BRAND_CSS__*//*__PARTY_CSS__*/" + INDEX_CSS + "</style></head><body>" +
            brand.header("Politicians", "Politician Profiles") + tabs + bar + '<div class="pi-grid" id="pi-grid"></div>'
            '<p class="pi-foot">Sitting members only. Each profile carries the member card, their votes on our issues and, for '
            'Westminster, their debates, questions and early day motions. <a id="pi-votes" href="/uk-votes.html">Every division on our issues →</a></p>'
            "<script>/*__PARTY_JS__*/\nwindow.PI_DATA = " + json.dumps(data, ensure_ascii=False, separators=(",", ":")) +
            ";\nwindow.PI_GROUPS = " + json.dumps(groups, separators=(",", ":")) + ";" + INDEX_JS + "</script></body></html>")
    return parties.inject(brand.inject(page))


# ---------------------------------------------------------------- writing

def write(site_dir, conn, today=None):
    """Every sitting member's profile and the index; {chamber slug: pages}."""
    from src import home_page, member_cards
    today = today or datetime.date.today()
    chambers = gather(conn, today, site_dir)
    done = {}
    for ch in chambers:
        folder = os.path.join(site_dir, "politicians", ch["slug"])
        os.makedirs(folder, exist_ok=True)
        for person in ch["people"]:
            rel = "politicians/{0}/{1}.html".format(ch["slug"], re.sub(r"[^A-Za-z0-9_-]", "-", person["key"]))
            page = member_cards.inject(profile_page(person, ch))
            with open(os.path.join(site_dir, rel), "w", encoding="utf-8") as handle:
                handle.write(home_page.wrap(page, rel))
        done[ch["slug"]] = len(ch["people"])
    with open(os.path.join(site_dir, "politicians.html"), "w", encoding="utf-8") as handle:
        handle.write(home_page.wrap(index_page(chambers, site_dir), "politicians.html"))
    return done
