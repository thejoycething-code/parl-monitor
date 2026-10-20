"""Ireland: the state agencies that answer us, read in place of what www.gov.ie
would have given (src/gov_doc_sources/ie.py imports these into its SOURCES).

Chris (20 October 2026): "Build readers for the other Irish agencies".
www.gov.ie answers our honest user agent with a CloudFront 403 everywhere,
robots.txt included, and that block is never worked around (ie.py's module
docstring, docs/robots-runtime.md "gov.ie: the routes tried"). Many of the
bodies that publish on our ground have their own hosts, and those answer:
the HSE (abortion services, the termination of pregnancy notifications and
reviews), Tusla and HIQA (children in care, child protection standards), the
Ombudsman for Children, the Irish Human Rights and Equality Commission
(submissions on General Schemes: hate offences, the three-day wait), the
Law Reform Commission (consultation papers and reports), the Assisted Human
Reproduction Regulatory Authority (surrogacy and donor-assisted reproduction,
being set up in 2026), the Decision Support Service (assisted
decision-making, advance healthcare directives), the Teaching Council, the
Electoral Commission, the Citizens' Assembly, the National Disability
Authority, the Health Research Board and the Medical Council (its guide to
professional conduct and ethics: conscientious objection, end of life).

Every request goes through src/robots_guard (robots.txt asked for every URL
and every redirect hop; a Crawl-delay is honoured) with the honest user
agent and nothing else: no browser, no archive copy, no key. Every source
has a cap on listing pages and on seconds; what the cap leaves unread is
named in the run's note. Rows on our ground only are stored, as gov_docs
does for every source (src/gov_docs.py: the precision gate, the text read).

THREE SHAPES, one helper each:

  * WordPress sites (the Ombudsman for Children, the Teaching Council, the
    Electoral Commission, the Law Reform Commission, the Citizens' Assembly,
    the Health Research Board, the AHRRA): WordPress's own REST API
    (/wp-json/wp/v2/<type>, the public, documented interface every WordPress
    site serves; none of these robots.txt files disallows it), newest first,
    WP_PER_PAGE a request, at most WP_PAGES requests a type while the page's
    oldest post is still in the window. One request gives title, date, link,
    excerpt and the full text: the text read (gov_docs page_text) and a
    consultation's closing date come from it, no page is asked twice.
    Preferred to the RSS feeds (/feed/), which carry ten posts and one type.
  * Listing pages with a date per item (the HSE's news and publications on
    about.hse.ie, HIQA's news, Tusla's news, the IHREC's press and
    publications, the NDA's news, the Decision Support Service's news, the
    Medical Council's press releases): read newest first until the oldest
    item is older than the window, at most a source's page cap. A
    consultation found there has its own page read once (at most
    CONSULT_READS a source) for the closing date, and its text is handed to
    the text read.
  * None of these hosts publishes an RSS feed of consultations with closing
    dates; where a consultation is announced, its closing date is read from
    its own text ("submissions ... by 18 September 2026", ie._CLOSES).

THE ISSUING BODY is each row's body ("Health Service Executive", "Health
Information and Quality Authority", ...). An agency whose own name is a
term of our taxonomy (the Assisted Human Reproduction Regulatory Authority:
"assisted human reproduction", area 10 tier 1) has the name struck from the
title, summary and text the classifier reads, as Coimisiún na Meán's is
(ie.py): a post is on our ground on its own words, not because the
regulator signed it.

Asked and not read (docs/robots-runtime.md, "Irish agencies, 20 October
2026", has the table): ncca.ie and attorneygeneral.ie (403 to robots.txt);
HIQA's consultations listing (/reports-and-publications/consultations, 503
four times; its consultations are announced in its news, which is read);
the Nursing and Midwifery Board and the Pharmaceutical Society (their
sitemaps list section pages, not dated documents; the PSI's lastmod is an
edit date: a 2023 survey shows October 2026); Comhairle na nOspidéal
(dissolved in 2005, its functions in the HSE); the gender recognition
register (not public under the Gender Recognition Act 2015).
"""

from __future__ import annotations

import datetime
import json
import re
import time

from src import gov_docs as G

FEED = "ie-govdocs"
WP_PER_PAGE = 20
WP_PAGES = 3
CONSULT_READS = 6
LISTING_SECONDS = 150      # a listing source stops asking new pages after this

_MON = {"jan": 1, "feb": 2, "mar": 3, "apr": 4, "may": 5, "jun": 6, "jul": 7, "aug": 8,
        "sep": 9, "sept": 9, "oct": 10, "nov": 11, "dec": 12}
_SHORT = re.compile(r"\b(\d{1,2})(?:st|nd|rd|th)?\s+([A-Za-z]{3,9})\.?,?\s+(\d{4})\b")


def short_date(value):
    """An ISO date from '16 Oct, 2026', '24 Sept 2026', 'Monday, 2nd March 2026'."""
    m = _SHORT.search(str(value or ""))
    if not m:
        return None
    n = _MON.get(m.group(2).lower()[:3])
    if not n:
        return None
    try:
        return datetime.date(int(m.group(3)), n, int(m.group(1))).isoformat()
    except ValueError:
        return None


def _closes(text):
    from src.gov_doc_sources import ie
    c = ie._CLOSES.search(ie._plain_dates(text or ""))
    return G.long_date(c.group(1)) if c else None


_CONSULT = re.compile(r"\b(?:public consultation|consultation paper|consultation on|consults? on|"
                      r"launch(?:es|ed)? (?:a )?(?:public )?consultation|call for submissions|"
                      r"invites? submissions|seeks? (?:views|submissions))\b", re.I)


def kind_of(title, default):
    """A consultation when the title announces one; else the source's own kind."""
    if _CONSULT.search(title or "") and not re.search(r"\b(?:report|outcome|results?) (?:of|on) "
                                                      r"(?:the )?(?:public )?consultation\b",
                                                      title or "", re.I):
        return "consultation"
    return default


# Staff and board recruitment, job adverts: not documents (the AHRRA's
# "Staff Recruitment" post names its remit, surrogacy, and was kept on the
# first live read).
_NOT_DOCS = re.compile(r"\b(?:recruit(?:ing|ment)|vacanc(?:y|ies)|job opportunit|careers? at|"
                       r"we are hiring|open competition for appointment|opening hours|essential maintenance)\b", re.I)


def not_a_document(title):
    return bool(_NOT_DOCS.search(title or ""))


def _strip(text, self_re):
    return self_re.sub("the Authority", text or "") if self_re is not None and text else text


def _slug(url):
    return re.sub(r"[^A-Za-z0-9_-]+", "-", (url or "").rstrip("/").rsplit("/", 1)[-1].split("?")[0]
                  .rsplit(".html", 1)[0])[:90] or "x"


# --- WordPress REST API -----------------------------------------------------------

def parse_wp(rows, code, body, default_kind, kind_by_path=(), self_re=None):
    """[entry] from a /wp-json/wp/v2/<type> reply: title, date, link, excerpt
    and the full text (handed to the text read as page_text). `kind_by_path`:
    (path fragment, doc_type) pairs, first match wins (the Electoral
    Commission files publications and news as one post type)."""
    out = []
    for r in rows if isinstance(rows, list) else []:
        title = G.text((r.get("title") or {}).get("rendered"))
        link = r.get("link") or ""
        if not title or not link or not_a_document(title):
            continue
        kind = default_kind
        for frag, k in kind_by_path:
            if frag in link:
                kind = k
                break
        kind = kind_of(title, kind)
        content = (r.get("content") or {}).get("rendered") or ""
        text = G.page_text(content)
        summary = G.text((r.get("excerpt") or {}).get("rendered"))
        summary = re.sub(r"\s*(?:\[(?:&hellip;|…|\.\.\.)\]|Read More|Continue reading).*$", "", summary)
        e = G.entry(code, str(r.get("id") or _slug(link)), _strip(title, self_re), kind, body=body,
                    published=(r.get("date") or "")[:10], url=link,
                    closing_date=_closes(G.text(content)) if kind == "consultation" else None,
                    summary=_strip(summary, self_re))
        if text:
            e["page_text"] = _strip(text, self_re)
        out.append(e)
    return out


def wp_fetch(code, host, body, types, kind_by_path=(), self_re=None):
    """A fetch(client, today, log) for a WordPress site: `types` is
    ((rest_base, doc_type), ...)."""
    def fetch(client, today, log):
        start = G.window_start(today)
        out, gaps, asked, skipped = [], [], 0, 0
        for base, kind in types:
            for page in range(1, WP_PAGES + 1):
                url = ("{0}/wp-json/wp/v2/{1}?per_page={2}&page={3}&orderby=date&order=desc"
                       "&_fields=id,date,link,title,excerpt,content".format(host, base, WP_PER_PAGE, page))
                try:
                    rows = client.get_json(url, FEED, "{0}-{1}-{2}-{3}".format(code, base, page, today),
                                           archive=False)
                except Exception as exc:                    # noqa: BLE001
                    if page == 1:
                        gaps.append("{0} {1}: {2}".format(host, base, str(exc)[:160]))
                    break                                   # past the last page: WordPress answers 400
                asked += 1
                got = parse_wp(rows, code, body, kind, kind_by_path, self_re)
                skipped += (len(rows) if isinstance(rows, list) else 0) - len(got)
                out += got
                oldest = min((e["published"] or "" for e in got), default="")
                if len(got) < WP_PER_PAGE or oldest < start:
                    break
                if page == WP_PAGES:
                    gaps.append("{0} {1}: {2} pages read, the window holds more".format(host, base, WP_PAGES))
        counts = {}
        for e in out:
            if (e["published"] or "") >= start:
                counts[e["doc_type"]] = counts.get(e["doc_type"], 0) + 1
        return G.fetched(out, note="WordPress API: {0} requests, {1} posts ({2} recruitment and notices "
                                   "left out), in the window: {3}".format(
            asked, len(out), skipped, ", ".join("{0} {1}".format(v, k) for k, v in sorted(counts.items())) or "none"),
            gaps=gaps, answered=asked > 0)
    return fetch


# --- listing pages ----------------------------------------------------------------

def read_listing(client, code, pages, parse, today, page_cap, seconds=LISTING_SECONDS):
    """Read `pages` (an iterable of URLs, newest first) with `parse(raw) ->
    [(url, title, published, label, summary)]` until an item is older than the
    window, `page_cap` pages or `seconds`. Returns (items, gaps, note)."""
    start = G.window_start(today)
    items, gaps, began, n = [], [], time.monotonic(), 0
    reached = None
    for n, url in enumerate(pages):
        if n >= page_cap or time.monotonic() - began > seconds:
            reached = "stopped at {0} pages (cap {1}, {2} s); older items in the window not listed".format(
                n, page_cap, seconds)
            break
        try:
            got = parse(client.get_text(url, FEED, "{0}-list-{1}-{2}".format(code, n, today), archive=False))
        except Exception as exc:                            # noqa: BLE001
            gaps.append("{0}: {1}".format(url, str(exc)[:160]))
            break
        items += got
        dated = [g[2] for g in got if g[2]]
        if not got or (dated and min(dated) < start):
            break
    return items, gaps, reached


def consult_reads(client, code, entries, cap=CONSULT_READS):
    """A consultation found on a listing has its own page read once, for the
    closing date; its text is handed to the text read."""
    gaps, n = [], 0
    for e in entries:
        if e["doc_type"] != "consultation" or not e.get("url") or n >= cap:
            continue
        n += 1
        try:
            page = client.get_text(e["url"], FEED, "{0}-consult-{1}".format(code, _slug(e["url"])[:50]),
                                   archive=False)
        except Exception as exc:                            # noqa: BLE001
            gaps.append("{0}: {1}".format(e["url"], str(exc)[:120]))
            continue
        text = G.page_text(page)
        e["closing_date"] = G.iso(_closes(G.text(page)))
        e["page_text"] = text
    return gaps


def listing_fetch(code, body, pages, parse, page_cap, kind_by_label=None, default_kind="press_release"):
    """A fetch(client, today, log) over a dated listing. `pages(today)` yields
    the listing URLs; `kind_by_label(label)` maps the site's own label (IHREC's
    'Submission', HSE's section) to a doc_type."""
    def fetch(client, today, log):
        items, gaps, reached = read_listing(client, code, pages(today), parse, today, page_cap)
        out, seen = [], set()
        for url, title, published, label, summary in items:
            if url in seen or not_a_document(title):
                continue
            seen.add(url)
            kind = kind_by_label(label) if kind_by_label else default_kind
            out.append(G.entry(code, _slug(url), title, kind_of(title, kind), body=body,
                               published=published, url=url, summary=summary, status=label or None))
        gaps += consult_reads(client, code, [e for e in out if G.in_window(e, today)])
        start = G.window_start(today)
        inwin = [e for e in out if (e["published"] or "") >= start]
        note = "{0} items listed, {1} in the window ({2} consultations)".format(
            len(out), len(inwin), sum(1 for e in inwin if e["doc_type"] == "consultation"))
        return G.fetched(out, note=note + ("; " + reached if reached else ""), gaps=gaps)
    return fetch


# The HSE (about.hse.ie: news and publications; www.hse.ie's press release
# address now lands there). Ten items a page, each with its published date.
HSE = "https://about.hse.ie"
HSE_BODY = "Health Service Executive"
HSE_PAGES = 30      # a section: ten items a page
_HSE_ITEM = re.compile(r'<li class="hse-listing__item[^"]*"[^>]*>(.*?)</article></li>', re.S)


def parse_hse(raw):
    out = []
    for block in _HSE_ITEM.findall(raw or ""):
        a = re.search(r'<a[^>]+href="([^"]+)"[^>]*>(.*?)</a>', block, re.S)
        if not a:
            continue
        t = re.search(r"<time[^>]*>([^<]*)</time>", block)
        url = a.group(1) if a.group(1).startswith("http") else HSE + a.group(1)
        section = "publication" if "/publications/" in url else "press_release"
        out.append((url, G.text(a.group(2)), G.long_date(t.group(1)) if t else None, section, None))
    return out


def fetch_hse(client, today, log):
    """News and publications, each read newest first to the window's start
    (the two run one after the other: a section ends when its oldest item is
    older than the window, then the next begins)."""
    out, gaps, notes = [], [], []
    for section, kind in (("news", "press_release"), ("publications", "publication")):
        pages = ("{0}/{1}/?page={2}".format(HSE, section, n) for n in range(1, 61))   # 1 is the newest
        got = listing_fetch("hse", HSE_BODY, lambda _t, p=pages: p, parse_hse, HSE_PAGES,
                            kind_by_label=lambda label: label)(client, today, log)
        out += got.entries
        gaps += got.gaps
        notes.append("{0}: {1}".format(section, got.note))
    return G.fetched(out, note="; ".join(notes), gaps=gaps)


# HIQA's news (/hiqa-news-updates): twelve a page, a datetime each. Its
# consultations are announced here ("HIQA launches public consultation on
# ..."); the consultations listing itself answered 503.
HIQA = "https://www.hiqa.ie"
HIQA_BODY = "Health Information and Quality Authority"


def parse_hiqa(raw):
    out = []
    for block in re.findall(r'<article[^>]*node--type-news[^>]*>(.*?)</article>', raw or "", re.S):
        a = re.search(r'<a href="(/hiqa-news-updates/[^"]+)"[^>]*>(.*?)</a>', block, re.S)
        if not a:
            continue
        t = re.search(r'<time datetime="([^"]+)"', block)
        out.append((HIQA + a.group(1), G.text(a.group(2)), G.iso(t.group(1)) if t else None, None, None))
    return out


def _hiqa_pages(today):
    return ("{0}/hiqa-news-updates?page={1}".format(HIQA, n) for n in range(0, 40))


HIQA_PAGES = 12


# Tusla's news (/news/): one page of the newest, each with its date in the
# text that follows the link ("Monday, 2nd March 2026: Tusla ...").
TUSLA = "https://www.tusla.ie"
TUSLA_BODY = "Tusla – Child and Family Agency"


def parse_tusla(raw):
    out = []
    for m in re.finditer(r'<p><a href="(https://www\.tusla\.ie/news/[^"]+)">(.*?)</a><br>(.*?)</p>', raw or "", re.S):
        lead = G.text(m.group(3))
        out.append((m.group(1), G.text(m.group(2)), short_date(lead[:60]), None, lead))
    return out


# The IHREC (/news-press, /publications; /<section>/p2 ...): cards with a
# label ('Press Release', 'Submission', 'Correspondence', ...) and a date.
IHREC = "https://www.ihrec.ie"
IHREC_BODY = "Irish Human Rights and Equality Commission"
IHREC_KINDS = {"press release": "press_release", "statement": "press_release",
               "submission": "publication", "correspondence": "publication", "report": "report",
               "research": "report", "guide": "guidance", "guidance": "guidance"}


def parse_ihrec(raw):
    out = []
    for block in re.split(r"<li>\s*", raw or ""):
        if "listing-card" not in block:
            continue
        d = re.search(r'listing-card__date-text">\s*([^<]*)<', block)
        a = re.search(r'<a (?:class="[^"]*" )?href="(https://www\.ihrec\.ie/(?:news-press|publications)/[^"]+)"'
                      r'[^>]*aria-label="Read more about ([^"]*)"', block) or \
            re.search(r'<a href="(https://www\.ihrec\.ie/(?:news-press|publications)/[^"]+)"[^>]*'
                      r'aria-label="Read more about ([^"]*)"', block)
        if not a or not d:
            continue
        tag = re.search(r'<span class="tag[^"]*">(.*?)</span>', block, re.S)
        desc = re.search(r'listing-card__description"\s*>(.*?)</p>', block, re.S)
        title = G.text(a.group(2))
        summary = G.text(desc.group(1)) if desc else None
        out.append((a.group(1), title, short_date(d.group(1)), G.text(tag.group(1)) if tag else None,
                    summary if summary and summary != title else None))
    return out


def _ihrec_kind(label):
    return IHREC_KINDS.get((label or "").lower(), "publication")


def fetch_ihrec(client, today, log):
    out, gaps, notes = [], [], []
    for section in ("news-press", "publications"):
        pages = ["{0}/{1}".format(IHREC, section)] + ["{0}/{1}/p{2}".format(IHREC, section, n)
                                                     for n in range(2, 20)]
        got = listing_fetch("ihrec", IHREC_BODY, lambda _t, p=pages: iter(p), parse_ihrec, IHREC_PAGES,
                            kind_by_label=_ihrec_kind)(client, today, log)
        out += got.entries
        gaps += got.gaps
        notes.append("{0}: {1}".format(section, got.note))
    return G.fetched(out, note="; ".join(notes), gaps=gaps)


IHREC_PAGES = 6


# The National Disability Authority's news (/news): one page, a date a card.
NDA = "https://nda.ie"
NDA_BODY = "National Disability Authority"


def parse_nda(raw):
    """Cards: a date ('24 Sept 2026'), a heading and a line of text."""
    out, seen = [], set()
    for m in re.finditer(r'<a href="((?:https://nda\.ie)?/news/[^"#?]+)" class="card[^"]*">(.*?)</a>', raw or "", re.S):
        url = m.group(1) if m.group(1).startswith("http") else NDA + m.group(1)
        block = m.group(2)
        t = re.search(r"<time[^>]*>([^<]*)</time>", block)
        h = re.search(r'card__heading">(.*?)</h\d>', block, re.S)
        p = re.search(r'card__text">(.*?)</p>', block, re.S)
        if url in seen or not h:
            continue
        seen.add(url)
        out.append((url, G.text(h.group(1)), short_date(t.group(1)) if t else None, None,
                    G.text(p.group(1)) if p else None))
    return out


# The Decision Support Service's news (/news-events): a date a card ('16 Oct, 2026').
DSS = "https://www.decisionsupportservice.ie"
DSS_BODY = "Decision Support Service"


def parse_dss(raw):
    out = []
    for m in re.finditer(r'<a class="[^"]*" href="(/news-events/[^"]+)">\s*(.*?)</a>\s*<p class="[^"]*small">'
                         r'([^<]*)</p>', raw or "", re.S):
        out.append((DSS + m.group(1), G.text(m.group(2)), short_date(m.group(3)), None, None))
    return out


# The Medical Council's press releases: month headings ('September 2026'), no
# day. The date stored is the month's first day; the status says so.
MC = "https://www.medicalcouncil.ie"
MC_LIST = MC + "/news-and-publications/press-releases/press-release/press-releases.html"
MC_BODY = "Medical Council"


def parse_mc(raw):
    out, month = [], None
    for m in re.finditer(r"<h3>\s*([A-Z][a-z]+ \d{4})\s*</h3>|<a href=\"(/news-and-publications/press-releases/"
                         r"press-release/items/[^\"]+)\"[^>]*>(.*?)</a>", raw or "", re.S):
        if m.group(1):
            month = G.long_date("1 " + m.group(1))
            label = m.group(1)
            continue
        if month:
            out.append((MC + m.group(2), G.text(m.group(3)), month, "published " + label + " (month only)",
                        None))
    return out


# --- WordPress sources ------------------------------------------------------------

AHRRA_SELF = re.compile(r"Assisted Human Reproduction Regulatory Authority", re.I)

SOURCES_SPEC = (
    # code, name, url, fetch
    ("hse", "Health Service Executive (news and publications)", HSE + "/news/", fetch_hse),
    ("hiqa", "Health Information and Quality Authority (news)", HIQA + "/hiqa-news-updates",
     listing_fetch("hiqa", HIQA_BODY, _hiqa_pages, parse_hiqa, HIQA_PAGES)),
    ("tusla", "Tusla – Child and Family Agency (news)", TUSLA + "/news/",
     listing_fetch("tusla", TUSLA_BODY, lambda _t: iter([TUSLA + "/news/"]), parse_tusla, 1)),
    ("oco", "Ombudsman for Children's Office", "https://www.oco.ie/wp-json/wp/v2/",
     wp_fetch("oco", "https://www.oco.ie", "Ombudsman for Children's Office",
              (("posts", "press_release"), ("library", "publication")))),
    ("ihrec", "Irish Human Rights and Equality Commission", IHREC + "/news-press", fetch_ihrec),
    ("lrc", "Law Reform Commission", "https://www.lawreform.ie/wp-json/wp/v2/",
     wp_fetch("lrc", "https://www.lawreform.ie", "Law Reform Commission", (("posts", "press_release"),))),
    ("ahrra", "Assisted Human Reproduction Regulatory Authority", "https://ahrra.ie/wp-json/wp/v2/",
     wp_fetch("ahrra", "https://ahrra.ie", "Assisted Human Reproduction Regulatory Authority",
              (("posts", "press_release"),), self_re=AHRRA_SELF)),
    ("dss", "Decision Support Service (news)", DSS + "/news-events",
     listing_fetch("dss", DSS_BODY, lambda _t: iter([DSS + "/news-events"]), parse_dss, 1)),
    ("tc", "Teaching Council", "https://www.teachingcouncil.ie/wp-json/wp/v2/",
     wp_fetch("tc", "https://www.teachingcouncil.ie", "Teaching Council", (("posts", "press_release"),))),
    ("ec", "Electoral Commission", "https://www.electoralcommission.ie/wp-json/wp/v2/",
     wp_fetch("ec", "https://www.electoralcommission.ie", "Electoral Commission", (("posts", "press_release"),),
              kind_by_path=(("/publications/", "publication"),))),
    ("ca", "Citizens' Assembly", "https://citizensassembly.ie/wp-json/wp/v2/",
     wp_fetch("ca", "https://citizensassembly.ie", "Citizens' Assembly", (("posts", "press_release"),))),
    ("nda", "National Disability Authority (news)", NDA + "/news",
     listing_fetch("nda", NDA_BODY, lambda _t: iter([NDA + "/news"]), parse_nda, 1)),
    ("hrb", "Health Research Board", "https://www.hrb.ie/wp-json/wp/v2/",
     wp_fetch("hrb", "https://www.hrb.ie", "Health Research Board",
              (("posts", "press_release"), ("publication", "publication")))),
    ("mc", "Medical Council (press releases)", MC_LIST,
     listing_fetch("mc", MC_BODY, lambda _t: iter([MC_LIST]), parse_mc, 1)),
)


def sources():
    return tuple(G.Source(code=c, name=n, url=u, fetch=f) for c, n, u, f in SOURCES_SPEC)
