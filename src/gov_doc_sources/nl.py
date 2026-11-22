"""The Netherlands: the government's letters to the Tweede Kamer, and the
Staatsblad (16 October 2026).

KAMERBRIEVEN ('kb'). Since 28 April 2026 most central government documents
appear only on open.overheid.nl (rijksoverheid.nl/documenten says so), whose
robots.txt refuses every crawler but Googlebot. The one complete, machine
readable stream of what ministers publish is the letters they send the
Tweede Kamer: Documents of Soort 'Brief regering' in the Tweede Kamer's Open
Data Portaal (gegevensmagazijn OData v4, documented, keyless, the source
tools/nl_rollcalls.py and tools/nl_chamber.py already read;
src/robots_guard.DOCUMENTED_APIS). Each has its subject (Onderwerp), date,
the signing minister or state secretary (DocumentActor 'Eerste
ondertekenaar', whose Functie names the ministry) and the Kamerstukdossier
it belongs to (its title is the summary classified with the subject).
Policy papers, evaluations, research reports and the government's answers
to the Kamer all arrive this way: 'publication', so the precision gate asks
tier 1. About 25 letters in ten days.

STAATSBLAD ('stb'). Acts and orders in council as made: the official
gazette on officielebekendmakingen.nl. Its search results are refused by
robots.txt (Disallow: /resultaten*, /zoeken/resultaat*), and KOOP's SRU
service (repository.overheid.nl/sru) and zoekservice.overheid.nl answer
`User-agent: * Disallow: /`. Allowed: the day's Staatsblad page
(www.officielebekendmakingen.nl/staatsblad, today's numbers) and each
publication's own page (zoek.officielebekendmakingen.nl/stb-YYYY-N.html),
whose Dublin Core meta tags carry the title, type (Wet, AMvB, Koninklijk
besluit), ministry and issue date. The numbers run in sequence through the
year, so the reader takes the highest number from the day's page (or, on a
day with none, probes from an estimate) and walks down, at most
STB_MAX_PAGES pages, until a publication is older than STB_LOOKBACK_DAYS
(once, on its first run, the whole gov docs window with pages in
proportion: src/gov_docs.py CATCH-UP, 21 October 2026). A Wet is a 'law', everything else a 'regulation'.

CONSULTATIONS AND DRAFT ORDERS FROM THE WETGEVINGSKALENDER ('ic', 'wgk'; 20
October 2026, branch gaps-europe). internetconsultatie.nl itself is
`Disallow: /`, but KOOP's bulk repository repository.officiele-
overheidspublicaties.nl (no robots.txt: 404, so no rules; the service is
described by its owner at /officielepublicaties/ and its daily event files in
KOOP's "Handleiding SRU 2.0" on data.overheid.nl) carries the
Wetgevingskalender: one XML fiche per law, order in council (AMvB) or
regulation in preparation, with its ministry, summary, phase, and dated
milestones, among them "Internetconsultatie (start)" and "(eind)" with the
consultation's internetconsultatie.nl number. A day's event file
(/wgk/_events/YYYY-MM-DD.xml, working days) names the fiches that changed;
each changed fiche of the last WGK_EVENT_DAYS days is read (at most
WGK_MAX_FICHES), so a consultation that opens, and its end when the fiche is
updated, are both seen. Each fiche with a consultation is a 'consultation'
(source 'ic': published its start, closing_date its end, the link the
internetconsultatie.nl page for people, never fetched); each AMvB still in
preparation is a 'regulation_draft' (source 'wgk'). HONEST LIMIT: the
Wetgevingskalender enters the consultation's END only once it has closed
(measured 20 October 2026: "(eind)" on 36 of the 41 sampled fiches that had
a start, none of the open ones), so an OPEN consultation has no closing date
here; the usual four weeks is policy, not data, and is never assumed.
Policy consultations outside the Wetgevingskalender are not seen.

VOORHANG ('vh', 20 October 2026). A draft order in council laid before the
Kamer is a Zaak in the Tweede Kamer's OData with `Grondslagvoorhang` (the
enabling provision) and `Termijn`, the voorhang DEADLINE, printed by the
Kamer (89 since April 2026, every one with its Termijn). Each government
letter's Zaak is a 'regulation_draft' with closing_date the Termijn;
src/secondary_leg_sources/nl.py turns it into a 'laid' step and a dated
'scrutiny_deadline' (Tweede Kamer). Treaties laid for approval are left out.

KOOP'S SRU SEARCH AND THE CONSULTATIONS FEED (22 October 2026: Chris,
'Action 2'). repository.overheid.nl and www.internetconsultatie.nl both
answer `User-agent: * Disallow: /`. We asked Logius (KOOP) in writing (weekly,
a few dozen requests at least 5 s apart, only the Staatsblad, the
Staatscourant, the Kamerstukken and the list of open consultations, with
attribution, no crawl) and they answered on 22 October 2026 (melding
KOOP26101236): the SRU API is public and may be queried in bulk, no
registration, a User-Agent is appreciated, about 100 requests a minute is
usual but may change, so back off on a 429; consultations are not in SRU but
in the RSS feed. src/robots_guard.PERMISSIONS records it for the SRU
endpoint (with its query) and the one feed only; docs/robots-runtime.md,
"Written permissions". What we keep to, below what they allow:
  * at most one request every SRU_INTERVAL (5) seconds to each host (the
    pace we promised), the shared client's identified User-Agent;
  * a refusal (429 included, after src/http's own retries, which wait for
    any Retry-After) closes the host for the run: the next SRU readers send
    nothing (src/http's breaker, close_host);
  * SRU_PAGE records a request (1,000, the service's page) and at most
    SRU_MAX_PAGES pages a publication a run: a weekly run is one page each
    (measured 22 October 2026, the week from 15 October: 14 Staatsblad,
    103 ministerial Staatscourant, 442 Kamerstukken records with their
    annexes), a catch-up of the 92-day window about a dozen in all;
  * the listing is the record: the documents themselves (/frbr/, still
    disallowed) are never fetched, and Staatscourant and Kamerstuk entries are
    not text-read (gov_docs Source.read_text=False).
Readers: the Staatsblad ('stb', SRU first; the page walk above is the
fallback when SRU fails, same doc ids); the Staatscourant ('stcrt', what
ministries publish: ministerial regulations, policy rules, other decisions
of general scope; permits, appointments and honours left out); the
Kamerstukken ('kst', both chambers; the government's letters to the Tweede
Kamer are left to 'kb', which names the signing minister; an unformatted
copy and its formatted one share the dossier-ondernummer id); and the open
consultations from the RSS feed ('icrss': title and link only, no dates, so
'published' is the day first seen; one the Wetgevingskalender already gave
under the same link is left to 'ic').

NOT READ (robots.txt): internetconsultatie.nl's own pages (the feed above
is the one exception), open.overheid.nl, repository.overheid.nl outside
/sru?, zoekservice.overheid.nl, linkeddata.overheid.nl, and data.overheid.nl's
CKAN API (/data/ disallowed). rijksoverheid.nl's news listing is rendered by
JavaScript and its news sitemap holds two days.
"""

from __future__ import annotations

import datetime
import html
import re

import urllib.parse
import xml.etree.ElementTree as ET

from src import gov_docs as G

CC = "nl"
ODATA = "https://gegevensmagazijn.tweedekamer.nl/OData/v4/2.0/Document"
KB_QUERY = ("?$filter=Soort eq 'Brief regering' and Verwijderd eq false and Datum ge {0}"
            "&$orderby=Datum desc&$select=Id,DocumentNummer,Onderwerp,Titel,Datum"
            "&$expand=DocumentActor($select=ActorNaam,Functie,Relatie),"
            "Kamerstukdossier($select=Nummer,Titel)")
KB_ITEM = "https://www.tweedekamer.nl/kamerstukken/brieven_regering/detail?id={0}&did={0}"
KB_MAX_PAGES = 10

STB_TODAY = "https://www.officielebekendmakingen.nl/staatsblad"
STB_ITEM = "https://zoek.officielebekendmakingen.nl/stb-{0}-{1}.html"
STB_MAX_PAGES = 40
STB_LOOKBACK_DAYS = 35
STB_PER_DAY = 1.12          # 322 numbers by 16 October 2026 (day 289)


# --- Kamerbrieven ---------------------------------------------------------------------

def _signer(actors):
    """The ministry, from the first signatory's Functie ('minister van Onderwijs,
    Cultuur en Wetenschap'); else the first Functie given."""
    actors = actors or []
    first = [a for a in actors if (a.get("Relatie") or "").lower().startswith("eerste")]
    for a in first + actors:
        if a.get("Functie"):
            return a["Functie"]
    return None


def parse_kamerbrieven(reply):
    out = []
    for r in reply.get("value") or []:
        num = r.get("DocumentNummer") or r.get("Id")
        title = r.get("Onderwerp") or r.get("Titel")
        if not num or not title:
            continue
        dossiers = [d for d in r.get("Kamerstukdossier") or [] if d.get("Titel")]
        summary = "; ".join("{0} ({1})".format(d["Titel"], d.get("Nummer")) for d in dossiers)
        out.append(G.entry("kb", num, title, "publication", body=_signer(r.get("DocumentActor")),
                           published=(r.get("Datum") or "")[:10], url=KB_ITEM.format(num),
                           summary=summary or None, status="Brief regering",
                           refs=[str(d.get("Nummer")) for d in dossiers if d.get("Nummer")]))
    return out


def kb_url(today):
    since = G.window_start(today)
    return (ODATA + KB_QUERY.format(since)).replace(" ", "%20").replace("'", "%27")


def fetch_kamerbrieven(client, today, log=print):
    url, out, pages, gaps = kb_url(today), [], 0, []
    while url and pages < KB_MAX_PAGES:
        try:
            reply = client.get_json(url, "nl-govdocs", "kb-{0}".format(pages))
        except Exception as exc:                        # noqa: BLE001
            gaps.append("Kamerbrieven page {0} unreadable: {1}".format(pages + 1, str(exc)[:160]))
            break
        out += parse_kamerbrieven(reply)
        pages += 1
        url = reply.get("@odata.nextLink")
    if url and pages >= KB_MAX_PAGES:
        gaps.append("Kamerbrieven: stopped after {0} pages".format(pages))
    return G.fetched(out, note="{0} letters from the government in the window ({1} page(s))"
                     .format(len(out), pages), gaps=gaps)


# --- the Wetgevingskalender (KOOP's bulk repository) -------------------------------------

WGK_EVENTS = "https://repository.officiele-overheidspublicaties.nl/wgk/_events/{0}.xml"
WGK_FICHE = "https://repository.officiele-overheidspublicaties.nl/wgk/{0}/1/xml/{0}.xml"
WGK_PUBLIC = "https://wetgevingskalender.overheid.nl/Regeling/{0}"    # for people; never fetched
IC_LINK = "https://www.internetconsultatie.nl/{0}"                     # for people; never fetched
WGK_EVENT_DAYS = 8             # the week since the last weekly run, and a day's overlap
WGK_MAX_FICHES = 200          # 161 changed in the 7 working days to 20 October 2026
WGK_SECONDS = 240             # the fiche reads stop starting after this (about 1 to 2.6 s each)
_DCT = "{http://purl.org/dc/terms/}"                 # ElementTree's Clark notation: names, never fetched
_WK = "{http://standaarden.overheid.nl/wk/terms/}"


def wgk_changed(events_xml):
    """The WGK ids a day's event file names."""
    return sorted(set(re.findall(r'itempath="(WGK\d+)/', events_xml or "")))


def _wtxt(el, path):
    x = el.find(path.replace("dcterms:", _DCT).replace("wk:", _WK))
    return (x.text or "").strip() if x is not None and x.text else None


def parse_wgk(xml_text):
    """One fiche -> {id, title, ministry, kind, status, phase, summary,
    opschrift, milestones [(phase, title, date)], ic_ref}; None if unparsable."""
    import xml.etree.ElementTree as ET
    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError:
        return None
    wid = _wtxt(root, ".//dcterms:identifier")
    if not wid:
        return None
    miles = []
    for fase in root.iter("fase"):
        for m in fase.iter("mijlpaal"):
            miles.append((fase.get("faseTitel"), _wtxt(m, "mijlpaalTitel"), _wtxt(m, "mijlpaalDatum")))
    ic_ref = None
    for p in root.iter(_DCT + "isPartOf"):
        mm = re.search(r"internetconsultatie\.nl/([\w-]+)", p.get("resourceIdentifier") or "")
        if mm:
            ic_ref = mm.group(1)
    return {"id": wid, "title": _wtxt(root, ".//dcterms:title"),
            "ministry": _wtxt(root, ".//dcterms:creator"), "kind": _wtxt(root, ".//wk:type"),
            "status": _wtxt(root, ".//wk:status"), "phase": _wtxt(root, ".//wk:actieveFase"),
            "summary": _wtxt(root, ".//samenvatting"), "opschrift": _wtxt(root, ".//opschrift"),
            "milestones": miles, "ic_ref": ic_ref}


def _milestone(f, prefix):
    for _fase, title, date in f["milestones"]:
        if title and title.lower().startswith(prefix.lower()):
            return date
    return None


def wgk_entries(f, today=None):
    """gov_docs entries of one fiche: its consultation ('ic') and, for an AMvB
    still in preparation, the draft ('wgk')."""
    out = []
    title = f["title"] or f["opschrift"]
    if not title:
        return out
    start = _milestone(f, "Internetconsultatie (start)")
    end = _milestone(f, "Internetconsultatie (eind)")
    if start:
        out.append(G.entry("ic", f["id"], title, "consultation", body=f["ministry"], published=start,
                           closing_date=end,
                           url=IC_LINK.format(f["ic_ref"]) if f["ic_ref"] else WGK_PUBLIC.format(f["id"]),
                           summary=f["summary"] or f["opschrift"],
                           status="Internetconsultatie ({0}){1}".format(
                               f["kind"] or "?", "" if end else "; closing date not yet in the Wetgevingskalender"),
                           refs=[f["id"]] + (["internetconsultatie:" + f["ic_ref"]] if f["ic_ref"] else [])))
    if ((f["kind"] or "").lower() in ("amvb", "rijksamvb") and (f["status"] or "").lower() == "lopend"
            and f["phase"] not in ("Bekendmaking", "Inwerkingtreding")):
        last = max((d for _a, _b, d in f["milestones"] if d and d <= (today or "9999")), default=None)
        out.append(G.entry("wgk", f["id"], title, "regulation_draft", body=f["ministry"], published=last,
                           closing_date=end if end and start else None, url=WGK_PUBLIC.format(f["id"]),
                           summary=f["summary"], status="Ontwerp-AMvB, fase {0}".format(f["phase"] or "?"),
                           refs=[f["id"]]))
    return out


def fetch_wetgevingskalender(client, today, log=print):
    day = datetime.date.fromisoformat(today)
    ids, gaps, days = [], [], 0
    for back in range(WGK_EVENT_DAYS):
        d = day - datetime.timedelta(days=back)
        if d.weekday() >= 5:
            continue
        try:
            got = client.get_text(WGK_EVENTS.format(d.isoformat()), "nl-govdocs", "wgk-events-" + d.isoformat(),
                                  archive=False)
        except Exception as exc:                        # noqa: BLE001
            if "404" not in str(exc):
                gaps.append("Wetgevingskalender events of {0}: {1}".format(d, str(exc)[:120]))
            continue
        days += 1
        ids += [i for i in wgk_changed(got) if i not in ids]
    import time
    out, read, moving = [], 0, 0
    started = time.monotonic()
    for wid in ids[:WGK_MAX_FICHES]:
        if time.monotonic() - started > WGK_SECONDS:
            log("  nl-govdocs-ic: time budget spent after {0} of {1} changed fiches; the rest next week".format(
                read, len(ids)))
            break
        try:
            f = parse_wgk(client.get_text(WGK_FICHE.format(wid), "nl-govdocs", "wgk-" + wid, archive=False))
        except Exception as exc:                        # noqa: BLE001
            if "404" in str(exc):
                # A fiche is replaced by deleting and re-adding it (the event
                # file shows Verwijderd then Toegevoegd): a 404 is a fiche
                # mid-replacement, read again when it next changes.
                moving += 1
                continue
            gaps.append("Wetgevingskalender fiche {0}: {1}".format(wid, str(exc)[:160]))
            continue
        read += 1
        if f:
            out += wgk_entries(f, today)
    if len(ids) > WGK_MAX_FICHES:
        log("  nl-govdocs-ic: {0} changed fiches, {1} read (cap); the rest next week".format(
            len(ids), WGK_MAX_FICHES))
    return G.fetched(out, note="Wetgevingskalender: {0} event file(s), {1} fiche(s) read{4}, {2} consultation(s), "
                               "{3} draft order(s)".format(days, read, sum(1 for e in out if e["source"] == "ic"),
                                                           sum(1 for e in out if e["source"] == "wgk"),
                                                           " ({0} mid-replacement)".format(moving) if moving else ""),
                     gaps=gaps)


# --- voorhang: the Tweede Kamer's Zaken with a Termijn ------------------------------------

VH_QUERY = ("https://gegevensmagazijn.tweedekamer.nl/OData/v4/2.0/Zaak?$filter=Grondslagvoorhang ne null "
            "and Verwijderd eq false and GestartOp ge {0}&$orderby=GestartOp desc"
            "&$expand=Document($select=DocumentNummer,Soort,Datum,Onderwerp),"
            "ZaakActor($select=ActorNaam,Functie,Relatie)")
VH_ITEM = "https://www.tweedekamer.nl/kamerstukken/detail?id={0}"


def parse_voorhang(reply):
    """regulation_draft entries, closing_date the Kamer's Termijn; treaties left out."""
    out = []
    for z in (reply or {}).get("value") or []:
        if z.get("Soort") != "Brief regering" or not z.get("Nummer"):
            continue
        docs = sorted(z.get("Document") or [], key=lambda d: d.get("Datum") or "")
        letter = next((d for d in docs if d.get("Soort") == "Brief regering"), docs[0] if docs else {})
        title = letter.get("Onderwerp") or z.get("Onderwerp") or z.get("Titel")
        signer = next((a.get("Functie") for a in z.get("ZaakActor") or []
                       if a.get("Relatie") == "Indiener" and a.get("Functie")), None)
        out.append(G.entry("vh", z["Nummer"], title, "regulation_draft", body=signer,
                           published=(z.get("GestartOp") or "")[:10] or None,
                           closing_date=(z.get("Termijn") or "")[:10] or None, url=VH_ITEM.format(z["Nummer"]),
                           summary=z.get("Titel"),
                           status="Voorhang: {0}{1}".format(z.get("Grondslagvoorhang"),
                                                            "; afgedaan" if z.get("Afgedaan") else ""),
                           refs=[d["DocumentNummer"] for d in docs if d.get("DocumentNummer")]))
    return out


def fetch_voorhang(client, today, log=print):
    url = VH_QUERY.format(G.window_start(today, 183)).replace(" ", "%20").replace("'", "%27")
    out, pages, gaps = [], 0, []
    while url and pages < KB_MAX_PAGES:
        try:
            reply = client.get_json(url, "nl-govdocs", "vh-{0}".format(pages), archive=False)
        except Exception as exc:                        # noqa: BLE001
            gaps.append("voorhang Zaken page {0} unreadable: {1}".format(pages + 1, str(exc)[:160]))
            break
        out += parse_voorhang(reply)
        pages += 1
        url = reply.get("@odata.nextLink")
    return G.fetched(out, note="{0} draft(s) laid for voorhang in six months, {1} with the term still open".format(
        len(out), sum(1 for e in out if (e["closing_date"] or "") >= today)), gaps=gaps)


# --- Staatsblad -----------------------------------------------------------------------

def stb_numbers(page, year):
    """The Staatsblad numbers of `year` listed on the day's page."""
    return sorted({int(n) for n in re.findall(r"stb-{0}-(\d+)\.html".format(year), page or "")})


def _meta(page, name):
    m = re.search(r'<meta name="{0}"[^>]*content="([^"]*)"'.format(re.escape(name)), page or "")
    return html.unescape(m.group(1)).strip() if m else None


def parse_stb(page, year, number):
    """One entry from a publication's own page; None when it has no title."""
    title = _meta(page, "DC.title")
    if not title:
        return None
    kind = None
    for m in re.finditer(r'<meta name="DC.type" data-scheme="([^"]*)" content="([^"]*)"', page):
        if m.group(1) == "OVERHEIDop.Staatsblad":
            kind = html.unescape(m.group(2))
    body = _meta(page, "DC.creator") or _meta(page, "DCTERMS.publisher")
    issued = _meta(page, "DCTERMS.issued") or _meta(page, "DCTERMS.available")
    dossier = _meta(page, "OVERHEIDop.behandeldDossier")
    category = _meta(page, "OVERHEID.category")
    doc_type = "law" if (kind or "").lower() in ("wet", "rijkswet") else "regulation"
    return G.entry("stb", "{0}-{1}".format(year, number), title, doc_type, body=body,
                   published=issued, url=STB_ITEM.format(year, number),
                   summary=category, status="Staatsblad {0}, {1} ({2})".format(year, number, kind or "?"),
                   refs=[dossier] if dossier else ())


def _stb_page(client, year, number):
    """The page, or None when the number does not exist (404)."""
    try:
        return client.get_text(STB_ITEM.format(year, number), "nl-govdocs",
                               "stb-{0}-{1}".format(year, number), archive=False)
    except Exception as exc:                            # noqa: BLE001
        if "404" in str(exc):
            return None
        raise


def fetch_staatsblad(client, today, log=print):
    """The Staatsblad from KOOP's SRU search (22 October 2026); the page walk
    when SRU fails, with the reason in the note."""
    got = fetch_staatsblad_sru(client, today, log)
    if not got.gaps:
        return got
    log("  nl-govdocs-stb: SRU failed ({0}); the page walk instead".format(got.gaps[0][:120]))
    walked = fetch_staatsblad_pages(client, today, log)
    return walked._replace(note="SRU failed ({0}); {1}".format(got.gaps[0][:120], walked.note or ""))


def fetch_staatsblad_pages(client, today, log=print):
    day = datetime.date.fromisoformat(today)
    year = day.year
    lookback = G.catch_up_days(STB_LOOKBACK_DAYS)
    stop = (day - datetime.timedelta(days=lookback)).isoformat()
    # a catch-up run (src/gov_docs.py CATCH-UP) gets pages in proportion
    budget = max(STB_MAX_PAGES, int(STB_MAX_PAGES * lookback / STB_LOOKBACK_DAYS))
    max_pages = budget
    pages = {}
    try:
        top_list = stb_numbers(client.get_text(STB_TODAY, "nl-govdocs", "stb-today"), year)
    except Exception as exc:                            # noqa: BLE001
        return G.fetched([], gaps=["Staatsblad day page unreadable: {0}".format(str(exc)[:160])])
    if top_list:
        top = top_list[-1]
    else:
        # No Staatsblad today (a weekend): probe from an estimate.
        guess = max(1, int(day.timetuple().tm_yday * STB_PER_DAY))
        page = _stb_page(client, year, guess)
        budget -= 1
        step = 1 if page is not None else -1
        top = guess if page is not None else None
        if page is not None:
            pages[guess] = page
        n = guess
        while budget > 0 and n > 1:
            n += step
            page = _stb_page(client, year, n)
            budget -= 1
            if step == 1:
                if page is None:
                    break
                pages[n], top = page, n
            elif page is not None:
                pages[n], top = page, n
                break
        if top is None:
            return G.fetched([], gaps=["Staatsblad: no publication of {0} found near number {1}"
                                       .format(year, guess)])
    out, n, missing = [], top, 0
    while n >= 1 and budget > 0:
        page = pages.get(n)
        if page is None:
            page = _stb_page(client, year, n)
            budget -= 1
        n -= 1
        if page is None:
            missing += 1
            continue
        e = parse_stb(page, year, n + 1)
        if e is None:
            missing += 1
            continue
        if e["published"] and e["published"] < stop:
            break
        out.append(e)
    else:
        if budget <= 0:
            log("  nl-govdocs-stb: page budget ({0}) spent at Staatsblad {1}, {2}".format(
                max_pages, year, n + 1))
    note = "Staatsblad {0}, {1} down to {2}: {3} publication(s){4}".format(
        year, top, n + 1, len(out), ", {0} number(s) missing".format(missing) if missing else "")
    return G.fetched(out, note=note)


# --- KOOP's SRU search and the consultations feed (22 October 2026) -------------------

SRU = "https://repository.overheid.nl/sru"
SRU_HOST = "repository.overheid.nl"
SRU_INTERVAL = 5.0        # seconds between requests to one host: what we promised Logius
SRU_PAGE = 1000
SRU_MAX_PAGES = 8         # a publication a run (a 92-day catch-up of Kamerstukken: about 6)
STCRT_LOOKBACK_DAYS = 10  # the week since the last weekly run, and a few days' overlap
KST_LOOKBACK_DAYS = 10
IC_RSS = "https://www.internetconsultatie.nl/rss/feed"
IC_HOST = "www.internetconsultatie.nl"
REFUSALS = (401, 403, 429)

# Staatscourant rubrieken left out: individual decisions, not rules or policy.
STCRT_SKIP = ("vergunning", "benoeming", "onderscheiding", "erfgoed", "cao-bepalingen",
              "ruimtelijk plan", "accountantsregister")
# ...and those filed as rules ('regulation'); the rest of a ministry's
# Staatscourant is 'publication' (precision gate: tier 1).
STCRT_RULES = ("voorschrift", "besluit van algemene strekking", "beleidsregel", "regeling",
               "mandaatbesluit")


def _local(tag):
    return tag.rsplit("}", 1)[-1]


def sru_url(cql, start=1, maximum=SRU_PAGE):
    return SRU + "?" + urllib.parse.urlencode(
        {"operation": "searchRetrieve", "version": "2.0", "query": cql,
         "startRecord": start, "maximumRecords": maximum}, quote_via=urllib.parse.quote)


def sru_query(publication, since, extra=""):
    return ("c.product-area==officielepublicaties and w.publicatienaam=={0}{1} and "
            "dt.available>={2}".format(publication, extra, since))


def parse_sru(xml_text):
    """(records, total, next_position) of one searchRetrieve answer. A record
    is a dict of its metadata by local name (lists where a name repeats:
    'indiener', 'dossiernummer'), plus 'url' (the preferred, human page) and
    the type's scheme as 'type_scheme'. A diagnostic raises ValueError."""
    root = ET.fromstring(xml_text)
    total, nxt, recs = 0, None, []
    for el in root:
        name = _local(el.tag)
        if name == "numberOfRecords":
            total = int((el.text or "0").strip() or 0)
        elif name == "nextRecordPosition":
            nxt = int((el.text or "").strip() or 0) or None
        elif name == "diagnostics":
            msg = " ".join((x.text or "").strip() for x in el.iter() if _local(x.tag) == "message")
            raise ValueError("SRU diagnostic: {0}".format(msg or "unknown"))
    for rec in root.iter():
        if _local(rec.tag) != "gzd":
            continue
        r = {"indiener": [], "dossiernummer": []}
        for x in rec.iter():
            name, value = _local(x.tag), (x.text or "").strip()
            if name in ("indiener", "dossiernummer"):
                if value:
                    r[name].append(value)
            elif name == "preferredUrl":
                r["url"] = value
            elif name == "type" and "type" not in r:
                r["type"], r["type_scheme"] = value, x.get("scheme")
            elif value and name not in r and name != "url" and len(x) == 0:
                r[name] = value
        if r.get("identifier"):
            recs.append(r)
    return recs, total, nxt


def _refused(client, exc):
    """Close KOOP's host for the run on a refusal (a 429 after src/http's own
    retries, a 401 or a 403): Logius asked us to back off."""
    from src.http import refusal_status
    status = refusal_status(exc)
    close = getattr(client, "close_host", None)
    if status in REFUSALS and callable(close):
        close(SRU_HOST, "answered HTTP {0}; Logius asks us to back off".format(status))
    return status


def sru_records(client, publication, since, slug, extra=""):
    """(records, total, gaps) of one publication since `since`, paged."""
    pace = getattr(client, "set_host_throttle", None)
    if callable(pace):
        pace(SRU_HOST, SRU_INTERVAL)
    out, total, start, gaps = [], 0, 1, []
    for page in range(SRU_MAX_PAGES):
        url = sru_url(sru_query(publication, since, extra), start)
        try:
            # XML asked for by name: the shared client's default Accept puts
            # JSON first, and the service then answers JSON.
            recs, total, nxt = parse_sru(client.get_text(url, "nl-govdocs", "{0}-{1}-{2}".format(
                slug, since, page + 1), headers={"Accept": "application/xml"}))
        except Exception as exc:                        # noqa: BLE001
            status = _refused(client, exc)
            gaps.append("SRU {0} page {1}{2}: {3}".format(
                publication, page + 1, " (HTTP {0})".format(status) if status else "",
                str(exc)[:160]))
            break
        out += recs
        if not nxt or not recs:
            break
        start = nxt
    else:
        if start and len(out) < total:
            gaps.append("SRU {0}: stopped after {1} pages, {2} of {3} records read".format(
                publication, SRU_MAX_PAGES, len(out), total))
    return out, total, gaps


def _since(today, days):
    return (datetime.date.fromisoformat(today) - datetime.timedelta(days=days)).isoformat()


def _num(identifier, prefix):
    """'stb-2026-319' -> '2026-319'."""
    return identifier[len(prefix) + 1:] if identifier.startswith(prefix + "-") else identifier


def stb_entry(r):
    if not r.get("identifier", "").startswith("stb-") or not r.get("title"):
        return None
    num = _num(r["identifier"], "stb")
    kind = r.get("type")
    doc_type = "law" if (kind or "").lower() in ("wet", "rijkswet") else "regulation"
    year, _, n = num.partition("-")
    refs = [x for x in (r.get("behandeldDossier"), r.get("ketenid")) if x]
    return G.entry("stb", num, r["title"], doc_type, body=r.get("creator") or r.get("publisher"),
                   published=r.get("issued") or r.get("available"),
                   url=r.get("url") or STB_ITEM.format(year, n), summary=r.get("subject"),
                   status="Staatsblad {0}, {1} ({2})".format(year, n, kind or "?"), refs=refs)


def fetch_staatsblad_sru(client, today, log=print):
    since = _since(today, G.catch_up_days(STB_LOOKBACK_DAYS))
    recs, total, gaps = sru_records(client, "Staatsblad", since, "sru-stb")
    out = [e for e in (stb_entry(r) for r in recs) if e]
    return G.fetched(out, note="Staatsblad from KOOP's SRU since {0}: {1} record(s), {2} entr(ies)".format(
        since, total, len(out)), gaps=gaps, answered=not gaps)


def stcrt_entry(r):
    ident = r.get("identifier", "")
    if not ident.startswith("stcrt-") or not r.get("title"):
        return None
    rubriek = (r.get("type") or "").strip()
    low = rubriek.lower()
    if any(k in low for k in STCRT_SKIP):
        return None
    doc_type = "regulation" if any(k in low for k in STCRT_RULES) and "interne" not in low \
        else "publication"
    num = _num(ident, "stcrt")
    return G.entry("stcrt", num, r["title"], doc_type, body=r.get("creator"),
                   published=r.get("issued") or r.get("available"),
                   url=r.get("url") or "https://zoek.officielebekendmakingen.nl/{0}.html".format(ident),
                   summary=r.get("subject"), status="Staatscourant {0} ({1})".format(
                       num.replace("-", ", ", 1), rubriek or "?"))


def fetch_staatscourant(client, today, log=print):
    since = _since(today, G.catch_up_days(STCRT_LOOKBACK_DAYS))
    recs, total, gaps = sru_records(client, "Staatscourant", since, "sru-stcrt",
                                    extra=" and w.organisatietype==ministerie")
    out = [e for e in (stcrt_entry(r) for r in recs) if e]
    return G.fetched(out, note="Staatscourant (ministries) from KOOP's SRU since {0}: {1} record(s), "
                               "{2} kept as rules or publications".format(since, total, len(out)),
                     gaps=gaps, answered=not gaps)


def kst_entry(r):
    ident = r.get("identifier", "")
    if not ident.startswith("kst-") or not r.get("title"):
        return None                                   # annexes ('blg-') are not Kamerstukken
    sub = r.get("subrubriek") or ""
    house = r.get("creator") or ""
    if sub == "Brief regering" and house.startswith("Tweede Kamer"):
        return None                                   # 'kb' has them, with the signing minister
    dossiers = r.get("dossiernummer") or []
    onder = r.get("ondernummer")
    num = "{0}-{1}".format(dossiers[0], onder) if dossiers and onder else _num(ident, "kst")
    return G.entry("kst", num, r["title"], "publication", body=house or None,
                   published=r.get("issued") or r.get("date") or r.get("available"),
                   url=r.get("url") or "https://zoek.officielebekendmakingen.nl/{0}.html".format(ident),
                   summary="; ".join(x for x in (r.get("dossiertitel"),
                                                 ", ".join(r.get("indiener") or [])) if x) or None,
                   status="Kamerstuk {0}{1}".format(num, " ({0})".format(sub) if sub else ""),
                   refs=dossiers)


def fetch_kamerstukken(client, today, log=print):
    since = _since(today, G.catch_up_days(KST_LOOKBACK_DAYS))
    recs, total, gaps = sru_records(client, "Kamerstuk", since, "sru-kst")
    seen, out = set(), []
    for e in (kst_entry(r) for r in recs):
        if e and e["doc_id"] not in seen:
            seen.add(e["doc_id"])
            out.append(e)
    return G.fetched(out, note="Kamerstukken from KOOP's SRU since {0}: {1} record(s) with annexes, "
                               "{2} Kamerstuk(ken)".format(since, total, len(out)),
                     gaps=gaps, answered=not gaps)


def parse_ic_rss(xml_text):
    """[(slug, title, link)] of the feed's items."""
    root = ET.fromstring(xml_text)
    out = []
    for item in root.iter("item"):
        link = (item.findtext("link") or "").strip()
        title = (item.findtext("title") or item.findtext("guid") or "").strip()
        m = re.match(r"https://www\.internetconsultatie\.nl/([^/?#]+)/?$", link)
        if m and title:
            out.append((m.group(1), title, link))
    return out


def fetch_ic_rss(client, today, log=print):
    pace = getattr(client, "set_host_throttle", None)
    if callable(pace):
        pace(IC_HOST, SRU_INTERVAL)
    try:
        items = parse_ic_rss(client.get_text(IC_RSS, "nl-govdocs", "icrss-" + today))
    except Exception as exc:                            # noqa: BLE001
        return G.fetched([], gaps=["internetconsultatie RSS feed: {0}".format(str(exc)[:160])])
    out = [G.entry("icrss", slug, title, "consultation", published=today, url=link,
                   status="Open on internetconsultatie.nl (its RSS feed; no dates given)",
                   refs=["internetconsultatie:" + slug]) for slug, title, link in items]
    return G.fetched(out, note="{0} open consultation(s) in internetconsultatie.nl's RSS feed".format(
        len(out)), answered=True)


def _ic_url(url):
    return (url or "").strip().rstrip("/").lower()


def settle_ic_rss(conn, cc, entries):
    """Drop a feed entry whose consultation the Wetgevingskalender already gave
    ('ic', same internetconsultatie.nl link); keep each one's first-seen day as
    its date (the feed has none)."""
    known = {_ic_url(r[0]) for r in conn.execute(
        "SELECT url FROM gov_docs WHERE cc=? AND source='ic' AND url IS NOT NULL", (cc,))}
    out = []
    for e in entries:
        if _ic_url(e["url"]) in known:
            continue
        row = conn.execute("SELECT first_seen FROM gov_docs WHERE cc=? AND doc_id=?",
                           (cc, e["doc_id"])).fetchone()
        out.append(dict(e, published=row[0]) if row and row[0] else e)
    return out


SOURCES = (
    G.Source(code="kb", name="Kamerbrieven (letters from the government to the Tweede Kamer)",
             url=ODATA, fetch=fetch_kamerbrieven),
    G.Source(code="stb", name="Staatsblad (acts and orders in council; KOOP's SRU, the day's page as fallback)",
             url=STB_TODAY,
             fetch=fetch_staatsblad, catch_up=True),
    G.Source(code="ic", name="Internet consultations and draft orders in council (the Wetgevingskalender, "
                             "KOOP's repository)", url=WGK_EVENTS.format("YYYY-MM-DD"),
             fetch=fetch_wetgevingskalender),
    G.Source(code="vh", name="Draft orders in council laid for voorhang, with the Kamer's term (Tweede Kamer OData)",
             url="https://gegevensmagazijn.tweedekamer.nl/OData/v4/2.0/Zaak", fetch=fetch_voorhang),
    # 22 October 2026 (Chris, 'Action 2'): KOOP's SRU and the consultations
    # feed under Logius's written permission (module docstring). 'icrss'
    # after 'ic', so a consultation the Wetgevingskalender gave is not twice.
    G.Source(code="stcrt", name="Staatscourant: ministries' regulations and decisions (KOOP's SRU)",
             url=SRU, fetch=fetch_staatscourant, catch_up=True, read_text=False),
    G.Source(code="kst", name="Kamerstukken of both chambers (KOOP's SRU)", url=SRU,
             fetch=fetch_kamerstukken, catch_up=True, read_text=False),
    G.Source(code="icrss", name="Open consultations (internetconsultatie.nl's RSS feed)", url=IC_RSS,
             fetch=fetch_ic_rss, settle=settle_ic_rss),
)
