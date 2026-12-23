"""robots.txt checked at RUN time, for collectors that do not run inside
src/prov_fetch.Context.

The regional collectors added on 12 October 2026 (tools/es_regions.py,
tools/pe_regions.py, tools/it_regions.py) read each site's robots.txt when
they were built, and then fetched on every run without asking again: a site
that later disallowed us would have gone on being crawled. This wraps their
HttpClient so every request asks robots.txt first, read once per host per
run, with the provinces' reader and rules (src/prov_fetch.Context):

  * both readers must allow the URL: Robots (the RFC 9309 matcher) and
    star_rules (every '*' group, literal paths);
  * a robots.txt answering 4xx means no rules; a 5xx or no answer at all
    means "unreachable", read as Disallow: / for the whole host (RFC 9309
    2.3.1; #142). Since 22 October 2026 a 429 is "back off": Disallow: /
    for this run, no retry, no cached copy. A 401 or 403 stays "no rules"
    (RFC 9309); a host that then refuses three real requests in a row (the
    House of Commons' hosts, 21 October) is closed by src/http's breaker. The read is patient (src/prov_fetch.read_robots, 12
    October 2026): 45 s per attempt, timeouts and dropped connections
    retried (3 attempts), a 5xx retried once, at most 150 s per host and
    never past a budget passed in, and a copy read in the last 24 hours
    (data/robots-cache/) stands in for an unreachable host. A host whose
    robots.txt has been unreachable for 30 days or more is read as
    unavailable, no rules (RFC 9309 2.3.1.4; 13 November 2026, Chris: the
    first failing day is kept in data/robots-unreachable.json);
  * a Crawl-delay larger than the client's throttle raises THAT host's
    interval (HttpClient.set_host_throttle never lowers one already set, so a
    collector's own per-host delay stands).

REDIRECTS (13 October 2026): every hop of a redirect chain is asked too,
before it is requested (src/http._RedirectHandler; the guard is registered
by Context.__init__). A refused hop raises RobotsRefused with "robots.txt
disallows <hop> (redirected from <first url>)". Found when docs.un.org began
redirecting to documents.un.org/api/..., which documents.un.org/robots.txt
disallows.

A refused request raises RobotsRefused, a FetchError, so the collectors'
existing `except FetchError` paths turn it into a [gap] line and a gaps row
and move on: never fatal, never a silent skip. `host_skipped` is True when
the whole host is refused (robots.txt unreachable), so a collector looping
over one host's pages can stop asking it.

12 October 2026 (additive, "only the scrapers"): the other collectors
listed in #144 wrap their client with `guard()`, which is GuardedClient with
`exempt=DOCUMENTED_APIS`. A URL under one of those prefixes is an official,
documented machine API or open-data endpoint meant for programs (the Sejm
API, Tweede Kamer OData, congress.gov ...): it is fetched exactly as before,
with no robots.txt read. Every other URL (parliament web pages, PDF
listings, search pages, a website's RSS, an undocumented JSON backend behind
a website) asks robots.txt first. The classification, collector by collector,
is docs/robots-runtime.md. GuardedClient's default (exempt nothing) is what
the regional collectors of #144 use, unchanged.

WRITTEN PERMISSIONS (13 October 2026). A host whose robots.txt refuses us
can still answer a written request from its owner. PERMISSIONS records each
such permission: the URL prefixes it covers (host and path, as narrow as the
datasets we read), who granted it, when, the condition in the grantor's own
words and where it is documented (docs/robots-runtime.md, "Written
permissions"). A URL under one of those prefixes is fetched with no
robots.txt read, by every GuardedClient (with or without the DOCUMENTED_APIS
exemption) and by probe_refusal; every other URL on the same host is still
asked. A permission is never inferred: only a prefix listed here skips the
check.

OWNER SCOPES (21 October 2026). The other way round: OWNER_SCOPES records a
host whose owner has told us in writing which of its paths programs may read
(www.nrsr.sk: /opendata/ only, the Kancelária NR SR, 21 October 2026). Any
other URL on that host is refused before it is requested, robots.txt
unasked, by every GuardedClient (GuardedClient.check, allowed and
scope_refusal), on every redirect hop and by probe_refusal; no documented
API and no written permission overrides it. The refusal is a RobotsRefused,
so collectors record it as a gap as they do any other.
"""

from __future__ import annotations

import urllib.request
from urllib.parse import urlsplit

from src.http import FetchError, RobotsRefused  # noqa: F401 (re-exported)
from src.prov_fetch import Context, obey_robots


# URL prefixes of documented machine APIs and open-data endpoints, exempt
# from the run-time robots.txt check under guard(). A prefix names a host and
# a path, so a website host that also serves an API (www.nrsr.sk/opendata/)
# exempts only the API paths. docs/robots-runtime.md says why each is here.
DOCUMENTED_APIS = (
    # Poland, Netherlands, Switzerland, EU
    "https://api.sejm.gov.pl/",
    "https://gegevensmagazijn.tweedekamer.nl/OData/",
    "https://ws.parlament.ch/odata.svc/",
    # Austria: the Parliament's documented Open Data filter API (the
    # gegenstand/person pages on the same host are web pages: checked)
    "https://www.parlament.gv.at/Filter/api/",
    "https://fedlex.data.admin.ch/sparqlendpoint",
    "https://data.europarl.europa.eu/api/",
    # France: the Assemblee's open-data repository (bulk zips) and the
    # Senat's open-data files
    "https://data.assemblee-nationale.fr/static/openData/",
    "https://data.senat.fr/data/",
    "https://www.hatvp.fr/livraison/",
    # Italy: the two chambers' SPARQL endpoints and the Openpolis API
    "https://dati.camera.it/sparql",
    "https://dati.senato.it/sparql",
    "https://service.opdm.openpolis.io/api-openparlamento/",
    # Slovakia: the National Council's open-data files
    "https://www.nrsr.sk/opendata/",
    # Brazil: Camara Dados Abertos (API and bulk files), Senado Dados Abertos
    "https://dadosabertos.camara.leg.br/",
    "https://legis.senado.leg.br/dadosabertos/",
    # Argentina HCDN CKAN, Colombia Socrata (datos.gov.co), Chile
    "https://datos.hcdn.gob.ar/api/",
    "https://www.datos.gov.co/resource/",
    "https://opendata.camara.cl/camaradiputados/WServices/",
    "https://tramitacion.senado.cl/wspublico/",
    # Uruguay: the Camara's datos abiertos JSON files (DA*.json); the PDFs
    # beside them are documents: checked
    "https://documentos.diputados.gub.uy/docs/DA",
    "https://datos.bcn.cl/sparql",
    # Ireland
    "https://api.oireachtas.ie/",
    "https://data.oireachtas.ie/",
    # Canada: openparliament.ca's documented JSON API, the House fallback
    # (Chris, 22 October 2026: "Treat it as a documented API"). Its
    # robots.txt reads "Disallow: /" for every agent; its API page invites
    # programs (version header, contact in the User-Agent, a rate limit),
    # and Chris chose this listing over asking for written permission.
    "https://api.openparliament.ca/",
    # Members' posts on X and Facebook, one post at a time by its link
    # (tools/social_posts.py; Chris, 22 November 2026: "Approve both
    # oEmbeds"). Both are the platforms' official, documented embedding
    # APIs; their hosts' robots.txt refuse every other path. X's undocumented
    # syndication feed (cdn.syndication.twimg.com) is NOT listed.
    "https://publish.twitter.com/oembed?",
    "https://publish.x.com/oembed?",              # where it redirects
    "https://graph.facebook.com/v22.0/oembed_post?",
    # Meta's Ad Library API (tools/mp_ads.py; Chris, 22 November 2026: "Add
    # in 5"): official and documented, read with his own token.
    "https://graph.facebook.com/v22.0/ads_archive?",
    # postcodes.io's bulk lookup (tools/pressure_map.py; Chris, 22 November
    # 2026: "build 1"): an open, documented, keyless API over ONS open data.
    # Only bare postcodes are sent, each once; nothing in the reply is kept
    # but the count per constituency.
    "https://api.postcodes.io/postcodes",
    # United States
    "https://api.congress.gov/",
    "https://api.govinfo.gov/",
    "https://www.govinfo.gov/bulkdata/",
    "https://www.federalregister.gov/api/",
    "https://v3.openstates.org/",
    "https://data.openstates.org/",
    "https://unitedstates.github.io/congress-legislators/",
    # Members' election ad spend (src/ad_spend.py, 24 November 2026): Google's
    # political ads transparency report, published as open data (the bundle's
    # own README), and the FEC's bulk candidate-committee linkage files.
    "https://storage.googleapis.com/political-csv/",
    "https://api.open.fec.gov/v1/",
    # Ireland's Register of Lobbying (src/lobbying.py, 24 November 2026): the
    # public API behind lobbying.ie's own search page; no robots.txt (404).
    "https://api.lobbying.ie/api/",
    "https://www.fec.gov/files/bulk-downloads/",
    # US states, alternative sources (13 October 2026): LegiScan's documented
    # Pull API (keyed; legiscan.com itself sits behind a Cloudflare challenge
    # we never bypass). Kansas KLISS and California's leginfo downloads are
    # NOT listed: robots.txt is asked for them every run. The Texas FTP (no
    # robots.txt exists for FTP) is exempted in tools/us_states_direct.py.
    "https://api.legiscan.com/",
    # Australia
    "https://api.prod.legislation.gov.au/",
    "https://handbookapi.aph.gov.au/api/",
    "https://data.openaustralia.org.au/",
    # Belgium's regional parliaments (tools/be_regions.py, 13 October 2026):
    # the Flemish Parliament's open-data web services (the search route
    # ws.vlpar.be/api/search/ behind its website is not listed: checked), and
    # the Walloon Parliament's documented Open Data (JSON/CSV, /opendata/)
    "https://ws.vlpar.be/e/opendata/",
    "https://www.parlement-wallonie.be/opendata/",
    # Hungary: the Országgyűlés's W-API (20 October 2026, tools/hu_rollcalls.py,
    # src/hu_wapi.py). A documented, keyed machine API: the Office of the
    # National Assembly (Országgyűlés Hivatala) registered this project,
    # exempted the Mac Mini's IP from the CAPTCHA in front of www.parlament.hu
    # on 14 October 2026 and issued the access code on 20 October 2026
    # (docs/robots-runtime.md, "Hungary's W-API"). Only the API's path: the
    # papers' PDFs and pages on the same host still ask robots.txt.
    "https://www.parlament.hu/cgi-bin/web-api-pub/",
    # Wikidata, GitHub (our own repository, and since 12 October 2026 the
    # Italian Senate's AkomaNtosoBulkData repository read by
    # tools/it_senato_amendments.py: the git trees API and raw files;
    # github.com's robots.txt sends programs to the API, and both hosts
    # answer 404 for robots.txt), our own partner site
    "https://query.wikidata.org/sparql",
    # Wikimedia Commons' MediaWiki Action API, for the licence, author and
    # thumbnail of a member's photo (22 October 2026: Chris, 'Build all 4':
    # "read the licence from Commons API extmetadata"; src/member_photos.py,
    # Canada's House of Commons). The API is documented for programs
    # (mediawiki.org API:Main_page, API:Etiquette: maxlag, a User-Agent with a
    # contact, requests in series); commons.wikimedia.org/robots.txt disallows
    # /w/ to crawlers of rendered pages. Only api.php: the file pages and the
    # images (upload/thumb.wikimedia.org) still ask robots.txt.
    "https://commons.wikimedia.org/w/api.php",
    # The Dutch Wikipedia's Action API, for the Belgian Senate's roster (28
    # October 2026: Chris, "Store senators, cards and portraits";
    # tools/be_senators.py): www.senate.be puts every request behind a
    # Cloudflare challenge. The same documented API and etiquette as Commons
    # above; nl.wikipedia.org/robots.txt disallows /w/ to crawlers of rendered
    # pages. Only api.php.
    "https://nl.wikipedia.org/w/api.php",
    # The English Wikipedia's Action API, for riding results before 2004 (28
    # October 2026: Chris approved Wikipedia for them; tools/pull_ca_wiki_history.py).
    # The same documented API and etiquette; only api.php.
    "https://en.wikipedia.org/w/api.php",
    # The Spanish Wikipedia's Action API, for Spain's regional deputies and their parties (4 December
    # 2026: Chris's standing rule, fill every gap the data allows; tools/esr_members.py), where a
    # parliament's own list is blocked or script-built. The same documented API and etiquette; only api.php.
    "https://es.wikipedia.org/w/api.php",
    "https://api.github.com/",
    "https://raw.githubusercontent.com/",
    "https://parliamentary-monitor.vercel.app/",
    "https://parl-monitor-partner.vercel.app/",          # the old address, now a redirect (19 October 2026)
)


class Permission:
    """One written permission to fetch what a host's robots.txt refuses."""

    __slots__ = ("prefixes", "granted_by", "date", "condition", "docs", "asks_robots")

    def __init__(self, prefixes, granted_by, date, condition, docs, asks_robots=False):
        self.prefixes = tuple(prefixes)
        self.granted_by = granted_by
        self.date = date
        self.condition = condition
        self.docs = docs
        # True: the owner granted access by changing robots.txt itself, so the
        # record is kept but robots.txt is still asked (and obeyed) every run.
        self.asks_robots = asks_robots

    def covers(self, url):
        return any(url.startswith(p) for p in self.prefixes)

    def __repr__(self):
        return "Permission({0}, {1})".format(self.granted_by, self.date)


_ODS_BS = "https://data.bs.ch/api/explore/v2.1/catalog/datasets/"
_ODS_TG = "https://data.tg.ch/api/explore/v2.1/catalog/datasets/"
_ODS_BL = "https://data.bl.ch/api/explore/v2.1/catalog/datasets/"

# Written permissions, dated. All three portals are Opendatasoft instances
# whose robots.txt disallows /api/ to every agent but Googlebot; each owner
# wrote that our targeted API use is welcome. Only the parliament datasets
# tools/ch_cantons.py reads are listed (records and exports, dataset by
# dataset); the rest of each portal's API is still asked.
PERMISSIONS = (
    Permission(
        tuple(_ODS_BS + d + "/" for d in ("100311", "100313", "100314", "100186")),
        "Basel-Stadt: Orhan Saeedi, Statistisches Amt Basel-Stadt (data.bs.ch)",
        "2026-10-13",
        "\"Sie können sehr gerne die API benutzen unter Einhaltung der Lizenz. Das "
        "heisst sie müssen die Datenquelle irgendwie verlinken.\" If the API is slow, "
        "download in batches.",
        "docs/robots-runtime.md#written-permissions"),
    Permission(
        tuple(_ODS_TG + d + "/" for d in ("sk-stat-140", "sk-stat-141", "sk-stat-136",
                                          "sk-stat-139")),
        "Thurgau: Felix Lorenz, Amt für Daten und Statistik (ogd@tg.ch, data.tg.ch)",
        "2026-10-13",
        "robots.txt is aimed at crawlers indexing the whole portal; targeted API "
        "retrieval of individual datasets is explicitly intended. "
        "CitizenGO-ParlMonitor/1.0 may retrieve the Grosser Rat datasets about weekly "
        "via the API; the licence allows commercial and non-commercial use.",
        "docs/robots-runtime.md#written-permissions"),
    Permission(
        tuple(_ODS_BL + d + "/" for d in ("13090", "13140", "13130", "13080")),
        "Basel-Landschaft: Johannes Hool, Statistisches Amt / Office for Data and Statistics "
        "(data.bl.ch)",
        "2026-10-13",
        "CitizenGO-ParlMonitor/1.0 is authorised to retrieve the Landrat's open data, voting "
        "results included, through the data.bl.ch API; large-scale retrieval is fine. The "
        "robots.txt /api/ rule targets generic crawlers; requests to specific, deliberately "
        "selected dataset endpoints count as API-client usage and it does not apply to them. "
        "No robots.txt change is needed: the email is the confirmation.",
        "docs/robots-runtime.md#written-permissions"),
    # abgeordnetenwatch.de (16 October 2026): its robots.txt disallows
    # /api/v2/ to every agent; the Product Owner wrote that the rule targets
    # general crawlers and search engines, not targeted API queries. Unlike
    # the Opendatasoft portals the API has no datasets: the permission names
    # the uses (votes, MP profiles, daily vote briefs) and the API prefix;
    # the website's own pages are still asked.
    Permission(
        ("https://www.abgeordnetenwatch.de/api/v2/",),
        "abgeordnetenwatch.de: Till Wolschina, Product Owner, abgeordnetenwatch | "
        "Parlamentwatch e.V. (wolschina@abgeordnetenwatch.de)",
        "2026-10-16",
        "The robots.txt Disallow /api/v2/ targets general crawlers and search engines and is "
        "not a ban on targeted automated API queries. CitizenGO-ParlMonitor/1.0 may use the "
        "API as described: weekly votes of the Bundestag and the Landtage, MP profiles, daily "
        "vote briefs. Conditions: technical limit 30 requests per minute per IP; fair use at "
        "most 1 request per second; larger pulls preferably between 22:00 and 06:00; on HTTP "
        "429, throttle and retry after a short wait. (Paraphrased.)",
        "docs/robots-runtime.md#written-permissions"),
    # Recorded, never a skip: ALMG granted access by rewriting robots.txt,
    # which still disallows paging and sorting (p=, tp=, ord=, ordenacao=).
    Permission(
        ("https://dadosabertos.almg.gov.br/api/v2/",),
        "ALMG Centro de Atendimento ao Cidadão (protocolo 126599)",
        "2026-10-14",
        "At our written request ALMG changed dadosabertos.almg.gov.br/robots.txt to allow "
        "/documentacao/, /api/ajuda/ and /api/v2/. On 10 November 2026 it also lifted the "
        "Disallow lines for paging and sorting (p=, tp=, ord=, ordenacao=) and asked us to "
        "page, one request at a time at least 1.5 s apart.",
        "docs/robots-runtime.md#written-permissions",
        asks_robots=True),
    # Logius (KOOP), 22 October 2026 (Chris, 'Action 2'), melding KOOP26101236:
    # repository.overheid.nl and www.internetconsultatie.nl answer
    # `User-agent: * Disallow: /`; KOOP wrote that the SRU API is public and
    # may be queried in bulk, and that open consultations are in the RSS
    # feed. Only the SRU endpoint (with its query string) and the one feed
    # are listed: the repository's /frbr/ files and every internetconsultatie
    # page are still asked, and refused.
    Permission(
        ("https://repository.overheid.nl/sru?", "https://www.internetconsultatie.nl/rss/feed"),
        "Logius (KOOP), Ministry of the Interior and Kingdom Relations "
        "(meldingen.publicatie@logius.nl, melding KOOP26101236)",
        "2026-10-22",
        "\"De SRU API is openbaar beschikbaar en bevragen in bulk is toegestaan. Er is geen "
        "registratie, een User-Agent meegeven wordt gewaardeerd. Een gangbare frequentie is "
        "100 verzoeken/minuut, maar deze limieten kunnen veranderen; daarom de vraag om af te "
        "houden bij het ontvangen van een 429-respons.\" \"Consultaties die via Internet "
        "Consultatie worden gepubliceerd zijn niet via SRU opvraagbaar. Via "
        "https://www.internetconsultatie.nl/rss/feed zijn deze wel in een RSS feed "
        "opvraagbaar.\" (User-Agent appreciated; about 100 requests a minute is typical; "
        "back off on a 429.)",
        "docs/robots-runtime.md#written-permissions"),
    # Austria, RIS (23 October 2026: RIS-IT Support / Cámara Unidad de Informática replies).
    # RIS-IT Support (Bundeskanzleramt) answered our request of 16 October:
    # the OGD RIS API (JSON) and OGD RIS SERVICE (XML) are public, no
    # registration, and robots.txt was revised so our application may read
    # them. Narrow prefixes: the API controllers we read, the SOAP service,
    # and the documents host's /Dokumente/ (fetched only through a ContentUrl
    # a reply returned). Every condition is enforced in src/ris_ogd.RisClient,
    # whatever this guard says: the window, the 2 s gap, one connection, the
    # Mini only, the cap. www.ris.bka.gv.at (the website) is not covered.
    Permission(
        tuple("https://data.bka.gv.at/ris/api/v2.6/" + c for c in
              ("Bundesrecht", "History", "Judikatur", "Landesrecht"))
        + ("https://data.bka.gv.at/ris/ogd/v2.6/ogdrisservice.asmx",
           "https://ogd.ris.bka.gv.at/Dokumente/"),
        "Austria RIS: RIS-IT Support, Bundeskanzleramt (ris.it@bka.gv.at)",
        "2026-10-23",
        "\"Höchstens 0,5 Requests pro Sekunde (d.h. eine Pause von mindestens zwei Sekunden "
        "zwischen den Abfragen); keine parallelen Verbindungen; Durchführung der Abfragen nur "
        "außerhalb der Bürozeiten (d.h. zwischen 20:00 und 05:00 Uhr; Sommerzeit: UTC+2, "
        "Winterzeit: UTC+1) oder an Wochenenden bzw. österreichischen Feiertagen\". No bulk "
        "downloads; the History query for changes; documents only via the ContentUrl addresses "
        "the API returns (ogd.ris.bka.gv.at/Dokumente/...). \"Unsere robots.txt wurde überarbeitet, "
        "sodass ein Zugriff durch Ihre Anwendung nun möglich sein sollte.\" On 23 October 2026 "
        "(Chris approved) we sent RIS-IT Support our address (31.51.160.254, the Mac Mini) and "
        "User-Agent and confirmed all of these rules, for a weekly read of the "
        "Bundesgesetzblatt and the Begutachtungsentwürfe with attribution (CC BY 4.0). "
        "Enforced in src/ris_ogd.py.",
        "docs/robots-runtime.md#written-permissions"),
    # Slovakia, Parlament SR's speeches API (16 November 2026). Kristián Zgibor,
    # founder of parlamentsr.sk (Civis Actum), answered our request of 15
    # November with a key for his app's speeches function on base44.app. The
    # one endpoint only; the 200-a-week cap is enforced in tools/sk_parlamentsr.py.
    # On 16 November he added a read-only export function for the whole
    # archive (date filters, updated_since, no weekly limit), read by
    # tools/sk_parlamentsr_export.py.
    Permission(
        ("https://parlamentny-monitor-d6d7f53f.base44.app/functions/speechesApi",
         "https://parlamentny-monitor-d6d7f53f.base44.app/functions/speechesExport"),
        "Slovakia Parlament SR: Kristián Zgibor, founder of parlamentsr.sk (Civis Actum)",
        "2026-11-16",
        "\"Regarding your request, you are welcome to reuse the speech transcripts through the "
        "following API, with a limit of 200 records per week\" (key sent by email, kept in "
        "~/runner/env as SK_PARLAMENTSR_KEY). We confirmed the limit and the credit "
        "\"Parlament SR, Civis Actum\" on every speech the same day (Chris approved). "
        "Export (16 November 2026): \"I have now implemented a separate read-only export API "
        "specifically designed for accessing the full historical archive, rather than relying "
        "on the original API with its 200-record weekly limit\"; he suggested a one-off "
        "9th-term export then updated_since syncs. Thanked and confirmed 17 November 2026.",
        "docs/robots-runtime.md#written-permissions"),
)


# OWNER SCOPES (21 October 2026). The reverse of a written permission: a host
# whose owner has said in writing which part of it programs may read. Every
# other URL on the host is refused before any request, whatever robots.txt
# says (www.nrsr.sk's robots.txt of 21 October names AI crawlers only, so it
# would let us through), by every GuardedClient, on every redirect hop and in
# probe_refusal. Nothing overrides a scope: not DOCUMENTED_APIS, not a
# PERMISSION. Found on the Mini's Slovak weekly of 21 October 2026, which,
# a day after the Kancelária NR SR put its site behind a BunkerWeb bot check
# and on the day its ICT director allowed programs the open data only,
# asked for 792 vote pages under /web/ and got the bot check's page back
# each time ("page carried no positions").
class Scope:
    """The paths of a host its owner lets programs read; nothing else."""

    __slots__ = ("hosts", "paths", "granted_by", "date", "condition", "docs")

    def __init__(self, hosts, paths, granted_by, date, condition, docs):
        self.hosts = tuple(h.lower() for h in hosts)
        self.paths = tuple(paths)
        self.granted_by = granted_by
        self.date = date
        self.condition = condition
        self.docs = docs

    def governs(self, url):
        return (urlsplit(url).hostname or "").lower() in self.hosts

    def admits(self, url):
        return any((urlsplit(url).path or "/").startswith(p) for p in self.paths)

    def __repr__(self):
        return "Scope({0}, {1})".format(self.hosts[0], self.date)


OWNER_SCOPES = (
    # Slovakia: since 20 October 2026 www.nrsr.sk answers programs with a
    # BunkerWeb bot check. On 21 October 2026 Radim Fajkus, the Kancelária
    # NR SR's ICT director, wrote that automated access would be permitted to
    # the /opendata/ section only. Any scheme (the site sends some https URLs
    # to plain http). On 14 December 2026 (KNR-REINF-5875/2026) the Kancelária
    # refused any automated reading of its web pages, even slow, with no
    # exceptions, and pointed to the open data: tv.nrsr.sk (its video archive,
    # never fetched) is held to the same scope so nothing on it is ever asked.
    Scope(
        ("www.nrsr.sk", "nrsr.sk", "tv.nrsr.sk"),
        ("/opendata/",),
        "Kancelária Národnej rady SR: Radim Fajkus, ICT director (Radim.Fajkus@nrsr.sk)",
        "2026-10-21",
        "Automated access is permitted to the /opendata/ section only. (Paraphrased.)",
        "docs/robots-runtime.md#owner-scopes"),
    # Chile: the Cámara de Diputadas y Diputados (23 October 2026: RIS-IT
    # Support / Cámara Unidad de Informática replies). ofciudad@congreso.cl,
    # for the Unidad de Informática, answered our request for resolution
    # texts: the website is not for automated use; use the Open Data web
    # services instead (opendata.camara.cl, a different host, untouched by
    # this scope). So www.camara.cl is never asked, by any path.
    Scope(
        ("www.camara.cl", "camara.cl"),
        (),
        "Cámara de Diputadas y Diputados de Chile: Unidad de Informática (ofciudad@congreso.cl)",
        "2026-10-23",
        "The website is not for automated use; use Open Data "
        "(opendata.camara.cl/camaradiputados/WServices/) instead. (Paraphrased.)",
        "docs/robots-runtime.md#owner-scopes"),
    # Ireland: the Courts Service (23 December 2026). Conor O'Reilly (Org ICT)
    # sees no issue in principle with the limited daily access we described,
    # but asked us to hold off until he confirms in writing; our reply promised
    # not to start before. So no courts.ie host is asked, by any path, until
    # then. On his written yes this scope names the paths he allows (the
    # judgment lists, judgment pages and summaries on judgments.courts.ie), in
    # the same commit that sets src/court_sources/ie_official.ENABLED = 1.
    Scope(
        ("judgments.courts.ie", "www.courts.ie", "courts.ie", "www2.courts.ie", "ww2.courts.ie",
         "highcourtsearch.courts.ie"),
        (),
        "Courts Service of Ireland: Conor O'Reilly, Org ICT (conororeilly@courts.ie)",
        "2026-12-23",
        "\"If you could hold off until I confirm in writing, I'd appreciate it.\"",
        "docs/ie-judgments-reader.md"),
)


def scope_refusal(url, scopes=None):
    """None when no owner scope governs `url`'s host or the scope admits it;
    else why it is refused. Never fetched, never asked of robots.txt."""
    for sc in (OWNER_SCOPES if scopes is None else scopes):
        if sc.governs(url) and not sc.admits(url):
            what = "{0} only".format(" and ".join(sc.paths)) if sc.paths else "nothing"
            return ("{0} lets programs read {1} ({2}, {3}); {4} not fetched".format(
                sc.hosts[0], what, sc.granted_by.split(":")[0], sc.date, url))
    return None


def permission_for(url, permissions=None):
    """The Permission that lets `url` skip the robots.txt read, or None. A
    permission given by changing robots.txt (asks_robots) never does."""
    for p in (PERMISSIONS if permissions is None else permissions):
        if p.covers(url) and not p.asks_robots:
            return p
    return None


def recorded_permission(url, permissions=None):
    """Any recorded Permission covering `url`, asks_robots ones included."""
    for p in (PERMISSIONS if permissions is None else permissions):
        if p.covers(url):
            return p
    return None


def is_documented_api(url, exempt=DOCUMENTED_APIS):
    return any(url.startswith(p) for p in exempt)


class RobotsGuard(Context):
    """Context's robots.txt reader without the rest of Context: no store, no
    budget. Gaps are the caller's to record (refusal() returns the reason)."""

    def __init__(self, client, feed, log=print, budget=None, **robots_kwargs):
        keep = getattr(client, "throttle", None)
        # budget (optional, src/drain.Budget): a robots.txt read never runs
        # past it. robots_kwargs: Context's read_robots knobs (cache dir,
        # clocks), for tests.
        super().__init__(None, client, feed, feed=feed, log=log, budget=budget,
                         **robots_kwargs)
        if keep is not None:
            # Context raises a client's throttle to 1.1 s for the provinces;
            # here the collector's own throttle stands.
            client.throttle = keep

    def refusal(self, url):
        why = scope_refusal(url, getattr(self, "scopes", None))
        if why:
            return why, False
        return super().refusal(url)

    def redirect_refusal(self, url, origin):
        # An owner scope refuses a hop even under a documented API or a
        # written permission (redirect_exempt).
        why = scope_refusal(url, getattr(self, "scopes", None))
        if why:
            return "{0} (redirected from {1})".format(why, origin), False
        return super().redirect_refusal(url, origin)

    def gap(self, detail):
        # The caller records the gap (it owns the store and the feed); the
        # unreachable reason comes back through refusal().
        self.gaps.append(detail)

    def crawl_delay(self, host, scheme="https"):
        """The Crawl-delay robots.txt asks of us on `host` (None if none)."""
        rp = self._parser("{0}://{1}/".format(scheme, host))
        return rp.crawl_delay(self.client.user_agent)

    def disallows_for_us(self, url):
        """Every Disallow pattern on `url`'s host whose group applies to OUR
        user agent: a group naming us (a token of our product name) or '*',
        read by both readers (Robots and star_rules). [] when none does.

        For hosts whose robots.txt singles out other agents (13 October
        2026: Santa Fe's SIEL names AI crawlers, ClaudeBot among them, and
        has no '*' group): a collector can stop the moment any rule covers
        us, not only when the URL it asks for is disallowed.
        [] while the project ignores robots.txt (src/prov_fetch.obey_robots)."""
        rp = self._parser(url)
        if not obey_robots():
            return []
        ua = self.client.user_agent
        found = [p for allow, p in getattr(rp, "star_rules", []) if not allow and p]
        for _agents, rules, _delay in rp._groups_for(ua):
            found += [p for allow, p in rules if not allow and p]
        return sorted(set(found))


class GuardedClient:
    """An HttpClient whose every request asks robots.txt first. Everything
    else (throttles, user_agent, raw_dir) passes through to the client."""

    def __init__(self, client, feed, log=print, exempt=(), budget=None, permissions=None,
                 scopes=None, **robots_kwargs):
        self._client = client
        self.robots = RobotsGuard(client, feed, log=log, budget=budget, **robots_kwargs)
        # Owner scopes (OWNER_SCOPES unless a test passes its own): asked
        # before anything else, on the first URL and on every redirect hop.
        self.scopes = OWNER_SCOPES if scopes is None else tuple(scopes)
        self.robots.scopes = self.scopes
        # URL prefixes fetched with no robots.txt read (documented APIs).
        self.exempt = tuple(exempt or ())
        # Written permissions (PERMISSIONS unless a test passes its own).
        self.permissions = PERMISSIONS if permissions is None else tuple(permissions)
        self._log = log
        self._told = set()
        # Redirect hops (13 October 2026): RobotsGuard registered itself on
        # the client as a redirect guard (src/prov_fetch.Context); a hop
        # under a documented API or a written permission passes unasked,
        # exactly as a first URL does.
        self.robots.redirect_exempt = self._passes_unasked

    def _passes_unasked(self, url):
        return bool((self.exempt and is_documented_api(url, self.exempt))
                    or permission_for(url, self.permissions) is not None)

    def _permitted(self, url):
        p = permission_for(url, self.permissions)
        if p is not None and p.granted_by not in self._told:
            self._told.add(p.granted_by)
            self._log("  robots.txt not asked for {0}: written permission, {1}, {2} ({3})".format(
                urlsplit(url).netloc, p.granted_by, p.date, p.docs))
        return p is not None

    def __getattr__(self, name):
        return getattr(self._client, name)

    def scope_refusal(self, url):
        """Why an owner scope refuses `url`, or None. A collector can ask
        once before a loop over one kind of page, rather than record a
        refusal per page."""
        return scope_refusal(url, self.scopes)

    def check(self, url, feed=None, slug=""):
        why = self.scope_refusal(url)
        if why:
            raise RobotsRefused(url, feed or self.robots.feed, slug, why, False)
        if self.exempt and is_documented_api(url, self.exempt):
            return
        if self._permitted(url):
            return
        refused = self.robots.refusal(url)
        if refused:
            reason, host_skipped = refused
            note = getattr(self._client, "note_skipped", None)
            if host_skipped and callable(note):
                note(url)       # counted in src/http's one line for a closed host
            raise RobotsRefused(url, feed or self.robots.feed, slug, reason, host_skipped)

    def allowed(self, url):
        if self.scope_refusal(url):
            return False
        if self.exempt and is_documented_api(url, self.exempt):
            return True
        if permission_for(url, self.permissions) is not None:
            return True
        return self.robots.refusal(url) is None

    def disallows_for_us(self, url):
        """RobotsGuard.disallows_for_us, or ['unreachable: <reason>'] when
        robots.txt could not be read (read as Disallow: / for the host)."""
        if not obey_robots():
            return []
        refused = self.robots.refusal(url)
        if refused and refused[1]:
            return ["unreachable: " + refused[0]]
        return self.robots.disallows_for_us(url)

    def crawl_delay(self, host):
        return self.robots.crawl_delay(host)

    def get_text(self, url, feed, slug, *args, **kwargs):
        self.check(url, feed, slug)
        return self._client.get_text(url, feed, slug, *args, **kwargs)

    def get_bytes(self, url, feed, slug, *args, **kwargs):
        self.check(url, feed, slug)
        return self._client.get_bytes(url, feed, slug, *args, **kwargs)

    def get_json(self, url, feed, slug, *args, **kwargs):
        self.check(url, feed, slug)
        return self._client.get_json(url, feed, slug, *args, **kwargs)

    def get_bytes_in_parts(self, url, feed, slug, *args, **kwargs):
        self.check(url, feed, slug)
        return self._client.get_bytes_in_parts(url, feed, slug, *args, **kwargs)

    def post_form(self, url, fields, feed, slug, *args, **kwargs):
        self.check(url, feed, slug)
        return self._client.post_form(url, fields, feed, slug, *args, **kwargs)

    def post_json(self, url, body, feed, slug, *args, **kwargs):
        self.check(url, feed, slug)
        return self._client.post_json(url, body, feed, slug, *args, **kwargs)




def guard(client, feed, log=print, budget=None):
    """The one-line wrap for the #144 collectors: every scraper request asks
    robots.txt, documented APIs (DOCUMENTED_APIS) pass straight through. A
    client that is already guarded is returned as it is."""
    if isinstance(client, GuardedClient):
        return client
    return GuardedClient(client, feed, log=log, exempt=DOCUMENTED_APIS, budget=budget)


_PROBE_GUARDS = {}


def probe_refusal(url, feed="robots-probe"):
    """For the urllib one-off scope probes (tools/nic_probe.py, ve_probe.py,
    ve_news_crawl.py), which have no HttpClient to wrap: None when robots.txt
    allows `url`, else the reason. robots.txt is read once per host per run,
    through an HttpClient (same UA), with the same rules as guard()."""
    why = scope_refusal(url)
    if why:
        return why
    if is_documented_api(url) or permission_for(url) is not None:
        return None
    if feed not in _PROBE_GUARDS:
        import os
        from src.http import HttpClient
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        _PROBE_GUARDS[feed] = RobotsGuard(HttpClient(raw_dir=os.path.join(root, "data", "raw")),
                                          feed, log=lambda *a, **k: None)
    refused = _PROBE_GUARDS[feed].refusal(url)
    return refused[0] if refused else None


def check_redirects(client, feed, log=print, budget=None):
    """Ask robots.txt about every redirect hop on `client` (13 October 2026).

    For the collectors that check the FIRST URL with their own robots.txt
    reader (urllib.robotparser: src/member_service.fetch_at,
    src/agendas/at.py, tools/at_rollcalls.py, tools/cr_probe.py,
    tools/mx_probe.py) and fetch through a plain HttpClient: their redirects
    were followed unasked. This registers a RobotsGuard on the client as its
    redirect guard (kept alive by the client) and returns it. GuardedClient
    and Context need nothing: they register themselves."""
    if isinstance(client, GuardedClient):
        return client.robots
    if not callable(getattr(client, "add_redirect_guard", None)):
        return None
    rg = RobotsGuard(client, feed, log=log, budget=budget)
    client.__dict__.setdefault("_redirect_guard_owners", []).append(rg)
    return rg


class _ProbeRedirectHandler(urllib.request.HTTPRedirectHandler):
    """urllib's redirect handler for the one-off probes, asking
    probe_refusal about each hop before it is requested."""

    def __init__(self, feed):
        self.feed = feed

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        new = super().redirect_request(req, fp, code, msg, headers, newurl)
        if new is None or urlsplit(new.full_url).path == "/robots.txt":
            return new
        origin = getattr(req, "_pm_origin", None) or req.full_url
        new._pm_origin = origin
        why = probe_refusal(new.full_url, self.feed)
        if why:
            reason = ("robots.txt disallows {0} (redirected from {1}); not fetched".format(
                new.full_url, origin) if why.startswith("robots.txt disallows") else
                "{0}; {1} (redirected from {2}) not fetched".format(why, new.full_url, origin))
            raise RobotsRefused(origin, self.feed, "", reason)
        return new


def probe_urlopen(request, feed="robots-probe", timeout=30, context=None):
    """urllib.request.urlopen for the probes, with every redirect hop asked
    of robots.txt (probe_refusal) before it is followed. The first URL is
    the caller's to check, as before."""
    handlers = [_ProbeRedirectHandler(feed)]
    if context is not None:
        handlers.append(urllib.request.HTTPSHandler(context=context))
    return urllib.request.build_opener(*handlers).open(request, timeout=timeout)
