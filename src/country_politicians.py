"""Politician Profiles for every country edition: the UK's design, not the
old Markdown profiles.

Chris, 8 November 2026: "Can you explain why Canada's page on my dashboard
uses the old pages for politican profiles etc. Look at the UK for what pages
should look like", then "Add all countries to the new builder not just
Canada". The UK's profiles (src/politicians.py, 23 to 25 October 2026) were
built for the five UK chambers only; every other edition kept the generic
Markdown profiles (src/member_profiles.py -> /<edition>/members/). This
module gives every country with a vote page on the shared template
(src/country_votes.COUNTRIES: 24 countries and the European Parliament) the
UK's pages: the shared member card, the Overview (positions, recent
activity, loyalty and the whip), the Timeline, the Votes tab grouped by
bill, the Debates tab where the edition names who spoke, and the Biography
tab, with an index that has a tab per chamber, all drawn by
src/politicians.py's own renderers.

    write(site_dir, conn, today) -> {"<cc>/<chamber>": pages}

    /<edition>/politicians.html                   the index, a tab per chamber
    /<edition>/politicians/<chamber>/<key>.html   one page per sitting member

Latin America is one edition of several countries (country_site.LATAM): its
index has a tab per country and chamber ('cl-camara').

WHERE EACH PART COMES FROM, all already in the store or the repo:
  votes      the country's vote page data (src/country_votes.build), so a
             profile and /<cc>-votes.html can never disagree: each division
             with the member's own word, the party at the vote, the verdict
             (with us, against us) and whether they voted against their
             group's majority.
  card       the vote page's member card facts (src/member_cards.fields):
             photo, contact, committees, groups, declared interests, 5CA
             chips; for Canada also the post in the Ministry, as a
             parliamentary secretary or in the shadow cabinet.
  debates    the edition's debate items that name their speakers, where its
             adapter sets DEBATE_SPEAKERS (Canada so far).
  sitting    the member list's own flag where it keeps one; for a chamber
             whose list does not (Canada's Senate), the members recorded on
             its latest division, as the Canada 5CA sheets do.
  live bills the country tracker's bills whose next step is still to come.

Not yet collected outside the UK, and so not shown: written questions by
member, biographies (data/bios.json is the UK's) and free-vote notes.
Germany (its own vote page), Uruguay (no roll calls) and the older editions
with their own vote pages (Australia, Ireland, the US) keep their Member
profiles for now.

Read-only on the store. No fetch, no AI call.
"""

import datetime
import json
import os
import re

from src import ad_spend, lobbying, on_record, politicians as pol

# The parliaments tools/mp_ads.py reads Meta's Ad Library for (its ABROAD).
ADS_ABROAD = frozenset(("br", "ar", "cl", "mx", "au", "us"))

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# A chamber's own tab words where the vote data's chamber name is not the
# word staff use: (slug, tab label, member title). Others: the chamber's name.
CHAMBER_WORDS = {
    ("ca", "House of Commons"): ("mps", "MPs", "Member of Parliament"),
    ("ca", "Senate"): ("senators", "Senators", "Senator"),
    ("au", "House"): ("mps", "MPs", "Member of the House of Representatives"),
    ("au", "Senate"): ("senators", "Senators", "Senator"),
    ("us", "House"): ("representatives", "Representatives", "Representative"),
    ("us", "Senate"): ("senators", "Senators", "Senator"),
    ("ie", "Dáil"): ("tds", "TDs", "Teachta Dála"),
    ("ie", "Seanad"): ("senators", "Senators", "Senator"),
    ("de", "Bundestag"): ("mdbs", "Members of the Bundestag", "Member of the Bundestag"),
}
# The tracker's next step names its chamber first in Canada ("Senate (Order
# Paper): Second reading of Bill S-240"); elsewhere every live bill of the
# country shows on each chamber.
LIVE_WORDS = {("ca", "mps"): ("house",), ("ca", "senators"): ("senate",)}
SEAT_WORD = {"ca": "riding or province", "au": "electorate or state", "us": "state or district",
             "ie": "constituency", "de": "constituency or state list"}

_BILL = re.compile(r"\b(?:Bill\s+)?([CS]-\d+[A-Z]?)\b")


def bill_and_stage(d):
    """(bill, stage) for a Canadian division: the bill by its number and long
    title ('Bill C-218, An Act to amend the Criminal Code (medical assistance
    in dying)'), the stage as the record words it ('2nd reading', 'Third
    Reading - Amendment (Sen. Martin)'). A division on no bill is its own."""
    title = (d.get("t") or "").strip()
    long_title = (d.get("g") or "").strip()
    m = _BILL.search(title)
    if not m:
        return (long_title or title or "A division"), "Division"
    number = m.group(1)
    parts = [p.strip() for p in title.split(" - ")]
    if not long_title:                                  # no bill row: the record's own words for it
        rest = title[m.end():].lstrip(" ,")
        long_title = rest if rest.startswith("An Act") else (parts[0] if len(parts) >= 3 and parts[0] != number else "")
    bill = "Bill {0}, {1}".format(number, long_title) if long_title else "Bill " + number
    if len(parts) >= 3 and any(_BILL.fullmatch(p) for p in parts):   # the Senate's 'Short title - C-16 - Third Reading'
        at = next(i for i, p in enumerate(parts) if _BILL.fullmatch(p))
        stage = " - ".join(parts[at + 1:])
    else:
        stage = title[:m.start()].strip()
        stage = re.sub(r"\s+(?:of|to|for|on)$", "", stage).strip(" ,:-")
    return bill, (stage[:1].upper() + stage[1:]) if stage else "Division"


def _since(note):
    """'serving since 3 December 2018' -> '3 December 2018'."""
    m = re.search(r"since (.+)$", note or "")
    return m.group(1).strip() if m else None


def _posts(conn):
    """{person_id: current post}: the Ministry first, then a parliamentary
    secretary's title, then a shadow cabinet role."""
    out = {}
    for sql, rank in (("SELECT person_id, title FROM ca_gov_posts WHERE kind = 'ministry' AND gone_seen IS NULL "
                       "AND ended IS NULL ORDER BY precedence", 0),
                      ("SELECT person_id, title FROM ca_gov_posts WHERE kind = 'parliamentary_secretary' "
                       "AND gone_seen IS NULL ORDER BY title", 1),
                      ("SELECT person_id, role FROM ca_shadow_posts WHERE gone_seen IS NULL ORDER BY position", 2)):
        try:
            rows = conn.execute(sql).fetchall()
        except Exception:                                   # noqa: BLE001
            continue
        for pid, title in rows:
            if title and str(pid) not in out:
                out[str(pid)] = title
    return out


def _debates(conn, cc, today):
    """{member key: [(date, line, url)]} newest first: the debates on our
    ground they spoke in."""
    from src import member_profiles as mp
    out = {}
    for key, rows in mp.debates_of(mp.edition_items(conn, cc, today)).items():
        seen, lines = set(), []
        for r in sorted(rows, key=lambda r: (r.get("date") or "", r.get("key") or ""), reverse=True):
            if r.get("key") in seen:
                continue
            seen.add(r.get("key"))
            n = r.get("speeches")
            where = r.get("where") or ""
            line = "Spoke in: {0}{1}".format(r.get("title") or "a debate",
                                           " ({0}{1})".format(where, ", {0} speeches".format(n) if isinstance(n, int) and n > 1 else "")
                                           if where else "")
            lines.append((r.get("date") or "", line, r.get("url")))
        out[str(key)] = lines[:pol.EVENT_CAP]
    return out


def _live(cc, ed, site_dir, words, today):
    """The country's bills whose next step is still to come, from its
    edition's tracker; with `words`, only steps in that chamber."""
    try:
        items = pol._page_data(os.path.join(site_dir, ed, "tracker", "index.html")).get("items") or []
    except Exception:                                       # noqa: BLE001
        return []
    t = today.isoformat() if hasattr(today, "isoformat") else str(today)
    out = []
    for it in items:
        if it.get("type") != "bill" or not (it.get("next") or "") >= t or it.get("cc", cc) != cc:
            continue
        step = (it.get("next_label") or "").lower()
        if words and not any(step.startswith(w) for w in words):
            continue
        out.append((it["next"], it.get("title") or "", it.get("next_label") or it.get("stage") or "", it.get("url"),
                    [a for a in it.get("areas") or [] if isinstance(a, str)]))
    return sorted(out)[:6]


def _facts(card, post, since):
    """The UK card's facts from a country card (src/member_cards.fields)."""
    f = {}
    if card.get("ct"):
        f["ct"] = card["ct"]
    if card.get("com"):
        f["com"] = card["com"]
    if card.get("grp"):
        f["grp"] = card["grp"]
    if card.get("int"):
        f["int"] = card["int"]
    if post:
        f["post"] = post
    if since:
        f["since"] = since
    return f



def generic_bill_and_stage(d):
    """(bill, stage) for any other country's division: under its bill's title
    where the vote page names one, else the division's own title."""
    title = (d.get("t") or "").strip()
    bill = (d.get("g") or "").strip()
    if bill:
        return bill, (title if title and title != bill else "Division")
    return pol.bill_and_stage(title or "A division")


def edition_of(cc):
    from src import country_site
    return "latam" if cc in country_site.LATAM else cc


# Countries with a roster but no roll calls we can reach (Uruguay: the
# Parliament's site refuses us): profiles from the roster alone.
ROSTER_ONLY = ("uy",)
NO_ROLL_CALLS = {"uy": "Uruguay's Parliament publishes no member-level votes we can reach (its site refuses us), "
                       "so there is no voting record to show yet."}


def countries():
    """The countries this builds: every vote page on the shared template
    (src/country_votes.py, and Germany, the US, Ireland and Australia through
    src/older_vote_pages.py), and the roster-only countries."""
    from src import country_votes as cv, older_vote_pages as ovp
    out = list(cv.COUNTRIES)
    out += [c for c in ovp.ADAPTED + ROSTER_ONLY if c not in out]
    return tuple(out)


def vote_data(conn, cc, today):
    """The vote page's data for a country, in src/country_votes.build's shape."""
    from src import country_votes as cv, older_vote_pages as ovp
    if cc in ovp.ADAPTED:
        return ovp.build(conn, cc, today)
    if cc in ROSTER_ONLY:
        return {"members": [], "_keys": [], "cards": {}, "divisions": [], "words": [], "groups": [],
                "chambers": []}
    return cv.build(conn, cc, today)


def _slug(text):
    from src import member_cards
    return re.sub(r"[^a-z0-9]+", "-", member_cards.fold(text or "")).strip("-") or "members"


def _sitting(data, roster, chamber):
    """The member keys sitting in a chamber now: the member list's own flag;
    for a chamber whose list keeps none, everyone recorded on its latest
    division."""
    flagged = {m.key for m in roster if m.chamber == chamber and m.current is True and not m.stub}
    if flagged:
        return flagged
    keys = data.get("_keys") or []
    # The vote page's own flag (Germany, the US, Ireland, Australia: in office).
    rows = {str(keys[i]) for i, m in enumerate(data.get("members") or [])
            if i < len(keys) and m[2] == chamber and m[4] is True and not m[5]}
    if rows:
        return rows
    latest = next((d for d in data["divisions"] if (d.get("c") or "") == chamber and d.get("p")), None)
    if latest is None:
        # No roll calls at all (Uruguay): the roster, as it is listed.
        if not data["divisions"]:
            return {m.key for m in roster if m.chamber == chamber and m.current is not False and not m.stub}
        return set()
    return {str(keys[p[0]]) for p in latest["p"] if p[0] < len(keys)}


def chamber_words(cc, chamber, prefix=None):
    """(slug, tab label, member title) for a chamber; the slug carries the
    country in an edition of several countries (Latin America)."""
    slug, label, title = CHAMBER_WORDS.get((cc, chamber), (_slug(chamber), chamber, "Member, " + chamber))
    if prefix is None:
        prefix = edition_of(cc) != cc
    return ("{0}-{1}".format(cc, slug) if prefix else slug), label, title


def page_name(key):
    return re.sub(r"[^A-Za-z0-9_-]", "-", str(key))


def profile_url(cc, chamber, key):
    """The member's Politician Profile, as write() names it: the vote page's
    member card links it (src/country_votes._cards, 9 November 2026)."""
    if not chamber or cc not in countries():
        return None
    return "/{0}/politicians/{1}/{2}.html".format(edition_of(cc), chamber_words(cc, chamber)[0], page_name(key))


def questions_of(conn, cc, roster):
    """{member key: [(date, line, url)]}: the country's questions on our
    ground by asker. The chamber collectors' printed askers are matched by
    name (src/member_questions.py, 9 November 2026: Chris, "Start doing the
    name matching"); the countries whose member list reads its own questions
    (src/member_profiles Spec.questions: Germany, Austria, Slovakia, the EU,
    Uruguay) through that list's own resolver."""
    from src import member_profiles as mp, member_questions as mq
    members = [(m.key, m.name, m.chamber) for m in roster if not m.stub]
    if cc in mq.COUNTRIES:
        got, stats = mq.by_member(conn, cc, members)
        if stats["matched"] or stats["unmatched"]:
            print("  {0} politicians: questions, {1} asker(s) matched, {2} not{3}".format(
                cc, stats["matched"], stats["unmatched"],
                " (e.g. " + "; ".join(stats["names"][:5]) + ")" if stats["names"] else ""))
        return got
    spec = mp.SPECS.get(cc)
    if not spec or not spec.questions or not roster:
        return {}
    import sqlite3
    conn.row_factory = sqlite3.Row
    ros = mp.Roster(list(roster))
    out = {}
    for row in spec.questions(conn, set()):
        m = ros.resolve(row.get("member_id"), row.get("name"), make_stub=False)
        if m is None:
            continue
        role = row.get("role") or "question"
        out.setdefault(m.key, []).append((row.get("date") or "", "{0}{1}: {2}".format(
            role[:1].upper(), role[1:], row.get("title") or ""), row.get("url")))
    for v in out.values():
        v.sort(key=lambda x: x[0], reverse=True)
    return out


# The older pages' words for a Yes and a No (src/older_vote_pages.WORDS).
OWN_SIDE = {"Ja": "aye", "Tá": "aye", "Nein": "no", "Níl": "no"}


# THE OLD MEMBER PAGES RETIRE (19 November 2026, Chris: "remove old pages
# entirely and fix all links", then "Port 3 sections, then remove"). The
# Markdown profiles (src/member_profiles.py, profiles/<cc>/, still written by
# each weekly and committed) carried three sections these pages did not:
# length of service, party history and attendance. Each profile here now
# shows them, as the weekly wrote them, in the Biography tab's "From the
# member's record" panel; the deploy then removes the old /<edition>/members/
# page and points every link to it here (tools/make_politicians.py,
# src/country_pages.retire_member_pages, tools/wrap_site.py). Canada's
# provincial legislators have no profile here yet and keep theirs.
RECORD_SECTIONS = ("Length of service", "Party history", "Attendance")
PROFILES_DIR = os.path.join(ROOT, "profiles")


_OLD = {}


def _old_index(cc, directory=None):
    """{source id: stem} of the old profiles in profiles/<cc>/."""
    folder = os.path.join(directory or PROFILES_DIR, cc)
    if folder not in _OLD:
        found = {}
        for name in sorted(os.listdir(folder)) if os.path.isdir(folder) else []:
            if name.endswith(".md") and name != "index.md":
                with open(os.path.join(folder, name), encoding="utf-8") as handle:
                    m = re.search(r"^- \*\*Source id:\*\* `([^`]+)`", handle.read(4000), re.M)
                if m:
                    found.setdefault(m.group(1), name[:-3])
        _OLD[folder] = found
    return _OLD[folder]


def old_profile(cc, member, directory=None):
    """(stem, Markdown) of the member's old profile in profiles/<cc>/, found by
    the "Source id" line the weekly writes (the file's name as a fallback), or None."""
    from src import member_profiles as mp
    if member is None or getattr(member, "stub", False):
        return None
    folder = os.path.join(directory or PROFILES_DIR, cc)
    stem = _old_index(cc, directory).get(str(getattr(member, "key", "")))
    if stem is None:
        try:
            stem = mp.filename(member)[:-3]
        except Exception:                                   # noqa: BLE001
            return None
    try:
        with open(os.path.join(folder, stem + ".md"), encoding="utf-8") as handle:
            return stem, handle.read()
    except OSError:
        return None


_REL_LINK = re.compile(r"\[([^\]]+)\]\((?![a-z]+:|/)[^)]*\)")


def record_html(markdown, sections=RECORD_SECTIONS):
    """The old profile's sections (RECORD_SECTIONS, or every one when
    sections is None) as HTML, in their order; "" when it has none. A link
    to another of the old Markdown files is left as its text: those pages
    are gone."""
    from src import partner
    keep, part = [], None
    for line in _REL_LINK.sub(r"\1", markdown).splitlines():
        if line.startswith("## "):
            title = line[3:].strip()
            part = title if sections is None or title in sections else None
            if part:
                keep.append("### " + part)
            continue
        if line.startswith("# "):
            part = None
        if part:
            keep.append(line)
    if not keep:
        return ""
    full = partner.to_html("# x\n\n" + "\n".join(keep), "x")
    body = full[full.index("<body>") + len("<body>"):full.rindex("</body>")]
    body = re.sub(r'\s*<div class="masthead">.*?</div>\n?', "", body, count=1, flags=re.S)
    return re.sub(r"<h1>.*?</h1>\n?", "", body, count=1, flags=re.S).strip()


def gather(conn, cc, today, site_dir, prefix=False):
    """[{chamber row, people: [person]}] for one country's chambers."""
    import sqlite3
    from src import country_votes as cv, member_cards, member_profiles as mp, parties
    today = today.isoformat() if hasattr(today, "isoformat") else str(today)     # the editions take ISO text
    data = vote_data(conn, cc, today)
    conn.row_factory = sqlite3.Row
    try:
        roster = list(mp.roster(conn, mp.SPECS[cc]).by_key.values())
    except Exception:                                       # noqa: BLE001
        roster = []
    conn.row_factory = sqlite3.Row
    by_key = {m.key: m for m in roster}
    from src import country_bios
    bios = country_bios.load()                              # tools/fetch_bios.py --countries (the Mini)
    posts = _posts(conn) if cc == "ca" else {}
    speakers = False
    try:
        import importlib
        speakers = bool(getattr(importlib.import_module("src.editions.{0}".format(cc)), "DEBATE_SPEAKERS", False))
    except Exception:                                       # noqa: BLE001
        speakers = False
    questions = {}
    try:
        questions = questions_of(conn, cc, roster)
    except Exception as exc:                                # noqa: BLE001
        print("  [gap] {0} politicians: no questions ({1})".format(cc, exc))
    finally:
        conn.row_factory = sqlite3.Row
    debates = {}
    if speakers:
        try:
            debates = _debates(conn, cc, today)
        except Exception as exc:                            # noqa: BLE001
            print("  [gap] {0} politicians: no debates ({1})".format(cc, exc))
        finally:
            conn.row_factory = sqlite3.Row
    us = us_extras(conn, today) if cc == "us" else None
    keys = [str(k) for k in data.get("_keys") or []]
    index_of = {k: i for i, k in enumerate(keys)}
    cards = data.get("cards") or {}
    words, groups = data["words"], data["groups"]
    rows_of = {}
    for d in data["divisions"]:
        for p in d["p"]:
            rows_of.setdefault(p[0], []).append((d, p))
    # Each country's own words for a Yes and a No (src/country_votes.side_of:
    # "Za", "Pour", "Yea"), so its whipped votes are found, not only English ones.
    def side_of(word, cc=cc):
        return ({"yea": "aye", "nay": "no"}.get(cv.side_of(cc, word) or "") or pol._SIDE.get(word)
                or OWN_SIDE.get(word))
    lines = pol.party_lines(data, {}, side_of)
    split = bill_and_stage if cc == "ca" else generic_bill_and_stage
    # A committee's divisions belong to its House's profiles (Ireland's
    # "Dáil committee"), never a tab of their own.
    def house_of(c):
        c = c or ""
        return c[:-len(" committee")] if c.endswith(" committee") else c
    for d in data["divisions"]:
        d["c"] = house_of(d.get("c"))
    chambers = []
    for c in data.get("chambers") or []:
        if house_of(c) not in chambers:
            chambers.append(house_of(c))
    for m in roster:
        if m.chamber and (m.current is True or (cc in ROSTER_ONLY and m.current is not False)) \
                and m.chamber not in chambers:
            chambers.append(m.chamber)
    ed = edition_of(cc)
    name = mp.country_name(cc)
    sitting_of = {ch: _sitting(data, roster, ch) for ch in chambers}
    # Sitting members no division names still get the card's facts.
    missing = [(k, by_key[k].shown if k in by_key else k) for ks in sitting_of.values() for k in ks if k not in index_of]
    try:
        extra = member_cards.fields(conn, cc, missing, today) if missing else {}
    except Exception:                                       # noqa: BLE001
        extra = {}
    finally:
        conn.row_factory = sqlite3.Row
    out = []
    for chamber in chambers:
        slug, label, title = chamber_words(cc, chamber, prefix)
        if prefix:
            label = "{0} · {1}".format(name, label)
        own = sum(1 for d in data["divisions"] if (d.get("c") or "") == chamber)
        ch = {"slug": slug, "label": label, "code": cc, "chamber": chamber, "title": title,
              "parliament": chamber, "kinds": (("debate",) if speakers else ()) + (("pq",) if questions else ()),
              "index": "/{0}/politicians.html".format(ed),
              "votes_page": "/votes-countries.html" if cc in ROSTER_ONLY else None,
              "votes_empty": NO_ROLL_CALLS.get(cc),
              "live": _live(cc, ed, site_dir, LIVE_WORDS.get((cc, slug.split("-", 1)[-1] if prefix else slug)), today)}
        if us is not None:
            ch.update(US_WORDS)
        people = []
        # Every member the vote page shows gets a page (its cards link them,
        # src/country_votes._cards); the index lists the sitting members only.
        recorded = {keys[i] for i, m in enumerate(data["members"])
                    if i < len(keys) and m[2] == chamber and not m[5]}
        for key in sorted(sitting_of[chamber] | recorded):
            i = index_of.get(key)
            m = data["members"][i] if i is not None else None
            r = by_key.get(key)
            card = cards.get(str(i), {}) if i is not None else extra.get(key, {})
            votes = []
            for d, p in rows_of.get(i, []) if i is not None else []:
                bill, stage = split(d)
                verdict = "good" if i in (d.get("wu") or []) else "bad" if i in (d.get("wa") or []) else None
                votes.append({"d": d["d"], "bill": bill, "stage": stage, "word": words[p[1]] if p[1] < len(words) else "",
                              "party": groups[p[2]] if isinstance(p[2], int) and p[2] < len(groups) else "",
                              "v": verdict, "auto": bool(d.get("v") and d["v"].get("auto")) and verdict is not None,
                              "reb": i in (d.get("rb") or []), "u": d.get("u"), "a": d.get("a") or [],
                              "res": d.get("r"), "y": d.get("y"), "n": d.get("n")})
            votes.sort(key=lambda v: v["d"] or "", reverse=True)
            shown = (m[0] if m else None) or (r.shown if r else key)
            party = (m[1] if m else None) or (r.party if r else "") or ""
            seat = (m[3] if m else None) or (r.region if r else "") or ""
            old = old_profile(cc, r)
            people.append({
                "old": "{0}{1}.html".format(members_base(ed, cc), old[0]) if old else None,
                "record": record_html(old[1]) if old else "",
                "key": key, "slug": slug, "sitting": key in sitting_of[chamber], "name": shown, "party": party, "seat": seat,
                "colour": parties.info(party)[0] if party else None,
                "votes": votes, "own": own, "took": len(votes),
                "good": sum(1 for v in votes if v["v"] == "good"), "bad": sum(1 for v in votes if v["v"] == "bad"),
                "rebels": sum(1 for v in votes if v["reb"]), "auto": any(v["auto"] for v in votes),
                "facts": dict(_facts(card, posts.get(key), _since(m[6] if m and len(m) > 6 else None)),
                              **((us["history"].get(key) or {}) if us is not None else {})),
                "chips": card.get("fca") or [], "fca_url": card.get("fcau"),
                "events": _events(key, debates, questions, us), "said": [],
                "photo": pol._devolved_photo(cc, key), "bio": bios.get("{0}:{1}".format(cc, key)),
                "whip": pol.whip_record(i, rows_of.get(i, []), lines, words, groups, side_of) if i is not None else {"n": 0, "defied": []},
                "ad_spend": ad_spend.summary(conn, cc, key),
                "ads": on_record.ads_summary(conn, key, cc) if cc in ADS_ABROAD else None,
                "fec_media": ad_spend.fec_summary(conn, cc, key),
                "lobbying": lobbying.summary(conn, cc, key, today),
            })
        # FORMER MEMBERS (19 November 2026, Chris: "do all four"): a member
        # with an old Markdown profile whom no vote page shows lost their page
        # when the old pages retired. Each gets a page here: the card, and
        # their whole record as the weekly wrote it (votes, debates, service,
        # placement) on the Overview. Never on the index, which lists the
        # sitting members.
        have = {p["key"] for p in people}
        for key, stem in sorted(_old_index(cc).items()):
            r = by_key.get(key)
            if key in have or r is None or getattr(r, "stub", False) or (r.chamber or chambers[0]) != chamber:
                continue
            old = old_profile(cc, r)
            if not old:
                continue
            party = r.party or ""
            people.append({
                "old": "{0}{1}.html".format(members_base(ed, cc), old[0]), "record": "",
                "archive": record_html(old[1], None),
                "key": key, "slug": slug, "sitting": False, "name": r.shown or key, "party": party, "seat": r.region or "",
                "colour": parties.info(party)[0] if party else None,
                "votes": [], "own": own, "took": 0, "good": 0, "bad": 0, "rebels": 0, "auto": False,
                "facts": {}, "chips": [], "fca_url": None, "events": _events(key, debates, questions, us), "said": [],
                "photo": pol._devolved_photo(cc, key), "bio": bios.get("{0}:{1}".format(cc, key)),
                "whip": {"n": 0, "defied": []},
            })
        if not people:
            continue
        people.sort(key=lambda p: (p["name"].split()[-1].lower() if p["name"] else "", p["name"]))
        ch["people"] = people
        out.append(ch)
    return drop_shadow_chambers(out)


# The US Congress (18 November 2026, Chris: "build the politician profile
# pages for the US"): bills and floor speeches on our ground, and every spell
# in Congress, from src/us_politicians.py; the words the UK's design uses for
# its own parliament, in the US's terms.
US_WORDS = {
    "kinds": ("debate", "bill"),
    "labels": {"debate": "Speeches"},
    "groups_word": "caucus offices",
    "interests_where": "in the Member's latest annual financial disclosure to the Clerk of the House",
    "timeline_what": "votes, floor speeches, bills sponsored (cosponsorships are on the Bills tab) and elections",
    "timeline_skip": ("Cosponsored ",),
}
US_HISTORY = ("In Congress", "Every term in the House and the Senate, from congress-legislators (public domain).")


def us_extras(conn, today):
    """{"debate", "bill": {bioguide: rows}, "history": {bioguide: facts}} (src/us_politicians.py)."""
    import sqlite3
    from src import readings5ca as r5, us_politicians as up
    try:
        read = r5.load_stance(os.path.join(ROOT, "config", "us_stance.yaml"), "bills")
    except Exception:                                       # noqa: BLE001
        read = {}
    conn.row_factory = None
    try:
        got = up.events(conn, bill_keys=read)
        hist = up.history(conn, today)
    finally:
        conn.row_factory = sqlite3.Row
    for h in hist.values():
        h["history_words"] = US_HISTORY
    print("  us politicians: bills on our ground for {0} member(s), floor speeches for {1}, service for {2}".format(
        len(got["bill"]), len(got["debate"]), len(hist)))
    return {"debate": got["debate"], "bill": got["bill"], "history": hist}


def _events(key, debates, questions, us):
    ev = {"debate": debates.get(key, []), "pq": questions.get(key, [])}
    if us is not None:
        ev["debate"] = us["debate"].get(key, [])[:pol.EVENT_CAP]
        ev["bill"] = us["bill"].get(key, [])[:pol.EVENT_CAP]
    return ev


def drop_shadow_chambers(chambers):
    """Leave out a chamber whose members all have pages in another one (13
    November 2026). The member list names a house by its own code ("camara",
    "kamer", "congreso") and the vote data by its name ("Câmara dos
    Deputados"), so the same house was built twice: 940 orphan pages in
    Brazil, Belgium and Spain that no index linked. Two real chambers never
    share a member key."""
    keys = [{p["key"] for p in ch["people"]} for ch in chambers]
    out = []
    for i, ch in enumerate(chambers):
        shadow = any(j != i and keys[i] <= keys[j] and (keys[i] < keys[j] or j < i)
                     for j in range(len(chambers)))
        if shadow:
            print("  {0} politicians: {1} ({2} page(s)) left out, every member is under another chamber".format(
                ch["code"], ch["slug"], len(ch["people"])))
            continue
        out.append(ch)
    return out


def index_spec(ed, site_dir):
    """The index's words and links for an edition (src/politicians.index_page)."""
    from src import country_site, member_profiles as mp
    ccs = [cc for cc in country_site.members(ed) if cc in countries()]
    name = "Latin America" if ed == "latam" else mp.country_name(ed)
    debates = "" if ed != "ca" else " and the debates on our issues they spoke in"
    return {
        "base": "/{0}/politicians/".format(ed), "eyebrow": "{0} · Politicians".format(name),
        "title": "Politician Profiles", "page_title": "Politician Profiles · {0} · CitizenGO staff".format(name),
        "lang": "en", "placeholder": "Find by name, {0}".format(SEAT_WORD.get(ed, "seat or region")),
        "constituencies": "/{0}/constituencies.html".format(ed)
        if os.path.exists(os.path.join(site_dir, ed, "constituencies.html")) else None,
        "votes": "/{0}-votes.html".format(ccs[0]) if len(ccs) == 1 else "/votes-countries.html",
        "who": False, "postcode": False, "groups_page": None,
        "foot": "Sitting members only. Each profile carries the member card, their votes on our issues{0}.".format(debates),
        "more": ("State legislators", "/us/state-legislators.html") if ed == "us" else
        ("Provincial and territorial members", "/ca/provincial-politicians.html")
        if ed == "ca" and os.path.exists(os.path.join(site_dir, "ca", "provincial-politicians.html")) else
        ("Provincial and territorial members", "/ca/members/provinces.html")
        if ed == "ca" and os.path.exists(os.path.join(site_dir, "ca", "members", "provinces.html")) else None,
    }


def members_base(ed, cc):
    from src import country_pages
    return country_pages.members_base(ed, cc)


def write(site_dir, conn, today=None, only=None, moved=None):
    """Every sitting member's profile and the index, per edition;
    {"<cc>/<chamber>": pages}. A country that fails is left out (its edition
    keeps its Member profiles link), never the rest. moved, when given, gets
    {old member page: this profile} for each member who had one."""
    today = today or datetime.date.today()
    done, by_ed = {}, {}
    for cc in (only or countries()):
        by_ed.setdefault(edition_of(cc), []).append(cc)
    db = _store_path(conn)
    workers = max(1, int(os.environ.get("PM_BUILD_WORKERS") or 1))
    if workers > 1 and db and len(by_ed) > 1:
        return _write_side_by_side(site_dir, db, today, by_ed, workers, moved)
    for ed, ccs in by_ed.items():
        _write_edition(site_dir, conn, today, ed, ccs, done, moved)
    return done


def _store_path(conn):
    try:
        rows = conn.execute("PRAGMA database_list").fetchall()
    except Exception:                                       # noqa: BLE001
        return None
    return next((r[2] for r in rows if r[1] == "main"), None) or None


def _edition_work(site_dir, db_path, today, ed, ccs, site_state):
    import contextlib
    import io
    from src import country_site, db
    if site_state is not None:
        country_site.use_site(site_state)
    buf = io.StringIO()
    done, moved = {}, {}
    with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
        conn = db.connect(db_path)
        try:
            _write_edition(site_dir, conn, today, ed, ccs, done, moved)
        finally:
            conn.close()
    return done, moved, buf.getvalue()


def _write_side_by_side(site_dir, db_path, today, by_ed, workers, moved):
    """THE EDITIONS SIDE BY SIDE (29 November 2026, Chris: "Do all five" of
    the deploy speed-ups): each edition's profiles in their own process
    (PM_BUILD_WORKERS, set by the deploy), printed lines in the usual order,
    `moved` filled in the same order."""
    import concurrent.futures
    import multiprocessing
    import sys
    import traceback
    from src import country_site
    done = {}
    ctx = multiprocessing.get_context("spawn")
    eds = list(by_ed.items())
    with concurrent.futures.ProcessPoolExecutor(max_workers=workers, mp_context=ctx) as pool:
        futures = [pool.submit(_edition_work, site_dir, db_path, today, ed, ccs,
                               getattr(country_site, "SITE_DIR", None)) for ed, ccs in eds]
        for (ed, ccs), fut in zip(eds, futures):
            try:
                got, got_moved, text = fut.result()
            except Exception:                               # noqa: BLE001
                traceback.print_exc()
                print("  [gap] {0} politicians: their process failed; built here instead".format(ed))
                from src import db
                got, got_moved, text = {}, {}, ""
                conn = db.connect(db_path)
                try:
                    _write_edition(site_dir, conn, today, ed, ccs, got, got_moved)
                finally:
                    conn.close()
            sys.stdout.write(text)
            sys.stdout.flush()
            done.update(got)
            if moved is not None:
                for k, v in got_moved.items():
                    moved.setdefault(k, v)
    return done


def _write_edition(site_dir, conn, today, ed, ccs, done, moved):
    from src import home_page, member_cards
    chambers = []
    for cc in ccs:
        try:
            chambers += gather(conn, cc, today, site_dir, prefix=ed != cc)
        except Exception as exc:                        # noqa: BLE001
            print("  [gap] {0} politicians not built ({1})".format(cc, exc))
    if not chambers:
        return
    for ch in chambers:
        folder = os.path.join(site_dir, ed, "politicians", ch["slug"])
        os.makedirs(folder, exist_ok=True)
        vdb = {}                                        # the chamber's one vote list (src/politicians.py VOTES_JS)
        for person in ch["people"]:
            rel = "{0}/politicians/{1}/{2}.html".format(ed, ch["slug"], page_name(person["key"]))
            if moved is not None and person.get("old"):
                moved.setdefault(person["old"], "/" + rel)
            page = member_cards.inject(pol.profile_page(person, ch, vdb))
            with open(os.path.join(site_dir, rel), "w", encoding="utf-8") as handle:
                handle.write(home_page.wrap(page, rel))
        with open(os.path.join(folder, pol.VOTES_JS), "w", encoding="utf-8") as handle:
            handle.write(pol.votes_script(vdb))
        done["{0}/{1}".format(ch["code"], ch["slug"])] = len(ch["people"])
    rel = "{0}/politicians.html".format(ed)
    with open(os.path.join(site_dir, rel), "w", encoding="utf-8") as handle:
        handle.write(home_page.wrap(pol.index_page([dict(ch, people=[p for p in ch["people"] if p["sitting"]]) for ch in chambers],
                                                         site_dir, index_spec(ed, site_dir)), rel))
