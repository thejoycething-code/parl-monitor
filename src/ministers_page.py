"""The staff site's "Ministers and departments" page (26 October 2026): who in
government is responsible for each of our issues, across the UK Government
and the devolved governments.

    build(site_dir, conn, areas) -> path of site_dir/ministers.html

Four tabs:

  * By issue: for each issue area (config/taxonomy.yaml), the department(s)
    that answered our written questions on it in the last WINDOW_DAYS days,
    with counts, and the ministers who answered them, most first. The lead
    department is the one that answered most, joined by any that answered at
    least half as many; config/issue_departments.yaml can name a department
    for an issue where we know better, and the page says so. No department
    is ever inferred from an issue's name.
  * By department: each department's ministerial team from Parliament's
    Members API, senior first, Lords ministers marked, with the
    responsibilities GOV.UK publishes for each role (Open Government
    Licence v3.0), and how many of our questions the department answered.
  * Recent changes: appointments and departures in the last RECENT_DAYS
    days, with Parliament's own dates (member_post and gov_posts).
  * Devolved: the Scottish Government (dv_post, the current administration:
    posts started on or after the sitting First Minister's), the Northern
    Ireland Executive (dv_post), and for Wales the Welsh Government roles
    that answered our Senedd questions (sd_items), since the store has no
    Welsh ministerial posts yet.

Sources, collected by tools/pull_ministers.py (gov_departments, gov_posts,
gov_responsibilities, pq_answerer) and the existing pulls (items pq,
member_post, members, dv_post, sp_members, ni_members, sp_items, sd_items,
ni_items). Photos are Parliament's Members API thumbnails (the devolved
ones the packed member photos), with initials when there is none.
Migration-only questions are left out, as everywhere.
"""

from __future__ import annotations

import collections
import datetime
import html
import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OVERRIDES = os.path.join(ROOT, "config", "issue_departments.yaml")
WINDOW_DAYS = 183
RECENT_DAYS = 120
HIDDEN = (11,)
THUMB = "https://members-api.parliament.uk/api/Members/{0}/Thumbnail"
SKIP_DEPARTMENTS = ("whips office (commons)", "whips office (lords)", "household")
_SENIOR = re.compile(r"^(Prime Minister|Secretary of State|Chancellor|Lord Chancellor|First Secretary|Foreign Secretary|"
                     r"Home Secretary|Attorney General|Advocate General|Leader of the House|Lord President|Minister for Women)", re.I)
_JUNIOR = re.compile(r"^(Parliamentary Under|Parliamentary Secretary|Economic Secretary|Exchequer Secretary|"
                     r"Financial Secretary|Solicitor General|Lord in Waiting|Baroness in Waiting)", re.I)
_SCOT_MINISTER = re.compile(r"^(First Minister|Deputy First Minister|Cabinet Secretary|Minister for|Lord Advocate|Solicitor General)")


def e(text):
    return html.escape(str(text if text is not None else ""), quote=True)


def _day(iso):
    try:
        return datetime.date.fromisoformat(str(iso)[:10]).strftime("%-d %b %Y")
    except (TypeError, ValueError):
        return ""


def dept_key(name):
    """As tools/pull_ministers.dept_key: '&' = 'and', 'HM Treasury' = 'Treasury'."""
    s = html.unescape(name or "").lower().replace("&", " and ")
    s = re.sub(r"^(hm|his majesty's|her majesty's)\s+", "", s.strip())
    return " ".join(re.sub(r"[^a-z0-9]+", " ", s).split())


def _areas(raw):
    try:
        got = json.loads(raw or "[]")
    except (TypeError, ValueError):
        got = [int(x) for x in re.findall(r"\d+", str(raw or ""))]
    return [a for a in (got if isinstance(got, list) else [got]) if a not in HIDDEN]


def _table(conn, name):
    return bool(conn.execute("SELECT 1 FROM sqlite_master WHERE type IN ('table', 'view') AND name=?", (name,)).fetchone())


def _scored(conn, table):
    """The judge's filter where the table has its score (a question scored 0 is not ours)."""
    cols = {r[1] for r in conn.execute("PRAGMA table_info({0})".format(table))}
    return " AND (triage_score IS NULL OR triage_score >= 1)" if "triage_score" in cols else ""


def overrides(path=OVERRIDES):
    """{area number: [department name]} from config/issue_departments.yaml."""
    try:
        import yaml
        with open(path, encoding="utf-8") as handle:
            got = yaml.safe_load(handle) or {}
    except (OSError, ImportError):
        return {}
    out = {}
    for k, v in (got.get("issues") or {}).items() if isinstance(got, dict) else []:
        names = [v] if isinstance(v, str) else list(v or [])
        if str(k).isdigit() and names:
            out[int(k)] = [str(n) for n in names]
    return out


def rank(post):
    """0 Secretary of State and the like, 1 Minister of State, 2 Under-Secretary and the like."""
    if _SENIOR.search(post or ""):
        return 0
    if _JUNIOR.search(post or ""):
        return 2
    return 1


# -- data --------------------------------------------------------------------

def profile(house, mid, sitting=True):
    if not mid or not sitting:
        return None
    slug = {"Commons": "mps", "Lords": "peers"}.get(house)
    return "/politicians/{0}/{1}.html".format(slug, mid) if slug else None


def sitting_ids(conn):
    try:
        return {r[0] for r in conn.execute("SELECT id FROM members WHERE current_mp = 1 OR current_peer = 1")}
    except Exception:                                       # noqa: BLE001
        return set()


def teams(conn, today):
    """[{id, name, url, key, members: [...]}] for every department with a current
    post holder, in the Members API's department order, whips left out."""
    if not _table(conn, "gov_posts"):
        return []
    resp = collections.defaultdict(list)
    if _table(conn, "gov_responsibilities"):
        for dept, person, mid, role, url, body, started in conn.execute(
                "SELECT department, person, member_id, role, role_url, body, started FROM gov_responsibilities ORDER BY role"):
            resp[(dept_key(dept), mid)].append({"role": role, "url": url, "body": body or "", "person": person})
    out, order = {}, []
    t = today.isoformat()
    for did, dname, durl, pid, post, mid, member, party, house, started in conn.execute(
            "SELECT d.id, d.name, d.url, p.post_id, p.post, p.member_id, p.member, p.party, p.house, p.started "
            "FROM gov_posts p JOIN gov_departments d ON d.id = p.department_id "
            "WHERE p.gone_seen IS NULL AND (p.ended IS NULL OR p.ended > ?) ORDER BY d.rowid, p.post_id", (t,)):
        if any(s in dname.lower() for s in SKIP_DEPARTMENTS):
            continue
        if did not in out:
            out[did] = {"id": did, "name": dname, "url": durl, "key": dept_key(dname), "members": {}}
            order.append(did)
        d = out[did]
        m = d["members"].setdefault(mid, {"id": mid, "name": member, "party": party, "house": house,
                                           "posts": [], "rank": 9, "since": started})
        m["posts"].append(post)
        m["rank"] = min(m["rank"], rank(post))
        if started and (not m["since"] or started < m["since"]):
            m["since"] = started
    for d in out.values():
        members = sorted(d["members"].values(), key=lambda m: (m["rank"], m["since"] or "", m["name"] or ""))
        for m in members:
            m["resp"] = resp.get((d["key"], m["id"]), [])
        matched = {m["id"] for m in members}
        d["unmatched"] = [r for (k, mid), rows in resp.items() if k == d["key"] and mid not in matched for r in rows]
        d["members"] = members
    return [out[i] for i in order]


def questions(conn, today):
    """[{body, mid, member, party, house, areas}] for our answered Westminster
    written questions in the window, with who answered (pq_answerer) where known."""
    since = (today - datetime.timedelta(days=WINDOW_DAYS)).isoformat()
    has = _table(conn, "pq_answerer")
    sql = ("SELECT i.issue_areas, i.extra, {0} FROM items i {1} WHERE i.source_feed = 'pq' "
           "AND COALESCE(i.event_date, i.date_tabled) >= ? AND (i.triage_score IS NULL OR i.triage_score >= 1)").format(
        "a.answering_body, a.answering_member_id, a.answering_member, a.answering_party, a.answering_house" if has
        else "NULL, NULL, NULL, NULL, NULL", "LEFT JOIN pq_answerer a ON a.item_id = i.id" if has else "")
    out = []
    for areas, extra, body, mid, member, party, house in conn.execute(sql, (since,)):
        areas = _areas(areas)
        if not areas:
            continue
        try:
            x = json.loads(extra or "{}")
        except (TypeError, ValueError):
            x = {}
        out.append({"body": (body or x.get("department") or "").strip(), "mid": mid, "member": member,
                    "party": party, "house": house, "areas": areas})
    return out


def by_issue(qs, areas, over):
    """[{area, label, n, depts: [(body, n)], lead: [body], set: bool, ministers: [(mid, n)]}]."""
    out = []
    for num, label in sorted(areas.items()):
        if num in HIDDEN:
            continue
        mine = [q for q in qs if num in q["areas"]]
        depts = collections.Counter(q["body"] for q in mine if q["body"]).most_common()
        top = depts[0][1] if depts else 0
        lead = [b for b, n in depts if n * 2 >= top] if depts else []
        fixed = over.get(num) or []
        if fixed:
            lead = fixed + [b for b in lead if dept_key(b) not in {dept_key(f) for f in fixed}]
        mins = collections.Counter(q["mid"] for q in mine if q["mid"]).most_common()
        out.append({"area": num, "label": label, "n": len(mine), "depts": depts, "lead": lead, "set": bool(fixed),
                    "ministers": mins})
    return out


def recent(conn, today):
    """[(date, 'in' | 'out' | 'gone', member id, name, party, house, post)] newest first."""
    cut = (today - datetime.timedelta(days=RECENT_DAYS)).isoformat()
    t = today.isoformat()
    seen, out = set(), []

    def add(when, kind, mid, name, party, house, post):
        key = (kind if kind != "gone" else "out", mid, (post or "").lower(), str(when)[:10])
        if when and cut <= str(when)[:10] <= t and key not in seen:
            seen.add(key)
            out.append((str(when)[:10], kind, mid, name, party, house, post))

    if _table(conn, "gov_posts"):
        for mid, member, party, house, post, started, gone in conn.execute(
                "SELECT member_id, member, party, house, post, started, gone_seen FROM gov_posts"):
            add(started, "in", mid, member, party, house, post)
    if _table(conn, "member_post"):
        for mid, post, started, ended, name, party, house in conn.execute(
                "SELECT p.member_id, p.name, p.started, p.ended, m.name, m.party, m.house FROM member_post p "
                "LEFT JOIN members m ON m.id = p.member_id WHERE p.kind = 'government'"):
            add(started, "in", mid, name, party, house, post)
            add(ended, "out", mid, name, party, house, post)
    if _table(conn, "gov_posts"):
        # A holder the pull no longer lists, when Parliament has not dated the departure.
        left = {(r[2], (r[6] or "").lower()) for r in out if r[1] == "out"}
        for mid, member, party, house, post, gone in conn.execute(
                "SELECT member_id, member, party, house, post, gone_seen FROM gov_posts WHERE gone_seen IS NOT NULL"):
            if (mid, (post or "").lower()) not in left:
                add(gone, "gone", mid, member, party, house, post)
    return sorted(out, key=lambda r: (r[0], r[1] == "in"), reverse=True)


def scotland(conn, since):
    """(ministers [(pid, name, party, [posts])], answered [(minister, n)])."""
    if not _table(conn, "dv_post"):
        return [], []
    rows = conn.execute("SELECT person_id, name, started FROM dv_post WHERE nation = 'scotland' AND kind = 'government' "
                        "AND ended IS NULL").fetchall()
    fm = max((s for _p, n, s in rows if n == "First Minister" and s), default="")
    names = {}
    if _table(conn, "sp_members"):
        for pid, name, pref, party, cur in conn.execute("SELECT person_id, name, preferred_name, party, is_current FROM sp_members"):
            surname, _, forename = (name or "").partition(", ")     # 'Constance, Angela'
            names[str(pid)] = ((pref or forename) + " " + surname if forename else name, party, cur)
    out = collections.OrderedDict()
    for pid, name, started in sorted(rows, key=lambda r: (_scot_rank(r[1]), r[2] or "")):
        facts = names.get(str(pid))
        if not _SCOT_MINISTER.search(name) or (started or "") < fm or (facts and facts[2] == 0):
            continue
        m = out.setdefault(str(pid), [str(pid), facts[0] if facts else str(pid), facts[1] if facts else None, []])
        if name not in m[3]:
            m[3].append(name)
    answered = []
    if _table(conn, "sp_items"):
        c = collections.Counter()
        for by, areas in conn.execute("SELECT answered_by, areas FROM sp_items WHERE kind = 'question' AND dated >= ?" + _scored(conn, "sp_items"), (since,)):
            if by and _areas(areas):
                c[by] += 1
        answered = c.most_common()
    return list(out.values()), answered


def _scot_rank(post):
    for i, p in enumerate(("First Minister", "Deputy First Minister", "Cabinet Secretary", "Lord Advocate", "Solicitor General")):
        if post.startswith(p):
            return i
    return 9


def northern_ireland(conn, since):
    """(ministers [(pid, name, party, role, department)], answered [(department, n)])."""
    if not _table(conn, "dv_post"):
        return [], []
    names = {}
    if _table(conn, "ni_members"):
        names = {str(p): (n, party) for p, n, party in conn.execute(
            "SELECT person_id, COALESCE(display_name, name), party FROM ni_members")}
    out = []
    for pid, name in conn.execute("SELECT person_id, name FROM dv_post WHERE nation = 'ni' AND kind = 'government' "
                                  "AND ended IS NULL ORDER BY name"):
        role, _, dept = name.partition(" -- ")
        n, party = names.get(str(pid), (str(pid), None))
        out.append((str(pid), n, party, role, dept))
    order = {"First Minister": 0, "deputy First Minister": 1, "junior Minister": 3}
    out.sort(key=lambda r: (order.get(r[3], 2), r[4]))
    answered = []
    if _table(conn, "ni_items"):
        c = collections.Counter()
        for dept, minister, areas in conn.execute("SELECT department, minister, areas FROM ni_items WHERE kind = 'question' "
                                                  "AND dated >= ?" + _scored(conn, "ni_items"), (since,)):
            if (dept or minister) and _areas(areas):
                c[dept or minister] += 1
        answered = c.most_common()
    return out, answered


def wales(conn, since):
    """[(Welsh Government role, n)] that answered our Senedd questions."""
    if not _table(conn, "sd_items"):
        return []
    c = collections.Counter()
    for by, areas in conn.execute("SELECT answered_by, areas FROM sd_items WHERE dated >= ?" + _scored(conn, "sd_items"), (since,)):
        if by and _areas(areas):
            c[by.strip()] += 1
    return c.most_common()


# -- rendering ---------------------------------------------------------------

def _ini(name):
    words = re.sub(r"^(Mr|Mrs|Ms|Miss|Dr|Sir|Dame|Lord|Baroness) ", "", name or "").split()
    return "".join(w[0] for w in words[:2] if w)


def _face(src, name, colour):
    ini = e(_ini(name))
    if src:
        return '<span class="mn-av" style="background:{0}"><img src="{1}" alt="" loading="lazy" onerror="this.parentNode.textContent=\'{2}\'"></span>'.format(
            e(colour), e(src), ini)
    return '<span class="mn-av" style="background:{0}">{1}</span>'.format(e(colour), ini)


def _dev_photo(code, key):
    try:
        from src import member_photos as mph
        got = mph.photo(code, key) if key else None
    except Exception:                                       # noqa: BLE001
        return None
    return got and got.get("src")


def _person(name, party, src, link, sub, extra=""):
    from src import parties
    colour = parties.info(party)[0] if party else parties.DEFAULT
    who = '<a href="{0}">{1}</a>'.format(e(link), e(name)) if link else e(name)
    return '<div class="mn-p">{0}<span><b>{1}</b> {2}<br><small>{3}</small>{4}</span></div>'.format(
        _face(src, name, colour), who, parties.tag(party) if party else "", sub, extra)


def _resp_html(rows):
    if not rows:
        return ""
    parts = []
    for r in rows:
        body = "".join("<li>{0}</li>".format(e(line[2:])) if line.startswith("• ") else "<p>{0}</p>".format(e(line))
                       for line in (r["body"] or "").splitlines())
        parts.append('<div class="mn-r"><a href="{0}" target="_blank" rel="noopener">{1} ↗</a>{2}</div>'.format(
            e(r["url"]), e(r["role"]), "<ul>" + body + "</ul>" if "<li>" in body else body))
    return '<details class="mn-det"><summary>Responsibilities</summary>{0}</details>'.format("".join(parts))


def page_html(sections, eyebrow, foot, placeholder="Find a minister, department or issue"):
    """The page for any set of tabs, each (key, label, extra section class,
    inner HTML), the first shown: the UK's, and each country edition's
    (src/country_ministers_page.py, 28 October 2026). `eyebrow` and `foot`
    are HTML."""
    from src import brand, parties
    first = sections[0][0]
    return ("<!doctype html><html lang=\"en-GB\"><head><meta charset=\"utf-8\">"
            "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\"><title>Ministers and departments · CitizenGO staff</title>"
            "<link href=\"https://fonts.googleapis.com/css2?family=Roboto:wght@400;500;700;900&display=swap\" rel=\"stylesheet\">"
            "<style>body{font-family:Roboto,-apple-system,'Segoe UI',sans-serif;color:#20242a;margin:0}/*__BRAND_CSS__*/" + parties.CSS + CSS + "</style></head><body>" +
            brand.header(eyebrow, "Ministers and departments") +
            '<div class="mn-bar0"><div class="mn-seg" id="mn-tabs">' + "".join(
                '<button data-v="{0}" class="{1}">{2}</button>'.format(k, "on" if k == first else "", e(t)) for k, t, _c, _h in sections) + '</div>'
            '<input id="mn-q" type="search" placeholder="' + e(placeholder) + '" aria-label="Find"></div>' + "".join(
                '<section class="mn-sec{0}" data-t="{1}"{2}>{3}</section>'.format(c, k, "" if k == first else " hidden", h)
                for k, _t, c, h in sections) +
            '<p class="mn-foot">' + foot + '</p>'
            "<script>" + JS + "</script></body></html>")


def build(site_dir, conn, areas=None, today=None, override_path=OVERRIDES):
    from src import brand, home_page, parties
    today = today or datetime.date.today()
    areas = areas or {}
    since = (today - datetime.timedelta(days=WINDOW_DAYS)).isoformat()
    sitting = sitting_ids(conn)
    depts = teams(conn, today)
    team_by_key = {d["key"]: d for d in depts}
    current = {}
    for d in depts:
        for m in d["members"]:
            current.setdefault(m["id"], m)
    qs = questions(conn, today)
    facts = {}
    for q in qs:
        if q["mid"]:
            facts.setdefault(q["mid"], (q["member"], q["party"], q["house"]))
    answered_by_dept = collections.Counter(dept_key(q["body"]) for q in qs if q["body"])
    top_by_dept = collections.defaultdict(collections.Counter)
    for q in qs:
        if q["mid"] and q["body"]:
            top_by_dept[dept_key(q["body"])][q["mid"]] += 1

    def who(mid):
        m = current.get(mid)
        if m:
            return m["name"], m["party"], m["house"], True
        name, party, house = facts.get(mid, (None, None, None))
        return name or "Member {0}".format(mid), party, house, mid in sitting

    def minister(mid, sub, extra=""):
        name, party, house, here = who(mid)
        return _person(name, party, THUMB.format(mid), profile(house, mid, here or mid in sitting), sub, extra)

    # By issue
    cards = []
    for a in by_issue(qs, areas, overrides(override_path)):
        top = a["depts"][0][1] if a["depts"] else 1
        bars = "".join('<div class="mn-bar"><span>{0}{1}</span><i style="width:{2:.0f}%"></i><b>{3}</b></div>'.format(
            e(b), ' <em class="mn-lead">lead</em>' if b in a["lead"] else "", n / top * 100, n) for b, n in a["depts"][:6])
        fixed = "".join('<div class="mn-bar"><span>{0} <em class="mn-lead">lead · set by us</em></span><i style="width:0"></i><b>0</b></div>'.format(e(b))
                        for b in a["lead"] if b not in dict(a["depts"]))
        people = [minister(mid, "answered {0} of these".format(n)) for mid, n in a["ministers"][:4]]
        shown = {mid for mid, _n in a["ministers"][:4]}
        for b in a["lead"]:
            t = team_by_key.get(dept_key(b))
            head = next((m for m in (t["members"] if t else []) if m["rank"] == 0
                         and not any(p.startswith("Prime Minister") for p in m["posts"])), None)
            if head and head["id"] not in shown:
                shown.add(head["id"])
                people.append(minister(head["id"], e(head["posts"][0]) + " · heads " + e(t["name"])))
        most = ""
        if a["ministers"]:
            name = who(a["ministers"][0][0])[0]
            most = '<p class="mn-s">Answered most: <b>{0}</b> ({1}).</p>'.format(e(name), a["ministers"][0][1])
        cards.append('<article class="mn-c" data-q="{0}"><h3>{1}</h3><p class="mn-s">{2}</p>{3}{4}{5}<div class="mn-ps">{6}</div></article>'.format(
            e((a["label"] + " " + " ".join(b for b, _n in a["depts"])).lower()), e(a["label"]),
            "{0} of our written questions answered in the last six months".format(a["n"]) if a["n"] else
            "No written question of ours on this issue answered in the last six months.",
            '<div class="mn-bars">' + bars + fixed + '</div>' if (bars or fixed) else "", most,
            '<p class="mn-s">The lead department here is set in config/issue_departments.yaml.</p>' if a["set"] else "",
            "".join(people)))
    issue_html = "".join(cards) or '<p class="mn-empty">No issue areas configured.</p>'

    # By department
    dcards = []
    for d in depts:
        n = answered_by_dept.get(d["key"], 0)
        top = top_by_dept.get(d["key"])
        lead = ""
        if top:
            mid, k = top.most_common(1)[0]
            lead = " · answered most: {0} ({1})".format(e(who(mid)[0]), k)
        people = []
        for m in d["members"]:
            badge = ' <em class="mn-lords">Lords minister</em>' if m["house"] == "Lords" else ""
            sub = e("; ".join(m["posts"])) + badge + (" · since " + e(_day(m["since"])) if m["since"] else "")
            people.append(_person(m["name"], m["party"], THUMB.format(m["id"]), profile(m["house"], m["id"]), sub, _resp_html(m["resp"])))
        extra = "".join('<div class="mn-p"><span><b>{0}</b><br><small>{1} · listed by GOV.UK; not matched to a member of Parliament</small>{2}</span></div>'.format(
            e(r["person"]), e(r["role"]), _resp_html([r])) for r in d["unmatched"])
        dcards.append('<article class="mn-c mn-wide" data-q="{0}"><h3>{1}{2}</h3><p class="mn-s">{3}{4}</p><div class="mn-team">{5}{6}</div></article>'.format(
            e((d["name"] + " " + " ".join(m["name"] or "" for m in d["members"])).lower()), e(d["name"]),
            ' <a class="mn-ext" href="{0}" target="_blank" rel="noopener">GOV.UK ↗</a>'.format(e(d["url"])) if d.get("url") else "",
            "{0} of our written questions answered in the last six months".format(n) if n else "None of our written questions answered in the last six months",
            lead, "".join(people), extra))
    dept_html = "".join(dcards) or '<p class="mn-empty">No ministerial posts collected yet (tools/pull_ministers.py).</p>'

    # Recent changes
    rows = recent(conn, today)
    verbs = {"in": ("Appointed", "in"), "out": ("Left", "out"), "gone": ("No longer listed", "out")}
    rec_html = "".join('<div class="mn-ch" data-q="{0}"><span class="mn-d">{1}</span><span class="mn-k {2}">{3}</span><span>{4}</span></div>'.format(
        e(((name or "") + " " + (post or "")).lower()), e(_day(when)), verbs[kind][1], verbs[kind][0],
        (('<a href="{0}">{1}</a>'.format(e(profile(house, mid)), e(name)) if profile(house, mid, mid in sitting or mid in current) else e(name or "Member {0}".format(mid)))
         + " " + (parties.tag(party) if party else "") + " · " + e(post)))
        for when, kind, mid, name, party, house, post in rows) or '<p class="mn-empty">No ministerial appointment or departure in the last {0} days.</p>'.format(RECENT_DAYS)

    # Devolved
    scot, scot_ans = scotland(conn, since)
    ni, ni_ans = northern_ireland(conn, since)
    wa = wales(conn, since)

    def counts(rows, label):
        if not rows:
            return '<p class="mn-s">None of our questions answered in the last six months.</p>'
        top = rows[0][1]
        return '<h4>{0}</h4><div class="mn-bars">{1}</div>'.format(e(label), "".join(
            '<div class="mn-bar"><span>{0}</span><i style="width:{1:.0f}%"></i><b>{2}</b></div>'.format(e(b), n / top * 100, n) for b, n in rows[:8]))

    scot_html = "".join(_person(n, party, _dev_photo("sp", pid), "/politicians/msps/{0}.html".format(re.sub(r"[^A-Za-z0-9_-]", "-", pid)), e("; ".join(posts)))
                        for pid, n, party, posts in scot) or '<p class="mn-empty">No Scottish Government posts in the store.</p>'
    ni_html = "".join(_person(n, party, _dev_photo("ni", pid), "/politicians/mlas/{0}.html".format(re.sub(r"[^A-Za-z0-9_-]", "-", pid)),
                              e(role + (", " + dept if dept else "")))
                      for pid, n, party, role, dept in ni) or '<p class="mn-empty">No Executive posts in the store.</p>'
    dev_html = (
        '<article class="mn-c mn-wide" data-q="scottish government holyrood"><h3>Scottish Government</h3><p class="mn-s">The current '
        'administration: posts held since the First Minister\'s appointment, from the Scottish Parliament\'s data.</p><div class="mn-team">'
        + scot_html + '</div>' + counts(scot_ans, "Who answered our Holyrood questions (last six months)") + '</article>'
        '<article class="mn-c mn-wide" data-q="welsh government senedd wales"><h3>Welsh Government</h3><p class="mn-s">Not collected yet: the '
        'store has no Welsh ministerial posts (the Senedd member list gives seats, not posts). The roles below are those that answered our '
        'Senedd questions, as the Senedd records them.</p>' + counts(wa, "Roles that answered our Senedd questions (last six months)") + '</article>'
        '<article class="mn-c mn-wide" data-q="northern ireland executive stormont"><h3>Northern Ireland Executive</h3><p class="mn-s">From the '
        'Assembly\'s data.</p><div class="mn-team">' + ni_html + '</div>' + counts(ni_ans, "Departments that answered our Assembly questions (last six months)") + '</article>')

    seen = conn.execute("SELECT MAX(last_seen) FROM gov_posts").fetchone()[0] if _table(conn, "gov_posts") else None
    sections = (("issue", "By issue", " mn-grid", issue_html), ("dept", "By department", "", dept_html),
                ("recent", "Recent changes", "", '<div class="mn-c mn-wide">' + rec_html + '</div>'),
                ("devolved", "Devolved", "", dev_html))
    page = page_html(sections, "Government" + (" · as of " + e(_day(seen)) if seen else ""),
                     'Who answered and which department: Parliament\'s Written Questions API, for our written questions answered in the '
                     'last six months (migration left out). The lead department for an issue is the one that answered most of our questions on it, with any '
                     'that answered at least half as many. Teams: Parliament\'s Members API. Responsibilities: GOV.UK, under the Open Government Licence '
                     'v3.0. Devolved posts: the Scottish Parliament\'s and the Northern Ireland Assembly\'s data. Photos: Parliament (CC BY 3.0) or initials.')
    path = os.path.join(site_dir, "ministers.html")
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(home_page.wrap(brand.inject(page), "ministers.html"))
    return path


CSS = """
.mn-bar0 { display:flex; flex-wrap:wrap; gap:.5rem; align-items:center; background:#fff; border-radius:14px; box-shadow:0 1px 3px #2B2F3314; padding:.55rem .7rem; margin-bottom:1rem; }
.mn-seg { display:inline-flex; background:#EEF1F6; border-radius:999px; padding:3px; gap:2px; flex-wrap:wrap; }
.mn-seg button { border:0; background:none; font:700 .8rem Roboto, sans-serif; color:#5F6670; padding:.45rem .75rem; border-radius:999px; cursor:pointer; }
.mn-seg button.on { background:#fff; color:#4285f4; box-shadow:0 1px 2px #0002; }
.mn-bar0 input { flex:1; min-width:12rem; font:500 .84rem Roboto, sans-serif; border:1.5px solid #D6E4FD; border-radius:999px; padding:.42rem .85rem; background:#fff; }
.mn-grid { display:grid; grid-template-columns:repeat(auto-fill,minmax(21rem,1fr)); gap:.8rem; align-items:start; }
.mn-sec[hidden] { display:none; }
.mn-c { background:#fff; border-radius:14px; box-shadow:0 1px 3px #2B2F3314; padding:.9rem 1rem; display:grid; gap:.55rem; align-content:start; }
.mn-wide { margin-bottom:.8rem; }
.mn-c h3 { font:900 1.02rem/1.25 Roboto, sans-serif; margin:0; color:#20242a; }
.mn-c h4 { font:700 .82rem Roboto, sans-serif; margin:.4rem 0 0; color:#5F6670; }
.mn-ext { font:700 .74rem Roboto, sans-serif; color:#2F6FE0; text-decoration:none; margin-left:.4rem; }
.mn-s { font-size:.8rem; color:#5F6670; margin:0; }
.mn-bars { display:grid; gap:.35rem; }
.mn-bar { display:grid; grid-template-columns:minmax(0,1.6fr) minmax(0,1fr) 2rem; gap:.5rem; align-items:center; font-size:.8rem; }
.mn-bar i { display:block; height:10px; border-radius:4px; background:#4285f4; }
.mn-bar b { text-align:right; font-variant-numeric:tabular-nums; }
.mn-lead { font:700 .62rem/1 Roboto, sans-serif; font-style:normal; background:#E8F0FE; color:#2F6FE0; border-radius:999px; padding:.15rem .4rem; }
.mn-lords { font:700 .62rem/1 Roboto, sans-serif; font-style:normal; background:#F6E8EE; color:#9C1F4D; border-radius:999px; padding:.15rem .4rem; }
.mn-ps, .mn-team { display:grid; gap:.5rem; }
.mn-team { grid-template-columns:repeat(auto-fill,minmax(19rem,1fr)); }
.mn-p { display:grid; grid-template-columns:2.6rem minmax(0,1fr); gap:.6rem; align-items:start; font-size:.86rem; }
.mn-p > span:only-child { grid-column:1/-1; }
.mn-p a { color:#20242a; text-decoration:none; } .mn-p a:hover { text-decoration:underline; }
.mn-p small { color:#5F6670; font-size:.76rem; }
.mn-av { width:2.6rem; height:2.6rem; border-radius:50%; display:grid; place-items:center; color:#fff; font:900 .8rem Roboto, sans-serif; text-shadow:0 0 2px #0006; overflow:hidden; }
.mn-av img { width:100%; height:100%; object-fit:cover; display:block; }
.mn-det { margin-top:.3rem; font-size:.78rem; }
.mn-det summary { cursor:pointer; color:#2F6FE0; font-weight:700; }
.mn-r { background:#F4F7FC; border-radius:9px; padding:.45rem .6rem; margin-top:.35rem; }
.mn-r a { font-weight:700; color:#2F6FE0; }
.mn-r ul { margin:.3rem 0 0; padding-left:1.1rem; } .mn-r p { margin:.3rem 0 0; }
.mn-ch { display:grid; grid-template-columns:6.5rem 8.5rem minmax(0,1fr); gap:.6rem; align-items:center; font-size:.85rem; padding:.35rem 0; border-bottom:1px solid #EEF1F6; }
.mn-ch a { color:#20242a; font-weight:700; text-decoration:none; }
.mn-d { font:700 .78rem Roboto, sans-serif; color:#2F6FE0; }
.mn-k { font:700 .7rem/1 Roboto, sans-serif; border-radius:999px; padding:.3rem .5rem; text-align:center; }
.mn-k.in { background:#E3F4E8; color:#1B7F3B; } .mn-k.out { background:#FBE9E9; color:#B80000; }
.mn-empty { color:#5F6670; font-size:.9rem; }
.mn-foot { color:#8A9097; font-size:.78rem; margin-top:1rem; max-width:52rem; }
@media (max-width: 700px) { .mn-ch { grid-template-columns:1fr; gap:.2rem; } .mn-team { grid-template-columns:1fr; } }
"""

JS = r"""
(function(){
  var tabs = document.getElementById('mn-tabs'), q = document.getElementById('mn-q');
  function show(v){ [].forEach.call(document.querySelectorAll('.mn-sec'), function(s){ s.hidden = s.dataset.t !== v; }); }
  tabs.addEventListener('click', function(ev){ var b = ev.target.closest('button'); if (!b) return;
    [].forEach.call(tabs.querySelectorAll('button'), function(x){ x.classList.toggle('on', x === b); }); show(b.dataset.v); });
  q.addEventListener('input', function(){ var t = this.value.toLowerCase();
    [].forEach.call(document.querySelectorAll('[data-q]'), function(c){ c.style.display = !t || c.dataset.q.indexOf(t) >= 0 ? '' : 'none'; }); });
})();
"""
