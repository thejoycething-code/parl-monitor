"""UN member states, their envoys and delegates, and the envoys' careers
(18 December 2026, Chris: "Sort out members, key representatives and
delegations for the UN too ... a personal profile based on what they've done
in their member state countries / nations and at the UN").

THREE SOURCES, all open, no logins:

  * THE BLUE BOOK, the UN Protocol and Liaison Service's list of permanent
    missions and their diplomats, as the e-BlueBook site serves it:
    bluebook.e-delegate.un.org/data.json (one file: 'countries' = the 250
    missions and observers, 'bluebooks' = about 3,000 diplomats with title,
    rank, function, appointment and credentials dates, and each mission's
    and diplomat's official telephone and e-mail, which are stored: Chris,
    18 December 2026, "Include phone and emails too"). A spouse is NOT
    stored from the Blue Book: only a spouse who holds or held political
    office by Wikidata (P26 with a P39), on the envoy's record ("Spouses who
    are political could also be included").
    Past copies of the file (the Internet Archive, from 2020) add the
    diplomats who have since left; a diplomat keeps first_seen / last_seen.
  * WIKIDATA: everyone who held a 'Permanent Representative to the United
    Nations' post (Q7888495 or a subclass, one item per state) since 2010,
    then each such person's offices (P39) with dates: the minister, member of
    parliament, ambassador, judge... at home. CC0. Wikidata is matched to a
    Blue Book diplomat only when one item and one diplomat of that state
    share the surname and the first given name, both ways (never a guess).
  * THE STORE'S OWN UN RECORD (read at render time, src/un_profiles.py):
    un_speeches (a speaker heading 'Mr. Kuzmin' with the state) and
    un_state_votes. A speech is linked to a diplomat of that state with that
    surname only when there is one; otherwise it stays the state's.
"""

from __future__ import annotations

import datetime
import json
import re
import unicodedata

BLUEBOOK = "https://bluebook.e-delegate.un.org/data.json"
SPARQL = "https://query.wikidata.org/sparql"
PR_CLASS = "Q7888495"          # Permanent Representative to the United Nations

# Blue Book mission categories: 1 member state, 2 non-member observer state
# (Holy See, State of Palestine); the others are organisations and offices.
STATE_CATEGORIES = ("1", "2")
HEADS = re.compile(r"^(?:Acting )?(?:Deputy )?Permanent (?:Representative|Observer)\s*$|"
                   r"^Chargé d'affaires", re.I)


def fold(text):
    text = unicodedata.normalize("NFKD", text or "")
    text = "".join(c for c in text if not unicodedata.combining(c)).lower()
    return " ".join(re.sub(r"[^a-z0-9]+", " ", text).split())


def _day(value):
    return (value or "")[:10] or None


# ---------------------------------------------------------------- Blue Book

def missions(data):
    """[{mission, name, long_name, member_since, category, website}]."""
    out = []
    for c in data.get("countries") or []:
        if not c.get("MC_Entity"):
            continue
        since = c.get("MC_MembershipDate") or ""
        m = re.fullmatch(r"(\d{1,2})/(\d{1,2})/(\d{4})", since.strip())
        out.append({"mission": c["MC_Entity"], "name": c.get("MC_EntityBB") or c.get("MC_EntityShort"),
                    "address": " ".join((c.get("MC_Address") or "").split()) or None,
                    "phone": (c.get("MC_Telephone") or "").strip() or None,
                    "email": (c.get("MC_eMail") or "").strip() or None,
                    "long_name": c.get("MC_EntityLong"),
                    "member_since": "{0}-{1:02d}-{2:02d}".format(m.group(3), int(m.group(1)), int(m.group(2)))
                    if m else None,
                    "category": c.get("MC_Category"), "website": c.get("MC_WebSite") or None})
    return out


def diplomats(data):
    """[{diplomat_id, mission, title, first_name, last_name, name, rank,
    function, position, appointed, credentials, phone, email}] -- never the
    spouse, which the file also holds."""
    out = []
    for b in data.get("bluebooks") or []:
        if not b.get("BB_Mission") or not (b.get("BB_LastName") or b.get("BB_FirstName")):
            continue
        # Footnote marks ride on the names: 'Fock Tave*', 'Chanfi+'.
        first = re.sub(r"[*+†‡#]+", "", b.get("BB_FirstName") or "").strip()
        last = re.sub(r"[*+†‡#]+", "", b.get("BB_LastName") or "").strip()
        # BB_NameOrder false: the family name is written first (Chinese,
        # Korean, Hungarian names ...).
        name = " ".join(x for x in ((first, last) if b.get("BB_NameOrder", True) else (last, first)) if x)
        out.append({"diplomat_id": b.get("BB_RefId") or b.get("_id"), "mission": b["BB_Mission"],
                    "title": (b.get("BB_Title") or "").strip() or None, "first_name": first or None,
                    "last_name": last or None, "name": " ".join(name.split()),
                    "rank": (b.get("BB_Dipl_Rank_Display") or b.get("BB_Dipl_Rank") or "").strip() or None,
                    "function": (b.get("BB_Function") or "").strip() or None,
                    "position": b.get("BB_Position"),
                    "appointed": _day(b.get("BB_Appointment")),
                    "credentials": _day(b.get("BB_Cred_Presented")),
                    "phone": (b.get("BB_PhnNumber") or "").strip() or None,
                    "email": (b.get("BB_Email") or "").strip() or None})
    return out


def store_bluebook(conn, data, seen):
    """Upsert one copy of the Blue Book file, read on day `seen`; returns
    (missions, diplomats). A diplomat's first_seen is the earliest copy that
    lists them, last_seen the latest."""
    ms, ds = missions(data), diplomats(data)
    for m in ms:
        conn.execute(
            "INSERT INTO un_missions (mission, name, long_name, member_since, category, website, "
            "address, phone, email, first_seen, last_seen) VALUES (?,?,?,?,?,?,?,?,?,?,?) "
            "ON CONFLICT(mission) DO UPDATE SET "
            "address=COALESCE(excluded.address, address), phone=COALESCE(excluded.phone, phone), "
            "email=COALESCE(excluded.email, email), "
            "name=COALESCE(excluded.name, name), long_name=COALESCE(excluded.long_name, long_name), "
            "member_since=COALESCE(excluded.member_since, member_since), "
            "category=COALESCE(excluded.category, category), website=COALESCE(excluded.website, website), "
            "first_seen=MIN(first_seen, excluded.first_seen), last_seen=MAX(last_seen, excluded.last_seen)",
            (m["mission"], m["name"], m["long_name"], m["member_since"], m["category"], m["website"],
             m["address"], m["phone"], m["email"], seen, seen))
    for d in ds:
        newer = conn.execute("SELECT last_seen FROM un_diplomats WHERE diplomat_id=?",
                             (d["diplomat_id"],)).fetchone()
        fresh = newer is None or (newer[0] or "") <= seen
        conn.execute(
            "INSERT INTO un_diplomats (diplomat_id, mission, title, first_name, last_name, name, rank, "
            "function, position, appointed, credentials, phone, email, first_seen, last_seen) "
            "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?) ON CONFLICT(diplomat_id) DO UPDATE SET "
            "first_seen=MIN(first_seen, excluded.first_seen), last_seen=MAX(last_seen, excluded.last_seen)"
            + (", mission=excluded.mission, title=excluded.title, first_name=excluded.first_name, "
               "last_name=excluded.last_name, name=excluded.name, rank=excluded.rank, "
               "function=excluded.function, position=excluded.position, appointed=excluded.appointed, "
               "credentials=excluded.credentials, phone=COALESCE(excluded.phone, phone), "
               "email=COALESCE(excluded.email, email)" if fresh else ""),
            (d["diplomat_id"], d["mission"], d["title"], d["first_name"], d["last_name"], d["name"],
             d["rank"], d["function"], d["position"], d["appointed"], d["credentials"], d["phone"],
             d["email"], seen, seen))
    return len(ms), len(ds)


# ------------------------------------------------------------------ Wikidata

ENVOYS_QUERY = """SELECT ?p ?pLabel ?pos ?posLabel ?start ?end ?cit ?citLabel WHERE {
  ?p p:P39 ?st . ?st ps:P39 ?pos . ?pos wdt:P279* wd:%s .
  OPTIONAL { ?st pq:P580 ?start } OPTIONAL { ?st pq:P582 ?end }
  OPTIONAL { ?p wdt:P27 ?cit }
  FILTER(!BOUND(?end) || ?end >= "%s"^^xsd:dateTime)
  SERVICE wikibase:label { bd:serviceParam wikibase:language "en". }
}"""

CAREER_QUERY = """SELECT ?p ?pLabel ?pDescription ?born ?pos ?posLabel ?start ?end ?ofLabel ?sp ?spLabel WHERE {
  VALUES ?p { %s }
  OPTIONAL { ?p wdt:P569 ?born }
  OPTIONAL { ?p wdt:P26 ?sp . FILTER EXISTS { ?sp wdt:P39 ?any } }
  OPTIONAL { ?p p:P39 ?st . ?st ps:P39 ?pos .
             OPTIONAL { ?st pq:P580 ?start } OPTIONAL { ?st pq:P582 ?end }
             OPTIONAL { ?st pq:P642 ?of } }
  SERVICE wikibase:label { bd:serviceParam wikibase:language "en". }
}"""


def _val(row, key):
    v = row.get(key)
    return v.get("value") if v else None


def _qid(uri):
    q = (uri or "").rsplit("/", 1)[-1]
    return q if re.fullmatch(r"Q\d+", q) else None


ENVOY_OF = re.compile(r"(?:Permanent Representative|Ambassador|Permanent Observer) of (?:the )?(.+?) to the United Nations",
                      re.I)
US_ENVOY = re.compile(r"^United States Ambassador to the United Nations$", re.I)


def envoy_state(pos_label, citizenship=None):
    """The state an envoy post is of: 'Permanent Representative of Spain to
    the United Nations' -> 'Spain'; the US post's own name; else the
    holder's citizenship (the generic post Q7888495 itself)."""
    m = ENVOY_OF.search(pos_label or "")
    if m:
        return m.group(1).strip()
    if US_ENVOY.match(pos_label or ""):
        return "United States of America"
    return citizenship


def envoys(rows):
    """{qid: {name, posts: [(state, start, end)]}} from ENVOYS_QUERY rows."""
    out = {}
    for r in rows:
        q = _qid(_val(r, "p"))
        name = _val(r, "pLabel")
        if not q or not name or re.fullmatch(r"Q\d+", name):
            continue
        st = envoy_state(_val(r, "posLabel"), _val(r, "citLabel"))
        p = out.setdefault(q, {"name": name, "posts": []})
        post = (st, _day(_val(r, "start")), _day(_val(r, "end")))
        if post not in p["posts"]:
            p["posts"].append(post)
    return out


def careers(rows):
    """{qid: {name, description, born, positions: [[label, start, end, of]]}}."""
    out = {}
    for r in rows:
        q = _qid(_val(r, "p"))
        if not q:
            continue
        p = out.setdefault(q, {"name": _val(r, "pLabel"), "description": _val(r, "pDescription"),
                               "born": _day(_val(r, "born")), "positions": [], "spouses": []})
        sp, spn = _qid(_val(r, "sp")), _val(r, "spLabel")
        if sp and spn and [sp, spn] not in p["spouses"]:
            p["spouses"].append([sp, spn])
        label = _val(r, "posLabel")
        if label and not re.fullmatch(r"Q\d+", label):
            row = [label, _day(_val(r, "start")), _day(_val(r, "end")), _val(r, "ofLabel")]
            if row not in p["positions"]:
                p["positions"].append(row)
    for p in out.values():
        p["positions"].sort(key=lambda x: (x[1] or x[2] or "9999"), reverse=True)
    return out


ALIASES = {
    "united states of america": ("united states",), "russian federation": ("russia",),
    "united kingdom of great britain and northern ireland": ("united kingdom",),
    "iran islamic republic of": ("iran",), "republic of korea": ("south korea",),
    "democratic people s republic of korea": ("north korea",), "syrian arab republic": ("syria",),
    "viet nam": ("vietnam",), "turkiye": ("turkey",), "czechia": ("czech republic",),
    "holy see": ("vatican city", "holy see"), "venezuela bolivarian republic of": ("venezuela",),
    "bolivia plurinational state of": ("bolivia",), "lao people s democratic republic": ("laos",),
    "republic of moldova": ("moldova",), "united republic of tanzania": ("tanzania",),
    "brunei darussalam": ("brunei",), "cote d ivoire": ("ivory coast", "cote d ivoire"),
    "state of palestine": ("palestine", "state of palestine"), "the bahamas": ("bahamas",),
    "the gambia": ("gambia",), "micronesia federated states of": ("federated states of micronesia",),
    "netherlands kingdom of the": ("netherlands", "kingdom of the netherlands"),
    # Older names, as the 2010-17 lists of delegations print them.
    "cape verde": ("cabo verde",), "libyan arab jamahiriya": ("libya",),
    "swaziland": ("eswatini",), "the former yugoslav republic of macedonia": ("north macedonia",),
}


def state_keys(*names):
    keys = set()
    for n in names:
        f = fold(n)
        if not f:
            continue
        keys.add(f)
        keys.update(ALIASES.get(f, ()))
        keys.add(re.sub(r"^the ", "", f))
    return keys


def _close(a, b):
    """One edit apart, for transliterations: 'nebenzia' / 'nebenzya'."""
    if a == b:
        return True
    if abs(len(a) - len(b)) > 1 or min(len(a), len(b)) < 5:
        return False
    if len(a) == len(b):
        return sum(x != y for x, y in zip(a, b)) == 1
    short, long_ = sorted((a, b), key=len)
    return any(long_[:i] + long_[i + 1:] == short for i in range(len(long_)))


def _surname_in(last, words):
    """Every surname word in `words`, or one transliteration apart."""
    return all(any(_close(w, x) for x in words) for w in last)


def match_envoys(diplomat_rows, envoy_map, mission_names):
    """{diplomat_id: qid}: a Blue Book diplomat and a Wikidata envoy of the
    same state whose surname words and first given name both appear in the
    other's name, one to one both ways."""
    def words(s):
        return set(fold(s).split())
    cands = {}
    for d in diplomat_rows:
        keys = state_keys(d["mission"], *mission_names.get(d["mission"], ()))
        last, first = words(d["last_name"]), fold(d["first_name"]).split()[:1]
        if not last:
            continue
        for q, e in envoy_map.items():
            if not any(st and fold(st) in keys for st, _s, _e in e["posts"]):
                continue
            ew = words(e["name"])
            if _surname_in(last, ew) and (not first or any(_close(first[0], w) for w in ew)):
                cands.setdefault(d["diplomat_id"], set()).add(q)
    taken = {}
    for did, qs in cands.items():
        if len(qs) == 1:
            taken.setdefault(next(iter(qs)), []).append(did)
    return {dids[0]: q for q, dids in taken.items() if len(dids) == 1}


def store_people(conn, envoy_map, career_map, today):
    n = 0
    for q, c in career_map.items():
        e = envoy_map.get(q) or {}
        conn.execute(
            "INSERT INTO un_people (qid, name, description, born, envoy_posts, positions, spouses, "
            "first_seen, last_seen) VALUES (?,?,?,?,?,?,?,?,?) ON CONFLICT(qid) DO UPDATE SET name=excluded.name, "
            "spouses=excluded.spouses, "
            "description=excluded.description, born=excluded.born, envoy_posts=excluded.envoy_posts, "
            "positions=excluded.positions, last_seen=excluded.last_seen",
            (q, c.get("name") or e.get("name"), c.get("description"), c.get("born"),
             json.dumps(e.get("posts") or [], ensure_ascii=False),
             json.dumps(c.get("positions") or [], ensure_ascii=False),
             json.dumps(c.get("spouses") or [], ensure_ascii=False), today, today))
        n += 1
    return n


SEARCH = ("https://www.wikidata.org/w/api.php?action=wbsearchentities&search={0}"
          "&language=en&type=item&limit=7&format=json")

CANDIDATES_QUERY = """SELECT ?p ?pLabel ?citLabel ?posLabel WHERE {
  VALUES ?p { %s }
  ?p wdt:P31 wd:Q5 .
  OPTIONAL { ?p wdt:P27 ?cit } OPTIONAL { ?p wdt:P39 ?pos }
  SERVICE wikibase:label { bd:serviceParam wikibase:language "en". }
}"""


def pick_candidate(diplomat, rows, mission_names):
    """The one human among a name search's items whose name matches the
    diplomat's and whose citizenship, or an office held, names the
    diplomat's state; None when none or several do."""
    keys = state_keys(diplomat["mission"], *mission_names.get(diplomat["mission"], ()))
    last = set(fold(diplomat["last_name"]).split())
    first = fold(diplomat["first_name"]).split()[:1]
    ok = {}
    for r in rows:
        q = _qid(_val(r, "p"))
        name = _val(r, "pLabel") or ""
        ew = set(fold(name).split())
        if not q or not last or not _surname_in(last, ew):
            continue
        if first and not any(_close(first[0], w) for w in ew):
            continue
        cit, pos = fold(_val(r, "citLabel")), fold(_val(r, "posLabel"))
        if cit in keys or any(k and len(k) > 3 and k in pos for k in keys):
            ok[q] = name
    return next(iter(ok)) if len(ok) == 1 else None


def is_head(function):
    return bool(HEADS.search((function or "").strip()))


# -------------------------------------------------------------- UN speakers

def speaker_surname(speaker):
    """'Mr. Pérez Ayestarán' -> 'perez ayestaran'; '' for an officer."""
    s = re.sub(r"^(?:H\.?E\.?\s+)?(?:Mr|Ms|Mrs|Miss|Dr|Sir|Dame|Archbishop|Monsignor|Prince|Princess|"
               r"Sheikh|Sheikha|Cardinal|King|Queen|Lord|Baroness|Bishop|Father)\.?\s+", "", speaker or "")
    return "" if s.startswith("The ") else fold(s)


def link_speakers(speeches, diplomat_rows, mission_names):
    """{speech_id: diplomat_id} for speeches whose speaker is the one
    diplomat of that state with that surname (the surname is what a record
    prints). A diplomat's dates are not checked: the Blue Book's earliest
    copy is 2020, so an older speech by someone of the same surname and
    state is linked only when nobody else of that state shares it."""
    by_state = {}
    for d in diplomat_rows:
        for k in state_keys(d["mission"], *mission_names.get(d["mission"], ())):
            by_state.setdefault(k, []).append(d)
    out = {}
    for sid, speaker, state in speeches:
        sur = speaker_surname(speaker)
        if not sur or not state:
            continue
        hits = {d["diplomat_id"] for k in state_keys(state) for d in by_state.get(k, ())
                # 'Mr. Nebenzia' (the surname), or the whole name as printed
                # family name first: 'Ms. Yu Kaili'.
                if fold(d["last_name"]) == sur or fold(d["name"]).endswith(" " + sur)
                or set(fold(d["name"]).split()) == set(sur.split())}
        if len(hits) == 1:
            out[sid] = hits.pop()
    return out


def today_iso():
    return datetime.date.today().isoformat()
