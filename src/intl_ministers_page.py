"""Ministers and departments for the EU and the European country editions:
/<cc>/ministers.html (29 October 2026; src/intl_ministers.py, the shared
gov_posts_intl table, tools/pull_intl_ministers.py in each edition's weekly).

Drawn by src/country_ministers_page.write through the UK page's shell
(ministers_page.page_html), as Canada's and Australia's are. Tabs:

  * the government (the College, the Council of Ministers, the Federal
    Council ...): each person once, with every open post, in the source's own
    order, the source's start date where it gives one;
  * the junior posts where the source lists them (Italy's vice-ministers and
    under-secretaries, Portugal's secretaries of state, the Netherlands' and
    Austria's state secretaries);
  * Recent changes: posts started or ended in the last RECENT_DAYS days by
    the source's dates, and those first listed or no longer listed by the
    weekly read where the source gives none (the first read is the baseline,
    not a change).

No edition here has an official shadow cabinet, so no Opposition tab: the foot
says so. A person is linked to the edition's member profile when the store's
own members match by name (src/intl_ministers.py), and shown unlinked with
the source's spelling otherwise.

    sections(conn, cc, today) -> (sections, seen, foot)
"""

from __future__ import annotations

import datetime
import os
import types

from src import intl_ministers as im
from src import ministers_page as mp

RECENT_DAYS = mp.RECENT_DAYS
GREY = "#5B6770"

# cc -> what the page says: the government's name, the source and its credit,
# the junior posts' name, how dates are given, the opposition line.
CONFIG = {
    "eu": dict(gov="The College of Commissioners", junior=None,
               source="the Publications Office of the EU's EU Whoiswho (CC BY 4.0)",
               link="https://op.europa.eu/en/web/who-is-who", dates="source",
               lead="The President, the Executive Vice-Presidents and the Commissioners in the Commission's order, "
                    "each with the English portfolio and the member state they come from.",
               opposition="The Commission has no opposition front bench: it answers to the European Parliament as "
                          "a whole."),
    "it": dict(gov="Il Consiglio dei ministri", junior="Vice-ministers and under-secretaries",
               source="the Camera dei deputati's open data (dati.camera.it, CC BY 4.0)",
               link="https://www.governo.it/it/ministri-e-sottosegretari", dates="source",
               lead="The President of the Council, the deputy presidents and the ministers, with and without "
                    "portfolio, as the Camera records each appointment.",
               opposition="Italy has no official shadow cabinet."),
    "es": dict(gov="El Consejo de Ministros", junior=None,
               source="La Moncloa (lamoncloa.gob.es); dates from the Boletín Oficial del Estado's open data (boe.es)",
               link="https://www.lamoncloa.gob.es/gobierno/composiciondelgobierno/Paginas/index.aspx", dates="boe",
               lead="The President, the vice-presidents and the ministers in La Moncloa's order. Dates are those of "
                    "the Reales Decretos de nombramiento in the BOE, where our reading of the BOE has reached them.",
               opposition="Spain has no official shadow cabinet."),
    "pt": dict(gov="O Governo", junior="Secretaries of State",
               source="the Government's portal (portugal.gov.pt)", link="https://www.portugal.gov.pt/pt/gc25/governo/composicao",
               dates="source",
               lead="The Prime Minister and the ministers of the XXV Constitutional Government, each with the start "
                    "date the portal gives.",
               opposition="Portugal has no official shadow cabinet."),
    "nl": dict(gov="Het kabinet: ministers", junior="State secretaries (staatssecretarissen)",
               source="Rijksoverheid (rijksoverheid.nl)", link="https://www.rijksoverheid.nl/regering/bewindspersonen",
               dates="source",
               lead="The Prime Minister and the ministers in Rijksoverheid's order, each with the date of appointment "
                    "their page gives and the party it names.",
               opposition="The Netherlands has no official shadow cabinet."),
    "be": dict(gov="De federale regering", junior=None,
               source="belgium.be (the federal portal)",
               link="https://www.belgium.be/nl/over_belgie/overheid/federale_overheid/federale_regering/samenstelling_regering",
               dates="read",
               lead="The Prime Minister, the deputy prime ministers and the ministers as belgium.be lists them "
                    "(its page names no state secretaries).",
               opposition="Belgium has no official shadow cabinet."),
    "at": dict(gov="Die Bundesregierung", junior="State secretaries (Staatssekretärinnen und Staatssekretäre)",
               source="the Federal Chancellery (bundeskanzleramt.gv.at)",
               link="https://www.bundeskanzleramt.gv.at/bundeskanzleramt/die-bundesregierung/"
                    "bundesministerinnen-und-bundesminister.html", dates="read",
               lead="The Federal Chancellor, the Vice-Chancellor and the federal ministers as the Federal Chancellery "
                    "lists them.",
               opposition="Austria has no official shadow cabinet."),
    "ch": dict(gov="Der Bundesrat", junior=None, source="the Federal Council's portal (admin.ch)",
               link="https://www.admin.ch/de/bundesrat-mitglieder", dates="read",
               lead="The seven members of the Federal Council, each heading a department, with party and canton as "
                    "admin.ch prints them and the year each was elected; then the Federal Chancellor, who heads the "
                    "Federal Chancellery and is not a member.",
               opposition="Under the concordance system every large party sits in the Federal Council: there is no "
                          "opposition front bench."),
    "pl": dict(gov="Rada Ministrów", junior=None, source="the Chancellery of the Prime Minister (gov.pl)",
               link="https://www.gov.pl/web/premier/sklad-rady-ministrow", dates="read",
               lead="The Prime Minister, the deputy prime ministers and the ministers as gov.pl lists them.",
               opposition="Poland has no official shadow cabinet."),
    "hr": dict(gov="Vlada Republike Hrvatske", junior=None, source="the Government of Croatia (vlada.gov.hr)",
               link="https://vlada.gov.hr/clanovi-vlade/128", dates="read",
               lead="The Prime Minister, the deputy prime ministers and the ministers as vlada.gov.hr lists them.",
               opposition="Croatia has no official shadow cabinet."),
    "hu": dict(gov="A kormány tagjai", junior=None, source="the Government of Hungary (kormany.hu)",
               link="https://kormany.hu/kormanyzat", dates="read",
               lead="The Prime Minister and the ministers as kormany.hu lists them (Hungarian name order: family name "
                    "first). The government spokespeople are not members and are not shown.",
               opposition="Hungary has no official shadow cabinet."),
    "de": dict(gov="Das Bundeskabinett", junior=None, source="the Federal Government (bundesregierung.de)",
               link="https://www.bundesregierung.de/breg-de/bundesregierung/bundeskabinett", dates="source",
               lead="The Federal Chancellor and the federal ministers, each with the date their Lebenslauf gives. "
                    "The Parliamentary State Secretaries are not on the Federal Government's list and are not shown.",
               opposition="Germany has no official shadow cabinet."),
}


def _rows(conn, sql, args=()):
    try:
        return conn.execute(sql, args).fetchall()
    except Exception:                                       # noqa: BLE001 - a store without the table
        return []


# -- matching to the edition's members ---------------------------------------------------

def members(conn, cc):
    """[(key, name, party, chamber, region, current)] as the profiles read them."""
    from src import member_profiles as mpf
    spec = mpf.SPECS.get(cc)
    if not spec:
        return []
    try:
        got = spec.members(conn) if callable(spec.members) else conn.execute(spec.members).fetchall()
    except Exception:                                       # noqa: BLE001 - a store without the tables
        return []
    return [tuple(r[:6]) for r in got if r and r[0] is not None and r[1]]


class Matcher:
    """A government member's name -> the edition's member, unique or nothing:
    equal name words first, then (not for the EU) one name's words inside the
    other's, two words at least."""

    def __init__(self, rows, strict=False):
        from src import member_profiles as mpf
        self.tok = mpf.name_tokens
        self.rows = rows
        self.strict = strict
        self.by = {}
        for r in rows:
            self.by.setdefault(self.tok(r[1]), []).append(r)

    def __call__(self, name):
        t = self.tok(name)
        if not t:
            return None
        got = self.by.get(t, [])
        if len(got) == 1:
            return got[0]
        if got or self.strict or len(t) < 2:
            return self._current(got)
        hits = [r for k, rs in self.by.items() if len(k) >= 2 and (k <= t or t <= k) for r in rs]
        return hits[0] if len(hits) == 1 else self._current(hits)

    @staticmethod
    def _current(rows):
        cur = [r for r in rows if r[5]]
        return cur[0] if len(cur) == 1 else None


def profile_link(cc, member, profiles_dir=None):
    """'/<cc>/members/<file>.html' when the edition draws a profile for the
    member (member_profiles.filename's name), else None."""
    from src import country_pages, member_profiles as mpf
    if not member or not country_pages.profiles_on(cc):
        return None
    stem = mpf.filename(types.SimpleNamespace(name=member[1], key=str(member[0])))[:-3]
    path = os.path.join(profiles_dir or country_pages.PROFILES_DIR, cc, stem + ".md")
    return "/{0}/members/{1}.html".format(cc, stem) if os.path.exists(path) else None


# -- the page --------------------------------------------------------------------------

def team(conn, cc, kind, today):
    """[{person, name, titles, since, party, portfolio, note, rank}] open on `today`."""
    t = today.isoformat()
    people = {}
    for person, title, name, portfolio, party, rank, started, note in _rows(
            conn, "SELECT person, title, name, portfolio, party, rank, started, note FROM gov_posts_intl "
                  "WHERE cc = ? AND kind = ? AND gone_seen IS NULL AND (ended IS NULL OR ended > ?) "
                  "ORDER BY rank, started, title", (cc, kind, t)):
        p = people.setdefault(person, {"person": person, "name": name, "titles": [], "since": None, "party": party,
                                       "portfolio": portfolio, "note": note, "rank": rank})
        p["titles"].append(title)
        p["rank"] = min(p["rank"] if p["rank"] is not None else 10 ** 6, rank if rank is not None else 10 ** 6)
        if started and (not p["since"] or started < p["since"]):
            p["since"] = started
        p["note"] = p["note"] or note
    return sorted(people.values(), key=lambda p: (p["rank"], p["name"] or ""))


def recent(conn, cc, today, days=RECENT_DAYS):
    """[(day, verb, person, name, title, dated)] newest first; verb 'in', 'out',
    'listed' (first listed), 'gone' (no longer listed); dated False when the
    day is the weekly read's, not the source's."""
    cut = (today - datetime.timedelta(days=days)).isoformat()
    t = today.isoformat()
    base = (_rows(conn, "SELECT MIN(substr(first_seen, 1, 10)) FROM gov_posts_intl WHERE cc = ?", (cc,)) or [(None,)])[0][0] or ""
    out, seen = [], set()

    def add(when, verb, person, name, title, dated):
        day = str(when or "")[:10]
        key = (verb, person, (title or "").lower())
        if day and cut <= day <= t and key not in seen:
            seen.add(key)
            out.append((day, verb, person, name, title, dated))

    for person, name, title, started, ended, first, gone in _rows(
            conn, "SELECT person, name, title, started, ended, first_seen, gone_seen FROM gov_posts_intl WHERE cc = ?",
            (cc,)):
        if started:
            add(started, "in", person, name, title, True)
        elif first and first[:10] > base:
            add(first, "listed", person, name, title, False)
        if ended:
            add(ended, "out", person, name, title, True)
        elif gone:
            add(gone, "gone", person, name, title, False)
    return sorted(out, key=lambda r: (r[0], r[1] in ("in", "listed")), reverse=True)


def _tag(party):
    if not party:
        return ""
    return '<span class="ptag" style="background:{0};color:#FFFFFF" title="{1}">{1}</span>'.format(GREY, mp.e(party))


def _es_caretaker(conn, today):
    """Spain: the line on the Government's standing while the Cortes are dissolved."""
    try:
        from src.editions import es as es_edition
        st = es_edition.state(conn, today.isoformat())
    except Exception:                                       # noqa: BLE001
        return ""
    if not st:
        return ""
    if today.isoformat() >= st.get("election", "9999"):
        return (" The general election was held on {0}: the Government continues in office en funciones until the "
                "new one takes office (Constitution, art. 101).".format(mp._day(st["election"])))
    return (" The Cortes Generales were dissolved on {0} ({1}); the general election is on {2}, after which the "
            "Government continues en funciones until the new one takes office (Constitution, art. 101).".format(
                mp._day(st["dissolved"]), st.get("decree", "Real Decreto"), mp._day(st["election"])))


def sections(conn, cc, today):
    cfg = CONFIG[cc]
    match = Matcher(members(conn, cc), strict=(cc == "eu"))
    links, facts = {}, {}

    def who(p):
        m = match(p["name"])
        if m:
            facts[p["person"]] = m
            links[p["person"]] = profile_link(cc, m)
        return m

    def person(p):
        m = who(p)
        party = p["party"] or (m[2] if m else None)
        sub = mp.e("; ".join(p["titles"]))
        bits = []
        if p["portfolio"] and cc == "eu":
            bits.append(mp.e(p["portfolio"]))
        if p["since"]:
            bits.append("since " + mp.e(mp._day(p["since"])))
        elif p["note"] and not p["note"].startswith("BOE"):
            bits.append(mp.e(p["note"]))
        if m and cc == "eu":
            bits.append("MEP this term" if m[5] else "former MEP")
        if bits:
            sub += " · " + " · ".join(bits)
        name = p["name"] or (m[1] if m else p["person"])
        link = links.get(p["person"])
        photo = mp._dev_photo(cc, m[0]) if m else None
        who_html = '<a href="{0}">{1}</a>'.format(mp.e(link), mp.e(name)) if link else mp.e(name)
        q = " ".join([name] + p["titles"] + [p["portfolio"] or ""])
        return '<div class="mn-p" data-q="{0}">{1}<span><b>{2}</b> {3}<br><small>{4}</small></span></div>'.format(
            mp.e(q.lower()), mp._face(photo, name, GREY), who_html, _tag(party), sub)

    def card(heading, note, people, empty):
        if not people:
            return '<p class="mn-empty">{0}</p>'.format(mp.e(empty))
        return ('<article class="mn-c mn-wide"><h3>{0} <a class="mn-ext" href="{1}" target="_blank" rel="noopener">'
                'source ↗</a></h3><p class="mn-s">{2}</p><div class="mn-team">{3}</div></article>').format(
            mp.e(heading), mp.e(cfg["link"]), note, "".join(person(p) for p in people))

    seen = _rows(conn, "SELECT MAX(last_seen) FROM gov_posts_intl WHERE cc = ?", (cc,))
    seen = seen[0][0] if seen else None
    if not seen:
        return (), None, ""
    gov = team(conn, cc, "cabinet", today)
    junior = team(conn, cc, "junior", today)
    as_listed = (" The source gives no dates: a change is the day our weekly read noticed it."
                 if cfg["dates"] == "read" else "")
    if cfg["dates"] == "boe":
        reach = im.boe_reach(conn)
        undated = sum(1 for p in gov if not p["since"])
        as_listed = (" Our reading of the BOE has reached {0}{1}.".format(
            mp.e(mp._day(reach)) if reach else "no issue yet",
            "; {0} member(s) not yet dated are as listed by La Moncloa".format(undated) if undated else "")
            + _es_caretaker(conn, today))
    note = "{0} {1} member(s), as listed by {2}.{3}".format(mp.e(cfg["lead"]), len(gov), mp.e(cfg["source"]), as_listed)
    tabs = [("government", "College" if cc == "eu" else "Government", "",
             card(cfg["gov"], note, gov, "No members collected yet (tools/pull_intl_ministers.py)."))]
    if cfg["junior"]:
        tabs.append(("junior", cfg["junior"].split(" (")[0], "", card(
            cfg["junior"], "{0} post holder(s) outside the government's core, as listed by {1}.".format(
                len(junior), mp.e(cfg["source"])), junior, "None listed by the source as last read.")))
    verbs = {"in": ("Appointed", "in"), "out": ("Left", "out"), "gone": ("No longer listed", "out"),
             "listed": ("First listed", "in")}
    rec = "".join(
        '<div class="mn-ch" data-q="{0}"><span class="mn-d">{1}</span><span class="mn-k {2}">{3}</span><span>{4}</span></div>'.format(
            mp.e(((name or "") + " " + (title or "")).lower()), mp.e(mp._day(when)), verbs[verb][1], verbs[verb][0],
            (('<a href="{0}">{1}</a>'.format(mp.e(links[person]), mp.e(name)) if links.get(person) else mp.e(name or person))
             + " · " + mp.e(title) + ("" if dated else ' <small>(the day our weekly read noticed; the source gives '
                                                     'no date)</small>')))
        for when, verb, person, name, title, dated in recent(conn, cc, today)) or \
        '<p class="mn-empty">No appointment or departure in the last {0} days.</p>'.format(RECENT_DAYS)
    tabs.append(("recent", "Recent changes", "", '<div class="mn-c mn-wide"><p class="mn-s">The last {0} days.{1}</p>'
                 '{2}</div>'.format(RECENT_DAYS, as_listed if cfg["dates"] != "source" else
                                    " Dates are the source's own.", rec)))
    matched = sum(1 for p in gov + junior if p["person"] in facts)
    foot = ("{0}: {1}, as last read. {2} {3} of {4} people matched to the edition's members by name (unique or nothing); "
            "the rest are shown with the source's spelling, unlinked. Photos: the member photos the edition holds "
            "(src/member_photos.py; each photo's own licence on the photo credits page) or initials.").format(
        "The College" if cc == "eu" else "The government", cfg["source"], cfg["opposition"], matched,
        len(gov) + len(junior))
    return tuple(tabs), seen, foot


def counts(conn, cc, today):
    """{posts, people, matched, dated} for a report."""
    gov = team(conn, cc, "cabinet", today) + team(conn, cc, "junior", today)
    match = Matcher(members(conn, cc), strict=(cc == "eu"))
    return {"people": len(gov), "matched": sum(1 for p in gov if match(p["name"])),
            "dated": sum(1 for p in gov if p["since"]),
            "posts": sum(len(p["titles"]) for p in gov)}
