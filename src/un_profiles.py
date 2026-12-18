"""UN profiles on the staff site (18 December 2026, Chris: "Sort out members,
key representatives and delegations for the UN too ... build a personal
profile based on what they've done in their member state countries /
nations and at the UN").

    /un/members.html            every member and observer state
    /un/states/<slug>.html      a state: its mission, delegation, past heads
                                of mission, speeches and votes on our issues
    /un/people/<id>.html        a head of mission or past envoy: their career
                                at home (Wikidata) and at the UN (the store)

From un_missions, un_diplomats, un_people (src/un_people.py), un_speeches
and un_resolutions / un_state_votes. States, not members: nothing here is a
score. Built by tools/make_politicians.py in every deploy; never fatal.
"""

from __future__ import annotations

import glob
import hashlib
import html
import json
import os
import re

from src import un_people as up
from src.us_state_legislators import FIND_JS, _area_name, _clip, _day, _shell, e

FOLDER = "un"
SHOWN = 60
POSITION = {"for": "Yes", "against": "No", "abstain": "Abstain", "not voting": "Not voting"}


ROLE_NAMES = {"head": "head of delegation", "representative": "representative",
              "alternate": "alternate representative", "adviser": "adviser", "delegate": "delegate"}
BODY_NAMES = {"csw": "Commission on the Status of Women", "cpd": "Commission on Population and Development"}


def _nth(n):
    return "{0}{1}".format(n, "th" if 10 <= n % 100 <= 20 else {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th"))


def slug(text):
    return re.sub(r"[^a-z0-9]+", "-", up.fold(text)).strip("-") or "x"


def _areas(raw):
    try:
        return [a for a in json.loads(raw or "[]") if a != 11]
    except (TypeError, ValueError):
        return []


def _has(conn, table):
    return bool(conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (table,)).fetchone())


def gather(conn):
    """{mission: state dict}; and {person id: person dict}."""
    states, people = {}, {}
    if not _has(conn, "un_missions"):
        return states, people
    for m in conn.execute("SELECT mission, name, long_name, member_since, category, website, address, "
                          "phone, email FROM un_missions WHERE category IN ('1', '2') ORDER BY name"):
        states[m[0]] = {"mission": m[0], "name": m[1] or m[0].title(), "long_name": m[2],
                        "member_since": m[3], "observer": m[4] == "2", "website": m[5], "address": m[6],
                        "phone": m[7], "email": m[8], "slug": slug(m[1] or m[0]), "delegation": [],
                        "past": [], "speeches": [], "votes": [], "ga": {}, "cm": {},
                        "upr_got": [], "upr_made": []}
    names = {k: (v["name"], v["long_name"]) for k, v in states.items()}
    keymap = {}
    for k, v in states.items():
        for key in up.state_keys(k, v["name"], v["long_name"] or ""):
            keymap.setdefault(key, k)

    def state_of(name):
        for key in up.state_keys(name):
            if key in keymap:
                return keymap[key]
        return None

    latest = (conn.execute("SELECT MAX(last_seen) FROM un_diplomats").fetchone() or [None])[0]
    pcareer = {}
    if _has(conn, "un_people"):
        for q, n, d, b, posts, pos, sp in conn.execute(
                "SELECT qid, name, description, born, envoy_posts, positions, spouses FROM un_people"):
            pcareer[q] = {"qid": q, "name": n, "description": d, "born": b,
                          "posts": json.loads(posts or "[]"), "positions": json.loads(pos or "[]"),
                          "spouses": json.loads(sp or "[]")}
    cols = ("diplomat_id", "mission", "title", "first_name", "last_name", "name", "rank", "function",
            "position", "appointed", "credentials", "phone", "email", "qid", "first_seen", "last_seen")
    dips = [dict(zip(cols, r)) for r in conn.execute("SELECT " + ", ".join(cols) + " FROM un_diplomats")]
    for d in dips:
        st = states.get(d["mission"])
        if not st:
            continue
        d["current"] = d["last_seen"] == latest
        d["head"] = up.is_head(d["function"])
        if d["current"]:
            st["delegation"].append(d)
        if d["head"] or d["qid"]:
            pid = d["qid"] or "bb-" + d["diplomat_id"]
            p = people.setdefault(pid, {"id": pid, "name": d["name"], "mission": d["mission"],
                                        "career": pcareer.get(d["qid"]), "roles": [], "speeches": []})
            p["roles"].append(d)
    # Past heads of mission, 2010 on, from Wikidata's envoy posts.
    for q, c in pcareer.items():
        for st_name, start, end in c["posts"]:
            k = state_of(st_name or "")
            if not k:
                continue
            states[k]["past"].append((start, end, q, c["name"]))
            people.setdefault(q, {"id": q, "name": c["name"], "mission": k, "career": c, "roles": [],
                                  "speeches": []})
    # General Assembly delegations 2010-17 (src/un_delegations.py), and the
    # same person's earlier sessions where the folded name is theirs alone
    # within that state.
    by_name, by_sess = {}, {}
    if _has(conn, "un_delegates"):
        for body, sess, mission, role, title, name, key, function in conn.execute(
                "SELECT body, session, mission, role, title, name, name_key, function FROM un_delegates"
                " WHERE mission IS NOT NULL ORDER BY body DESC, session, heading, seq"):
            st = states.get(mission)
            if not st:
                continue
            row = {"body": body, "session": sess, "role": role, "title": title, "name": name, "function": function}
            if body == "ga":
                st["ga"].setdefault(sess, []).append(row)
                by_sess.setdefault((mission, sess), []).append((key, name))
            else:
                st["cm"].setdefault((sess, body), []).append(row)
                by_sess.setdefault((mission, ("year", sess)), []).append((key, name))
            by_name.setdefault((mission, key), []).append(row)
        for p in people.values():
            p["ga"] = by_name.get((p["mission"], up.fold(p["name"])), [])
    for st in states.values():
        st["past"] = sorted(set(st["past"]), key=lambda x: (x[0] or x[1] or ""), reverse=True)
        st["delegation"].sort(key=lambda d: (not d["head"], (d["function"] or "").startswith("Deputy"),
                                             d["position"] or 999, d["last_name"] or ""))
    # Speeches on our issues, linked to a diplomat where one is certain.
    if _has(conn, "un_speeches"):
        sp = list(conn.execute("SELECT speech_id, speaker, state, body, date, symbol, url, words, areas "
                               "FROM un_speeches ORDER BY date DESC"))
        links = up.link_speakers([(r[0], r[1], r[2]) for r in sp], dips, names)
        by_did = {}
        for pid, p in people.items():
            for d in p["roles"]:
                by_did[d["diplomat_id"]] = pid
        for r in sp:
            k = state_of(r[2] or "")
            if not k:
                continue
            row = {"id": r[0], "speaker": r[1], "body": r[3], "date": r[4], "symbol": r[5], "url": r[6],
                   "words": r[7], "areas": _areas(r[8]), "person": by_did.get(links.get(r[0]))}
            if not row["person"] and r[4]:
                row["person"] = _delegate_person(k, r[1], r[4], by_sess, by_name, people)
            states[k]["speeches"].append(row)
            if row["person"]:
                people[row["person"]]["speeches"].append(row)
    # Universal Periodic Review recommendations on our ground: those a state
    # was given, and those it made to others (src/ingest/un_upr.py).
    if _has(conn, "un_upr_recs"):
        for rid, date, reviewed, number, words, by, status, areas, url in conn.execute(
                "SELECT rec_id, date, reviewed, number, words, by_states, status, areas, url FROM un_upr_recs"
                " ORDER BY date DESC, rec_id"):
            row = {"date": date, "reviewed": reviewed, "words": words, "by": json.loads(by or "[]"),
                   "status": status, "areas": _areas(areas), "url": url}
            k = state_of(reviewed or "")
            if k:
                states[k]["upr_got"].append(row)
            for b in row["by"]:
                k = state_of(b)
                if k:
                    states[k]["upr_made"].append(row)
    # Recorded votes on our issues.
    if _has(conn, "un_resolutions") and _has(conn, "un_state_votes"):
        res = {}
        for rid, sym, body, date, title, areas, url in conn.execute(
                "SELECT record_id, symbol, body, date, title, areas, url FROM un_resolutions "
                "WHERE areas IS NOT NULL AND areas NOT IN ('', '[]')"):
            a = _areas(areas)
            if a:
                res[rid] = (sym, body, date, title, a, url)
        if res:
            q = ",".join("?" * len(res))
            for rid, state, pos in conn.execute(
                    "SELECT record_id, state, position FROM un_state_votes WHERE record_id IN (" + q + ")",
                    list(res)):
                k = state_of(state or "")
                if k:
                    sym, body, date, title, a, url = res[rid]
                    states[k]["votes"].append({"symbol": sym, "body": body, "date": date, "title": title,
                                               "areas": a, "url": url, "position": pos})
            for st in states.values():
                st["votes"].sort(key=lambda v: v["date"] or "", reverse=True)
    return states, people


def _speech_li(s, people, show_speaker=True):
    who = ""
    if show_speaker:
        who = e(s["speaker"] or "")
        if s["person"]:
            who = '<a href="/un/people/{0}.html">{1}</a>'.format(e(s["person"]), who)
        who = " · " + who
    return ('<li>{0} · {1}{2} · <a href="{3}" target="_blank" rel="noopener">{4}</a> <small>({5})</small>'
            '<br><span class="q">{6}</span></li>').format(
        e(_day(s["date"])), e(s["body"]), who, e(s["url"] or "#"), e(s["symbol"]),
        e(", ".join(_area_name(a) for a in s["areas"])), e(_clip(s["words"], 320)))


def _vote_li(v, mark=""):
    return ('<li>{0}: <b>{1}</b> on <a href="{2}" target="_blank" rel="noopener">{3}</a> · {4} <small>({5}{6})</small></li>').format(
        e(_day(v["date"])), e(POSITION.get(v["position"], v["position"])), e(v["url"] or "#"),
        e(v["symbol"] or ""), e(_clip(v["title"], 140)), e(", ".join(_area_name(a) for a in v["areas"])), mark)


def _contact(phone, email):
    bits = []
    if phone:
        bits.append("tel. " + e(phone))
    if email:
        bits.append('<a href="mailto:{0}">{0}</a>'.format(e(email)))
    return " · ".join(bits)


def _dip_line(d, people):
    pid = d["qid"] or ("bb-" + d["diplomat_id"] if d["head"] else None)
    name = e(" ".join(x for x in (d["title"], d["name"]) if x))
    if pid and pid in people:
        name = '<a href="/un/people/{0}.html">{1}</a>'.format(e(pid), name)
    role = " · ".join(x for x in (d["function"], d["rank"]) if x)
    since = " · since " + _day(d["appointed"]) if d["appointed"] else ""
    contact = _contact(d["phone"], d["email"])
    return "<li><b>{0}</b> · {1}{2}{3}</li>".format(name, e(role), e(since), " · " + contact if contact else "")


NOTE = ("States, not members: nothing here is a score. Delegation and contacts from the UN Protocol's Blue Book "
        "(as published, refreshed each run); careers from Wikidata (CC0), matched only when one item fits one "
        "diplomat of the state; speeches from the General Assembly's verbatim records and the Third Committee's "
        "summary records; votes from the UN Digital Library. Only speeches and votes on our issues are listed.")


def _ga_session(date):
    """The General Assembly session a day falls in (it opens in September)."""
    y, m = int(date[:4]), int(date[5:7])
    return y - 1945 if m >= 9 else y - 1946


def _delegate_person(mission, speaker, date, by_sess, by_name, people):
    """A speech made in a session whose printed delegation has exactly one
    member of that state with the speaker's surname: that delegate, with a
    page of their own ('dl-...') when the Blue Book does not know them."""
    sur = up.speaker_surname(speaker)
    if not sur:
        return None
    # The session's General Assembly list; after 2017 (none printed), the
    # women's and population commissions' lists of that year, whose
    # delegations are mostly the same mission staff.
    pool = by_sess.get((mission, _ga_session(date))) or by_sess.get((mission, ("year", int(date[:4])))) or ()
    hits = {(key, name) for key, name in pool
            if key == sur or key.endswith(" " + sur) or set(key.split()) == set(sur.split())}
    if len({k for k, _ in hits}) != 1:
        return None
    key, name = hits.pop()
    for pid, p in people.items():
        if p["mission"] == mission and up.fold(p["name"]) == key:
            return pid
    pid = "dl-" + hashlib.sha1((mission + "|" + key).encode("utf-8")).hexdigest()[:12]
    people.setdefault(pid, {"id": pid, "name": name, "mission": mission, "career": None, "roles": [],
                            "speeches": [], "ga": by_name.get((mission, key), [])})
    return pid


def state_page(st, people, today):
    body = '<div class="eb">United Nations · {0}</div><h1>{1}</h1>'.format(
        "Observer state" if st["observer"] else "Member state", e(st["name"]))
    facts = [x for x in (st["long_name"] if st["long_name"] != st["name"] else None,
                         "member since " + _day(st["member_since"]) if st["member_since"] else None) if x]
    body += '<p class="note">{0}</p>'.format(e(" · ".join(facts)))
    contact = _contact(st["phone"], st["email"])
    web = '<a href="https://{0}" target="_blank" rel="noopener">{0}</a>'.format(e(st["website"].replace("https://", "").replace("http://", ""))) if st["website"] else ""
    body += '<p class="note">{0}</p>'.format(" · ".join(x for x in (e(st["address"] or ""), contact, web) if x))
    body += '<p class="note"><a href="/un/members.html">All states</a> · read {0}. {1}</p>'.format(
        e(_day(str(today))), e(NOTE))
    dl = st["delegation"]
    body += "<h2>Delegation in New York · {0}</h2>".format(len(dl))
    body += "<ul>" + "".join(_dip_line(d, people) for d in dl) + "</ul>" if dl else "<p class=note>None listed.</p>"
    if st["past"]:
        body += "<h2>Heads of mission since 2010 (Wikidata)</h2><ul>"
        for start, end, q, name in st["past"][:SHOWN]:
            body += '<li><a href="/un/people/{0}.html">{1}</a> · {2} to {3}</li>'.format(
                e(q), e(name), e(_day(start) or "?"), e(_day(end) or "?"))
        body += "</ul>"
    if st["ga"]:
        body += "<h2>General Assembly delegations, 2010 to 2017</h2>"
        for sess in sorted(st["ga"], reverse=True):
            rows = st["ga"][sess]
            lead = [r for r in rows if r["role"] in ("head", "representative")]
            rest = len(rows) - len(lead)
            body += "<details><summary>{0} session ({1}-{2}) · {3} delegates</summary><ul>{4}</ul>{5}</details>".format(
                _nth(sess), 1945 + sess, str(1946 + sess)[2:], len(rows),
                "".join("<li>{0}{1}</li>".format(
                    '<a href="{0}">{1}</a>'.format(e(r["home"]), e(r["name"])) if r.get("home") else e(r["name"]),
                    " · " + e(r["function"]) if r["function"] else "") for r in lead),
                "<p class=note>and {0} alternates and advisers</p>".format(rest) if rest else "")
        body += "<p class=note>From the UN's printed lists of delegations (ST/SG/SER.C/L.619 to L.625).</p>"
    if st["cm"]:
        body += "<h2>At the Commission on the Status of Women and on Population and Development</h2>"
        for (year, bd) in sorted(st["cm"], reverse=True):
            rows = st["cm"][(year, bd)]
            body += "<details><summary>{0} {1} · {2} delegates</summary><ul>{3}</ul></details>".format(
                e(BODY_NAMES[bd]), year, len(rows),
                "".join("<li>{0}{1}</li>".format(
                    '<a href="{0}">{1}</a>'.format(e(r["home"]), e(r["name"])) if r.get("home") else e(r["name"]),
                    " · " + e(ROLE_NAMES[r["role"]]) if r["role"] not in ("delegate",) else "") for r in rows))
        body += ("<p class=note>From each commission's yearly list of delegations (E/CN.6 and E/CN.9 .../INF/1). "
                 "Roles are read from the list's columns and can be wrong where the columns run together.</p>")
    body += "<h2>Speeches on our issues · {0}</h2>".format(len(st["speeches"]))
    body += ("<ul>" + "".join(_speech_li(s, people) for s in st["speeches"][:SHOWN]) + "</ul>") if st["speeches"] else "<p class=note>None found.</p>"
    if len(st["speeches"]) > SHOWN:
        body += "<p class=note>and {0} more</p>".format(len(st["speeches"]) - SHOWN)
    for key, title, who in (("upr_got", "Told by other states in its human rights review (UPR)", "by"),
                            ("upr_made", "What it told other states in their human rights reviews (UPR)", "to")):
        recs = st[key]
        if not recs:
            continue
        body += "<h2>{0} · {1}</h2><ul>".format(title, len(recs))
        for r in recs[:SHOWN]:
            whom = ", ".join(r["by"]) if who == "by" else r["reviewed"]
            body += '<li>{0} · <a href="{1}" target="_blank" rel="noopener">{2}</a> {3} {4}{5}</li>'.format(
                e(_day(r["date"]) or ""), e(r["url"]), e(r["words"]), who, e(whom),
                " · " + e(r["status"]) if r["status"] else "")
        body += "</ul>"
        if len(recs) > SHOWN:
            body += "<p class=note>and {0} more</p>".format(len(recs) - SHOWN)
    body += "<h2>Recorded votes on our issues · {0}</h2>".format(len(st["votes"]))
    body += ("<ul>" + "".join(_vote_li(v) for v in st["votes"][:SHOWN]) + "</ul>") if st["votes"] else "<p class=note>None found.</p>"
    if len(st["votes"]) > SHOWN:
        body += "<p class=note>and {0} more</p>".format(len(st["votes"]) - SHOWN)
    return _shell("{0} · United Nations · CitizenGO staff".format(st["name"]), body)


def _during(date, roles, posts):
    """True when `date` falls in one of the person's terms as head of mission."""
    if not date:
        return False
    spans = [(d["appointed"] or d["first_seen"], None if d["current"] else d["last_seen"]) for d in roles if d["head"]]
    spans += [(s, en) for _st, s, en in posts]
    return any((not s or s <= date) and (not en or date <= en) for s, en in spans if s or en)


def person_page(p, states, today):
    st = states.get(p["mission"]) or {}
    c = p.get("career") or {}
    body = '<div class="eb">United Nations · {0}</div><h1>{1}</h1>'.format(e(st.get("name", "")), e(p["name"]))
    bits = [x for x in (c.get("description"), "born " + _day(c["born"]) if c.get("born") else None) if x]
    if c.get("qid"):
        bits.append('<a href="https://www.wikidata.org/wiki/{0}" target="_blank" rel="noopener">Wikidata</a>'.format(e(c["qid"])))
    body += '<p class="note">{0}</p>'.format(" · ".join(e(b) if not b.startswith("<a") else b for b in bits))
    if p.get("home"):
        body += '<p class="note">Also a member of their own parliament: <a href="{0}">Politician Profile</a></p>'.format(e(p["home"]))
    if st:
        body += '<p class="note"><a href="/un/states/{0}.html">{1} at the UN</a> · <a href="/un/members.html">All states</a></p>'.format(
            e(st["slug"]), e(st["name"]))
    if p["roles"]:
        body += "<h2>At the UN now (Blue Book)</h2><ul>"
        for d in p["roles"]:
            role = " · ".join(x for x in (d["function"], d["rank"]) if x)
            dates = " · appointed " + _day(d["appointed"]) if d["appointed"] else ""
            if d["credentials"]:
                dates += " · credentials " + _day(d["credentials"])
            if not d["current"]:
                dates += " · last listed " + _day(d["last_seen"])
            contact = _contact(d["phone"], d["email"])
            body += "<li>{0}{1}{2}</li>".format(e(role), e(dates), " · " + contact if contact else "")
        body += "</ul>"
    if p.get("ga"):
        body += "<h2>In their state's delegations</h2><ul>"
        for r in p["ga"]:
            if r["body"] == "ga":
                when = "General Assembly, {0} session ({1}-{2})".format(
                    _nth(r["session"]), 1945 + r["session"], str(1946 + r["session"])[2:])
            else:
                when = "{0} {1}".format(BODY_NAMES[r["body"]], r["session"])
            body += "<li>{0} · {1}{2}</li>".format(
                e(when), e(ROLE_NAMES.get(r["role"], r["role"])), " · " + e(r["function"]) if r["function"] else "")
        body += "</ul>"
    if c.get("spouses"):
        body += "<p class=note>Spouse in political office: {0}</p>".format(", ".join(
            '<a href="https://www.wikidata.org/wiki/{0}" target="_blank" rel="noopener">{1}</a>'.format(e(q), e(n))
            for q, n in c["spouses"]))
    if c.get("positions"):
        body += "<h2>Career (offices held, Wikidata)</h2><ul>"
        for label, start, end, of in c["positions"]:
            when = " · ".join(x for x in (_day(start) and "from " + _day(start), _day(end) and "to " + _day(end)) if x)
            body += "<li>{0}{1}{2}</li>".format(e(label), " (" + e(of) + ")" if of else "", " · " + e(when) if when else "")
        body += "</ul>"
    elif not p["roles"]:
        body += "<p class=note>No career recorded on Wikidata.</p>"
    body += "<h2>Their speeches on our issues · {0}</h2>".format(len(p["speeches"]))
    body += ("<ul>" + "".join(_speech_li(s, {}, show_speaker=False) for s in p["speeches"][:SHOWN]) + "</ul>") if p["speeches"] else (
        "<p class=note>None linked to them. A speech is linked only when the record's speaker is the one diplomat of "
        "this state with that surname, in the Blue Book or in that session's printed delegation.</p>")
    votes = [v for v in st.get("votes", []) if _during(v["date"], p["roles"], (c.get("posts") or []))]
    body += "<h2>Their state's votes on our issues while they led the mission · {0}</h2>".format(len(votes))
    body += ("<ul>" + "".join(_vote_li(v) for v in votes[:SHOWN]) + "</ul>") if votes else "<p class=note>None in their term.</p>"
    body += '<p class="note">{0}</p>'.format(e(NOTE))
    return _shell("{0} · United Nations · CitizenGO staff".format(p["name"]), body)


def index_page(states, people, today):
    rows = ""
    for st in sorted(states.values(), key=lambda s: s["name"]):
        heads = [d for d in st["delegation"] if d["head"] and not (d["function"] or "").startswith(("Deputy", "Acting Deputy"))]
        head = ""
        if heads:
            d = heads[0]
            pid = d["qid"] or "bb-" + d["diplomat_id"]
            head = '<a href="/un/people/{0}.html">{1}</a>'.format(e(pid), e(d["name"]))
        rows += ('<details><summary><b><a href="/un/states/{0}.html">{1}</a></b><span>{2}</span>'
                 '<span class="n">{3} delegates · {4} speeches · {5} votes on our issues</span></summary></details>').format(
            e(st["slug"]), e(st["name"]), head or ("observer" if st["observer"] else ""), len(st["delegation"]),
            len(st["speeches"]), len(st["votes"]))
    body = ('<div class="eb">United Nations</div><h1>Member and observer states</h1>'
            '<p class="note">{0} states, read {1}. {2}</p><input id="sl-find" placeholder="Find a state or envoy" '
            'aria-label="Find a state">{3}').format(len(states), e(_day(str(today))), e(NOTE), rows)
    return _shell("UN member states · CitizenGO staff", body + FIND_JS)


# The editions whose members have Politician Profiles, and the UN state each
# one is (Latin America's chambers carry their country in the tab:
# 'cl-camara'). The EU is not a state.
EDITION_STATE = {
    "": "United Kingdom", "gb": "United Kingdom", "ie": "Ireland", "us": "United States", "au": "Australia",
    "ca": "Canada", "de": "Germany", "fr": "France", "es": "Spain", "it": "Italy", "pl": "Poland",
    "pt": "Portugal", "nl": "Netherlands", "be": "Belgium", "at": "Austria", "ch": "Switzerland",
    "hr": "Croatia", "hu": "Hungary", "sk": "Slovakia", "mx": "Mexico", "br": "Brazil", "ar": "Argentina",
    "co": "Colombia", "cl": "Chile", "pe": "Peru", "ec": "Ecuador", "bo": "Bolivia", "uy": "Uruguay",
    "gt": "Guatemala", "pa": "Panama", "hn": "Honduras", "sv": "El Salvador", "do": "Dominican Republic",
}
TITLE = re.compile(r"<title>(.*?) · Politician Profiles</title>")


def _name_keys(name):
    """The folded name, and its first and last words: 'Bogusław Marian Winid'
    is found as 'boguslaw winid' too."""
    f = up.fold(name)
    words = f.split()
    return {f, " ".join((words[0], words[-1]))} if len(words) > 2 else {f}


def national_profiles(site_dir):
    """{state key: {name key: [url, ...]}} from the Politician Profiles
    already written (tools/make_politicians.py builds them first)."""
    found = {}
    for path in glob.glob(os.path.join(site_dir, "politicians", "*", "*.html")) + \
            glob.glob(os.path.join(site_dir, "*", "politicians", "*", "*.html")):
        rel = os.path.relpath(path, site_dir).replace(os.sep, "/")
        parts = rel.split("/")
        ed = "" if parts[0] == "politicians" else parts[0]
        chamber = parts[-2]
        code = chamber.split("-")[0] if ed == "latam" else ed
        state = EDITION_STATE.get(code)
        if not state:
            continue
        try:
            with open(path, encoding="utf-8") as h:
                m = TITLE.search(h.read(4096))
        except OSError:
            continue
        if not m:
            continue
        name = html.unescape(m.group(1))
        book = found.setdefault(up.fold(state), {})
        for k in _name_keys(name):
            book.setdefault(k, []).append("/" + rel)
    return found


def link_national(states, people, found):
    """A UN person, or a General Assembly delegate, gets their own
    parliament's profile when exactly one member of that state has the name."""
    def one(st, name):
        book = None
        for key in up.state_keys(st["name"], st["long_name"] or ""):
            book = book or found.get(key)
        if not book:
            return None
        urls = {u for k in _name_keys(name) for u in book.get(k, [])}
        return urls.pop() if len(urls) == 1 else None
    n = 0
    for st in states.values():
        for rows in list(st["ga"].values()) + list(st["cm"].values()):
            for r in rows:
                r["home"] = one(st, r["name"])
                n += bool(r["home"])
    for p in people.values():
        st = states.get(p["mission"])
        p["home"] = one(st, p["name"]) if st else None
        n += bool(p["home"])
    return n


def write(site_dir, conn, today):
    """The index, a page per state and per person; {"states": n, "people": n}."""
    from src import home_page
    states, people = gather(conn)
    if not states:
        return {}
    linked = link_national(states, people, national_profiles(site_dir))
    for sub in ("states", "people"):
        os.makedirs(os.path.join(site_dir, FOLDER, sub), exist_ok=True)
    for st in states.values():
        rel = "{0}/states/{1}.html".format(FOLDER, st["slug"])
        with open(os.path.join(site_dir, rel), "w", encoding="utf-8") as h:
            h.write(home_page.wrap(state_page(st, people, today), rel))
    for pid, p in people.items():
        rel = "{0}/people/{1}.html".format(FOLDER, pid)
        with open(os.path.join(site_dir, rel), "w", encoding="utf-8") as h:
            h.write(home_page.wrap(person_page(p, states, today), rel))
    rel = "{0}/members.html".format(FOLDER)
    with open(os.path.join(site_dir, rel), "w", encoding="utf-8") as h:
        h.write(home_page.wrap(index_page(states, people, today), rel))
    return {"states": len(states), "people": len(people), "linked to their parliament": linked}
