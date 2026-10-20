"""Ireland: statutory instruments from the electronic Irish Statute Book.

Probed 16 October 2026.

WHAT IRELAND'S UK PARITY WOULD BE, AND WHY IT IS NOT HERE. Government
consultations and publications live on www.gov.ie, which answers our
user agent with a CloudFront 403 "Request blocked", robots.txt included
(the scope doc found the same for a browser UA and curl on 9 October).
That is an address block; it is never worked around. The legitimate routes
tried instead (docs/ireland-scope.md, "Government consultations and
publications"):
  * Iris Oifigiúil (the state gazette, where SIs, notices and some
    consultations are notified): robots.txt is Disallow: / for every agent;
  * data.gov.ie: robots.txt disallows /api/ (the CKAN API), so its
    datasets cannot be searched by program;
  * merrionstreet.ie (the Government news service) and ncca.ie (the
    curriculum council: SPHE and RSE consultations): 403 to robots.txt;
  * agencies with their own hosts answer (hiqa.ie, cnam.ie,
    electoralcommission.ie, lawreform.ie, citizensassembly.ie) but none
    publishes a machine-readable list of consultations with closing dates;
    each would be its own HTML scraper for a handful of items a year. Left
    as later options (built 20 October 2026: _ie_agencies.py, below);
  * GitHub's runners (16 October 2026, probe-hosts.yml, honest UA): the
    same CloudFront 403 to robots.txt, so the listing was not asked. No
    network we use can read gov.ie (docs/robots-runtime.md).

STATUTORY INSTRUMENTS (code 'isb'). www.irishstatutebook.ie (Office of the
Attorney General) lists every SI of a year on one page,
/eli/<year>/si/ (515 for 2026 on 16 October, eleven of them PDF-only and
not yet hyperlinked), number and title, no date.
robots.txt answers 404 (no rules). The newest TAIL numbers are the
candidates (about 55 SIs a month, so 250 covers the 92-day window with
room); a candidate whose TITLE already matches the taxonomy has its page
read (at most PAGE_CAP a run), which gives:
  * the date the making was notified in Iris Oifigiúil ("Notice of the
    making of this Statutory Instrument was published in 'Iris Oifigiúil'
    of 2nd October, 2026"): the published date, else the signing date;
  * the maker ("I, JAMES BROWNE, Minister for Housing, Local Government and
    Heritage"): the body;
  * the Explanatory Note: the summary.
A candidate whose title does not match is not read, carries no date and so
falls outside the window: it could not pass the precision gate (a made
regulation needs tier 1, on title and summary) without its note, and the
title is the strongest signal we have before reading. In January to April
the previous year's tail is read too.

CLASSIFICATION. The English shared taxonomy (config/taxonomy.yaml), with
its Irish vocabulary (v1.20), as tools/ie_monitor.py classifies.

OTHER WAYS TO BROWSE GOV.IE (20 October 2026; Chris: "Find other ways to
browse gov.ie"). www.gov.ie still answers our honest user agent with the
CloudFront 403, robots.txt included, from the laptop, the Mini and GitHub's
runners; merrionstreet.ie and the old departmental hosts (health.gov.ie,
education.ie, justice.ie, taoiseach.gov.ie, agriculture.gov.ie and the rest)
now only redirect into it, and the guard follows the hop into the same 403.
Every candidate was asked through src/robots_guard (docs/robots-runtime.md,
"gov.ie: the routes tried, 20 October 2026"). Three are read here:

  * 'dete': the Department of Enterprise, Tourism and Employment, the one
    department that still publishes on its own host (enterprise.gov.ie;
    robots.txt allows everything but MJ12bot). Its sitemap.xml (one request,
    about 5,900 URLs, each with a lastmod) lists every consultation,
    publication and press release; those of the window (lastmod) are read,
    newest first, at most DETE_PAGES a run and DETE_SECONDS, for the title,
    the printed date ("13th October 2026"), the type and, for a
    consultation, the closing date ("send submissions ... by 18 September
    2026"). The Irish-language copies (/ga/) are not read: each has an
    English twin. Statutory instruments (/en/legislation/) are the Statute
    Book's ('isb'). First read (20 October 2026): 45 pages in the window
    (2 consultations, 8 publications, 35 releases), none kept; the release
    on the Pregnancy Loss Leave Bill (15 October) matches area 1 on
    "pregnancy loss", a tier 2 term, below a press release's gate. The
    pages' text is handed to the text read (page_text): no second request.
  * 'pls': the General Schemes of Bills at pre-legislative scrutiny. The
    Government Legislation Programme itself is a gov.ie page (and a PDF on
    assets.gov.ie that no host we can read links to), so what can be read is
    the step that follows it in public: the Government approves a General
    Scheme and an Oireachtas committee scrutinises it. The Oireachtas Open
    Data API (documented, robots_guard.DOCUMENTED_APIS) lists the committee
    debate records of the window with every section and its text, in one
    request; each "General Scheme of the ... Bill 2026: Discussion" section
    is one 'bill_draft' (the scheme, keyed by its title, first session's
    date as published, later sessions in status). The summary is the
    chair's or the officials' statement of the Bill's purpose ("The main
    purpose of the Bill is to ..."), else the first witness's opening
    statement (the Department's, or a stakeholder's where the committee
    heard them first). Measured: 8 schemes in the window, 39 from January
    2025, none on our ground on title and purpose (the Equality
    (Miscellaneous Provisions) Bill 2024 included); the source is there for
    the scheme that is.
  * 'cnam': Coimisiún na Meán (the media and online safety regulator), a
    WordPress site whose robots.txt allows us: its RSS feed (ten newest
    posts) with a 'Consultations' category; a consultation's closing date is
    read from the post's own text in the feed. First read: 10 posts, 3
    consultations, 1 kept on a text match ("freedom of expression", the
    draft methodology for appraising public service media).

Asked and not read (docs/robots-runtime.md has the table):
  * assets.gov.ie, gov.ie's file host, answers us: robots.txt allows every
    agent but named AI crawlers, and a file asked by its full URL comes back
    (two PDFs cited in Dáil written answers, 20 October 2026). But its root
    and sitemap.xml answer 403 and nothing lists its files: a file is only
    reachable from a page that links it, and the gov.ie pages are the ones
    refused. Dáil written answers cite a few (26 assets.gov.ie links in a
    month, none to the Legislation Programme): too few and too old to be a
    reader. URLs are never guessed.
  * data.gov.ie answers its DCAT catalogue (/catalog.rdf) and CKAN's Atom
    feeds (/feeds/dataset.atom, /feeds/organization/<id>.atom; robots.txt
    still disallows /api/ and every search): statistics only (CSO PxStat
    tables, departmental registers); the Department of the Taoiseach
    publishes no dataset, and no department publishes its consultations or
    the Legislation Programme there.
  * api.gov.ie and www.transport.gov.ie resolve to gov.ie's own load
    balancers behind the CDN (govie-prod-cms-lb, govie-prod-frontend-lb).
    Not asked: reaching an origin behind the CDN that refuses us would be
    going round the block, and no public gov.ie API is documented anywhere.
  * citizensinformation.ie and ireland.ie (Foreign Affairs): the same
    CloudFront 403. Iris Oifigiúil: robots.txt Disallow: / (unchanged).
  * The Legislation Programme in the Oireachtas record: ministers cite it in
    written answers ("The Autumn Legislative Programme, published on 16
    September, sets out the 32 Bills ... prioritised for publication") but
    never link it or list it. Reading it needs gov.ie's permission (the
    draft request is in docs/robots-runtime.md).
"""

from __future__ import annotations

import datetime
import email.utils
import json
import re
import time

from src import gov_docs as G

CC = "ie"
TAXONOMIES = (("taxonomy.yaml", None),)

ISB = "https://www.irishstatutebook.ie"
YEAR_LIST = ISB + "/eli/{0}/si/"
SI_PAGE = ISB + "/eli/{0}/si/{1}/made/en/html"
TAIL = 250
PAGE_CAP = 40

ROW = re.compile(r'<td class="align-center">\s*(\d+)\s*</td>\s*<td>(.*?)</td>', re.S)
IRIS = re.compile(r"published in\W{0,3}Iris Oifigi[uú]il\W{0,3}of\s+(\d{1,2})\s*(?:st|nd|rd|th)?\s+"
                  r"([A-Za-z]+),?\s+(\d{4})")
GIVEN = re.compile(r"(?:GIVEN under|Signed|Made)\b[^.]{0,80}?(\d{1,2})\s*(?:st|nd|rd|th)?\s+"
                   r"([A-Za-z]+),?\s+(\d{4})")
MAKER = re.compile(r"\bI,\s+[A-Z][A-Z .'’-]+,\s+((?:Minister|Minister of State) (?:for|at) "
                   r".{3,160}?),?\s+in exercise")
MAKER_BODY = re.compile(r"^\s*(?:The\s+)?([A-Z][A-Za-z ,&'-]{3,80}?),? in exercise of the powers")


def parse_year_list(raw):
    """[(number, title, has_page)] from a year's SI list, in the page's order. An SI
    not yet hyperlinked (PDF only, the newest few) has no HTML page to read."""
    out = []
    for n, cell in ROW.findall(raw or ""):
        title = G.text(cell).rstrip(".")
        if title:
            out.append((int(n), title, "/si/" in cell and ".html" in cell))
    return out


def _date(m):
    if not m:
        return None
    return G.long_date("{0} {1} {2}".format(m.group(1), m.group(2), m.group(3)))


def parse_si_page(raw):
    """{published, body, summary} from an SI's page."""
    s = G.text(raw)
    out = {"published": _date(IRIS.search(s)) or _date(GIVEN.search(s)), "body": None,
           "summary": None}
    m = MAKER.search(s)
    if m:
        out["body"] = m.group(1).strip()
    else:
        i = s.find("Notice of the making")
        tail = s[i:] if i >= 0 else s
        tail = re.sub(r"^.*?\d{4}\.\s*", "", tail, count=1)
        m2 = MAKER_BODY.search(tail)
        if m2:
            out["body"] = m2.group(1).strip()
    i = s.find("EXPLANATORY NOTE")
    if i >= 0:
        note = s[i + len("EXPLANATORY NOTE"):]
        note = re.sub(r"^\s*\(\s*This note is not part of the Instrument.*?\)\s*", "", note)
        for stop in ("Privacy Statement", "Ráiteas Príobháideachais"):
            j = note.find(stop)
            if j >= 0:
                note = note[:j]
        out["summary"] = note.strip()[:G.SUMMARY_CAP] or None
    if not out["summary"]:
        # No Explanatory Note (common in a minister's regulations): the
        # enacting words and the first provisions stand in.
        i = s.find("in exercise of the powers")
        if i >= 0:
            out["summary"] = s[i:i + 600].strip()
    return out


def _looks_ours(title, taxes, wl):
    from src import latam
    e = G.classify({"doc_id": "isb:x", "title": title, "summary": None}, taxes, wl)
    return bool(latam.areas_of(e["areas"]) or e["watch_keys"])


def fetch_isb(client, today, log, taxes=None, wl=None):
    taxes = taxes if taxes is not None else G.taxonomies(CC)
    wl = wl if wl is not None else G.watchlist(CC)
    d = datetime.date.fromisoformat(today)
    years = [d.year] + ([d.year - 1] if d.month <= 4 else [])
    out, gaps, notes, read = [], [], [], 0
    for year in years:
        try:
            rows = parse_year_list(client.get_text(YEAR_LIST.format(year), "ie-govdocs",
                                                   "isb-{0}-{1}".format(year, today)))
        except Exception as exc:                            # noqa: BLE001
            gaps.append("ISB {0} list: {1}".format(year, str(exc)[:160]))
            continue
        if not rows:
            continue
        top = max(r[0] for r in rows)
        tail = sorted([r for r in rows if r[0] > top - TAIL], reverse=True)
        ours = [r for r in tail if _looks_ours(r[1], taxes, wl)]
        unlinked = [r for r in ours if not r[2]]
        notes.append("{0}: {1} SIs listed, {2} in the tail, {3} titles on our ground".format(
            year, len(rows), len(tail), len(ours)))
        if unlinked:
            notes.append("{0} on our ground not yet hyperlinked (PDF only): {1}".format(
                len(unlinked), ", ".join("S.I. {0}/{1}".format(r[0], year) for r in unlinked)))
        for n, title, has_page in ours:
            if not has_page:
                continue
            if read >= PAGE_CAP:
                gaps.append("ISB: page cap {0} reached; later titles not read".format(PAGE_CAP))
                break
            url = SI_PAGE.format(year, n)
            try:
                page = parse_si_page(client.get_text(url, "ie-govdocs", "isb-{0}-{1}".format(year, n),
                                                     archive=False))
            except Exception as exc:                        # noqa: BLE001
                gaps.append("ISB S.I. {0}/{1}: {2}".format(n, year, str(exc)[:120]))
                continue
            read += 1
            out.append(G.entry("isb", "{0}/si/{1}".format(year, n), title, "regulation",
                               body=page["body"], published=page["published"], url=url,
                               summary=page["summary"], status="S.I. No. {0} of {1}".format(n, year),
                               refs=["S.I. No. {0} of {1}".format(n, year)]))
    return G.fetched(out, note="; ".join(notes) + "; {0} pages read".format(read), gaps=gaps)


# --- the Department of Enterprise, Tourism and Employment ('dete') ----------------

DETE = "https://enterprise.gov.ie"
DETE_SITEMAP = DETE + "/sitemap.xml"
DETE_BODY = "Department of Enterprise, Tourism and Employment"
DETE_PAGES = 120          # page reads a run (about 30 a month in the three sections)
DETE_SECONDS = 300
# The sections read, and what each page is. Department news is the press
# office's; speeches and events are not documents.
DETE_SECTIONS = (
    ("/en/consultations/", "consultation"),
    ("/en/publications/", "publication"),
    ("/en/news-and-events/department-news/", "press_release"),
)
_LOC = re.compile(r"<loc>\s*([^<\s]+)\s*</loc>\s*(?:<lastmod>\s*([^<\s]+)\s*</lastmod>)?")
_ORD = re.compile(r"\b(\d{1,2})(?:st|nd|rd|th)\b")
_DAY = re.compile(r"\b(\d{1,2})\s+(January|February|March|April|May|June|July|August|September|"
                  r"October|November|December)\s+(\d{4})\b")
# "Please send submissions by email to ... by 18 September 2026", "The closing
# date for submissions is 5.30pm on Friday, 9 January 2026", "closes on ...".
_CLOSES = re.compile(r"(?:closing date[^.]{0,60}?|clos(?:es|ing)\s+(?:on\s+)?|deadline[^.]{0,40}?|"
                     r"submissions?(?:[^.]|\.(?=\w)){0,120}?\b(?:by|before|until|no later than)\s+)"
                     r"(?:[\d.:]+\s*(?:am|pm)\b[^0-9]{0,12})?(?:on\s+)?(?:[A-Z][a-z]+day,?\s+)?"
                     r"(\d{1,2}\s+(?:January|February|March|April|May|June|July|August|September|"
                     r"October|November|December)\s+\d{4})", re.I)


def _plain_dates(s):
    return _ORD.sub(r"\1", s or "")


def parse_sitemap(raw, start):
    """[(url, kind, lastmod)] of the sitemap's English pages in the three
    sections, last modified on or after `start`, newest first. A section's
    own index page ('/en/consultations/', a month's news list) is not a
    document."""
    out = []
    for url, lastmod in _LOC.findall(raw or ""):
        path = url.split(DETE, 1)[-1]
        if not path.endswith(".html") or (lastmod or "")[:10] < start:
            continue
        for prefix, kind in DETE_SECTIONS:
            if path.startswith(prefix):
                out.append((url, kind, lastmod[:10]))
                break
    out.sort(key=lambda r: r[2], reverse=True)
    return out


def _meta(page, prop):
    m = re.search(r'<meta\s+(?:name|property)="{0}"\s+content="([^"]*)"'.format(re.escape(prop)), page or "")
    return G.text(m.group(1)) if m else ""


def parse_dete_page(page, kind):
    """{title, published, closing_date, status, summary} from a DETE page. The
    date is the one printed under the title ('13th October 2026 | Reports');
    a consultation's label there says whether it is open."""
    title = _meta(page, "og:title")
    i = (page or "").find('id="main"')
    main = G.text((page or "")[i:] if i >= 0 else page)
    if not title:
        m = re.search(r"<title>([^<]*)</title>", page or "")
        title = G.text(m.group(1)).split(" - ")[0] if m else ""
    head = main.find(title) if title else -1
    after = _plain_dates(main[head + len(title):] if head >= 0 else main)
    m = _DAY.search(after[:200])
    published = G.long_date(m.group(0)) if m else None
    body = after[m.end():] if m else after
    for stop in ("Back to Top", "Documents ", "Topics:"):
        j = body.find(stop)
        if j > 0:
            body = body[:j]
    summary = _meta(page, "description") or body.strip(" |")
    closing = status = None
    if kind == "consultation":
        c = _CLOSES.search(_plain_dates(main))
        closing = G.long_date(c.group(1)) if c else None
        st = re.match(r"\s*\|\s*(Open|Closed|Current|Upcoming)\s+Consultations?\b", body)
        status = st.group(1) if st else None
    return {"title": title, "published": published, "closing_date": closing,
            "status": status, "summary": summary[:G.SUMMARY_CAP] or None}


def fetch_dete(client, today, log):
    start = G.window_start(today)
    try:
        rows = parse_sitemap(client.get_text(DETE_SITEMAP, "ie-govdocs", "dete-sitemap-" + today,
                                             archive=False), start)
    except Exception as exc:                                # noqa: BLE001
        return G.fetched([], gaps=["DETE sitemap: {0}".format(str(exc)[:160])])
    out, gaps, began = [], [], time.monotonic()
    for n, (url, kind, lastmod) in enumerate(rows):
        if n >= DETE_PAGES or time.monotonic() - began > DETE_SECONDS:
            gaps.append("DETE: {0} of {1} pages read (cap {2} pages, {3} s); the rest next run".format(
                n, len(rows), DETE_PAGES, DETE_SECONDS))
            break
        try:
            page = client.get_text(url, "ie-govdocs", "dete-" + url.rsplit("/", 1)[-1][:60], archive=False)
        except Exception as exc:                            # noqa: BLE001
            gaps.append("DETE {0}: {1}".format(url.rsplit("/", 1)[-1], str(exc)[:120]))
            continue
        got = parse_dete_page(page, kind)
        if not got["title"]:
            continue
        slug = url.split(DETE + "/en/", 1)[-1].rsplit(".html", 1)[0]
        e = G.entry("dete", slug, got["title"], kind, body=DETE_BODY,
                    published=got["published"] or lastmod, closing_date=got["closing_date"],
                    url=url, summary=got["summary"], status=got["status"])
        e["page_text"] = G.page_text(page)      # the text read uses it: no second request
        out.append(e)
    kinds = {k: sum(1 for e in out if e["doc_type"] == k) for _p, k in DETE_SECTIONS}
    return G.fetched(out, note="sitemap: {0} pages in the window; read {1} ({2})".format(
        len(rows), len(out), ", ".join("{0} {1}".format(v, k) for k, v in kinds.items())), gaps=gaps)


# --- General Schemes at pre-legislative scrutiny ('pls') --------------------------

OIR_DEBATES = ("https://api.oireachtas.ie/v1/debates?chamber_type=committee&date_start={0}"
               "&date_end={1}&limit=500")
OIR_WEB = "https://www.oireachtas.ie/en/debates/debate/{0}/{1}/{2}/"
_SCHEME = re.compile(r"\bGeneral Schemes? of (?:the )?([^:]+)", re.I)
_PURPOSE = re.compile(r"(?:The|This)\s+(?:main\s+|primary\s+|overall\s+)?(?:purpose|aim|objective)s?\s+of\s+"
                      r"(?:the|this)\s+(?:General Scheme|Bill|proposed legislation)\s+(?:is|are)\b[^.]*\.(?:[^.]*\.){0,2}")


def _day(iso):
    """'2026-10-07' -> '7 October 2026'."""
    try:
        d = datetime.date.fromisoformat(iso)
    except (TypeError, ValueError):
        return str(iso)
    return "{0} {1} {2}".format(d.day, d.strftime("%B"), d.year)


def schemes_in(show_as):
    """The Bills a section heading names: 'General Schemes of Regulation of
    Artificial Intelligence Bill 2026 and Data Bill 2025: Discussion' -> two."""
    m = _SCHEME.search(show_as or "")
    if not m:
        return []
    names, depth, cut, s = [], 0, 0, m.group(1)
    for i, ch in enumerate(s):
        depth += {"(": 1, ")": -1}.get(ch, 0)
        # ' and ' between two Bills, never inside '(Networks and Miscellaneous
        # Provisions)': only at depth 0, and only after a 'Bill <year>'.
        if depth == 0 and s.startswith(" and ", i) and re.search(r"\bBill \d{4}\s*$", s[cut:i]):
            names.append(s[cut:i])
            cut = i + 5
    names.append(s[cut:])
    names = [re.sub(r"^the\s+", "", G.one_line(x).rstrip("."), flags=re.I) for x in names]
    return [n for n in names if re.search(r"\bBill\b", n)]


def _scheme_key(name):
    return re.sub(r"[^a-z0-9]+", "-", name.lower().replace("’", "").replace("'", "")).strip("-")


def scheme_summary(texts):
    """The Bill's purpose as the committee heard it: a "The main purpose of
    the Bill is ..." sentence from the first turns, else the first long turn
    by someone who is not a member (the officials' opening statement), else
    the first turn."""
    turns = [G.one_line(t.get("text")) for t in texts or [] if t.get("text")]
    for t in turns[:6]:
        m = _PURPOSE.search(t)
        if m:
            return m.group(0)
    for t in texts or []:
        sp = t.get("speaker") or {}
        if not sp.get("memberCode") and len((t.get("text") or "").split()) >= 120:
            said = G.one_line(t["text"])
            name = G.one_line(sp.get("showAs"))
            return said[len(name):].strip() if name and said.startswith(name) else said
    return turns[0] if turns else None


def parse_committee_debates(reply):
    """[entry] for each General Scheme the window's committee records
    scrutinised: first session's date as published, every session in status."""
    found = {}
    for r in (reply or {}).get("results") or []:
        dr = r.get("debateRecord") or {}
        house = dr.get("house") or {}
        committee, code, date = house.get("showAs"), house.get("committeeCode"), dr.get("date")
        for wrap in dr.get("debateSections") or []:
            sec = wrap.get("debateSection") or {}
            for name in schemes_in(sec.get("showAs")):
                key = _scheme_key(name)
                n = (sec.get("debateSectionId") or "").replace("dbsect_", "")
                session = (date, committee, OIR_WEB.format(code, date, n), sec.get("text"))
                found.setdefault(key, {"name": name, "sessions": []})["sessions"].append(session)
    out = []
    for key, f in found.items():
        sessions = sorted(f["sessions"], key=lambda s: s[0] or "")
        first = sessions[0]
        summary = next((x for x in (scheme_summary(s[3]) for s in sessions) if x), None)
        status = "Pre-legislative scrutiny, {0}: {1}".format(
            first[1], ", ".join(_day(s[0]) for s in sessions))
        out.append(G.entry("pls", key, "General Scheme of the " + f["name"], "bill_draft", body=first[1], published=first[0], url=first[2],
                           summary=summary, status=status, refs=[f["name"]]))
    return out


def fetch_pls(client, today, log):
    start = G.window_start(today)
    try:
        reply = client.get_json(OIR_DEBATES.format(start, today), "ie-govdocs", "pls-" + today,
                                archive=False)
    except Exception as exc:                                # noqa: BLE001
        return G.fetched([], gaps=["Oireachtas committee debates: {0}".format(str(exc)[:160])])
    out = parse_committee_debates(reply)
    records = len((reply or {}).get("results") or [])
    return G.fetched(out, note="{0} committee records from {1}; {2} General Schemes at "
                              "pre-legislative scrutiny".format(records, start, len(out)))


# --- Coimisiún na Meán ('cnam') ------------------------------------------------------

CNAM_FEED = "https://www.cnam.ie/feed/"
CNAM_BODY = "Coimisiún na Meán"
# Its own name is a tier 2 term of area 7 (taxonomy v1.20, for the Irish
# broadcasting bills), and every post names it ("Coimisiún na Meán has today
# ... launched"): so the name is struck from the summary the classifier reads,
# and a post is on our ground only on its own words.
_CNAM_SELF = re.compile(r"Coimisi[uú]n na Me[aá]n", re.I)


def parse_cnam_feed(xml):
    out = []
    for block in re.findall(r"<item(?:\s[^>]*)?>(.*?)</item>", xml or "", re.S):
        def tag(name):
            m = re.search(r"<{0}>(.*?)</{0}>".format(name), block, re.S)
            v = (m.group(1) if m else "").strip()
            return v[9:-3] if v.startswith("<![CDATA[") else v
        title = G.text(tag("title"))
        link = G.one_line(tag("link"))
        if not title or not link:
            continue
        cats = [G.one_line(G.html.unescape(c)) for c in
                re.findall(r"<category><!\[CDATA\[(.*?)\]\]></category>", block)]
        try:
            published = email.utils.parsedate_to_datetime(tag("pubDate")).date().isoformat()
        except (TypeError, ValueError):
            published = None
        desc = tag("description")
        desc = re.split(r"<p>The post <a ", desc)[0]
        content = G.text(tag("content:encoded"))
        consult = "Consultations" in cats or title.lower().startswith("consultation")
        closing = None
        if consult:
            c = _CLOSES.search(_plain_dates(content))
            closing = G.long_date(c.group(1)) if c else None
        slug = link.rstrip("/").rsplit("/", 1)[-1]
        out.append(G.entry("cnam", slug, title, "consultation" if consult else "press_release",
                           body=CNAM_BODY, published=published, closing_date=closing, url=link,
                           summary=_CNAM_SELF.sub("the Commission", G.text(desc)),
                           status=", ".join(cats) or None))
    return out


def fetch_cnam(client, today, log):
    try:
        out = parse_cnam_feed(client.get_text(CNAM_FEED, "ie-govdocs", "cnam-" + today, archive=False))
    except Exception as exc:                                # noqa: BLE001
        return G.fetched([], gaps=["Coimisiún na Meán feed: {0}".format(str(exc)[:160])])
    return G.fetched(out, note="feed: {0} posts, {1} consultations".format(
        len(out), sum(1 for e in out if e["doc_type"] == "consultation")))


SOURCES = (
    G.Source(code="isb", name="Irish Statute Book (statutory instruments)",
             url="https://www.irishstatutebook.ie/eli/", fetch=fetch_isb),
    G.Source(code="dete", name="Department of Enterprise, Tourism and Employment",
             url=DETE + "/en/", fetch=fetch_dete),
    G.Source(code="pls", name="General Schemes at pre-legislative scrutiny (Oireachtas committees)",
             url="https://api.oireachtas.ie/v1/debates", fetch=fetch_pls),
    G.Source(code="cnam", name="Coimisiún na Meán", url=CNAM_FEED, fetch=fetch_cnam),
)

# The state agencies that answer us (20 October 2026: "Build readers for the
# other Irish agencies"): src/gov_doc_sources/_ie_agencies.py.
from src.gov_doc_sources import _ie_agencies  # noqa: E402

SOURCES = SOURCES + _ie_agencies.sources()
