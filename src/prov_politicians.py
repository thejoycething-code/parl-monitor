"""Canada's provincial and territorial legislators on the Politician Profiles
design (19 November 2026, Chris: "do all four", the second of them).

The federal members moved to the UK's design on 8 November
(src/country_politicians.py) and their old Markdown pages retired on 19
November; the provincial members (tools/prov_profiles.py ->
profiles/ca-prov/<prov>/, served at /ca/members/<prov>/) were the last on
the old pages. Each legislature now gets the same pages:

    /ca/provincial-politicians.html                 the index, a tab per legislature
    /ca/politicians/prov-<prov>/<key>.html          one page per member

WHO: every sitting member on the legislature's latest roster, and every
former member with a record on our ground (a recorded vote on a division on
our ground, a speech in a debate on our ground, or an old profile).

WHAT, from the store and the committed Markdown alone:
  votes     each recorded position on a division on our ground whose tally
            check passed, as tools/prov_profiles.votes reads them, shown as
            cast: no state of the provincial readings is signed on this
            page, so no vote carries a with-us or against-us mark here;
  debates   the debates on our ground they spoke in (prov_speeches), a line
            and a link each, never the words;
  service   each Legislature's term with party and seat (prov_member_terms)
            in the Biography tab's "In the Legislature" panel;
  5CA       the placement chips the provincial sheets give, as the weekly
            wrote them into the member's Markdown ("## 5CA placement"), and
            that section in full on the Overview.

    write(site_dir, conn, today, moved=None) -> {"<prov>": pages}

Read-only on the store. No fetch, no AI call.
"""

from __future__ import annotations

import os
import re

from src import country_politicians as cpol
from src import politicians as pol

FOLDER = "ca-prov"
SLUG = "prov-{0}"
INDEX = "ca/provincial-politicians.html"
HISTORY_WORDS = ("In the Legislature", "From the legislature's own records in the store (prov_member_terms).")
_CHIP = re.compile(r"^- (.+?) \([^)]*\): \*\*([+\-0]{1,2})\*\*", re.M)


def _tools():
    from tools import prov_profiles
    return prov_profiles


def _section(markdown, title):
    """One section of the old profile as HTML, without its own heading."""
    got = cpol.record_html(markdown, (title,)) if markdown else ""
    return re.sub(r"^<h3>.*?</h3>\s*", "", got, count=1, flags=re.S)


def chips(markdown):
    """[[area, column]] from the old profile's "## 5CA placement" lines."""
    part = (markdown or "").split("## 5CA placement", 1)
    if len(part) < 2:
        return []
    body = part[1].split("\n## ", 1)[0]
    return [[a.strip(), c] for a, c in _CHIP.findall(body)]


def _vote(v, tools):
    bill = "Bill {0}".format(v["number"]) if v.get("number") else ""
    title = " ".join(x for x in (bill, (v.get("title_en") or "")[:90] if bill else "") if x)
    title = title or " ".join((v.get("question") or "").split())[:110] or "A division"
    return {"d": (v.get("date") or "")[:10], "bill": title, "stage": v.get("stage") or v.get("vote_on") or "",
            "word": v.get("position") or "", "party": v.get("party_at_vote") or "", "v": None, "auto": False,
            "reb": False, "u": v.get("source_url"), "a": [], "res": v.get("result"), "y": v.get("yeas"), "n": v.get("nays")}


def _served(member_terms):
    served, parties = [], []
    for t in member_terms or []:
        leg = "{0}th Legislature".format(t["legislature"]) if t.get("legislature") else "Legislature"
        seat = " · ".join(x for x in (leg, t.get("riding") or "") if x)
        if t.get("start"):
            served.append((t["start"], t.get("end"), seat))
            if t.get("party"):
                if parties and parties[-1][0] == t["party"]:
                    parties[-1][2] = t.get("end")
                else:
                    parties.append([t["party"], t["start"], t.get("end")])
    return {"served": served, "parties": [tuple(p) for p in parties], "history_words": HISTORY_WORDS} if served else {}


def gather(conn, prov, tools=None):
    """The legislature's chamber row with its people, or None."""
    import sqlite3
    from src import ca_5ca_issues as issues, parties
    tools = tools or _tools()
    conn.row_factory = sqlite3.Row
    leg, _plural, title, seat_word = issues.LEGISLATURES[prov]
    province = issues.PROVINCE[prov]
    try:
        tool = tools._prov_5ca()
        vs = tools.votes(conn, prov, tool)
    except Exception as exc:                                # noqa: BLE001
        print("  [gap] {0} provincial votes not read ({1})".format(prov, exc))
        vs = {}
    sp, tm = tools.speeches(conn, prov), tools.terms(conn, prov)
    names = {}
    try:
        from src import intel
        names = intel.area_names(os.path.join(cpol.ROOT, "config", "taxonomy.yaml"))
    except Exception:                                       # noqa: BLE001
        names = {}
    old_index = cpol._old_index(os.path.join(FOLDER, prov))
    slug = SLUG.format(prov)
    ch = {"slug": slug, "label": province, "code": "ca", "chamber": leg, "title": title, "parliament": leg,
          "kinds": ("debate",), "labels": {"debate": "Debates"}, "index": "/" + INDEX,
          "votes_page": None, "votes_empty": None, "live": [], "history_words": HISTORY_WORDS}
    people = []
    for m in conn.execute("SELECT * FROM prov_members WHERE prov=? ORDER BY surname, name", (prov,)):
        key = m["member_key"]
        stem = old_index.get(str(key))
        md = None
        if stem:
            try:
                with open(os.path.join(cpol.PROFILES_DIR, FOLDER, prov, stem + ".md"), encoding="utf-8") as h:
                    md = h.read()
            except OSError:
                md = None
        if not (m["sitting"] == 1 or vs.get(key) or sp.get(key) or md):
            continue
        votes = [_vote(v, tools) for v in vs.get(key) or []]
        debates = [(g["date"] or "", "Spoke in: {0} ({1} speech{2}{3})".format(
            " ".join((g["debate"] or "a debate").split())[:120], g["n"], "" if g["n"] == 1 else "es",
            "; " + ", ".join(names.get(a, str(a)).lower() for a in g["areas"]) if g["areas"] else ""), g["url"])
            for g in sp.get(key) or []]
        debates.sort(key=lambda r: r[0], reverse=True)
        party = m["party"] or ""
        placement = _section(md, "5CA placement")
        people.append({
            "old": "/ca/members/{0}/{1}.html".format(prov, stem) if stem else None,
            "record": "", "archive": None, "placement": placement,
            "key": str(key), "slug": slug, "sitting": m["sitting"] == 1, "name": m["name"] or str(key),
            "party": party, "seat": m["riding"] or "", "colour": parties.info(party)[0] if party else None,
            "votes": votes, "own": len(votes), "took": len(votes), "good": 0, "bad": 0, "rebels": 0, "auto": False,
            "facts": _served(tm.get(key)), "chips": chips(md), "fca_url": None,
            "events": {"debate": debates}, "said": [], "photo": None, "bio": None,
            "whip": {"n": 0, "defied": []},
        })
    if not people:
        return None
    people.sort(key=lambda p: (p["name"].split()[-1].lower() if p["name"] else "", p["name"]))
    ch["people"] = people
    return ch


def index_spec(site_dir):
    return {
        "base": "/ca/politicians/", "eyebrow": "Canada · Provinces and territories",
        "title": "Provincial Politician Profiles", "page_title": "Provincial Politician Profiles · Canada · CitizenGO staff",
        "lang": "en", "placeholder": "Find by name, party or riding", "constituencies": None,
        "votes": "/ca-votes.html", "who": False, "postcode": False, "groups_page": None,
        "foot": ("Sitting members of each provincial and territorial legislature the monitor collects. "
                 "Votes are shown as cast; the placements are the provincial 5CA sheets'."),
        "more": ("Federal Politician Profiles", "/ca/politicians.html"),
    }


def write(site_dir, conn, today=None, moved=None, provs=None):
    """Each legislature's pages and the index; {"<prov>": pages}. A legislature
    that fails is left out, never the rest. moved gets {old page: new page}."""
    from src import ca_5ca_issues as issues, home_page, member_cards
    tools = _tools()
    done, chambers = {}, []
    for prov in provs or tools.PROVS:
        try:
            ch = gather(conn, prov, tools)
        except Exception as exc:                            # noqa: BLE001
            print("  [gap] {0} provincial politicians not built ({1})".format(prov, exc))
            continue
        if not ch:
            continue
        folder = os.path.join(site_dir, "ca", "politicians", ch["slug"])
        os.makedirs(folder, exist_ok=True)
        vdb = {}
        for person in ch["people"]:
            rel = "ca/politicians/{0}/{1}.html".format(ch["slug"], cpol.page_name(person["key"]))
            if moved is not None and person.get("old"):
                moved.setdefault(person["old"], "/" + rel)
            page = member_cards.inject(pol.profile_page(person, ch, vdb))
            with open(os.path.join(site_dir, rel), "w", encoding="utf-8") as handle:
                handle.write(home_page.wrap(page, rel))
        with open(os.path.join(folder, pol.VOTES_JS), "w", encoding="utf-8") as handle:
            handle.write(pol.votes_script(vdb))
        done[prov] = len(ch["people"])
        chambers.append(ch)
        if moved is not None:
            moved.setdefault("/ca/members/{0}/index.html".format(prov), "/{0}#{1}".format(INDEX, ch["slug"]))
    if chambers:
        chambers.sort(key=lambda c: issues.PROVINCE.get(c["slug"][5:], c["label"]))
        with open(os.path.join(site_dir, INDEX), "w", encoding="utf-8") as handle:
            handle.write(home_page.wrap(pol.index_page([dict(c, people=[p for p in c["people"] if p["sitting"]] or c["people"])
                                                        for c in chambers], site_dir, index_spec(site_dir)), INDEX))
        if moved is not None:
            moved.setdefault("/ca/members/provinces.html", "/" + INDEX)
    return done
