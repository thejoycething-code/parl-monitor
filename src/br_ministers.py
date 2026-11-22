"""Brazil's Ministers of State: parse, match and store (29 October 2026, the
Brazil "Ministers and departments" page).

    tools/pull_br_ministers.py reads the source; src/country_ministers_page.py
    draws the page. This module is the part between them, offline and tested
    on a fixture (tests/test_br_ministers.py).

THE SOURCE. One page, the Planalto's list of ministers
(www.gov.br/planalto/pt-br/conheca-a-presidencia/ministros-e-ministras/
ministros-1; gov.br's robots.txt allows it): in its body text
(#parent-fieldname-text) each post is a bold paragraph ('Ministra de Estado
da Casa Civil da Presidência da República') followed by the holder's full
civil name ('Miriam Belchior'), in the Planalto's order: the five ministers
of the Presidency first, then the Advocacia-Geral and the Controladoria-Geral
da União (heads with a minister's status), then the ministries in
alphabetical order. 38 posts on 29 October 2026; the page says it was last
updated 05/05/2026 ("Atualizado em"), stored as page_updated.

NO DATES. The page gives no date of appointment, so a change is dated by the
weekly read: first_seen for a holder first listed, gone_seen for one no
longer listed (the UK's gov_posts and Canada's parliamentary secretaries do
the same); the first read is the baseline, not a change. The Diário Oficial
da União would date them but its robots.txt is Disallow: /, so it is not
read; Wikidata is not an approved source.

MEMBERS OF CONGRESS. Many ministers hold a seat in Congress and are on leave
from it while in office. A holder is joined to br_members (match()) only when
exactly one person there fits: a parliamentary name that is the start of the
minister's full civil name, or whose words are words of it in order ending
with its surname ('Alexandre Silveira' in 'Alexandre Silveira de Oliveira',
'Wellington Dias' in 'José Wellington Barroso de Araujo Dias', 'Alexandre
Padilha' in 'Alexandre Rocha Santos Padilha'; never 'Jorge Araújo' in 'Jorge
Rodrigo Araújo Messias'), Filho, Júnior and Neto aside; NOT sitting (in_office 1: a minister's
seat is held by an alternate while they serve, so a sitting namesake is
someone else, as 'Vinicius Carvalho' is); and with a fact dated in the last
RECENT_MEMBER_DAYS (a senator of 2014 who shares a name is not today's
minister). Else not joined, never guessed. Measured 29 October 2026 on the
Mini's members: 7 of the 38. The page then shows that member's party and
state as the Câmara or the Senate last listed them.

No shadow cabinet: Brazil has none, and none is invented. A read shorter than
MIN_SHARE of the open posts last listed marks nobody gone; a refused or
unreadable page is a gap that keeps the stored rows.
"""

from __future__ import annotations

import html
import re
import unicodedata

FEED = "br-ministers"
URL = "https://www.gov.br/planalto/pt-br/conheca-a-presidencia/ministros-e-ministras/ministros-1"
HOST = "www.gov.br"
CREDIT = "the Presidency of the Republic (Planalto), gov.br/planalto"
MIN_SHARE = 0.5
RECENT_MEMBER_DAYS = 1600         # a legislature (four years) and some
CHALLENGE = ("cf-chl", "Just a moment", "captcha", "Access Denied")
# Groups, by the post's own words.
PRESIDENCY = "presidency"          # '... da Presidência da República'
STATUS = "status"                  # AGU, CGU: heads with a minister's status
MINISTRY = "ministry"
_ROLE = re.compile(r"^Ministr[oa] de Estado( Chefe)?\s+(d[aoe]s?\s+)?", re.I)
_SMALL = {"de", "da", "do", "das", "dos", "e"}
_SUFFIX = {"filho", "filha", "junior", "jr", "neto", "neta", "sobrinho"}


class Unreadable(ValueError):
    """The page answered with something that is not the list."""


def fold(text):
    s = unicodedata.normalize("NFKD", html.unescape(text or ""))
    s = "".join(c for c in s if not unicodedata.combining(c)).lower()
    return " ".join(re.sub(r"[^a-z0-9]+", " ", s).split())


def _text(fragment):
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", fragment or "")).split())


def group(title):
    if "presidencia da republica" in fold(title):
        return PRESIDENCY
    return MINISTRY if fold(title).startswith("ministr") else STATUS


def portfolio(title):
    """'Ministra de Estado da Casa Civil da Presidência da República' ->
    'Casa Civil da Presidência da República'; 'Advocacia-Geral da União'
    stays as it is."""
    return _ROLE.sub("", " ".join((title or "").split())).strip() or title


def parse(text):
    """{updated, posts: [{position, title, portfolio, name, group, gender}]}."""
    if not text or any(mark in text for mark in CHALLENGE[:2]):
        raise Unreadable("a challenge page, not the list")
    body = re.search(r'id="parent-fieldname-text"[^>]*>(.*?)</div>', text, re.S)
    if not body:
        raise Unreadable("no body text (#parent-fieldname-text)")
    updated = re.search(r'documentModified".*?class="value">\s*(\d\d)/(\d\d)/(\d{4})', text, re.S)
    posts, title = [], None
    for para in re.findall(r"<p\b[^>]*>(.*?)</p>", body.group(1), re.S):
        words = _text(para)
        if not words:
            continue
        if re.search(r"<(strong|b)\b", para):
            title = words
        elif title:
            posts.append({"position": len(posts) + 1, "title": title, "portfolio": portfolio(title), "name": words,
                          "group": group(title),
                          "gender": "f" if fold(title).startswith("ministra") else "m" if fold(title).startswith(
                              "ministro") else ""})
            title = None
    if len(posts) < 10:
        raise Unreadable("only {0} post(s) on the page".format(len(posts)))
    return {"updated": "{0}-{1}-{2}".format(updated.group(3), updated.group(2), updated.group(1)) if updated else None,
            "posts": posts}


# -- matching --------------------------------------------------------------------

def _words(name):
    return [w for w in fold(name).split() if w not in _SMALL]


def _within(short, full):
    """Every word of `short` in `full`, in order."""
    it = iter(full)
    return all(w in it for w in short)


def _core(words):
    return [w for w in words if w not in _SUFFIX] or words


def names_match(parliamentary, civil):
    short, full = _core(_words(parliamentary)), _core(_words(civil))
    if len(short) < 2 or len(short) > len(full):
        return False
    return full[:len(short)] == short or (short[-1] == full[-1] and _within(short, full))


def match(members, name, today=None):
    """The member_key of the one br_members person who fits `name`
    (names_match), not sitting and with a fact dated in the last
    RECENT_MEMBER_DAYS before `today`, or None. members: [(member_key, name,
    last_seen, in_office, as_of)]. The same name in both chambers (a deputy
    who became a senator) is the latest seen; two different names that fit
    are no match."""
    import datetime
    cut = ((today or datetime.date.today()) - datetime.timedelta(days=RECENT_MEMBER_DAYS)).isoformat()
    hits = [m for m in members if not m[3] and (m[4] or "") >= cut and names_match(m[1], name)]
    if not hits or len({fold(m[1]) for m in hits}) > 1:
        return None
    return max(hits, key=lambda m: m[2] or "")[0]


# -- storing ---------------------------------------------------------------------

def store(conn, parsed, stamp):
    """Upsert the posts read and mark gone the holders no longer listed.
    Returns (stored, matched, gone); gone is None when the read was too short
    to trust for departures (rows are stored all the same)."""
    import datetime
    members = conn.execute("SELECT member_key, name, last_seen, in_office, as_of FROM br_members "
                           "WHERE name IS NOT NULL").fetchall()
    today = datetime.date.fromisoformat(stamp[:10])
    current = conn.execute("SELECT COUNT(*) FROM br_gov_posts WHERE gone_seen IS NULL").fetchone()[0]
    rows = parsed["posts"]
    trusted = not current or len(rows) >= current * MIN_SHARE
    matched = 0
    for r in rows:
        key = match(members, r["name"], today)
        matched += key is not None
        conn.execute(
            "INSERT INTO br_gov_posts (title, name, portfolio, grp, gender, position, member_key, page_updated, "
            "first_seen, last_seen, gone_seen) VALUES (?,?,?,?,?,?,?,?,?,?,NULL) ON CONFLICT(title, name) DO UPDATE SET "
            "portfolio = excluded.portfolio, grp = excluded.grp, gender = excluded.gender, position = excluded.position, "
            "member_key = excluded.member_key, page_updated = excluded.page_updated, last_seen = excluded.last_seen, "
            "gone_seen = NULL",
            (r["title"], r["name"], r["portfolio"], r["group"], r["gender"], r["position"], key, parsed["updated"],
             stamp, stamp))
    gone = None
    if trusted:
        gone = conn.execute("UPDATE br_gov_posts SET gone_seen = ? WHERE gone_seen IS NULL AND last_seen < ?",
                            (stamp[:10], stamp)).rowcount
    conn.commit()
    return len(rows), matched, gone


def current(conn):
    """[{title, name, portfolio, group, gender, position, member_key, updated, last_seen}] in the Planalto's order."""
    return [{"title": t, "name": n, "portfolio": p, "group": g, "gender": s, "position": pos, "member_key": k,
             "updated": u, "last_seen": seen}
            for t, n, p, g, s, pos, k, u, seen in conn.execute(
                "SELECT title, name, portfolio, grp, gender, position, member_key, page_updated, last_seen "
                "FROM br_gov_posts WHERE gone_seen IS NULL ORDER BY position, title").fetchall()]


def recent(conn, today, days):
    """[(date, kind, title, name, member_key)] newest first: kind 'listed'
    (first listed after the baseline read) or 'gone' (no longer listed)."""
    import datetime
    cut = (today - datetime.timedelta(days=days)).isoformat()
    t = today.isoformat()
    base = (conn.execute("SELECT MIN(substr(first_seen, 1, 10)) FROM br_gov_posts").fetchone() or (None,))[0] or ""
    out = []
    for title, name, key, first, gone in conn.execute(
            "SELECT title, name, member_key, first_seen, gone_seen FROM br_gov_posts").fetchall():
        if first and first[:10] > base and cut <= first[:10] <= t:
            out.append((first[:10], "listed", title, name, key))
        if gone and cut <= gone[:10] <= t:
            out.append((gone[:10], "gone", title, name, key))
    return sorted(out, key=lambda r: (r[0], r[1] == "listed"), reverse=True)
