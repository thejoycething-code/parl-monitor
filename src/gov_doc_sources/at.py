"""Austria: Ministerialentwürfe in Begutachtung (mirrored), the Council of
Ministers' papers, and the Federal Chancellery's and the social and health
ministry's news (16 October 2026).

The edition adapter (src/editions/at.py) supplies the taxonomy (taxonomy-atch).

BEGUTACHTUNG (mirror). src/petition_sources/at.py already reads the
Parliament's Filter list 81 (a documented Open Data API) into
country_petitions (cc 'at', source 'me', kind 'consultation') every week:
each government draft in Begutachtung, with its ministry and its
Begutachtungsfrist (the deadline for statements). The rows are re-filed here,
not fetched twice: a draft law is a 'bill_draft', a draft Verordnung a
'regulation_draft', closing_date the Frist, body the ministry.

MINISTERRAT (www.bundeskanzleramt.gv.at/medien/ministerraete.html). The
current government's index of Council of Ministers sittings and circular
resolutions (Umlaufbeschlüsse), each page listing the Ministerratsvorträge
(the ministers' papers the government adopted, "Titel; 66/5") as PDFs. Each
paper is a 'publication', body "Bundesregierung (Ministerrat)", dated by the
sitting. Pages of the sittings in the window are read (at most SITTING_CAP).

NEWS. The Federal Chancellery's 'Nachrichten der Bundesregierung' (the
government's news, including the family, youth and integration minister's)
and the social and health ministry's 'Aktuelles' (BMASGPK), both card
listings of the federal CMS with a date, a title and a teaser, a page per
year. 'press_release'.

robots.txt (read 16 October 2026): www.bundeskanzleramt.gv.at disallows only
/401 and /401.html for every agent; www.sozialministerium.gv.at disallows
/.search/, /Portal.Node/, test folders and /.syndication/ (its RSS route,
which is therefore not used) and allows /Services/Aktuelles/.

RIS (23 October 2026: RIS-IT Support / Cámara Unidad de Informática replies).
The RIS OGD API (data.bka.gv.at/ris/api/v2.6/), refused by robots.txt until
October 2026, is read under RIS-IT Support's written conditions, every one
enforced by src/ris_ogd.RisClient (Vienna 20:00 to 05:00, weekends and
Austrian public holidays only; at least 2 s between requests, one at a time;
the Mac Mini only; no bulk; the History query for changes; documents only
through returned ContentUrls; attribution, CC BY 4.0):

  bgbl   the Bundesgesetzblatt authentisch (Applikation BgblAuth), Teile I,
         II and III: a Verordnung is a 'regulation' (the secondary-legislation
         mirror makes it 'registered' on its Ausgabedatum), a Bundesgesetz or
         BVG a 'law', a Kundmachung or anything else a 'publication'.
  begut  the Begutachtungsentwürfe (Applikation Begut): every ministry's
         draft law or Verordnung out for comment, with its
         Begutachtungsfrist as the closing date. The Parliament's Filter
         list 81 (source 'me') has only the drafts sent to Parliament; a
         RIS draft whose title matches an 'me' draft is left to 'me'.

Each reader's first run (no ok run of its own on record) searches the
window by date; every later run asks the History query for what changed
since its last ok run (a day's overlap), as RIS-IT Support asked. A run
outside the window (or on GitHub's runners) asks nothing and is a skip, not
a gap (27 October 2026, Chris approved; as the secondary-legislation source
src/secondary_leg_sources/at.py): a [skip] line, no gov_doc_runs row, so the
next run in the window picks up from the last ok run and a skipped week
costs nothing. In the history backfill tools/country_gov_docs.py says the
period waits for the next run, so the year is retried, not marked done.
The weekly runs on Saturdays at 04:00 Vienna (ops/launchd), inside the
window either way. The website (www.ris.bka.gv.at) is still never fetched:
its ELI links are stored for readers.
"""

from __future__ import annotations

import datetime
import re
import time

from src import gov_docs as G
from src import ris_ogd as R

CC = "at"
BKA = "https://www.bundeskanzleramt.gv.at"
MR_INDEX = BKA + "/medien/ministerraete.html"
BKA_NEWS = BKA + "/bundeskanzleramt/nachrichten-der-bundesregierung/{year}.html?currentPage={page}"
SOZ = "https://www.sozialministerium.gv.at"
SOZ_NEWS = SOZ + "/Services/Aktuelles/archiv-{year}.html"
PARL = "https://www.parlament.gv.at"
FEED = "at-govdocs"
SITTING_CAP = 16
NEWS_PAGES = 3
SOURCE_BUDGET = 150


# --- Begutachtung mirror -----------------------------------------------------------

def draft_kind(title):
    t = (title or "").lower()
    if "gesetz" in t:
        return "bill_draft"
    return "regulation_draft" if "verordnung" in t else "bill_draft"


def mirror_me(conn, cc, today):
    start = G.window_start(today)
    try:
        rows = conn.execute(
            "SELECT item_id, title, status, opened, closes, body, url, summary, last_seen "
            "FROM country_petitions WHERE cc = ? AND source = 'me' AND kind = 'consultation' "
            "AND (closes >= ? OR opened >= ?)", (cc, start, start)).fetchall()
    except Exception as exc:                                # noqa: BLE001
        return G.fetched([], gaps=["country_petitions unreadable: {0}".format(str(exc)[:160])])
    out = []
    for r in rows:
        key = r[0].split(":", 1)[-1]
        out.append(G.entry("me", key, r[1], draft_kind(r[1]), body=r[5], published=r[3],
                           closing_date=r[4], url=r[6], summary=r[7], status=r[2],
                           refs=[key]))
    ever = conn.execute("SELECT COUNT(*), MAX(last_seen) FROM country_petitions WHERE cc = ? "
                        "AND source = 'me'", (cc,)).fetchone()
    last = ever[1] if ever else None
    gaps = [] if ever and ever[0] else ["country_petitions holds no Ministerialentwurf at all "
                                        "(has the petitions step run?)"]
    return G.fetched(out, note="mirrored from country_petitions source 'me' (last read {0})"
                     .format(last), gaps=gaps)


# --- Ministerrat -------------------------------------------------------------------

def parse_mr_index(page):
    """The current government's sittings index: the first ministerraete-seit link."""
    m = re.search(r'href="(/medien/ministerraete/ministerraete-[^"/]+\.html)"', page or "")
    return BKA + m.group(1) if m else None


def parse_sittings(page):
    """[{url, label, date}] from a government's sittings index, newest first."""
    out = []
    for href, label in re.findall(
            r'<a [^>]*href="(/medien/ministerraete/ministerraete-[^"/]+/[^"]+\.html)"[^>]*>(.*?)</a>',
            page or "", re.S):
        label = G.text(label)
        out.append({"url": BKA + href, "label": label, "date": G.long_date(label)})
    return out


_MRV = re.compile(r";\s*(\d+[a-z]?/\d+)\s*$")


def parse_sitting(page):
    """[(number, title, pdf url)] for the Ministerratsvorträge on a sitting's page
    (annexes, Vorblätter and Erläuterungen are left out)."""
    out = []
    for href, inner in re.findall(r'<a href="(/dam/[^"]+\.pdf)"[^>]*>(.*?)</a>', page or "", re.S):
        inner = re.sub(r'<span class="fileinfo">.*?</span>', "", inner, flags=re.S)
        title = G.text(inner)
        m = _MRV.search(title)
        if not m:
            continue
        out.append((m.group(1), _MRV.sub("", title).rstrip(" ;"), BKA + href))
    return out


def fetch_mr(client, today, log=print):
    start = G.window_start(today)
    gaps, out = [], []
    try:
        index = parse_mr_index(client.get_text(MR_INDEX, FEED, "bka-ministerraete"))
        if not index:
            return G.fetched([], gaps=["Ministerrat index has no government link (layout changed?)"])
        sittings = parse_sittings(client.get_text(index, FEED, "bka-ministerraete-regierung"))
    except Exception as exc:                                # noqa: BLE001
        return G.fetched([], gaps=["Ministerrat index unreadable: {0}".format(str(exc)[:160])])
    until = time.monotonic() + SOURCE_BUDGET
    read = 0
    for s in sittings:
        if not s["date"] or s["date"] < start:
            continue
        if read >= SITTING_CAP or time.monotonic() > until:
            gaps.append("Ministerrat: stopped at {0} sitting pages; older ones in the window not read"
                        .format(read))
            break
        read += 1
        try:
            papers = parse_sitting(client.get_text(s["url"], FEED, "bka-mr-" + s["url"].rsplit("/", 1)[-1]))
        except Exception as exc:                            # noqa: BLE001
            gaps.append("Ministerrat page {0} unreadable: {1}".format(s["label"], str(exc)[:100]))
            continue
        for num, title, pdf in papers:
            out.append(G.entry("mr", num, title, "publication", body="Bundesregierung (Ministerrat)",
                               published=s["date"], url=pdf, status=s["label"],
                               summary="Ministerratsvortrag {0}, {1}".format(num, s["label"])))
    return G.fetched(out, note="{0} sittings listed, {1} read in the window".format(len(sittings), read),
                     gaps=gaps)


# --- news card listings ------------------------------------------------------------

def parse_cards(page, base):
    """[{url, date, title, teaser}] from a federal CMS card listing."""
    out = []
    for block in re.findall(r'<a href="([^"]+)" class="card-link"\s*>(.*?)</a>', page or "", re.S):
        href, inner = block
        d = re.search(r'<small class="card-date">([^<]+)</small>', inner)
        h = re.search(r'<h2 class="card-title-heading">(.*?)</h2>', inner, re.S)
        p = re.search(r'<p class="card-text">(.*?)</p>', inner, re.S)
        if not h:
            continue
        out.append({"url": href if href.startswith("http") else base + href,
                    "date": G.long_date(d.group(1)) if d else None, "title": G.text(h.group(1)),
                    "teaser": G.text(p.group(1)) if p else ""})
    return out


def _years(today):
    t = datetime.date.fromisoformat(today)
    first = datetime.date.fromisoformat(G.window_start(today)).year
    return list(range(t.year, first - 1, -1))


def _card_entries(cards, source, body):
    out = []
    for c in cards:
        key = re.sub(r"\.html$", "", c["url"].split("?", 1)[0]).rsplit("/", 1)[-1]
        ym = re.search(r"/(\d{4})/(\d{2})/", c["url"])
        if ym:
            key = "{0}-{1}/{2}".format(ym.group(1), ym.group(2), key)
        out.append(G.entry(source, key, c["title"], "press_release", body=body, published=c["date"],
                           url=c["url"], summary=c["teaser"]))
    return out


def fetch_bka_news(client, today, log=print):
    start = G.window_start(today)
    gaps, cards = [], []
    for year in _years(today):
        for page in range(NEWS_PAGES):
            url = BKA_NEWS.format(year=year, page=page)
            try:
                got = parse_cards(client.get_text(url, FEED, "bka-news-{0}-{1}".format(year, page)), BKA)
            except Exception as exc:                        # noqa: BLE001
                gaps.append("BKA news {0} page {1} unreadable: {2}".format(year, page, str(exc)[:100]))
                break
            cards += got
            if not got or min((c["date"] or "9999") for c in got) < start:
                break
    return G.fetched(_card_entries(cards, "bka", "Bundeskanzleramt"),
                     note="{0} news items read".format(len(cards)), gaps=gaps)


def fetch_soz_news(client, today, log=print):
    gaps, cards = [], []
    for year in _years(today):
        url = SOZ_NEWS.format(year=year)
        try:
            cards += parse_cards(client.get_text(url, FEED, "soz-news-{0}".format(year)), SOZ)
        except Exception as exc:                            # noqa: BLE001
            gaps.append("Sozialministerium news {0} unreadable: {1}".format(year, str(exc)[:100]))
    return G.fetched(_card_entries(cards, "soz", "Bundesministerium für Arbeit, Soziales, Gesundheit, "
                                   "Pflege und Konsumentenschutz"),
                     note="{0} news items read".format(len(cards)), gaps=gaps)


# --- RIS: the Bundesgesetzblatt and the Begutachtungsentwürfe ------------------------
# (23 October 2026: RIS-IT Support / Cámara Unidad de Informática replies; see the
# module docstring and src/ris_ogd.py.)

RIS_FEED = "at-ris"
RIS_PAGES = 10


def last_ok_run(conn, source):
    """The date of this source's last ok run, or None (first run, or a store
    without the table)."""
    if conn is None:
        return None
    try:
        row = conn.execute("SELECT MAX(run_date) FROM gov_doc_runs WHERE cc = 'at' AND source = ? "
                           "AND ok = 1", (source,)).fetchone()
    except Exception:                                   # noqa: BLE001
        return None
    return row[0] if row and row[0] else None


def ris_mode(conn, source, today, window_days):
    """('history', since) after a first ok run; ('search', window start) on the
    first run and in a history backfill (PM_BACKFILL=1, one period a call)."""
    import os
    last = None if os.environ.get("PM_BACKFILL") == "1" else last_ok_run(conn, source)
    if last and last < today:
        since = (datetime.date.fromisoformat(last) - datetime.timedelta(days=1)).isoformat()
        return "history", since
    return "search", G.window_start(today, window_days)


def _meta(ref):
    data = (ref or {}).get("Data") or {}
    meta = data.get("Metadaten") or {}
    return meta, meta.get("Technisch") or {}, meta.get("Bundesrecht") or {}


def _iso(value):
    m = re.match(r"(\d{4}-\d{2}-\d{2})", str(value or ""))
    return m.group(1) if m else None


def bgbl_kind(typ, title=""):
    t = (typ or "").lower()
    if "verordnung" in t:
        return "regulation"
    if "gesetz" in t or t in ("bvg", "bg"):
        return "law"
    if not t:
        tl = (title or "").lower()
        if tl.startswith("verordnung"):
            return "regulation"
        if "gesetz" in tl.split(",")[0]:
            return "law"
    return "publication"


def parse_bgbl(doc):
    """Entries from a BgblAuth search or History reply (OGD-RIS Service
    Handbuch V2_6, the BgblAuth result: Bundesrecht/Kurztitel, Titel, Eli,
    BgblAuth/Bgblnummer, Teil, Ausgabedatum, Typ). Raises ValueError on the
    API's error object."""
    total, refs = R.results(doc)
    out = []
    for ref in refs:
        meta, tech, br = _meta(ref)
        auth = br.get("BgblAuth") or {}
        doc_id = tech.get("ID")
        nummer = (auth.get("Bgblnummer") or "").strip()
        if not doc_id or not (br.get("Titel") or br.get("Kurztitel")):
            continue
        title = (br.get("Kurztitel") or "").strip() or br.get("Titel")
        long_title = (br.get("Titel") or "").strip()
        url = br.get("Eli") or auth.get("EuropeanLegislationIdentifier") or \
            (meta.get("Allgemein") or {}).get("DokumentUrl")
        out.append(G.entry(
            "bgbl", doc_id, title, bgbl_kind(auth.get("Typ"), long_title),
            body=tech.get("Einbringer") or tech.get("Organ"),
            published=_iso(auth.get("Ausgabedatum") or br.get("Kundmachungsdatum")), url=url,
            summary=" ".join(x for x in (long_title if long_title != title else "", nummer) if x),
            status="{0}{1}; {2}".format(nummer or doc_id, " ({0})".format(auth["Typ"]) if auth.get("Typ") else "",
                                        "RIS, CC BY 4.0"),
            refs=[r for r in (nummer, doc_id) if r]))
    return total, out


# Field names a Begut reply carries its dates under. The handbook prints no
# Begut result; the live reply of 23 October 2026 (20:05 Vienna, inside RIS's
# hours) has Begut/EinbringendeStelle, BeginnBegutachtungsfrist,
# EndeBegutachtungsfrist, Schlagworte and Abkuerzung. The other names are
# kept as fallbacks, and a reply with drafts but no closing date at all is
# a gap (the shape changed).
_BEGUT_END = ("EndeBegutachtungsfrist", "Begutachtungsfrist", "BegutachtungsfristEnde",
              "BegutachtungsfristBis", "Fristende")
_BEGUT_START = ("BeginnBegutachtungsfrist", "BegutachtungsfristBeginn", "BegutachtungsfristVon",
                "Begutachtungsbeginn", "Datum", "Erstellungsdatum")


def _first(d, names):
    for n in names:
        v = _iso(d.get(n))
        if v:
            return v
    return None


def parse_begut(doc):
    """(total, entries, keys seen) from a Begut search or History reply."""
    total, refs = R.results(doc)
    out, seen = [], set()
    for ref in refs:
        meta, tech, br = _meta(ref)
        b = br.get("Begut") or {}
        seen.update(b.keys())
        doc_id = tech.get("ID")
        title = (br.get("Kurztitel") or "").strip() or (br.get("Titel") or "").strip()
        if not doc_id or not title:
            continue
        long_title = (br.get("Titel") or "").strip()
        closes = _first(b, _BEGUT_END) or _first(br, _BEGUT_END)
        opened = _first(b, _BEGUT_START) or _iso(tech.get("ImportTimestamp"))
        url = br.get("Eli") or (meta.get("Allgemein") or {}).get("DokumentUrl")
        gz = (b.get("Geschaeftszahl") or "").strip() if isinstance(b.get("Geschaeftszahl"), str) else ""
        out.append(G.entry(
            "begut", doc_id, title, draft_kind(long_title or title),
            body=b.get("EinbringendeStelle") or tech.get("Einbringer") or tech.get("Organ"),
            published=opened, closing_date=closes, url=url,
            summary=" ".join(x for x in (long_title if long_title != title else "",
                                         "Schlagworte: " + b["Schlagworte"] if isinstance(b.get("Schlagworte"), str)
                                         and b["Schlagworte"].strip() else "") if x) or None,
            status="Begutachtung{0}; RIS, CC BY 4.0".format(" bis " + closes if closes else ""),
            refs=[r for r in (gz, doc_id) if r]))
    return total, out, seen


def _ris_read(client, today, log, conn, window_days, source, application, search_params, parse):
    """One RIS reader: the gate, then History (or the first run's search),
    page by page. Returns fetched(...): skipped (nothing asked) outside RIS's
    hours or on GitHub's runners; a gap if RIS refuses for any other reason."""
    rc = R.wrap(client)
    closed = rc.closed()
    if closed:
        return G.fetched([], note=closed, skipped=True), set()
    why = rc.refusal()
    if why:
        return G.fetched([], gaps=[why]), set()
    mode, since = ris_mode(conn, source, today, window_days)
    entries, gaps, keys, read = [], [], set(), 0
    for page in range(1, RIS_PAGES + 1):
        url = (R.history_url(application, since, today, page) if mode == "history"
               else R.search_url("Bundesrecht", search_params(since, today), page))
        try:
            doc = rc.get_json(url, RIS_FEED, "{0}-{1}-{2}-{3}-p{4}".format(source, mode, since, today, page))
        except R.RisClosed as exc:
            gaps.append(str(exc))
            break
        except Exception as exc:                        # noqa: BLE001
            gaps.append("RIS {0} page {1} unreadable: {2}".format(application, page, str(exc)[:160]))
            break
        try:
            got = parse(doc)
        except ValueError as exc:
            gaps.append(str(exc)[:200])
            break
        total, more = got[0], got[1]
        if len(got) > 2:
            keys |= got[2]
        entries += more
        read = page
        if page * 100 >= total:
            break
    else:
        gaps.append("RIS {0}: more than {1} pages since {2}; the rest wait for the next run".format(
            application, RIS_PAGES, since))
    note = "{0} {1} since {2}: {3} documents in {4} page(s). {5}".format(
        application, "History" if mode == "history" else "search", since, len(entries), read,
        R.ATTRIBUTION)
    return G.fetched(entries, note=note, gaps=gaps, answered=read > 0), keys


def bgbl_params(since, today):
    return [("Applikation", "BgblAuth"), ("Kundmachung.Von", since), ("Kundmachung.Bis", today),
            ("Sortierung.SortDirection", "Descending"), ("Sortierung.SortedByColumn", "Kundmachungsdatum")]


def begut_params(since, today):
    return [("Applikation", "Begut"), ("ImRisSeit", "DreiMonaten"),
            ("Sortierung.SortDirection", "Descending"),
            ("Sortierung.SortedByColumn", "EndeBegutachtungsfrist")]


def fetch_bgbl(client, today, log=print, conn=None, window_days=G.WINDOW_DAYS):
    result, _keys = _ris_read(client, today, log, conn, window_days, "bgbl", "BgblAuth",
                              bgbl_params, parse_bgbl)
    return result


def fetch_begut(client, today, log=print, conn=None, window_days=G.WINDOW_DAYS):
    result, keys = _ris_read(client, today, log, conn, window_days, "begut", "Begut",
                             begut_params, parse_begut)
    if result.entries and not any(e.get("closing_date") for e in result.entries):
        result = result._replace(gaps=list(result.gaps) + [
            "Begut: {0} drafts read but none with a Begutachtungsfrist; the reply's Begut fields "
            "were {1} (has the shape changed? add the date field to _BEGUT_END)".format(
                len(result.entries), sorted(keys)[:12])])
    return result


_COMMON = ("bundesgesetz", "bundesgesetze", "verordnung", "verordnungen", "anderung", "anderungen",
           "novelle", "geandert", "gesetzes", "bundesministerium", "bundesministerin")


def _stems(title):
    """Distinctive word stems of a title: words of 8+ letters, folded, their
    first 9 letters ('universitatsgesetz' and 'universitatsgesetzes' share
    'universit'), common legislative words left out."""
    import unicodedata
    t = unicodedata.normalize("NFKD", (title or "").lower())
    t = "".join(c for c in t if not unicodedata.combining(c))
    return {w[:9] for w in re.findall(r"[a-z]{8,}", t) if w not in _COMMON}


def same_draft(ris, me_title, me_closes):
    """A RIS draft and a Parliament 'me' draft are the same when their
    Begutachtungsfrist is the same day, they are the same kind (law or
    Verordnung) and their titles share a distinctive
    word ("Chemikaliengesetz, Fluorierte Treibhausgase-Gesetz ..." and
    "Bundesgesetz, mit dem das Chemikaliengesetz 1996 ... geändert werden").
    Measured on the live reply of 23 October 2026 against the store's 13 'me'
    drafts: their titles never match exactly."""
    if not me_closes or ris.get("closing_date") != me_closes:
        return False
    if draft_kind(me_title) != ris.get("doc_type"):
        return False                # a Verordnung is not the Gesetz it implements
    return bool(_stems(ris.get("title")) & _stems(me_title))


def settle_begut(conn, cc, entries):
    """Leave to 'me' (the Parliament's list, which the petitions layer and
    the countdown already show) a RIS draft that is the same draft."""
    try:
        me = conn.execute("SELECT title, closes FROM country_petitions WHERE cc = ? AND source = 'me'",
                          (cc,)).fetchall()
    except Exception:                                   # noqa: BLE001
        return entries
    return [e for e in entries if not any(same_draft(e, t, c) for t, c in me)]


def _fold(title):
    return " ".join(re.sub(r"[^\w]+", " ", (title or "").lower()).split())


SOURCES = (
    G.Source(code="me", name="Ministerialentwürfe in Begutachtung (mirrored)", mirror=mirror_me,
             url=PARL + "/Filter/api/filter/data/81"),
    G.Source(code="mr", name="Ministerrat papers (Bundeskanzleramt)", fetch=fetch_mr, url=MR_INDEX),
    G.Source(code="bka", name="Nachrichten der Bundesregierung (Bundeskanzleramt)", fetch=fetch_bka_news,
             url=BKA + "/bundeskanzleramt/nachrichten-der-bundesregierung.html"),
    G.Source(code="soz", name="Sozialministerium news", fetch=fetch_soz_news,
             url=SOZ + "/Services/Aktuelles.html"),
    # RIS (23 October 2026: RIS-IT Support / Cámara Unidad de Informática replies): its listing
    # is the record, so no page is text-read (and RIS documents are fetched
    # only through returned ContentUrls).
    G.Source(code="bgbl", name="Bundesgesetzblatt (RIS OGD, BgblAuth)", fetch=fetch_bgbl,
             url=R.API + "Bundesrecht?Applikation=BgblAuth", read_text=False, wants_conn=True),
    G.Source(code="begut", name="Begutachtungsentwürfe (RIS OGD, Begut)", fetch=fetch_begut,
             url=R.API + "Bundesrecht?Applikation=Begut", read_text=False, wants_conn=True,
             settle=settle_begut),
)
