"""GOV.UK consultations and key publications on our ground -> govuk_docs
(16 October 2026).

    python3 tools/govuk_docs.py [--db PATH] [--since-days N] [--today YYYY-MM-DD]

Run by the Sunday pull (jobs/sunday-pull.sh) after run_weekly.py, so the
Monday edition can list the consultations on our issues with their closing
dates, and the week's notable publications.

GOV.UK, through its documented public APIs (docs.publishing.service.gov.uk:
the Search API www.gov.uk/api/search.json and the Content API
www.gov.uk/api/content/<path>). www.gov.uk/robots.txt (read 16 October 2026)
disallows only /*/print$ and /search/all*; every request still asks it at
run time (src/robots_guard.guard). Four reads:

  1. every open consultation, any department (43 on 16 October 2026);
  2. consultations that closed in the last WINDOW_DAYS, any department
     (filter_end_date), and consultation outcomes published in that window;
  3. publications of EVERY department and body, of the types in
     PUBLICATION_TYPES, published in the last --since-days (14; 35 on a
     store with no row yet). Until 18 October 2026 this read named 17
     organisations, and the FCDO was not one: its 24 September 2026 press
     release on the GBP 254m CHOICES programme ("safe abortion products ...
     across 54 countries") never reached the edition;
  4. the Content API for a consultation on our ground whose search record
     has no closing date;
  5. the Content API for the text of every publication in (3) whose title
     and description are not on our ground (READING THE TEXT, below).

Two regulator routes land in the same table (source says which), for the
regulators the older feed (src/ingest/regulators.py) declared 403:

  * Ofcom: www.ofcom.org.uk answers our identified UA again (16 October
    2026; robots.txt allows the listing). Its consultations-and-statements
    listing is read, and each item on our ground's page for its closing date.
  * NHS England: its WordPress publication feed (/publication/feed/, paged
    with ?paged=N; robots.txt disallows only /wp-admin/), back to the window,
    and each item's page for its summary (the feed's descriptions are empty).
    NHS England's statistics also reach gov.uk (organisation nhs-england).
  * EHRC: equalityhumanrights.com answers 403 to every request (a Cloudflare
    check, including its RSS and sitemap); its gov.uk organisation page is
    read in (3). GMC: gmc-uk.org answers 403 to everything, robots.txt too,
    and has no gov.uk organisation. Both stay declared in
    regulators.BLOCKED, so the edition's footer says so every week.

ON OUR GROUND. The English taxonomy (src/filter.filter_item) over title +
description (+ NHS England's own categories). Precision gate: a consultation
is kept on any match; a publication needs tier 1 or a watchlist name, as
tier-2 vocabulary in descriptions ("children", "schools") would otherwise
admit much of the Department for Education's output.

READING THE TEXT (18 October 2026). A title and summary can hide the
point: CHOICES' press release says "greater choice over pregnancy" up top
and "safe abortion products" only in its body. So each publication the
heading test misses has its text read (details.body, and details.parts for
multi-page guides; attachments such as PDFs are not opened) and matched
passage by passage (src/filter.match_passages: a tier 1 term or a watchlist
name in one passage, never terms scattered across a page). A match is
stored with matched_in='text' and the passage as its excerpt (since 18
October 2026 the edition lists heading matches only: the daily Breakfast
Briefing places text matches, under its own rules). It is FLAGGED only
when the document announces something (ANNOUNCEMENT_
TYPES: press releases, news, speeches, policy papers, funding calls...);
reference pages (guidance, detailed guides) are stored but not flagged, as
their text names our terms in passing (passport profiles listing surrogacy
and civil partnership rules; vets' guidance on euthanasia). In the week of
20 to 27 September 2026 this read 745 publications and added 20 text
matches, 8 of them announcements, CHOICES and the bereavement-leave press
release (miscarriage, stillbirth, surrogacy) among them. Texts are read
without a raw-archive copy (archive=False, as for Holyrood's year dumps):
the Content API serves them canonically by path, and about 1,500 a run
would add tens of MB a week to the committed raw tree; what matters (the
excerpt, the terms) is in the store. govuk_text_reads remembers each text
read, so a page is read again only when gov.uk updates it (the 14-day
window would otherwise read every text twice).

FAILING LOUD. Every read that failed is a [gap] line and a gaps row for the
coming edition, and the exit status is 1.
"""

from __future__ import annotations

import argparse
import datetime
import email.utils
import html
import json
import os
import re
import sys
import urllib.parse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db, filter as filt, robots_guard, uk_civic_store  # noqa: E402
from src.http import FetchError, HttpClient  # noqa: E402

FEED = "govuk_docs"
SEARCH = "https://www.gov.uk/api/search.json"
CONTENT = "https://www.gov.uk/api/content{0}"
FIELDS = ("title", "link", "description", "end_date", "start_date", "public_timestamp", "organisations",
          "content_store_document_type")
WINDOW_DAYS = 92
SINCE_DAYS = 14
FIRST_RUN_DAYS = 35
PAGE = 500
MAX_RESULTS = 5000

# Publications are read from every department and body (18 October 2026;
# until then from a list of 17, which left out the FCDO). Of these types:
PUBLICATION_TYPES = (
    "policy_paper", "guidance", "statutory_guidance", "detailed_guide", "official_statistics",
    "national_statistics", "research", "independent_report", "impact_assessment", "corporate_report",
    "press_release", "news_story", "speech", "correspondence", "decision", "notice",
    "closed_consultation", "consultation_outcome", "open_consultation",
    # FCDO's overseas news and its grant calls (P4HER, 2 October 2026:
    # sexual and reproductive health and rights grants in South Africa)
    "world_news_story", "international_development_fund",
)
# A match found only in the text is flagged for the edition when the
# document announces something; the other types are reference pages.
ANNOUNCEMENT_TYPES = (
    "press_release", "news_story", "world_news_story", "speech", "policy_paper", "correspondence",
    "decision", "notice", "independent_report", "international_development_fund", "consultation_outcome",
    "open_consultation", "closed_consultation",
)
# Animal health: "abortions" in cattle (APHA, 24 September 2026, Shamonda
# virus) and "euthanasia" of animals are not our ground in a text match.
TEXT_SKIP_ORGANISATIONS = ("Animal and Plant Health Agency", "Veterinary Medicines Directorate")
TEXT_MAX_CHARS = 60000
# Flags are news: only a text match published in the last FLAG_DAYS is flagged, and each
# run clears older flags (18 October 2026: the 30-day backfill had flagged 32 September
# items; Chris: "just ones over the past week").
FLAG_DAYS = 7
TEXT_WORKERS = 4
CONSULTATION_TYPES = ("open_consultation", "closed_consultation", "consultation_outcome")

OFCOM_LIST = "https://www.ofcom.org.uk/consultations-and-statements"
OFCOM_PREFIXES = ("consultation", "call for", "statement")
OFCOM_SELF = re.compile(r"\bOfcom(?:'s|\u2019s)?\b", re.I)
NHSE_FEED = "https://www.england.nhs.uk/publication/feed/"
NHSE_MAX_PAGES = 10

MONTHS = {m: i for i, m in enumerate(["january", "february", "march", "april", "may", "june", "july",
                                       "august", "september", "october", "november", "december"], 1)}
_TAG = re.compile(r"<[^>]+>")
_BLOCK = re.compile(r"</?(?:p|h[1-6]|li|ul|ol|div|section|blockquote|tr|br)\b[^>]*>", re.I)


def edition_week(today):
    if today.weekday() == 6:
        return (today + datetime.timedelta(days=1)).isoformat()
    return (today - datetime.timedelta(days=today.weekday())).isoformat()


def write_gaps(conn, today, gaps):
    """The run's gaps, as rows for the edition the Sunday pull feeds (its
    footer prints them). run_weekly.py --pull clears that edition's gaps when
    it starts; this runs after it, so these stand."""
    edition = edition_week(today)
    for detail in gaps:
        conn.execute("INSERT OR IGNORE INTO gaps (edition, feed, detail) VALUES (?,?,?)", (edition, FEED, detail))
    conn.commit()
    return edition


def _text(fragment):
    return html.unescape(" ".join(_TAG.sub(" ", fragment or "").split()))


def _long_date(text):
    m = re.search(r"(\d{1,2})\s+([A-Za-z]+)\s+(\d{4})", text or "")
    if not m or m.group(2).lower() not in MONTHS:
        return None
    try:
        return datetime.date(int(m.group(3)), MONTHS[m.group(2).lower()], int(m.group(1))).isoformat()
    except ValueError:
        return None


class Doc:
    __slots__ = ("base_path", "title", "doc_type", "organisation", "public_updated_at", "closing_date", "url",
                 "description", "source", "opening_date", "extra_text", "matched_in", "excerpt")

    def __init__(self, base_path, title, doc_type, organisation, public_updated_at, url, description="",
                 closing_date=None, source="govuk", opening_date=None, extra_text=""):
        self.base_path, self.title, self.doc_type = base_path, title, doc_type
        self.organisation, self.public_updated_at, self.url = organisation, public_updated_at, url
        self.description, self.closing_date, self.source = description or "", closing_date, source
        self.opening_date, self.extra_text = opening_date, extra_text or ""
        self.matched_in, self.excerpt = "heading", None

    def flagged(self, since):
        """A text match in a document that announces something, published on or after
        `since` (YYYY-MM-DD: the run's FLAG_DAYS cutoff)."""
        return (self.matched_in == "text" and self.doc_type in ANNOUNCEMENT_TYPES
                and (self.public_updated_at or "") >= since)

    @property
    def is_consultation(self):
        return self.doc_type in CONSULTATION_TYPES or self.doc_type == "consultation"


# --- GOV.UK ---------------------------------------------------------------

def search_url(params, start=0, count=PAGE):
    q = list(params) + [("count", str(count)), ("start", str(start)), ("order", "-public_timestamp")]
    q += [("fields", f) for f in FIELDS]
    return SEARCH + "?" + urllib.parse.urlencode(q)


def parse_search(payload):
    out = []
    for r in payload.get("results") or []:
        link = r.get("link") or ""
        if not link.startswith("/"):
            continue                              # external links: not a gov.uk page
        orgs = [o.get("title") for o in (r.get("organisations") or []) if isinstance(o, dict) and o.get("title")]
        out.append(Doc(base_path=link, title=(r.get("title") or "").strip(),
                       doc_type=r.get("content_store_document_type") or "",
                       organisation="; ".join(orgs), public_updated_at=(r.get("public_timestamp") or "")[:10] or None,
                       url="https://www.gov.uk" + link, description=(r.get("description") or "").strip(),
                       closing_date=(r.get("end_date") or "")[:10] or None,
                       opening_date=(r.get("start_date") or "")[:10] or None))
    return out, payload.get("total") or 0


def parse_content(payload):
    """(closing_date, opening_date) from a Content API consultation."""
    d = payload.get("details") or {}
    return (d.get("closing_date") or "")[:10] or None, (d.get("opening_date") or "")[:10] or None


def _html_paragraphs(fragment):
    """Text with one line per paragraph (src/filter.split_passages splits on lines)."""
    lines = (_text(x) for x in _BLOCK.split(fragment or ""))
    return "\n".join(x for x in lines if x)


def _body_html(body):
    """details.body is HTML, or a list of {content_type, content} renderings."""
    if isinstance(body, list):
        for b in body:
            if isinstance(b, dict) and b.get("content_type") == "text/html":
                return b.get("content") or ""
        return ""
    return body if isinstance(body, str) else ""


def parse_content_text(payload):
    """The readable text of a Content API document: details.body, then the
    body of each part of a multi-page guide. One line per paragraph."""
    d = payload.get("details") or {}
    chunks = [_body_html(d.get("body"))]
    for part in d.get("parts") or []:
        if isinstance(part, dict):
            chunks.append("<h2>{0}</h2>".format(html.escape(part.get("title") or "")))
            chunks.append(_body_html(part.get("body")))
    return _html_paragraphs("\n".join(chunks))[:TEXT_MAX_CHARS]


class TextMatch:
    """A filter result built from the text's qualifying passages."""

    def __init__(self, matches):
        areas, terms, self.excerpt = filt.aggregate_passages(matches)
        self.issue_areas = areas
        wl = []
        for m in matches:
            for w in m.result.watchlist_hits:
                if w not in wl:
                    wl.append(w)
        self.watchlist_hits = wl
        self.matched_terms = [t for t in terms if t not in wl]
        self.tier = 1 if any(m.result.tier == 1 for m in matches) else min(
            (m.result.tier for m in matches if m.result.tier), default=None)


# --- Ofcom ------------------------------------------------------------------

def parse_ofcom_listing(page):
    """Each card: <a href=URL><div class="info-card"> <h3 class="info-card-header">TITLE</h3> ...
    Published: D Month YYYY / Last updated: ... <p>DESCRIPTION</p>. PDFs and Welsh copies are skipped;
    only consultations, calls for evidence/input and statements are kept."""
    out, seen = [], set()
    for m in re.finditer(r'<a href="([^"]+)">\s*<div class="info-card">(.*?)</a>', page or "", re.S):
        url, body = m.group(1), m.group(2)
        if url.startswith("/"):
            url = "https://www.ofcom.org.uk" + url
        if "ofcom.org.uk" not in url or "/siteassets/" in url or "/cy/" in url or url in seen:
            continue
        t = re.search(r'info-card-header">(.*?)</h3>', body, re.S)
        title = _text(t.group(1)) if t else ""
        low = title.lower()
        if not low.startswith(OFCOM_PREFIXES) and "call for" not in low:
            continue
        # 'consultation' (calls for evidence and input too) is the word the
        # edition reads as a deadline (src/countdown.govuk_from_store); a
        # statement is a publication. source='ofcom' keeps the origin.
        kind = "ofcom_statement" if low.startswith("statement") else "consultation"
        pub = re.search(r"Published:\s*([^<]+)", body)
        upd = re.search(r"Last updated:\s*([^<]+)", body)
        desc = re.findall(r"<p>(.*?)</p>", body, re.S)
        seen.add(url)
        # The page's section is Ofcom's own subject label ('online-safety',
        # 'spectrum', 'tv-radio-and-on-demand'): matched with the title.
        section = urllib.parse.urlsplit(url).path.strip("/").split("/")[0].replace("-", " ")
        out.append(Doc(base_path=url, title=title, doc_type=kind, organisation="Ofcom", extra_text=section,
                       public_updated_at=_long_date(upd.group(1) if upd else "") or _long_date(pub.group(1) if pub else ""),
                       url=url, description=_text(desc[-1]) if desc else "", source="ofcom",
                       opening_date=_long_date(pub.group(1)) if pub else None))
    return out


def parse_ofcom_page(page):
    """(closing_date, status) from an Ofcom consultation page:
    'Consultation closes: 4 November 2026 Status: Open'."""
    text = _text(page)
    m = re.search(r"(?:Consultation|Call for \w+|Submission)\s+closes:\s*(\d{1,2}\s+[A-Za-z]+\s+\d{4})", text, re.I)
    s = re.search(r"Status:\s*(\w+)", text)
    return (_long_date(m.group(1)) if m else None), (s.group(1) if s else None)


# --- NHS England ----------------------------------------------------------

def parse_rss(xml_text):
    """[(title, link, pub_date ISO, categories, description)] from a WordPress RSS 2.0 feed."""
    out = []
    for item in re.findall(r"<item>(.*?)</item>", xml_text or "", re.S):
        def tag(name):
            m = re.search(r"<{0}>(.*?)</{0}>".format(name), item, re.S)
            v = m.group(1) if m else ""
            v = re.sub(r"^<!\[CDATA\[(.*)\]\]>$", r"\1", v.strip(), flags=re.S)
            return _text(v)
        cats = [_text(re.sub(r"^<!\[CDATA\[(.*)\]\]>$", r"\1", c.strip(), flags=re.S))
                for c in re.findall(r"<category>(.*?)</category>", item, re.S)]
        pub = None
        try:
            pub = email.utils.parsedate_to_datetime(tag("pubDate")).date().isoformat()
        except (TypeError, ValueError):
            pass
        out.append((tag("title"), tag("link"), pub, cats, tag("description")))
    return out


def parse_nhse_page(page):
    """The summary of an NHS England publication page: the text of <main>
    up to the footer links, at most 800 characters."""
    page = page or ""
    i = page.find("<main")
    body = page[i:] if i >= 0 else page
    j = body.find("</main>")
    body = body[:j] if j >= 0 else body
    body = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", body, flags=re.S)
    return _text(body)[:800]


# --- the sweep --------------------------------------------------------------

class Sweep:
    def __init__(self, client, conn, tax, wl, today, log=print, since_days=None):
        self.client, self.conn, self.tax, self.wl = client, conn, tax, wl
        self.today, self.today_iso = today, today.isoformat()
        self.log = log
        if since_days is None:
            have = conn.execute("SELECT COUNT(*) FROM govuk_docs WHERE source = 'govuk'").fetchone()[0]
            since_days = SINCE_DAYS if have else FIRST_RUN_DAYS
        self.since = (today - datetime.timedelta(days=since_days)).isoformat()
        self.window = (today - datetime.timedelta(days=WINDOW_DAYS)).isoformat()
        self.flag_since = (today - datetime.timedelta(days=FLAG_DAYS)).isoformat()
        self.gaps = []
        self.stats = {}

    def gap(self, detail):
        self.gaps.append(detail)
        self.log("  [gap] {0}: {1}".format(FEED, detail))

    def search(self, label, params):
        """Every result of one search, paged. -> [Doc] (partial on failure, with a gap)."""
        out, start = [], 0
        while start < MAX_RESULTS:
            try:
                payload = self.client.get_json(search_url(params, start), FEED,
                                               "{0}-{1}".format(label, start))
            except FetchError as exc:
                self.gap("GOV.UK search '{0}' failed at {1}: {2}".format(label, start, str(exc)[:160]))
                break
            docs, total = parse_search(payload)
            out.extend(docs)
            start += PAGE
            if not docs or start >= total:
                break
        self.stats[label] = len(out)
        return out

    def govuk(self):
        docs = {}
        reads = [
            ("open-consultations", [("filter_content_store_document_type", "open_consultation")]),
            ("closed-consultations", [("filter_content_store_document_type", "closed_consultation"),
                                      ("filter_end_date", "from:" + self.window)]),
            ("consultation-outcomes", [("filter_content_store_document_type", "consultation_outcome"),
                                       ("filter_public_timestamp", "from:" + self.window)]),
            ("publications", [("filter_content_store_document_type", t) for t in PUBLICATION_TYPES]
             + [("filter_public_timestamp", "from:" + self.since)]),
        ]
        self.publication_paths = set()
        for label, params in reads:
            for d in self.search(label, params):
                docs.setdefault(d.base_path, d)
                if label == "publications":
                    self.publication_paths.add(d.base_path)
        return list(docs.values())

    def ofcom(self):
        try:
            page = self.client.get_text(OFCOM_LIST, FEED, "ofcom-consultations")
        except FetchError as exc:
            self.gap("Ofcom consultations listing unreadable: {0}".format(str(exc)[:160]))
            return []
        docs = parse_ofcom_listing(page)
        if not docs:
            self.gap("Ofcom listing answered but nothing parsed (layout changed?)")
        self.stats["ofcom"] = len(docs)
        return docs

    def nhs_england(self):
        out = []
        for n in range(1, NHSE_MAX_PAGES + 1):
            url = NHSE_FEED if n == 1 else NHSE_FEED + "?paged={0}".format(n)
            try:
                items = parse_rss(self.client.get_text(url, FEED, "nhse-publications-{0}".format(n)))
            except FetchError as exc:
                self.gap("NHS England publication feed page {0} unreadable: {1}".format(n, str(exc)[:160]))
                break
            if not items and n == 1:
                self.gap("NHS England publication feed answered but held no items")
            for title, link, pub, cats, desc in items:
                if not link:
                    continue
                out.append(Doc(base_path=link, title=title, doc_type="nhs_england_publication",
                               organisation="NHS England", public_updated_at=pub, url=link, description=desc,
                               source="nhs-england", extra_text=" ".join(cats)))
            if not items or all((pub or "") < self.since for _t, _l, pub, _c, _d in items):
                break
        out = [d for d in out if (d.public_updated_at or "") >= self.since]
        # The feed's descriptions are empty: the page's own summary (topic,
        # type, the paragraph under them) is what the taxonomy reads.
        for d in out:
            try:
                d.description = parse_nhse_page(self.client.get_text(
                    d.url, FEED, "nhse-" + d.url.rstrip("/").rsplit("/", 1)[-1][:60]))
            except FetchError as exc:
                self.gap("NHS England page {0} unreadable: {1}".format(d.url, str(exc)[:120]))
                continue
            # "Publication type: Guidance" -> doc_type 'guidance', the label
            # the edition prints; source='nhs-england' keeps the origin.
            m = re.search(r"Publication type:\s*([A-Za-z][A-Za-z ,&-]{1,40}?)\s+(?:This|The|These|A|An|Link|Summary)\b",
                          d.description)
            if m:
                d.doc_type = m.group(1).strip().lower().replace(" ", "_")
        self.stats["nhs-england"] = len(out)
        return out

    def on_our_ground(self, d):
        title, desc, extra = d.title, d.description, d.extra_text
        if d.source == "ofcom":
            # "Ofcom" is itself a taxonomy term: on Ofcom's own pages it says
            # nothing, so it is taken out before matching (it matched all 17
            # listed items on 16 October 2026, spectrum auctions included).
            title, desc, extra = (OFCOM_SELF.sub(" ", x) for x in (title, desc, extra))
        r = filt.filter_item(self.tax, self.wl, title, desc, extra)
        if not r.matched():
            return None
        if d.is_consultation or r.tier == 1 or r.watchlist_hits:
            return r
        return None

    def wants_text(self, d):
        """A gov.uk publication the heading test missed, not read already in
        this version, and not from an animal-health body."""
        if d.source != "govuk" or d.base_path not in self.publication_paths:
            return False
        if any(o in (d.organisation or "") for o in TEXT_SKIP_ORGANISATIONS):
            return False
        seen = self.conn.execute("SELECT public_updated_at FROM govuk_text_reads WHERE base_path = ?",
                                 (d.base_path,)).fetchone()
        return not (seen and seen[0] == d.public_updated_at)    # unchanged: its match is stored already

    def fetch_texts(self, docs):
        """{base_path: payload | FetchError}, TEXT_WORKERS at a time (the
        client's per-host throttle and concurrency cap still apply). About
        1.3 s a read from the laptop on 18 October 2026: one at a time, a
        week's ~750 took 16 minutes."""
        from concurrent.futures import ThreadPoolExecutor

        def one(d):
            try:
                return self.client.get_json(CONTENT.format(urllib.parse.quote(d.base_path)), FEED,
                                            "text-" + d.base_path.strip("/").replace("/", "-")[:60], archive=False)
            except FetchError as exc:
                return exc

        with ThreadPoolExecutor(max_workers=TEXT_WORKERS) as pool:
            return {d.base_path: p for d, p in zip(docs, pool.map(one, docs))}

    def in_the_text(self, d, payload):
        """Match a publication's text passage by passage. -> TextMatch or None."""
        if isinstance(payload, FetchError):
            self.text_failures.append("{0} ({1})".format(d.base_path, str(payload)[:60]))
            return None
        self.stats["texts"] = self.stats.get("texts", 0) + 1
        matches = filt.match_passages(self.tax, self.wl, parse_content_text(payload))
        self.conn.execute("INSERT OR REPLACE INTO govuk_text_reads (base_path, public_updated_at, read_on, matched) "
                          "VALUES (?,?,?,?)", (d.base_path, d.public_updated_at, self.today_iso, 1 if matches else 0))
        if not matches:
            return None
        r = TextMatch(matches)
        d.matched_in, d.excerpt = "text", r.excerpt
        return r

    def enrich(self, d):
        """Closing dates the listing lacks: Content API (gov.uk), the page (Ofcom)."""
        try:
            if d.source == "govuk" and d.doc_type in CONSULTATION_TYPES and not d.closing_date:
                d.closing_date, opening = parse_content(self.client.get_json(
                    CONTENT.format(d.base_path), FEED, "content-" + d.base_path.strip("/").replace("/", "-")[:60]))
                d.opening_date = d.opening_date or opening
            elif d.source == "ofcom" and d.doc_type != "ofcom_statement":
                d.closing_date, _status = parse_ofcom_page(self.client.get_text(
                    d.url, FEED, "ofcom-" + d.url.rstrip("/").rsplit("/", 1)[-1][:60]))
        except FetchError as exc:
            self.gap("closing date for {0} unreadable: {1}".format(d.url, str(exc)[:120]))

    def store(self, d, r):
        self.conn.execute(
            "INSERT INTO govuk_docs (base_path, title, doc_type, organisation, public_updated_at, closing_date, url, "
            "areas, matched_terms, first_seen, last_seen, description, source, tier, opening_date, "
            "matched_in, excerpt, flagged) "
            "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?) ON CONFLICT(base_path) DO UPDATE SET title=excluded.title, "
            "doc_type=excluded.doc_type, organisation=excluded.organisation, "
            "public_updated_at=excluded.public_updated_at, "
            "closing_date=COALESCE(excluded.closing_date, govuk_docs.closing_date), url=excluded.url, "
            "areas=excluded.areas, matched_terms=excluded.matched_terms, last_seen=excluded.last_seen, "
            "description=excluded.description, source=excluded.source, tier=excluded.tier, "
            "opening_date=COALESCE(excluded.opening_date, govuk_docs.opening_date), "
            "matched_in=excluded.matched_in, excerpt=excluded.excerpt, flagged=excluded.flagged",
            (d.base_path, d.title, d.doc_type, d.organisation, d.public_updated_at, d.closing_date, d.url,
             json.dumps(r.issue_areas), json.dumps(r.matched_terms + r.watchlist_hits), self.today_iso,
             self.today_iso, d.description[:1000], d.source, r.tier, d.opening_date, d.matched_in, d.excerpt,
             1 if d.flagged(self.flag_since) else 0))

    def run(self):
        docs = self.govuk() + self.ofcom() + self.nhs_england()
        kept, self.text_failures, unread = [], [], []
        for d in docs:
            r = self.on_our_ground(d)
            if r is not None:
                kept.append((d, r))
            elif self.wants_text(d):
                unread.append(d)
        texts = self.fetch_texts(unread)
        for d in unread:
            r = self.in_the_text(d, texts[d.base_path])
            if r is not None:
                kept.append((d, r))
        if self.text_failures:
            # One line, not one per page: a GOV.UK outage would otherwise
            # print hundreds.
            self.gap("{0} publication text(s) unreadable, e.g. {1}".format(
                len(self.text_failures), "; ".join(self.text_failures[:3])))
        for d, r in kept:
            self.enrich(d)
            self.store(d, r)
        self.conn.commit()
        self.stats["fetched"], self.stats["matched"] = len(docs), len(kept)
        self.stats["text matches"] = sum(1 for d, _r in kept if d.matched_in == "text")
        self.stats["flagged"] = sum(1 for d, _r in kept if d.flagged(self.flag_since))
        # Flags older than the window, from earlier runs, are cleared.
        self.stats["unflagged"] = self.conn.execute(
            "UPDATE govuk_docs SET flagged = 0 WHERE flagged = 1 AND COALESCE(public_updated_at, '') < ?",
            (self.flag_since,)).rowcount
        self.conn.commit()
        uk_civic_store.record_run(self.conn, FEED, self.today_iso, not self.gaps, len(docs), len(kept),
                                  "; ".join(self.gaps)[:500] or None)
        return kept


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--since-days", type=int, help="publications window (default 14; 35 on an empty table)")
    ap.add_argument("--today", help="YYYY-MM-DD (tests and replays)")
    args = ap.parse_args(argv)
    today = datetime.date.fromisoformat(args.today) if args.today else datetime.date.today()
    conn = db.init_db(db.connect(args.db))
    client = robots_guard.guard(HttpClient(raw_dir=os.path.join(ROOT, "data", "raw")), FEED)
    tax = filt.load_taxonomy(os.path.join(ROOT, "config", "taxonomy.yaml"))
    wl = filt.load_watchlist(os.path.join(ROOT, "config", "watchlist.yaml"))
    sweep = Sweep(client, conn, tax, wl, today, since_days=args.since_days)
    try:
        sweep.run()
    except Exception as exc:                                # noqa: BLE001
        sweep.gap("sweep failed: {0}".format(str(exc)[:200]))
    write_gaps(conn, today, sweep.gaps)
    s = sweep.stats
    print("govuk_docs: {0} read ({1}), {2} on our ground; {3} gap(s)".format(
        s.get("fetched", 0), ", ".join("{0} {1}".format(k, v) for k, v in s.items()
                                       if k not in ("fetched", "matched")),
        s.get("matched", 0), len(sweep.gaps)))
    return 1 if sweep.gaps else 0


if __name__ == "__main__":
    sys.exit(main())
