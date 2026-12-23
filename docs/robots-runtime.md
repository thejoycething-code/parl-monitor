# robots.txt at run time: which collectors ask, and why

12 October 2026. Chris: wrap "only the scrapers" with the per-run robots.txt
guard. PR #144 listed the collectors added since 1 October that never asked
robots.txt again after they were built. This page classifies every host each
of them requests, says which requests now ask robots.txt on every run, and
lists the feeds whose robots.txt, read live from the laptop on 12 October
2026, now refuses what we fetch or does not answer.

> **7 December 2026: robots.txt is ignored project-wide.** Chris, 10:14: "Ignore all
> robots.txt for this project". `config/robots.yaml` holds `obey: false`; set it to
> `true` (or export `PARL_OBEY_ROBOTS=1`) to obey robots.txt again, and everything
> below applies as written. While it is off, robots.txt is still read once per host
> per run for its Crawl-delay, which is kept, with the honest CitizenGO user agent
> and our own throttles. An owner's written limit (`src/robots_guard.OWNER_SCOPES`,
> NR SR's "only /opendata/") is not robots.txt and still refuses. Nothing gets past a
> bot check, a CAPTCHA, an IP block, a login or a player's access check.

## How it works

- `src/robots_guard.guard(client, feed)` wraps a collector's `HttpClient` in one
  line. Every request asks robots.txt first, read once per host per run, with
  the provinces' rules (`src/prov_fetch.Context`): Robots and star_rules must
  both allow the URL; a 4xx robots.txt means no rules (a 429: back off,
  Disallow: / for the run, since 22 October 2026); a 5xx or no answer at all
  means Disallow: / for the whole host (RFC 9309 2.3.1) until it has been
  unreachable for 30 days, after which it reads as unavailable, no rules (RFC
  9309 2.3.1.4; 13 November 2026, Chris; the first failing day per host is in
  `data/robots-unreachable.json`, committed with data/, and a good read
  removes the host); a Crawl-delay larger
  than the client's throttle raises that host's interval and never lowers one.
  The read itself is patient and bounded: see "Patient robots.txt reads" below.
- A URL under one of `robots_guard.DOCUMENTED_APIS` (a URL prefix: host and
  path) is a documented machine API or open-data endpoint. It is fetched exactly
  as before, with no robots.txt read. A website host that also serves an API
  (www.nrsr.sk/opendata/, www.parlament.gv.at/Filter/api/) exempts only the API
  paths; its web pages are checked.
- A refused request raises `RobotsRefused`, a `FetchError`, so the collector's
  existing `except FetchError` writes a `[gap]` line and a gaps row and moves
  on. Nothing is fatal. A host whose robots.txt is unreachable is "host
  skipped" (`host_skipped=True`); `tools/hr_chamber.py` stops its walk on it,
  and `chamber_store.not_found()` never reads a refusal as a 404.
- Where several collectors share one client (the country drivers
  `tools/country_agenda.py`, `country_petitions.py`, `country_attendance.py`,
  `country_vote_briefs.py`, `country_debate_today.py`, `country_live_debate.py`,
  `member_service.py`, and `src/chamber_store.py`'s main for every
  `tools/*_chamber.py`), the shared client is wrapped once and the API list
  decides per URL.
- The three urllib scope probes (`tools/nic_probe.py`, `ve_probe.py`,
  `ve_news_crawl.py`) have no client to wrap; they call
  `robots_guard.probe_refusal(url)` before each request.
- A collector that reads only documented APIs is not wrapped at all: its
  behaviour is unchanged.

Classification rule: SCRAPER = a web page or file on a website (parliament
pages, PDF listings, search pages, a site's RSS, and the undocumented JSON
backend behind a website, such as a WordPress `wp-json` route or a single-page
app's API). DOCUMENTED API = an official, documented machine API or open-data
endpoint meant for programs. Where in doubt, the host is treated as a scraper
and asked.

## Feeds that will stop or slow on the next run

Live robots.txt read from the laptop, 12 October 2026, with the identified UA
`CitizenGO-ParlMonitor/1.0 (contact: cjoyce@citizengo.net)`, one read per host,
for 80 scraper hosts and about 150 sample URLs taken from each collector's own URL
templates.

Will go dark (robots.txt refuses or does not answer):

| Collector | Host | What stops | Live answer |
|---|---|---|---|
| tools/pa_rollcalls.py | sistemas.asamblea.gob.pa | segLegis: every bill, its stage history and text (deputies and the orden del dia on www.asamblea.gob.pa still read) | robots.txt answers HTTP 500, twice: read as Disallow: /. Still 500 on 13 November 2026 (GitHub runner), so from that day the 30-day rule (RFC 9309 2.3.1.4) reads it as no rules and segLegis is read again. Legispan has no bill list (norms, gazettes and actas only), so there was no other source for the bills |
| tools/mx_rollcalls.py | sitl.diputados.gob.mx | SITL roll calls by group and member positions | robots.txt (and the site) timed out, three tries. The job runs on GitHub Actions (mx-weekly.yml), not the laptop: if it times out there too, the feed stops |
| tools/mx_rollcalls.py | gaceta.diputados.gob.mx | the Gaceta's iniciativas and votaciones indexes | as above |
| tools/ar_rollcalls.py | votaciones.hcdn.gob.ar | nothing new: already unreachable and not collected (docs/argentina-scope.md); the weekly knock now asks robots.txt first and logs the refusal | TLS handshake timed out |

At risk (intermittent):

| Collector | Host | Note |
|---|---|---|
| src/agendas/es.py, tools/es_rollcalls.py, src/member_service.py (es), the ES day sweep | www.congreso.es | robots.txt answered in 13 s once, allowed everything we fetch, and timed out (over 30 s) twice. Since the patient reads (below) a run waits up to 45 s per attempt, three attempts, and falls back to a copy read in the last 24 hours; only a host dead for all of that is skipped for the run |

Partly refused (a few items only):

| Collector | Host | Note |
|---|---|---|
| src/country_clips.py (at), tools/at_chamber.py, src/member_service.py (at) | www.parlament.gv.at | robots.txt disallows a few hundred single items by path (takedown tickets), among them `/aktuelles/mediathek/XXVIII/NRSITZ/19` (one Nationalrat sitting's clips) and many `/gegenstand/.../SNME/...` pages. Those items are skipped with a gap; everything else is allowed |

Slower (Crawl-delay now honoured):

| Host | Crawl-delay | Collectors |
|---|---|---|
| www.assemblee-nationale.fr | 30 s | tools/fr_chamber.py (up to 60 opendata XMLs a run: the run's budget ends sooner and the rest lands next run, disclosed), src/country_clips.py (fr), the FR day sweep (3 listing pages) |
| questions.assemblee-nationale.fr | 30 s | tools/fr_chamber.py |
| www.tc.gob.pe | 30 s | tools/pe_courts.py (up to 3 listing pages and 6 notes) |
| www.impo.com.uy | 10 s | tools/uy_rollcalls.py (law texts), src/secondary_leg_sources/uy.py (decrees, `/bases/decretos/`, allowed; since 20 October 2026, within a ten-minute cap) |
| www.legnb.ca | 10 s | tools/review_photos.py (manual) |
| www.lachambre.be | 5 s | src/agendas/be.py, tools/be_rollcalls.py, tools/be_chamber.py (src/country_clips.py already used 5 s) |

Every other scraper host answered and allows every sample URL.

## Owner scopes

21 October 2026. The reverse of a written permission: a host whose owner has
told us in writing which part of it programs may read.
`src/robots_guard.OWNER_SCOPES` records the host, the paths admitted, who
said so, when, and their condition. Any other URL on the host is refused
before it is requested, with robots.txt unasked, by every `GuardedClient`
(`check`, `allowed`, `scope_refusal`), on every redirect hop (`RobotsGuard.
redirect_refusal`) and by `probe_refusal`. Nothing overrides a scope: not
`DOCUMENTED_APIS`, not a `PERMISSIONS` entry (tested). The refusal is a
`RobotsRefused`, so a collector records it as a gap; a collector that loops
over one kind of page asks `client.scope_refusal(url)` once first and
records one gap with the count owed, not one per page.

| Host | Admitted | Said by | Date | Condition | Our side |
|---|---|---|---|---|---|
| www.nrsr.sk (and nrsr.sk, any scheme; tv.nrsr.sk is another host and not covered) | `/opendata/` | Radim Fajkus, ICT director, Kancelária Národnej rady SR (Radim.Fajkus@nrsr.sk) | 21 Oct 2026 | Since 20 October the site answers programs with a BunkerWeb bot check; automated access is permitted to the `/opendata/` section only. (Paraphrased.) Its robots.txt of 21 October names AI crawlers only and would not refuse us, which is why the scope is needed. | The open data is read as before (`tools/sk_rollcalls.py`, `src/agendas/sk.py`, `src/pq_answers_sk.py`, the day sweep, member service). The vote pages, print pages and documents, interpellation pages and scans, debate records and committees' joint reports under `/web/` are not asked: each reader records one gap. The Mini's weekly of 21 October, before this, had asked for 792 vote pages and got the bot check back each time. Never probe the open data by guessing endpoint names: BunkerWeb bans the address after a burst of 404s (it did on 21 October, see docs/slovakia-scope.md) |
| www.camara.cl (and camara.cl) | nothing | Unidad de Informática, Cámara de Diputadas y Diputados de Chile (reply from ofciudad@congreso.cl) | 23 Oct 2026 | The website is not for automated use; use Open Data (opendata.camara.cl/camaradiputados/WServices/) instead. (Paraphrased.) Our request had asked for the resolutions' texts, which www.camara.cl publishes behind Cloudflare. | Nothing on www.camara.cl is ever asked (it was already never fetched; the scope makes that a rule, on every hop). The resolutions are read from the Open Data instead: `WSProyectosResolucion.asmx` (`retornarProyectosResolucionXAnno`, `retornarProyectoResolucion`), through `tools/cl_resolutions.py`, 2 s apart (23 October 2026: RIS-IT Support / Cámara Unidad de Informática replies). The website's addresses stay in the store as links for people only |

## Written permissions

13 October 2026. Some hosts whose robots.txt refuses programs answered a
written request from Chris with permission for our targeted use. Chris
approved acting on them. `src/robots_guard.PERMISSIONS` records each one: the
URL prefixes it covers (host and path, one Opendatasoft dataset each, never a
whole host or a whole `/api/`; the one exception is abgeordnetenwatch.de, a
keyless API with no datasets, whose permission names `/api/v2/` and our uses
of it), who granted it, the date, the condition in the
grantor's words, and a pointer to this section. A URL under a listed prefix
is fetched with no robots.txt read by every `GuardedClient` (wrapped with or
without `DOCUMENTED_APIS`) and by `probe_refusal`; the guard logs the
permission once per run. Every other URL on the same host still asks
robots.txt and is refused there (tested). A permission is never inferred: a
dataset not listed is asked.

| Host | Prefixes (datasets) | Granted by | Date | Condition (their words) | Our side |
|---|---|---|---|---|---|
| data.bs.ch | `/api/explore/v2.1/catalog/datasets/` 100311 (Grosser Rat: Geschäfte), 100313 (Dokumente), 100314 (Vorgänge von Geschäften), 100186 (Live-Abstimmungsergebnisse, members' votes) | Orhan Saeedi, Statistisches Amt Basel-Stadt | 13 Oct 2026 | "Sie können sehr gerne die API benutzen unter Einhaltung der Lizenz. Das heisst sie müssen die Datenquelle irgendwie verlinken." If the API is slow, download in batches. | Licence CC BY 4.0 (Parlamentsdienst des Grossen Rates). Every Basel-Stadt item and vote in the Swiss edition carries a "Source:" link to its dataset (`ch_canton_acts.source_url`, `ch_canton_divisions.source_url`), and the Cantons coverage line links all four datasets. Exports filtered server-side; votes fetched in 14-day batches; 3 s between requests |
| data.tg.ch | `/api/explore/v2.1/catalog/datasets/` sk-stat-140 (Politische Geschäfte des Grossen Rats), sk-stat-141 (Vorstösserinnen und Vorstösser), sk-stat-136 (Abstimmungen im Grossen Rat, members' votes), sk-stat-139 (Dokumente; listed, not read yet) | Felix Lorenz, Amt für Daten und Statistik (ogd@tg.ch) | 13 Oct 2026 | robots.txt is aimed at crawlers indexing the whole portal; targeted API retrieval of individual datasets is explicitly intended; our client "CitizenGO-ParlMonitor/1.0" may retrieve the Grosser Rat datasets about weekly via the API; the licence allows commercial and non-commercial use. | Licence CC0 1.0. Read once a week by jobs/ch-weekly.sh; votes from the newest stored day on (the first read: the 2024-2028 legislature in quarterly batches). Items carry their dataset link too |
| data.bl.ch | `/api/explore/v2.1/catalog/datasets/` 13090 (Landratsgeschäfte seit 2017), 13140 (Beteiligungen von Landratsmitgliedern an Vorstössen: authors and co-signatories), 13130 (Unterlagen zu Landratsgeschäften: documents), 13080 (Abstimmungsverhalten der Landratsmitglieder seit 2018: members' votes) | Johannes Hool, Project Manager, Statistisches Amt / Office for Data and Statistics, Finance and Church Directorate, Canton of Basel-Landschaft | 13 Oct 2026 | Client "CitizenGO-ParlMonitor/1.0" is authorised to retrieve the Landrat's open data records, voting results included, via the data.bl.ch API; large-scale retrieval is fine. The robots.txt `/api/` disallow targets generic crawlers; requests to specific, deliberately selected dataset endpoints (`/api/explore/v2.1/catalog/datasets/<id>/records?...`) count as API-client usage and the rule does not apply. No robots.txt change is needed; the email is the confirmation. (Paraphrased.) | Publisher Landeskanzlei des Kantons Basel-Landschaft; licence opendata.swiss `terms_by` (free use, commercial allowed, the source must be cited): every Basel-Landschaft item and vote carries a "Source:" link to its dataset, and the Cantons coverage line links all four. Read once a week by jobs/ch-weekly.sh: exports filtered server-side, business in the last 45 days plus everything in progress, votes from the newest stored day on (the first read: the 2023-2027 legislature in quarterly batches, about 1,100 votes and 97,000 member votes, under two minutes on 13 October 2026); 3 s between requests. The other Landrat datasets (13100 interests, 13110 memberships, 13120 agendas, 13150/13160 bodies) are not listed and are still asked (refused) |
| www.abgeordnetenwatch.de | `/api/v2/` (the whole keyless API: it has no datasets; the website's pages, and the bare `/api/v2` without the slash, are still asked) | Till Wolschina, Product Owner, abgeordnetenwatch \| Parlamentwatch e.V. (wolschina@abgeordnetenwatch.de) | 16 Oct 2026 | The robots.txt `Disallow: /api/v2/` targets general crawlers and search engines and is not a ban on targeted automated API queries; client "CitizenGO-ParlMonitor/1.0" may use the API as described to them: weekly votes of the Bundestag and the Landtage, MP profiles, daily vote briefs. Conditions: technical limit 30 requests per minute per IP; fair use at most 1 request per second; larger pulls preferably between 22:00 and 06:00; on HTTP 429, throttle and retry after a short wait. (Paraphrased.) | Licence CC0 1.0. Read by `tools/de_rollcalls.py` (weekly: the Bundestag and the sixteen Landtage), `tools/de_profiles.py` (MP profiles and the sitting roster) and `src/vote_brief_sources.DE` (the daily vote briefs, through `tools/country_vote_briefs.py`), all through the guarded client (`robots_guard.guard`), which logs the permission once per run. 2.5 s between requests (24 a minute, under both limits); a 429 is retried with the backoff (2, 8, 20 s) and waits at least the `Retry-After` it carries, capped at 60 s (`src/http.py`). Backfills (`--all`) belong in the night window. **Sidejobs (Nebentätigkeiten), since 19 October 2026:** read weekly by `src/member_intel.fetch_de` (`/api/v2/sidejobs`, five requests of 1,000 for this Bundestag, 2.5 s apart, through the guarded client) at Chris's decision of 19 October 2026, as part of the MP profiles the permission names (they were OFF by his decision of 16 October; `DE_SIDEJOBS=0` switches them off). The email names votes, MP profiles and vote briefs, not sidejobs by name; Chris confirmed on 19 October 2026 that sidejobs were agreed with abgeordnetenwatch outside that email, so no further confirmation is needed |
| dadosabertos.almg.gov.br | `/api/v2/` (recorded with `asks_robots=True`: **not** a skip, see below) | ALMG Centro de Atendimento ao Cidadão (protocolo 126599) | 14 Oct 2026 | At our written request ALMG changed its robots.txt to `Allow: /documentacao/`, `Allow: /api/ajuda/`, `Allow: /api/v2/`, while keeping `Disallow: /api/v2/*?*p=`, `/api/v2/*?*ord=`, `/api/v2/*?*tp=`, `/api/v2/*?*ordenacao=` and `Disallow: /`. We asked whether paging is acceptable. **10 Nov 2026:** ALMG lifted the four paging/sorting Disallow lines and asked us to page instead of reading bills one by one. | Read by `tools/br_states.py` (`fetch_mg_api`), Minas Gerais, weekly. robots.txt is still read every run and obeyed: the wildcard rules refuse every paged or sorted URL (Robots and star_rules both match `*` and take the longest rule; `tests/test_robots_runtime.py`, `AlmgRobotsTests`), and the collector's `mg_api_url()` refuses to build one. Searches narrow by publication date (a week, split to days when a week holds more than one page of 20); a day holding more than one page is completed by reading bills one by one by number, and what a run's cap leaves is a gap carried to the next run. ALMG's own limits are kept: one request at a time, 1.5 s apart (they ask for at most two at once and one second between). Since 13 Nov 2026 the reader pages with `p=` (weekly searches, every page, default size and order) and still never sends `tp=`, `ord=` or `ordenacao=` |
| repository.overheid.nl, www.internetconsultatie.nl | `https://repository.overheid.nl/sru?` (the SRU search endpoint with its query; the repository's `/frbr/` files and the bare `/sru` are still asked, and refused) and `https://www.internetconsultatie.nl/rss/feed` (the one feed; every page of the portal is still asked, and refused) | Logius (KOOP), Ministry of the Interior and Kingdom Relations: written reply from meldingen.publicatie@logius.nl, melding KOOP26101236 | 22 Oct 2026 | "De SRU API is openbaar beschikbaar en bevragen in bulk is toegestaan. Er is geen registratie, een User-Agent meegeven wordt gewaardeerd. Een gangbare frequentie is 100 verzoeken/minuut, maar deze limieten kunnen veranderen; daarom de vraag om af te houden bij het ontvangen van een 429-respons." and "Consultaties die via Internet Consultatie worden gepubliceerd zijn niet via SRU opvraagbaar. Via https://www.internetconsultatie.nl/rss/feed zijn deze wel in een RSS feed opvraagbaar." (The SRU API is public and bulk queries are allowed; no registration; a User-Agent is appreciated; about 100 requests a minute is usual, but limits may change, so back off on a 429. Consultations are not in SRU but in the RSS feed.) | Our request (Chris) said: weekly, a few dozen requests at least 5 s apart, only the Staatsblad, the Staatscourant, the Kamerstukken and the list of open consultations, with attribution, no bulk crawl; we keep to that, below what they allow. Read by `src/gov_doc_sources/nl.py` (gov docs `stb`, `stcrt`, `kst`, `icrss`; `tools/country_gov_docs.py nl`, a step of the Dutch weekly) through the guarded client, which logs the permission once per run; the shared client's User-Agent (`CitizenGO-ParlMonitor/1.0 (contact: ...)`); 5 s between requests to each host (`set_host_throttle`); 1,000 records a request, at most 8 pages a publication a run (a weekly run: one page each; 22 October 2026: 68 Staatsblad records in 35 days, 157 Staatscourant records of ministries and 809 Kamerstuk records with their annexes in 10 days); a 429 is retried by `src/http` (waiting for any Retry-After) and, if it persists, closes the host for the run (`close_host`), one gap. Only the listing is read: no document is fetched from the repository, and Staatscourant and Kamerstuk entries are not text-read. Each entry links to its page on zoek.officielebekendmakingen.nl or internetconsultatie.nl |
| data.bka.gv.at, ogd.ris.bka.gv.at | `https://data.bka.gv.at/ris/api/v2.6/` + `Bundesrecht`, `History`, `Judikatur`, `Landesrecht` (the OGD RIS API controllers we read); `https://data.bka.gv.at/ris/ogd/v2.6/ogdrisservice.asmx` (OGD RIS SERVICE, XML; not used yet); `https://ogd.ris.bka.gv.at/Dokumente/` (documents, only at a ContentUrl a reply returned). www.ris.bka.gv.at (the website) is not covered and never fetched | RIS-IT Support, Bundeskanzleramt (ris.it@bka.gv.at), reply of 23 October 2026 to our request of 16 October | 23 Oct 2026 | Both interfaces are public, no registration (docs: https://www.data.gv.at/datasets/0fb9ae1a-92cb-4ab8-a589-470c16d4fe21, FAQ https://www.ris.bka.gv.at/UI/Ogd.aspx). Conditions, verbatim: "Höchstens 0,5 Requests pro Sekunde (d.h. eine Pause von mindestens zwei Sekunden zwischen den Abfragen); keine parallelen Verbindungen; Durchführung der Abfragen nur außerhalb der Bürozeiten (d.h. zwischen 20:00 und 05:00 Uhr; Sommerzeit: UTC+2, Winterzeit: UTC+1) oder an Wochenenden bzw. österreichischen Feiertagen". No bulk downloads; the History query for changes; documents only via the ContentUrl addresses the API returns (ogd.ris.bka.gv.at/Dokumente/...). "Unsere robots.txt wurde überarbeitet, sodass ein Zugriff durch Ihre Anwendung nun möglich sein sollte." Licence CC BY 4.0. | **Confirmed to them on 23 October 2026** (Chris approved; sent by the coordinator): our address 31.51.160.254 (the Mac Mini) and User-Agent, and that we follow every rule above, for a weekly read of the Bundesgesetzblatt and the Begutachtungsentwürfe with attribution. Enforced in code by `src/ris_ogd.RisClient`, around every RIS request any collector makes (tested in `tests/test_ris_ogd.py`): Vienna 20:00 to 05:00, Saturdays, Sundays and the 13 statutory Austrian holidays only, asked before every request (outside: no request, a gap, the next run in the window catches up); never from GitHub's runners (`GITHUB_ACTIONS`); at least 2 s from the end of one RIS request to the start of the next, one at a time (a process-wide lock), and the hosts' client throttle set to 2 s; at most 60 requests a process; a document URL only if a reply of the same process returned it; nothing on data.bka.gv.at but the listed interfaces and robots.txt. Readers: gov docs `bgbl` and `begut` (`src/gov_doc_sources/at.py`; History from the last ok run, a date search only on the first run and in the history backfill), the secondary-legislation reader of BGBl II Verordnungen (`src/secondary_leg_sources/at.py`, 27 October 2026: History from its last ok run, a 92-day search on its first; each Verordnung's text once, through the HTML ContentUrl its reply returned, at most 40 a run; outside the window a logged skip, nothing asked), the VfGH reader (`src/court_sources/at.py`, now inside the window only, the Court's press feed otherwise) and `tools/at_landtage.py --ris` (on request only). Attribution: each row's status and each run's note say "RIS, CC BY 4.0". The Austrian weekly runs Saturdays 04:00 Vienna, inside the window |
| parlamentny-monitor-d6d7f53f.base44.app | `/functions/speechesApi` and, from 16 Nov 2026, `/functions/speechesExport` (the two functions; nothing else on the host) | Kristián Zgibor, founder of parlamentsr.sk (Civis Actum) | 16 Nov 2026 | "Regarding your request, you are welcome to reuse the speech transcripts through the following API, with a limit of 200 records per week." Key by email. He cannot guarantee an uninterrupted feed (his own sources are sometimes blocked). | Confirmed to him on 16 Nov 2026 (Chris approved): his API, at most 200 records a week, "Parlament SR, Civis Actum" credited on every speech. Read by `tools/sk_parlamentsr.py` (sk-weekly, Mini only) with the key from `~/runner/env` (`SK_PARLAMENTSR_KEY`, header `x-api-key`, never in a URL or the raw archive). The cap is enforced in code: every record the API returns counts against a rolling seven-day ledger in `sk_record_reads`, kept at 190 so hand probes have room; a run stops at the cap and records a gap. The site's own public list (`parlamentsr.sk/api/apps/.../MPSpeech`), read on 15 Nov 2026 before his reply, is no longer read. Export (16 Nov 2026, after we asked for a date filter and a one-off export): "a separate read-only export API specifically designed for accessing the full historical archive, rather than relying on the original API with its 200-record weekly limit"; he suggested one 9th-term export then `updated_since` syncs. Thanked and confirmed 17 Nov 2026 (Chris approved). Read by `tools/sk_parlamentsr_export.py` (sk-weekly sync; the one-off `jobs/sk-export-backfill.sh`), same key and header, 2 s a page of 500 |

Collector: `tools/ch_cantons.py` (`fetch_baselstadt_api`, `fetch_thurgau_api`,
`fetch_baselland_api`). If an API fails, the canton is read from its
parliament's own pages as before (grosserrat.bs.ch, grgeko.tg.ch,
baselland.talus.ch) and one gap line says so. Scope:
docs/switzerland-cantons-scope.md.

**Logius (KOOP), 22 October 2026 (Chris, "Action 2").** Our request asked
about KOOP's SRU search (repository.overheid.nl/sru) and internetconsultatie.nl,
whose robots.txt both say `User-agent: * Disallow: /`. KOOP's written reply
(melding KOOP26101236, from meldingen.publicatie@logius.nl) is in the table
above, in their words. The permission lists the SRU endpoint with its query
string and the one RSS feed, nothing wider: a document file under `/frbr/` or
any internetconsultatie.nl page is still asked of robots.txt and refused
(tested in `tests/test_robots_runtime.py`, `LogiusKoopPermissionTests`).
Readers and their pacing: `src/gov_doc_sources/nl.py` and
docs/netherlands-scope.md.

**abgeordnetenwatch.de, 16 October 2026.** Replaces the note of 13 October
("keep reading pending permission": the API was read unguarded as a
documented open API while permission was requested from
info@abgeordnetenwatch.de). The Product Owner's written permission is now
recorded in `PERMISSIONS`, so `tools/de_rollcalls.py`, `tools/de_profiles.py`
and the German daily vote-brief reader (`src/vote_brief_sources.DE`) moved
from the unguarded client to the guarded one; the permission is what lets
`/api/v2/` through (tested: with no permission the guard refuses it, and a
refused URL is never requested). Scope: docs/germany-scope.md.

**Basel-Stadt, later on 13 October 2026 (branch `bs-gribs`).** The data.bs.ch
permission above **stands** and is still used: for the votes (100186, every
member's vote) and as the business fallback (100311, 100313, 100314). The
Grand Council's business is now read first from its own raw data exports,
offered the same day by Peter Frankenbach (IT lead and webmaster,
Parlamentsdienst des Grossen Rates Basel-Stadt), who wrote that data.bs.ch's
robots.txt is outside his control:
`https://grosserrat.bs.ch/component/gribs?chosentable=<table>&view=exporter&Itemid=105&format=json`
(or `format=csv`), tables `ges`, `dok`, `vor`, `siz`. **These need no
permission entry:** grosserrat.bs.ch's robots.txt allows `/component/` to
`*` (it disallows `/administrator/`, `/api/`, system folders, and five AI
crawlers by name, none of them ours), so the run-time guard asks robots.txt
for them like any other page and would refuse them if that changed (tested:
a `Disallow: /component/` makes Basel-Stadt step down to data.bs.ch with a
gap). Collector: `fetch_baselstadt_gribs`; order: exports, then data.bs.ch,
then the Grand Council's pages.

**Minas Gerais, 15 October 2026 (branch `almg-bs-extra`).** ALMG's answer
was a robots.txt change, not an exemption, so its `Permission` carries
`asks_robots=True`: `permission_for()` never returns it (no skip), while
`recorded_permission()` does, so the record stays with the others. A paged
or sorted URL (`p=`, `tp=`, `ord=`, `ordenacao=`) is refused by the guard
exactly as before the change. On 10 November 2026 ALMG removed those
Disallow lines and asked us to page; the guard still reads robots.txt every
run, so the paged searches (since 13 November) are allowed by the file itself.

**Basel-Stadt, daily downloads (15 October 2026).** Peter Frankenbach (IT
lead, Parlamentsdienst des Grossen Rates Basel-Stadt) wrote on 13 October
2026 offering further GRIBS exports and allowing a DAILY download (the data
are updated nightly around 03:00): `zuw` (Zuweisungen an Gremien: committee
assignments), `dok` (documents) and `adr` (Ratsmitglieder: members),
`https://grosserrat.bs.ch/component/gribs/?chosentable={zuw|dok|adr}&view=exporter&Itemid=105&format={csv|json}`.
`tools/ch_cantons.py` now reads `zuw` and `adr` beside `ges`, `dok`, `vor`
and `siz`, once a week in jobs/ch-weekly.sh (well inside the daily
allowance). Like the other GRIBS exports these need no `Permission` entry:
grosserrat.bs.ch's robots.txt allows `/component/`, and the run-time guard
still asks it. Votes stay on data.bs.ch 100186 under Orhan Saeedi's
permission above.

A new permission is added by appending a `Permission(...)` to
`robots_guard.PERMISSIONS` with the same fields and a row here;
`tests/test_robots_runtime.py` (`WrittenPermissionTests`) checks that every
entry is dated, attributed, dataset-narrow and documented on this page.

## Hungary's W-API (20 October 2026)

The Országgyűlés publishes a documented machine API, the W-API
(`https://www.parlament.hu/cgi-bin/web-api-pub/<service>.cgi`, XML), for
registered users only: each registrant receives a personal access code
(passed as `access_token=` on every request; the Office logs every request)
and the manual (v2.5, not redistributed). The whole of www.parlament.hu sits
behind a bot-management CAPTCHA (docs/hungary-scope.md, "The blocker"), which
we never solve or work around.

| Step | Date | What |
|---|---|---|
| Registration | before 14 Oct 2026 | the Office of the National Assembly (Országgyűlés Hivatala) registered the project as a W-API user (HU1) |
| IP exception | 14 Oct 2026 | the Office exempted the Mac Mini's IP address from the CAPTCHA |
| Credentials | 20 Oct 2026 | the access code was issued; a test call to `kepviselok.cgi` from the Mini returned HTTP 200 |

So the API's path is listed in `robots_guard.DOCUMENTED_APIS` (a documented,
keyed API meant for programs; it needs no `Permission`, since robots.txt does
not refuse it: www.parlament.hu/robots.txt is `User-Agent: *` / `Disallow:`,
read from the Mini on 20 October 2026). Every other URL on the host, the
papers' PDFs under `/irom43/` included, is still asked.

Our side: the code is read from `HU_WAPI_TOKEN` (`~/runner/env` on the Mini,
the Actions secret on GitHub), never stored, logged, archived or committed
(`src/hu_wapi.redact`, tested); requests at least 1 s apart (karzat, the
third-party client that documented the API, uses 0.6 s); the term's votes
asked day by day. GitHub's runners are not covered by the IP exception: a
CAPTCHA or HTML answer there is a gap (`hu-wapi`), and nothing more is asked
that run. Collector: `tools/hu_rollcalls.py`.

## Redirects: every hop is asked (13 October 2026)

Until 13 October robots.txt was asked about the URL a collector requested,
and urllib then followed any redirect unasked. `docs.un.org/<symbol>?direct=true`
had begun answering `302` to `documents.un.org/api/symbol/access`, a path
`documents.un.org/robots.txt` disallows (docs/un-sources.md). Now:

* `src/http.HttpClient` asks its registered redirect guards about every hop
  before requesting it (`_RedirectHandler`; an opener a collector passes in has
  urllib's redirect handler wrapped the same way). A refused hop raises
  `RobotsRefused` (a `FetchError`): "robots.txt disallows <hop> (redirected
  from <first url>); not fetched". Nothing is sent to the refused URL, and it
  is never served from the day's archive.
* `GuardedClient`, `guard()` and `prov_fetch.Context` register themselves; a
  hop under `DOCUMENTED_APIS` or a written permission passes unasked, as a
  first URL does. A robots.txt file is always fetchable (redirects included).
* Collectors with their own `urllib.robotparser` check register with
  `robots_guard.check_redirects(client, feed)`: `src/member_service.fetch_at`,
  `src/agendas/at.py`, `tools/at_rollcalls.py`. The urllib probes open through
  `robots_guard.probe_urlopen` (`tools/nic_probe.py`, `ve_probe.py`,
  `ve_news_crawl.py`).
* A client nothing has registered on (a documented API's) follows redirects
  exactly as before.

A robots.txt read follows its own redirects unasked (RFC 9309): the first
live scan hung on a robots.txt that redirected to a login page, because the
guard asked robots.txt about that hop, recursively.

Tests: `tests/test_robots_redirects.py`.

**Read-only scan, 13 October 2026.** Every `https://` URL literal in `src/`,
`tools/` and `config/` (392 hosts; one URL per host and two-segment path
prefix, at most 12 per host, `{...}` templates cut at the placeholder), each
fetched once as a 1-byte ranged GET through `guard()` with the honest
User-Agent: 416 read, 209 errors (mostly the cut templates answering 404),
38 refused on the first URL (already refused before this change), and 6
refused on a redirect hop:

| URL | Redirect | Effect on collectors |
|---|---|---|
| `docs.un.org/en/<symbol>?direct=true` (scanned separately) | `documents.un.org/api/symbol/access` (`Disallow: /api`) | UN drafts and HRC session reports: could not read (docs/un-sources.md) |
| `www.ourcommons.ca/Content/House/`, `/DocumentViewer/en/`, `/petitions/en/Petition/Details?Petition=`; `www.parl.ca/legisinfo/en/bill/` | a missing page redirects to `/ErrorPage/Default.aspx?...StatusCode=404`, which robots.txt disallows | only pages that do not exist: on a guarded client (`tools/ca_committees.py`, `ca_senate_committees.py`, `ca_committee_reports.py`) such a miss is now a `RobotsRefused` gap naming the ErrorPage instead of the error page; real pages are unaffected. `tools/ca_hansard.py` (an unguarded client, which detects its frontier by a 404) is unchanged |
| `datos.hcdn.gob.ar/api/` (the bare base) | `http://datos.hcdn.gob.ar/api` (robots.txt answered 500) | none: the collectors' real paths (`/api/3/action/...`) do not redirect |
| `www.abgeordnetenwatch.de/api/v2` (no slash) | `/api/v2/`, which robots.txt **disallows** (`Disallow: /api/v2/`) | none from the redirect (the real URLs carry the slash). The API itself (`/api/v2/`, with the slash) is read under abgeordnetenwatch's written permission of 16 October 2026 (see "Written permissions"), through the guarded client; the bare `/api/v2` is not under that prefix and would still be asked (and refused). Until then (decision of 13 Oct 2026) it was read unguarded as a documented open API while permission was requested |

Also seen: `www.nrsr.sk` redirects some https URLs to plain `http://`; the
hop is asked of robots.txt like any other, but a downgrade is not refused as
such (outside this change).

## Patient robots.txt reads

12 October 2026, Chris: "Patient robots.txt reads". One slow robots.txt
(www.congreso.es; sitl/gaceta.diputados.gob.mx) made the guard read the host
as Disallow: / for the whole run, which cost Spain a week of agenda, roll
calls, member service and day sweep. robots.txt is now read in ONE place,
`src/prov_fetch.read_robots()`, which both `prov_fetch.Context` and
`src/robots_guard` (a Context) use:

| Answer | What happens |
|---|---|
| 2xx | rules read; the text is saved to `data/robots-cache/` with its fetch time |
| 4xx | no rules (RFC 9309 2.3.1.2), at once, no retry; saved as "no rules" |
| 429 (since 22 October 2026) | back off: Disallow: / for this run, at once, no retry, no saved copy stands in. 401 and 403 stay "no rules" (the 4xx row); a host that refuses real requests is closed by `src/http`'s breaker: see "Hosts that refuse us" below |
| 3xx | followed, to any host and unasked, at most 5 hops (`src/http.ROBOTS_MAX_REDIRECTS`, urllib and the curl fallback alike); the file at the end is read as if served at the first URL. A sixth hop: unavailable, so no rules (RFC 9309 2.3.1.2) |
| 2xx web page | a body that is an HTML document (opens with `<!DOCTYPE html>`/`<html>`/`<head>`/`<body>` and has no line-initial `User-agent`/`Allow`/`Disallow`) has no robots groups: no rules, logged "robots.txt answered a web page, not a robots file; no rules" |
| timeout or connection error | retried: 3 attempts in all, 45 s each, 5 s then 15 s between them |
| 5xx answered promptly | retried ONCE after 5 s (RFC 9309 lets us treat it as temporary), then unreachable |
| still unreachable | a saved copy under 24 hours old stands in (logged); otherwise Disallow: / for the host, one gap, "host skipped" |

- Bounded: at most 150 s (2.5 minutes) per host for all attempts and waits;
  a later attempt's timeout shrinks to the time left, and no attempt starts
  with under 5 s left. When the collector passes its budget (`Context(budget=)`,
  `guard(client, feed, budget=)`, a `src/drain.Budget`) the read never runs
  past it either.
- The client's own retries are switched off for the read (and restored), so
  every attempt is ours and logged: `www.congreso.es: robots.txt attempt 1
  failed (timed out); retrying in 5s`, then `read on attempt 2`, or the
  cached-copy line, or the gap.
- The result is cached per host for the run, as before: one read per host.
- The on-disk copy: `data/robots-cache/<scheme>_<host>.json` (gitignored,
  per machine), holding the host, status, fetch time and text, beside the
  client's `data/raw`. RFC 9309 2.4: a cached robots.txt is not used beyond
  24 hours, so an older copy is ignored and the host is skipped as before.
  A client whose raw directory is not called `raw` (a test double) keeps no
  disk copy.

**A robots.txt that ends on a web page (16 October 2026, Chris).**
`dokumente.landtag.rlp.de/robots.txt` answers 302 to
`www.landtag.rlp.de/de/startseitex/`, which answers 302 to the Landtag's home
page. RFC 9309 follows the redirects and finds no groups: no rules. Two things
had made it "unreachable" instead: the laptop's Python cannot negotiate that
host's TLS, and the curl fallback (`HttpClient._fetch_via_curl`) did not follow
redirects, so it reported "HTTP 302". The fallback now follows redirects for
robots.txt URLs only (`-L --max-redirs 5`, http/https only) and raises the
final status as an HTTP error (so a 404 is no rules and a 503 is still a
skipped host); any other URL is still not followed by curl, whose hops would
bypass the redirect guards. Unchanged: 5xx and unreachable = Disallow: /;
4xx = no rules (429: back off for the run, since 22 October 2026); every hop of a fetched document's redirect chain is asked of
its own host's robots.txt. A genuine robots file reached by redirect is
honoured. Tests: `tests/test_robots_redirects.py`
(RobotsTxtRedirectToPageTests, LooksLikeHtmlTests, CurlFallbackRedirectTests).

## Hosts that refuse us (22 October 2026)

The House of Commons' hosts (www.ourcommons.ca, www.noscommunes.ca,
www.parl.ca) answered 403 to everything from the Mac Mini from 21 October,
robots.txt included, and the next ca-weekly still asked them for some 214
pages, one gap each. What changed, for every country:

- **robots.txt, read once.** A 4xx (401 and 403 included) is "unavailable",
  no rules, as RFC 9309 2.3.1.2 says: business.senedd.wales's ModernGov API,
  the Italian popular-initiative portal, pallast2.stmk.gv.at and the Senado's
  non-API paths answer behind a 403 robots.txt and are still read. A 429 is
  "back off": Disallow: / for this run. Neither is retried, and no saved copy
  stands in for them (a copy saved with a 401/403/429 is never a stand-in).
- **A host that refuses three requests in a row is closed for the run**
  (`src/http.HttpClient`, `REFUSALS_TO_CLOSE`): a request ending, after its
  retries, in 401, 403 or 429, the robots.txt read included. Every later
  request to it raises `HostClosed` (a `FetchError` with `host_skipped`)
  without being sent, and the run says so in ONE line: `[gap] host <host>
  closed for this run: <why>; <n> request(s) not sent`. Any answer (2xx, 404,
  5xx, timeout) resets the count, so a host whose robots.txt says 403 but
  whose pages answer is never closed. On the Mini the closure lasts the whole
  job (`tools/mini_run.sh` sets `PM_HOST_BREAKER`), so later steps do not ask
  again. Collectors that loop over one host's pages fold the refusals into
  one gap (`src/http.ClosedHosts`).

## Counts

Of the 113 collectors in the #144 list: 76 now ask robots.txt at run time
(wrapped), 35 read only documented APIs and are unchanged, and 2 already asked
robots.txt themselves (`src/agendas/at.py`, which is now also guarded through
`tools/country_agenda.py`; `tools/fetch_portraits.py`, through
`src/portraits.Robots`). Not in the #144 list and not changed: `tools/at_rollcalls.py`
(checks robots.txt), `tools/ca_rollcalls.py`, `tools/de_rollcalls.py` (guarded
since 16 October 2026, with `tools/de_profiles.py`: see "Written permissions"),
`tools/eu_rollcalls.py`, `tools/de_courts.py`, `tools/eu_courts.py` (all
built before 1 October).

## Classification

"Wrapped": yes = the request asks robots.txt every run; API = a documented API
prefix, fetched as before; no = the collector is not wrapped (API only). "Via"
names the client that is wrapped when it is not the collector's own.

### src/agendas (via tools/country_agenda.py)

| Collector | Host | Kind | Wrapped | Note |
|---|---|---|---|---|
| ar | www.senado.gob.ar | scraper | yes | weekly agenda page; allowed |
| at | www.parlament.gv.at/Filter/api/ | API | API | Parliament Open Data filter API |
| at | www.parlament.gv.at (sitting pages) | scraper | yes | already read robots.txt itself (RobotFileParser); now both |
| be | www.lachambre.be/agenda/api/ | scraper | yes | undocumented backend of the website; Crawl-delay 5 |
| br | dadosabertos.camara.leg.br, legis.senado.leg.br/dadosabertos/ | API | API | Dados Abertos |
| ch | ws.parlament.ch/odata.svc/ | API | API | OData |
| co | www.camara.gov.co (/wp-json/wp/v2/evento and the taxonomies, the orders of the day's PDFs under /wp-content/uploads/), www.senado.gov.co (/index.php/documentos/senado-prensa/agenda-legislativa-actual and its `/file` PDFs) | scraper | yes | WordPress REST of the Cámara's website and the Senate's press documents (21 Oct 2026); both allowed. Not fetched: secretariasenado.gov.co (robots.txt timed out on every attempt, read as Disallow: /) |
| es | www.congreso.es | scraper | yes | agenda page and its PDFs; robots.txt intermittent |
| fr | data.assemblee-nationale.fr/static/openData/ | API | API | open-data repository |
| it | www.camera.it | scraper | yes | calendar pages; allowed |
| nl | gegevensmagazijn.tweedekamer.nl/OData/ | API | API | OData |
| pl | api.sejm.gov.pl | API | API | Sejm API |
| pt | agenda.parlamento.pt | scraper | yes | the agenda site's calendar handler; allowed |
| sk | www.nrsr.sk/opendata/ | API | API | open data |

### src/petition_sources (via tools/country_petitions.py)

| Collector | Host | Kind | Wrapped | Note |
|---|---|---|---|---|
| ar | consultapublica.argentina.gob.ar/api | scraper | yes | the site's own backend; allowed |
| at | www.parlament.gv.at/Filter/api/ | API | API | |
| at | www.bmi.gv.at/411/ | scraper | yes | Volksbegehren page; allowed |
| be | dekamer.mijnopinie.belgium.be/api | scraper | yes | the site's backend; allowed |
| br | www12.senado.leg.br/ecidadania/ | scraper | yes | allowed |
| br | brasilparticipativo.presidencia.gov.br/api | scraper | yes | Decidim backend; allowed |
| ch | fedlex.data.admin.ch/sparqlendpoint, ws.parlament.ch | API | API | |
| co | www.sucop.gov.co (SharePoint REST) | scraper | yes | allowed |
| fr | petitions.assemblee-nationale.fr, petitions.senat.fr | scraper | yes | allowed |
| it | firmereferendum.giustizia.it, partecipa.gov.it/api | scraper | yes | allowed |
| nl | gegevensmagazijn.tweedekamer.nl/OData/ | API | API | |
| pl | api.sejm.gov.pl | API | API | |
| pt | www.parlamento.pt | scraper | yes | allowed |
| pe | api.congreso.gob.pe/spley-portal-service/ | scraper | yes | robots.txt 404 (no rules); the bills JSON tools/pe_rollcalls.py reads (21 October 2026) |
| sk | api-gateway.slov-lex.sk/internal/elegislativa/, /internal/sprava-pripomienok/ | scraper | yes | 404, no rules; the JSON Slov-Lex's public comment pages load (21 October 2026) |

Petition routes refused or unreachable (21 October 2026, branch petitions-more; nothing
read, nothing worked around): www.valasztas.hu (Hungary's National Election Office:
robots.txt `User-agent: *` / `Disallow: /`, so its referendum-initiative pages are not
read; vtr.valasztas.hu and static.valasztas.hu allow all but carry per-election results,
not initiatives); www.vlada.gov.sk and vlada.gov.sk (connection reset on robots.txt from
the UK laptop); www.prezident.sk (an F5 "Request Rejected" page for robots.txt and pages);
www.nrsr.sk (BunkerWeb bot check, `Disallow: /`, not asked); www.ine.mx (its pages answer an
AWS WAF `x-amzn-waf-action: challenge` with an empty body); www.registraduria.gov.co (403);
sistemas.asamblea.gob.pa (robots.txt answers 500, so the host is skipped).

### src/gov_doc_sources (via tools/country_gov_docs.py, 16 October 2026)

Government consultations and publications (src/gov_docs.py). One guarded
client (`guard()`): every URL below that is not a documented API asks
robots.txt on every run, every redirect hop included. Mirrors (AT `me`, CH
`vl`, IT `partecipa`, PL `sejm`, AR `cp`, BR `bp`, CO `sucop`, US `fr`, CA
`gazette`, HU `mk`) fetch nothing: they re-file rows a sibling collector
stored this week.

| Reader | Host | Path | Kind | Wrapped | robots.txt (16 October 2026) |
|---|---|---|---|---|---|
| ar | www.boletinoficial.gob.ar | /seccion/primera/, /detalleAviso/primera/ | scraper | yes | disallows only /seccion/segunda* and /detalleAviso/segunda/* |
| at | www.bundeskanzleramt.gv.at | /medien/ministerraete*, /bundeskanzleramt/nachrichten-der-bundesregierung/ | scraper | yes | disallows only /401 |
| at | www.sozialministerium.gv.at | /Services/Aktuelles/ | scraper | yes | /.syndication/ (its RSS), /.search/, /Portal.Node/ disallowed and not used |
| au | consultations.health.gov.au | /api/2.4/json_search_results | scraper | yes | Disallow /*view_respondent; Crawl-delay 5 honoured |
| au | api.prod.legislation.gov.au | /v1/titles/search | API | API | Federal Register of Legislation API |
| be | www.belgium.be | /fr/actualites/ | scraper | yes | Drupal defaults |
| be | www.health.belgium.be | /fr/news | scraper | yes | Disallow /*?find= (its rss.xml redirect is refused there; the listing is read) |
| be | justice.belgium.be | /fr/news/rss | scraper | yes | Drupal defaults |
| be | igvm-iefh.belgium.be | /fr/actualite | scraper | yes | Drupal defaults |
| br | legis.senado.leg.br/dadosabertos/ | /legislacao/lista.json | API | API | Senado Dados Abertos |
| ca | open.canada.ca | /static/current_consultations_open.csv | scraper | yes | Crawl-delay 20 honoured; Drupal paths disallowed |
| ca | api.io.canada.ca | /io-server/gc/news/en/v2 | scraper | yes | 404, no rules |
| ch | www.newsd.admin.ch | /newsd/feeds/rss | scraper | yes | 404, no rules |
| ch | fedlex.data.admin.ch | /sparqlendpoint | API | API | |
| cl | www.diariooficial.interior.gob.cl | /edicionelectronica/index.php | scraper | yes | Disallow /edicionelectronica/ with Allow index.php; select_edition.php refused and never requested (editions are asked by number on index.php) |
| ec | www.registroficial.gob.ec | /category/productos/<cat>/feed/ (registro-oficial, suplemento, edicion-especial, ediciones-constitucionales) | scraper | yes | Disallow /wp-admin/ only (20 October 2026, branch gaps-latam) |
| do | www.consultoria.gov.do | /api/documents, /uploads/<gazette>.pdf, /api/public-consultations | scraper | yes | allows /; disallows /oficina-virtual/dashboard/, /api/auth/, /api/admin/ only (20 October 2026, branch gaps-latam); POST /api/consultas/search answers a Cloudflare challenge and is not used |
| de | www.bmjv.de (www.bmj.de redirects) | /SiteGlobals/Functions/RSSNewsfeed/, /SharedDocs/ | scraper | yes | Allow /SiteGlobals/Functions/RSSNewsfeed/; the rest of /SiteGlobals/ disallowed and not used |
| de | www.bmbfsfj.bund.de | /bmbfsfj/ministerium/gesetze, /service/rss/ | scraper | yes | Disallow: (empty) |
| de | www.bundesgesundheitsministerium.de | /service/gesetze-und-verordnungen, /pressemitteilungen.xml | scraper | yes | Allow /; ?id=, cHash, forms disallowed |
| de | www.bundesregierung.de | /service/rss/breg-de/ | scraper | yes | no * group |
| es | www.boe.es | /datosabiertos/api/boe/sumario/ | scraper | yes | nothing under /datosabiertos/ disallowed (documented API; candidate for DOCUMENTED_APIS) |
| es | www.igualdad.gob.es, www.mpr.gob.es | /servicios/participacion/ | scraper | yes | nothing disallowed |
| es | www.sanidad.gob.es | /normativa/ | scraper | yes | /buscador/ etc. disallowed |
| es | www.mjusticia.gob.es | /es/ciudadania/normas-tramitacion | scraper | yes | /_layouts/ etc. disallowed |
| es | www.educacionfpydeportes.gob.es | /servicios-al-ciudadano/informacion-publica* | scraper | yes | /*docroot/ disallowed |
| fr | echanges.dila.gouv.fr | /OPENDATA/JORF/ | scraper | yes | 404, no rules (DILA open data) |
| fr | www.consultations-publiques.developpement-durable.gouv.fr | /spip.php?page=liste-consultations | scraper | yes | Disallow /ecrire/; Crawl-delay 1 |
| fr | solidarites.gouv.fr | /rss.xml | scraper | yes | Drupal defaults |
| hr | data.gov.hr | /ckan/api/3/action/package_show, the dataset's data.json | scraper | yes | robots.txt answers the HTML app: no rules |
| hr | narodne-novine.nn.hr | /get_index_file.aspx, /api/act | scraper | yes | /clanci/oglasi/ and single articles disallowed; our paths allowed |
| hu | kormany.hu | /application/document-groups | scraper | yes | Disallow /publicapi only; the JSON the site loads, allowed |
| ie | www.irishstatutebook.ie | /eli/<year>/si/ | scraper | yes | 404, no rules |
| it | www.gazzettaufficiale.it | /30giorni/, /gazzetta/serie_generale/ | scraper | yes | 404, no rules |
| mx | sidof.segob.gob.mx | /dof/sidof/notas/ | scraper | yes | /CopiasCert? and about 100 single notes disallowed (documented keyless web service) |
| nl | gegevensmagazijn.tweedekamer.nl/OData/ | Document | API | API | |
| nl | www.officielebekendmakingen.nl, zoek.officielebekendmakingen.nl | /staatsblad, /stb-YYYY-N.html | scraper | yes | disallows only /noindex/*, /zoeken/resultaat*, /resultaten* |
| pa | www.gacetaoficial.gob.pa | /storage/gacetas/<y>/<m>/<n>/GacetaNo_<n>_<ymd>.pdf (Range requests for a 404 probe) | scraper | yes | "Disallow:" with nothing after it (allows all); every HTML page answers an Incapsula challenge and is never requested (20 October 2026, branch gaps-latam) |
| pe | diariooficial.elperuano.pe | /Normas/Filtro | scraper | yes | /NormasElperuano/, /DatosAbiertos/ etc. disallowed; the filter allowed |
| pe | busquedas.elperuano.pe | /dispositivo/ | scraper | yes | Allow / |
| pl | www.gov.pl | /web/premier/wplip-rm, /register-file/*.csv | scraper | yes | Allow / |
| pl | api.sejm.gov.pl | /eli/ | API | API | |
| pt | files.diariodarepublica.pt | /rss/ | scraper | yes | robots.txt answers the app shell: no rules |
| pt | www.consultalex.gov.pt | / | scraper | yes | 404, no rules |
| sk | api-gateway.slov-lex.sk | /internal/elegislativa/legislativne-materialy/ | scraper | yes | 404, no rules (the JSON slov-lex.sk's pages load) |
| sv | www.diariooficial.gob.sv | POST /api/v1/diarios-disponibles, /seleccion/<Id> | scraper | yes | "Disallow:" with nothing after it (allows all); the API needs TLS 1.3 (the Mini's runner Python and GitHub's have it; the laptop's Python 3.9 does not) (20 October 2026, branch gaps-latam) |

### src

| Collector | Host | Kind | Wrapped | Note |
|---|---|---|---|---|
| amendtext_ca (via tools/amendment_text.py, 19 October 2026) | www.ourcommons.ca/members/en/votes/, www.ourcommons.ca/DocumentViewer/, sencanada.ca/en/in-the-chamber/votes/details/, sencanada.ca/en/content/sen/chamber/ | scraper | yes | vote pages and Journals; allowed (ourcommons.ca disallows only /Embed/, /ErrorPage/, /ParlDataWidgets/, /PublicationSearch/, /Search/; sencanada.ca's robots.txt is empty) |
| amendtext_ie (via tools/amendment_text.py, 19 October 2026) | data.oireachtas.ie | API | API | debate records (Akoma Ntoso XML) |
| amendtext_au (via tools/amendment_text.py, 19 October 2026) | data.openaustralia.org.au | API | API | day files, 1 s apart; amendment sheets, Journals and Votes and Proceedings are on www.aph.gov.au / parlinfo.aph.gov.au (403 to robots.txt itself, WAF): a gap per vote, never worked around |
| amendtext_us (via tools/amendment_text.py, 19 October 2026) | api.congress.gov | API | API | keyed (congress_api_key as an X-Api-Key header, never in a URL) |
| amendtext_us | www.congress.gov/<congress>/crec/, www.congress.gov/<congress>/crpt/ | scraper | yes | Congressional Record and Rules report text; allowed, Crawl-delay 2 |
| attendance (via country_attendance) | dadosabertos.camara.leg.br, data.assemblee-nationale.fr, gegevensmagazijn, opendata.camara.cl | API | API | |
| attendance | www.parlamento.pt | scraper | yes | plenary attendance pages; allowed |
| chamber_store (main) | see tools/*_chamber.py | | yes | the shared client of every chamber collector |
| country_clips | www.parlament.gv.at/aktuelles/mediathek/ | scraper | yes | single sittings disallowed by path |
| country_clips | api.ausp.cloud.insysgo.com, par-pcache.simplex.tv | scraper | yes | video files; no robots.txt (404) |
| country_clips | www.assemblee-nationale.fr/dyn/opendata/, videos.assemblee-nationale.fr | scraper | yes | website host; Crawl-delay 30 |
| country_clips | media.lachambre.be/api, www1.lachambre.be | scraper | yes | allowed |
| country_clips | cdn.debatdirect.tweedekamer.nl/api, debatdirect.tweedekamer.nl | scraper | yes | Debat Direct backend; allowed |
| day_sweep_sources (via country_vote_briefs) | www.assemblee-nationale.fr/dyn/17/dossiers | scraper | yes | Crawl-delay 30 |
| day_sweep_sources | www.parlamento.pt, www.sabor.hr | scraper | yes | allowed |
| day_sweep_sources | the rollcall modules' sources | as below | as below | reuses tools/<cc>_rollcalls.py readers; same classification |
| member_intel (tools/member_intel.py) | api.sejm, dadosabertos, data.assemblee, dati.camera.it/sparql, gegevensmagazijn, ws.parlament.ch, www.parlament.gv.at/Filter/api/ | API | no | API only |
| member_intel committee seats (src/member_intel.py fetch_hr, fetch_pt, fetch_be; 20 October 2026) | www.sabor.hr/hr/radna-tijela/, www.parlamento.pt (DAComposicaoOrgaos) and app.parlamento.pt/webutils/docs/, www.dekamer.be/kvvcr/ | scraper | yes (each fetcher wraps its client with `guard`) | allowed; dekamer.be's Crawl-delay 5 honoured |
| member_intel co committee seats (src/member_intel.py fetch_co; 21 October 2026) | www.camara.gov.co (/wp-json/wp/v2/search and /pages, then admin-ajax.php, which robots.txt allows by name), www.senado.gov.co (/index.php/comisiones and each committee's page) | scraper | yes (`guard`) | allowed; no Crawl-delay; about 50 requests a week |
| member_intel ie/us committee seats (20 October 2026) | api.oireachtas.ie, unitedstates.github.io/congress-legislators/ | API | API | documented APIs |
| member_intel registers and groups (UK-parity package 6, 21 October 2026: src/member_registers.py fetch_eu, fetch_pt, fetch_be, fetch_br, fetch_ar; src/member_intel.py fetch_de_groups, fetch_us_cmo, fetch_ca_groups, fetch_pt_groups) | data.europarl.europa.eu/api/v2/meps-declarations; www.parlamento.pt (ROfertasDHList, RDH, DAGPA) and app.parlamento.pt/webutils/docs/; www.ccrek.be (/nl/mandaten/publicaties, /sites/default/files/PDF/); cdn.tse.jus.br/estatistica/sead/odsele/; datos.jus.gob.ar/dataset/ (pages and downloads; never /api/); www.bundestag.de/europa_internationales/parlamentariergruppen; cha.house.gov (the CMO page and its PDF); www.parl.ca/diplomacy/en/ | API (EP) and scraper | yes (every fetcher wraps its client with `guard`; the EP API is exempt as before) | allowed; datos.jus.gob.ar's Crawl-delay 10 honoured; parl.ca's 404 for an interparliamentary group's members page redirects to /ErrorPage/, which robots.txt disallows: the hop is refused, so only the associations are read. Not fetched: www.europarl.europa.eu (AWS WAF challenge), www.sejm.gov.pl (Disallow: / for all but Googlebot), www.sukobinteresa.hr/hr/crm-core/contact/ (disallowed), dadosabertos.tse.jus.br/api/ (disallowed), datos.jus.gob.ar's family-group file (never, by rule) |
| member_intel groups and registers (UK-parity package 8, 21 October 2026: src/member_intel.py fetch_ch_groups, fetch_pl_groups, fetch_at_groups, fetch_hr_groups, fetch_eu_intergroups, fetch_ec; src/member_registers.py fetch_hr, fetch_hu, fetch_cl) | www.parlament.ch/centers/documents/de/ (the two Article 63 ParlG registers); api.sejm.gov.pl/sejm/term10/bilateralGroups; www.parlament.gv.at/dokument/eu-internationales/bilaterales/; www.sabor.hr/hr/medunarodna-suradnja/; data.europarl.europa.eu/api/v2/ (meps, corporate-bodies); www.asambleanacional.gob.ec/es/contenido/; www.sukobinteresa.hr/export/; www.parlament.hu (/keresheto-vagyonnyilatkozatok-kepv, /documents/d/guest/); www.infoprobidad.cl (/Home/Listado, /Declaracion/Declaracion) | scraper, and API (Sejm, EP) | yes (every fetcher wraps its client with `guard`; the documented APIs exempt as before). archive=False where a page carries third parties' or family data: the Swiss registers (secretariats' contacts), the EP Member records (birthday, e-mail), the Croatian CSV, the Hungarian PDFs, the InfoProbidad pages | allowed; sukobinteresa.hr's Crawl-delay 10 and the Asamblea's Crawl-delay 1 honoured. Not fetched: www.sejm.gov.pl (zespoły and declarations; Disallow: / for all but Googlebot), www.sukobinteresa.hr/hr/crm-core/contact/ (disallowed), gdppdf01.camera.it (Disallow: /), internazionale.camera.it, ipu.senate.be, www.senado.es, camara.cl, www.senado.cl, datos.cplt.cl, parlamento.gub.uy, congreso.gob.gt (403), every diputados.gob.mx host (robots.txt times out), senado.gob.mx (403), www3.congreso.gob.pe (disallowed as the guard reads it), www.hcdn.gob.ar (not read, by decision), the Felicitas query API behind parlament.hu's widgets (undocumented POST; not used) |
| member_intel register, Austria (23 October 2026: Chris, 'source the data where we are short'; src/member_registers.py fetch_at) | www.parlament.gv.at/person/unvtrans/BezBegrBVGPar9-NR.html and -BR.html, each with ?json=TRUE | scraper (the site's own JSON switch) | yes (guard) | allowed: /person/ is not among robots.txt's takedown paths; two requests a week. Not fetched for registers: www.senat.gov.pl (Cloudflare challenge, 23 Oct), www.nrsr.sk (BunkerWeb; /opendata/ has no declarations) |

| member_intel cross-party groups, tier 2 (23 October 2026: Chris, 'source the data where we are short'; src/member_intel.py fetch_ar_groups, fetch_it_groups, fetch_be_groups) | www.senado.gob.ar/micrositios/RInternacionalesGrupos; internazionale.camera.it (/uip/bilaterali-amicizia and the PDF it links under /sites/internazionale/files/); ipu.senate.be/ipu/sections_fr.html | scraper | yes (`guard`) | allowed: senado.gob.ar shuts out only the Internet Archive's crawlers, internazionale.camera.it's robots.txt has no rules, ipu.senate.be's robots.txt is absent. internazionale.camera.it and ipu.senate.be answered 403 on 21 October 2026 and 200 on 23 October 2026 (a refusal is a [gap] line). archive=False for the AR page (names its staff) and the BE page (a staff e-mail in its head); the sections' secretaries are never read. One, two and one requests a week |
| src/agendas/hr.py (20 October 2026) | www.sabor.hr/hr/press/najave, /hr/press/<sitting>, /hr/sjednice/dnevni-red | scraper | yes | allowed |
| src/agendas/it.py committee convocations (20 October 2026) | www.camera.it/leg19/76 (weekly tab), /leg19/1099 | scraper | yes | allowed (robots.txt has no rules) |
| www.nrsr.sk (20 October 2026) | the whole site, open data included | blocked | — | BunkerWeb "Bot Detection" page to the laptop and a robots.txt that disallows `/`; the open data is a documented API and still answered the Mini on 20 October. Committee pages (sid=vybory) not read: never worked around |
| datasets-server.huggingface.co/rows, huggingface.co/api/datasets/NaiveNeuron/SloPal (23 October 2026: Chris, 'Try everything here now'; tools/sk_slopal.py) | SloPal, the NR SR's plenary transcripts 2001-2024 (CC BY 4.0, NaiveNeuron) | API (Hugging Face's documented dataset-viewer API) | yes | allowed: datasets-server has no robots.txt (404), huggingface.co `Allow: /`; 3 s a request; the dataset card's licence is checked every run (not CC BY 4.0: nothing read). Never nrsr.sk |
| parlamentsr.sk/api/apps/<app>/entities/MPSpeech/v2/list (15 November 2026: Chris, "try and collect data from it now also"; tools/sk_parlamentsr.py) | Parlament SR (Civis Actum), the MPs' speeches of the NR SR's 9th term as automatic transcripts of the session video, with the PoslanecID | scraper (the site's own public JSON, which its pages load; not documented) | yes (`guard`) | allowed: robots.txt `Allow: /` except the account pages; 2 s a request, 2 to 4 requests a run. No licence stated; reuse request sent to kontakt@parlamentsr.sk on 15 November 2026. Never nrsr.sk |
| zenodo.org (27 October 2026: Chris, "build the Zenodo readers"; src/zenodo.py, tools/sk_zenodo_votes.py, tools/sk_svkcorp.py) | two CC BY 4.0 datasets of the NR SR: Müller's voting dataset (record 18818472) and Mochtak's SVKCorp debates (record 7020474, latest version 18543598) | scraper (not listed as a documented API) | yes (`guard`) | robots.txt read through the guard on 27 October 2026: `Disallow: /api` (so the REST API's `/api/records/<id>` is never asked, though Zenodo documents it), `Allow: /api/records/*/files` (the files listing and each file's `/content`), `Disallow: /api/records/*/files-archive`, `Disallow: /records/*/preview`, `Crawl-delay: 10` (honoured; the readers also set 10 s). The record's metadata and licence come from `/records/<id>/export/json` (allowed), checked every run: not CC BY 4.0, nothing read. Each file is downloaded once and archived under data/raw/zenodo/; a run whose listing gives the same md5 as the archived copy requests no file. About 4 requests a period after the first. Never nrsr.sk's /web/ |
| www.psp.cz/eknih/ (23 October 2026, asked by hand, 9 requests) | the joint Czech-Slovak digital parliamentary library, Czech side | not read | — | robots.txt allows /eknih/ (disallows /cgi-bin/eng/eknih and others); holds the NR SR's stenoprotocols of terms 2 to 4 (1998-2010) only and links every other NR SR term, the 9th included, to www.nrsr.sk/dl/ (OWNER_SCOPES), so no reader was built |
| api-gateway.slov-lex.sk/internal/elegislativa (21 October 2026, tools/sk_slovlex.py) | legislative materials at the Národná rada | allowed (no robots.txt; www.slov-lex.sk `Disallow:` empty) | — | the partial route around nrsr.sk's bot check: bills' stage, result and Collection number; undocumented backend of Slov-Lex's own pages. data.slovensko.sk's NR SR datasets only link back to www.nrsr.sk (not used) |
| vote_brief_sources (via country_vote_briefs) | api.sejm, dadosabertos, dati.camera.it/sparql; www.abgeordnetenwatch.de/api/v2/ (DE, since 16 October 2026) | API | API; abgeordnetenwatch under written permission | API only; DE reads the guarded client as it comes (no unwrapping), 2.5 s apart |

### tools/*_rollcalls.py

| Collector | Host | Kind | Wrapped | Note |
|---|---|---|---|---|
| ar | www.senado.gob.ar | scraper | yes | actas, detalle, verExp, ordenDelDiaResultadoLink (21 Oct 2026), DatosAbiertos export pages; allowed |
| ar | datos.hcdn.gob.ar/api/ | API | API | CKAN |
| ar | es.wikipedia.org/wiki/ | scraper | yes | the Diputados roster's fallback when datos.hcdn.gob.ar refuses it (21 Oct 2026): one page, the current Cámara's list; robots.txt allows /wiki/ |
| ar | votaciones.hcdn.gob.ar | scraper | yes | unreachable (known; TLS handshake timeout from the laptop and the Mini, 21 Oct 2026) |
| ar (tools/ar_hcdn_actas.py) | www.hcdn.gob.ar | scraper | yes | the Diputados actas probe (21 Oct 2026): Mac Mini only (AR4), robots.txt and Crawl-delay asked every run, no retries, at most a listing (plus the home page once) and three actas; never fetched by a Claude session, so unmeasured until its first scheduled run. Since 29 Oct 2026 also the committee agenda (/comisiones/agenda/, one page a run, plus at most 12 meeting pages not read before; src/agendas/ar_hcdn.py), same rules |
| au | data.openaustralia.org.au, handbookapi.aph.gov.au, api.prod.legislation.gov.au | API | no | API only |
| be | www.lachambre.be | scraper | yes | CRI, flwb pages; Crawl-delay 5 |
| bo | diputados.gob.bo/wp-json, apisi.senado.gob.bo | scraper | yes | WordPress and SPA backends; allowed |
| br | dadosabertos.camara.leg.br, legis.senado.leg.br/dadosabertos/ | API | no | API only |
| ch | ws.parlament.ch/odata.svc/ | API | API | |
| ch | www.parlament.ch (Council of States xlsx) | scraper | yes | allowed |
| cl | opendata.camara.cl, tramitacion.senado.cl/wspublico/ | API | API | |
| cl | www.senado.cl | scraper | yes | senators page; allowed |
| cl | datos.bcn.cl/sparql (the sitting senators, when www.senado.cl refuses; 15 November 2026) | API | no | |
| co | www.camara.gov.co (pages, admin-ajax), leyes.senado.gov.co/api | scraper | yes | allowed |
| co | www.datos.gov.co/resource/ | API | API | Socrata |
| do | www.diputadosrd.gob.do/sil/api/ | scraper | yes | SIL backend, undocumented; allowed |
| ec | datos.asambleanacional.gob.ec/ecurul/, www.asambleanacional.gob.ec | scraper | yes | allowed |
| es | www.congreso.es | scraper | yes | opendata pages and files on the website; intermittent |
| fr | data.assemblee-nationale.fr/static/openData/ | API | no | API only |
| gt | www.congreso.gob.gt | scraper | yes | allowed |
| hn | congresonacional.hn, api.congresonacional.hn, enag.gob.hn | scraper | yes | allowed |
| hr | www.sabor.hr | scraper | yes | allowed |
| hu | www.parlament.hu/cgi-bin/web-api-pub/ | API | API | the W-API, keyed; registered with the Office of the National Assembly (see "Hungary's W-API") |
| hu | www.parlament.hu/irom43/ (papers' PDFs, by tools/amendment_text.py --cc hu) | scraper | yes | robots.txt `Disallow:` (empty): allowed (read from the Mini, 20 October 2026) |
| hu | www.parlament.hu/felicitas/api/query/ (the public pages' JSON: votes, papers, members and committees by tools/hu_felicitas.py, speeches and sitting days by tools/hu_chamber.py) | scraper | yes | robots.txt `Disallow:` (empty): allowed (read from the Mini, 13 November 2026); no token; the Mini's address is exempt from the CAPTCHA |
| ie | api.oireachtas.ie | API | no | API only |
| it | dati.camera.it/sparql, dati.senato.it/sparql, service.opdm.openpolis.io | API | no | API only |
| mx | sitl.diputados.gob.mx, gaceta.diputados.gob.mx | scraper | yes | unreachable from the laptop (see above) |
| nl | gegevensmagazijn.tweedekamer.nl/OData/ | API | no | API only |
| pa | www.asamblea.gob.pa | scraper | yes | deputies, orden del dia; allowed |
| pa | sistemas.asamblea.gob.pa | scraper | yes | robots.txt 500: GOES DARK |
| pe | api.congreso.gob.pe (spley), senado/diputados.congreso.gob.pe (wp-json, uploads) | scraper | yes | allowed |
| pl | api.sejm.gov.pl | API | no | API only |
| pt | www.parlamento.pt | scraper | yes | allowed |
| sk | www.nrsr.sk/opendata/ | API | API | |
| sk | www.nrsr.sk/web/ | scraper | refused | vote, print, interpellation and document pages: outside the owner's scope since 21 Oct 2026 (see "Owner scopes"), never asked |
| sv | www.asamblea.gob.sv | scraper | yes | allowed |
| us | api.congress.gov, www.govinfo.gov/bulkdata/, unitedstates.github.io | API | API | |
| us | clerk.house.gov/evs/, www.senate.gov/legislative/LIS/ | scraper | yes | roll-call XML on websites; allowed |
| uy | documentos.diputados.gub.uy/docs/DA*.json | API | API | datos abiertos files |
| uy | documentos.diputados.gub.uy (PDFs), www.impo.com.uy | scraper | yes | allowed; IMPO Crawl-delay 10 |

### tools/*_chamber.py (via src/chamber_store.py; also read by country_live through country_debate_today / country_live_debate)

| Collector | Host | Kind | Wrapped | Note |
|---|---|---|---|---|
| at | www.parlament.gv.at/Filter/api/ | API | API | |
| at | www.parlament.gv.at (gegenstand ?json=TRUE, documents) | scraper | yes | single items disallowed by path |
| be | www.lachambre.be | scraper | yes | Crawl-delay 5 |
| br | dadosabertos.camara.leg.br | API | API | |
| br | www.camara.leg.br (SitCamaraWS, sitaqweb) | scraper | yes | allowed |
| ch | ws.parlament.ch/odata.svc/ | API | API | |
| ch | www.parlament.ch (Amtliches Bulletin) | scraper | yes | allowed |
| fr | data.assemblee-nationale.fr/static/openData/ | API | API | |
| fr | www.assemblee-nationale.fr/dyn/opendata/, questions.assemblee-nationale.fr | scraper | yes | Crawl-delay 30: slower |
| hr | edoc.sabor.hr | scraper | yes | allowed; a host skip ends the walk with one gap |
| nl | gegevensmagazijn.tweedekamer.nl/OData/ | API | API | API only |
| pl | api.sejm.gov.pl | API | API | API only |
| pt | www.parlamento.pt | scraper | yes | allowed |
| sk | www.nrsr.sk/web/ | scraper | refused | outside the owner's scope since 21 Oct 2026 (see "Owner scopes") |

### tools/*_courts.py

| Collector | Host | Kind | Wrapped | Note |
|---|---|---|---|---|
| ca | decisions.scc-csc.ca, www.scc-csc.ca, decisions.fct-cf.gc.ca | scraper | yes | RSS and item pages; allowed |
| co | www.datos.gov.co/resource/ | API | no | API only |
| ec | www.corteconstitucional.gob.ec/wp-json | scraper | yes | allowed |
| pe | www.tc.gob.pe | scraper | yes | Crawl-delay 30 |
| pt | www.tribunalconstitucional.pt | scraper | yes | allowed |
| us | www.supremecourt.gov | scraper | yes | allowed (its static ROBOTS_DISALLOW stays) |

### src/court_sources (via tools/country_courts.py, 21 October 2026)

Constitutional and supreme courts for sixteen more editions (parity package
6). One guarded client per country (`guard()`); none of these hosts is in
DOCUMENTED_APIS, so robots.txt is asked for every request, including the
documented open-data APIs (BOE, Rechtspraak, RIS). Probed 20 and 21 October
2026 from the laptop.

| Reader | Host | Kind | Note |
|---|---|---|---|
| fr | echanges.dila.gouv.fr/OPENDATA/CONSTIT/ | open-data bulk (tar.gz increments) | allowed |
| es | www.boe.es/datosabiertos/api/boe/sumario/ | documented API | allowed; www.tribunalconstitucional.es answers a "Voight-Kampff Browser Test" JavaScript challenge: not read |
| nl | data.rechtspraak.nl/uitspraken/zoeken | documented API | allowed |
| at | data.bka.gv.at/ris/api/v2.6/Judikatur | documented API | **robots.txt changed**: read 20 October 2026 (Last-Modified that day) it is only "User-agent: DG_JUSTICE_CRAWLER" and Sitemap lines, no '*' group and no Disallow, so allowed; it was "User-agent: * Disallow: /" (see the AT row of the government documents table). Since 23 October 2026 under RIS-IT Support's written permission and conditions ("Written permissions"): asked only inside their hours, through `src/ris_ogd.RisClient`; outside them, or on a refusal, www.vfgh.gv.at/rss/rss_Feed.de.xml ("Disallow:" empty) |
| it | www.gazzettaufficiale.it | scraper (issue index, issue, decision pages) | no robots.txt (404); www.cortecostituzionale.it answers a Radware CAPTCHA page after its home page: not read; dati.cortecostituzionale.it (allowed) has only whole-archive ZIPs |
| be | fr.const-court.be/judgments | scraper (Nuxt payload) | allowed; the Court's /api/ is disallowed on its language hosts and its /apis page forbids mass download: not used, nor reached through www. |
| ch | search.bger.ch/ext/eurospider/ | scraper (daily lists) | Crawl-delay 2 honoured; /php/azabvger, /php/taf, /php/jurivoc disallowed and never asked |
| pl | trybunal.gov.pl | scraper | allowed; its wyroki RSS is an empty channel; ipo.trybunal.gov.pl robots.txt unreachable (read as Disallow: /); saos.org.pl disallows /api/ |
| sk | static.slov-lex.sk | scraper (Zbierka zákonov register and texts) | no robots.txt (404); www.ustavnysud.sk's decisions search is behind Google reCAPTCHA: not read |
| hr | narodne-novine.nn.hr | scraper (official part, per issue) | allowed (its Disallow list names other articles and kategorija=3); sljeme.usud.hr, where usud.hr links its decisions, is "Disallow: /" |
| hu | alkotmanybirosag.hu | scraper (Next.js payload) | no robots.txt (404); the payload's PDF links on an IP host and public.mkab.hu are never followed |
| ie | www.bailii.org/recent-decisions-ie.html; www.irishlegal.com/category/case-reports and /articles/ | scraper (interim, since 3 Nov 2026) | BAILII disallows /ie (judgment pages linked, never fetched), the root recent-decisions page is allowed; Irish Legal News allows all; 5 s a request on each. judgments.courts.ie (where www.courts.ie/judgments 301s since 28 Oct) is robots.txt `Disallow: /` for everyone (probed 3 Nov, Last-Modified 2 Nov): not asked, nor www2/ww2/highcourtsearch.courts.ie. Asked the Courts Service (Conor O'Reilly) 3 Nov for written permission and the planned API. 23 Dec 2026: he asked us to hold off until he confirms in writing; every courts.ie host is held to no path in OWNER_SCOPES, and the judgments.courts.ie reader is built switched off (docs/ie-judgments-reader.md) |
| br | www.stf.jus.br, portal.stf.jus.br | scraper (weekly Informativo) | allowed (portal disallows /processos, never asked); transparencia.stf.jus.br 403 even for robots.txt; jurisprudencia.stf.jus.br a POST-only search |
| ar | sjconsulta.csjn.gov.ar | JSON behind a web page | no robots.txt (404); www.cij.gov.ar redirects into a path www.csjn.gov.ar disallows; datos.csjn.gov.ar disallows /api/ |
| mx | www.scjn.gob.mx | scraper (comunicados list) | allowed; sjf2/www2.scjn.gob.mx answer an Incapsula challenge, bj.scjn.gob.mx 403 for robots.txt, www.internet2.scjn.gob.mx a JavaScript redirect loop: none read |
| au | www.hcourt.gov.au | none | robots.txt unreachable (stream reset after TLS): Disallow: /; AustLII lists 403; JADE outlines disallowed. **Not collected** |

### Other tools

| Collector | Host | Kind | Wrapped | Note |
|---|---|---|---|---|
| au_debates | www.openaustralia.org.au | scraper | yes | allowed |
| prov_collect sk (src/ingest/prov_sk.py, 28 October 2026) | www.legassembly.sk.ca (/legislative-business/bills/, the Progress of Bills PDF it links); publications.saskatchewan.ca/api/v1/ (categories 1560 and 1595, product lists, products, format downloads) | scraper (the public JSON API Publications Saskatchewan's own pages call, no key) | yes (prov_fetch.Context) | robots.txt 404 on both (no rules); each host spaced 2 s (prov_sk.HOSTS). Bill and chapter texts are read to classify only; the King's Printer's terms speak of "personal use" for Freelaw, flagged for Chris |
| au_division_brief | data.openaustralia.org.au | API | no | API only (au_rollcalls.make_client) |
| au_schedule | handbookapi.aph.gov.au, api.prod.legislation.gov.au | API | no | |
| bo_questions | apisi.senado.gob.bo, diputados.gob.bo/wp-json | scraper | yes | allowed |
| pq_answers (bo) | apisi.senado.gob.bo/images/ | scraper | yes | the answer PDFs the Senate API links; allowed (20 October 2026, branch gaps-latam) |
| pe_questions, pq_answers (pe) | api.congreso.gob.pe/visor-pedidos-informacion-service/ | scraper | yes | robots.txt 404 (no rules); the JSON the Congreso's public pedidos viewer calls (20 October 2026, branch gaps-latam) |
| amendment_text (do) | www.diputadosrd.gob.do/sil/api/sesion/documentos, s-sil.camaradediputados.gob.do:8095/ReportesGenerales/VerDocumento | scraper | yes | both robots.txt 404 (no rules); the SIL's session documents and the actas (20 October 2026, branch gaps-latam) |
| pa_tallies | legispan.asamblea.gob.pa/api/search/record | scraper | yes | robots.txt answers the app's page (no rules); the plenary actas' full text (20 October 2026, branch gaps-latam) |
| mx_reservas | gaceta.diputados.gob.mx/Gaceta/66/ | scraper | yes | not measured: the host times out from the UK; robots.txt is asked on GitHub's runner (20 October 2026, branch gaps-latam) |
| mx_gaceta (tools/mx_gaceta.py, src/agendas/mx.py; 23 October 2026) | gaceta.diputados.gob.mx/Gaceta/66/ (day issues, Anexo O, OV, III and III-k), sitl.diputados.gob.mx/LXVI_leg/curricula.php | scraper | yes | not measured: the hosts refuse the UK; robots.txt is asked on GitHub's runner. Built on the raw archive's day issues and Wayback copies |
| be_senators | nl.wikipedia.org/w/api.php (action=parse, and generator=links with pageprops); query.wikidata.org/sparql (P3298) | API | API | the Belgian Senate's roster (28 October 2026): www.senate.be is behind a Cloudflare challenge and is never asked. Three requests a week, a second apart |
| be_regions | ws.vlpar.be/e/opendata/, www.parlement-wallonie.be/opendata/ | API | API | the Flemish Parliament's open-data web services and the Walloon Parliament's documented Open Data (13 October 2026) |
| be_regions | ws.vlpar.be/api/search/ | scraper | yes | the Flemish website's search route; robots.txt redirects to the host's access page (no rules) |
| be_regions | www.parlement.brussels, www.pfwb.be | scraper | yes | the Brussels dossier file behind the website; the PFWB pages; both allowed |
| ca_committee_reports | www.ourcommons.ca, www.parl.ca, sencanada.ca | scraper | yes | allowed (12 October 2026) |
| ca_committees | www.ourcommons.ca, www.parl.ca | scraper | yes | allowed |
| ca_senate_committees | sencanada.ca | scraper | yes | allowed (12 October 2026) |
| ca_openparliament | api.openparliament.ca | API (third party) | no (documented API) | robots.txt reads `User-agent: * / Disallow: /` (checked 22 October 2026; openparliament.ca itself disallows only `/search`), but the API's page invites programs; listed under DOCUMENTED_APIS by Chris's decision (22 October 2026: "Treat it as a documented API"). openparliament.ca has not been contacted and its API mailing list not joined, pending his OK. Since the same day's second round (Chris, more of the House from openparliament.ca while the House refuses us) it also reads `/bills/`, `/bills/<session>/<number>/`, `/politicians/<slug>/` (MP contact details, each at most weekly), `/committees/`, `/committees/<slug>/` and `/committees/meetings/?date__gte=` on the same terms: one request at a time a second apart, `version=v1`, never `/search`, never the main site; a 429 or a refusal stops the part for the run (the main site: since 22 October 2026 its committee meeting pages only, see parts 9 and 10 below) |
| social_posts (22 November 2026: Chris, "Approve both oEmbeds") | publish.twitter.com, publish.x.com, graph.facebook.com, web.archive.org, members' own websites | API (X oEmbed), scraper (the rest) | no (X oEmbed, documented API), yes (the rest) | Members' X and Facebook posts, one post at a time by its link (tools/social_posts.py). X's and Meta's oEmbed are their official, documented embedding APIs; their hosts' robots.txt refuse every path to our UA (read live 22 November 2026), so both are listed under DOCUMENTED_APIS by Chris's decision. Meta's oEmbed answers with no token but returns an empty frame with no post text, so the collector does not use it: Facebook text comes from the post's Wayback capture (og:description). X's undocumented syndication feed (cdn.syndication.twimg.com, robots.txt refuses us) is NOT listed and never requested. The Wayback index and captures, and members' websites, are read through the guard |
| ca_openparliament (parts 9 and 10, 22 October 2026: Chris, 'Build all 4') | openparliament.ca (the main site), api.openparliament.ca | scraper (main site), API | yes (main site), no (API) | The main site's robots.txt is read at run time through the guard: `User-agent: * / Disallow: /search` (read live 22 October 2026, 33 bytes). Only House committee meeting pages are requested (`/committees/<committee>/<session>/<n>/`, `site_url` refuses any other path and `/search`), for "On the agenda" (study titles); each meeting ahead at most daily, two seconds apart, at most 40 a run. Part 10 (the Thursday Business of the House) reads the API's `/speeches/?document=` on the API's terms above |
| ca_parlinfo (22 October 2026: Chris, 'Build all 4') | lop.parl.ca, query.wikidata.org/sparql | scraper, API | yes (lop.parl.ca), no (Wikidata) | lop.parl.ca/robots.txt answers 200 (read live 22 October 2026) and allows `/sites/ParlInfo/default/en_CA/People/Profile?*` (the bare path is disallowed; `/ParlinfoWebAPI/` is not named). But the profile page and the web API behind it both answer **403 with Cloudflare's "Just a moment..." challenge** (`cf-mitigated: challenge`), as on 21 October: a bot check, never worked around. ONE profile request a run (three seconds apart on the host), recorded as a gap; the ParlInfo ids come from Wikidata's P6616. The ParlInfo sitting calendar is on the same host: not read |
| member_photos (Canada's House of Commons, 22 October 2026: Chris, 'Build all 4') | query.wikidata.org/sparql, commons.wikimedia.org/w/api.php, upload.wikimedia.org, thumb.wikimedia.org | API, images | no (both APIs documented), yes (images, through src/portraits.Robots) | commons.wikimedia.org/robots.txt disallows `/w/` to every agent (read live 22 October 2026: "Friendly, low-speed bots are welcome viewing article pages, but not dynamically-generated pages please"), which covers `/w/api.php`; Chris asked for the licence "from Commons API extmetadata", and the MediaWiki Action API is documented for programs (API:Etiquette: requests in series, `maxlag`, a User-Agent with a contact), so `https://commons.wikimedia.org/w/api.php` alone is listed in DOCUMENTED_APIS: the file pages and everything else on the host still ask. upload.wikimedia.org's robots.txt is read for the images (allowed, 22 October 2026). One SPARQL request and one imageinfo request per 50 files, a second apart, `maxlag=5` (a maxlag answer is a gap for the run) |
| ca_senate_debates | sencanada.ca | scraper | yes | allowed |
| ch_cantons (CH7, 13 October 2026) | parlzhcdws.cmicloud.ch, ogd.parl.apps.be.ch, ge.ch, www.vd.ch, www4.ti.ch | scraper and open data | yes (GuardedClient, no exemptions) | all allowed on 13 October 2026 (cmicloud and ogd.parl 404, ge.ch serves a web page as robots.txt); Ticino's acts search is disallowed and not used. data.bs.ch and data.tg.ch (`/api/` disallowed): the Grand Council datasets only, read with written permission since 13 October 2026 (see "Written permissions"); data.bl.ch likewise (the Landrat datasets 13090, 13140, 13130, 13080, branch `ch-bl-ods`). Not read because robots.txt refuses: daten.sg.ch (`/api/`), www.ag.ch (`/grossrat`). Added 13 October 2026 (access-routes), all allowed: grosserrat.bs.ch (disallows `/api/`, not used; since `bs-gribs` its `/component/gribs` exports, allowed, are Basel-Stadt's primary business source), baselland.talus.ch (disallows `/*searchTerm=`, not used; Basel-Landschaft's fallback since `ch-bl-ods`), www.ratsinfo.sg.ch (serves its app page as robots.txt: no rules), grgeko.tg.ch (allows all), gesetzessammlungen.ag.ch (disallows its search paths, not used) |
| cl_senate_parties | datos.bcn.cl/sparql | API | no | |
| country_agenda, country_petitions, country_attendance, country_vote_briefs, country_debate_today, country_live_debate | (drivers) | | yes | wrapped once, see above |
| devolved_brief | parl-monitor-partner.vercel.app, github.com | own | no | our own site and repository |
| fetch_portraits | (many) | scraper | already | src/portraits.Robots reads robots.txt per run |
| fr_hatvp | www.hatvp.fr/livraison/ | API | no | HATVP open-data files |
| fr_senat | data.senat.fr/data/ | API | no | |
| hr_party_history | edoc.sabor.hr | scraper | yes | allowed |
| hu_gazette | magyarkozlony.hu | scraper | yes | feed, listing, PDFs; allowed |
| hu_karzat_backfill | api.github.com, raw.githubusercontent.com | API | no | our own repository |
| it_senato_dump | raw.githubusercontent.com | API | no | the Senate's OpenData repository, files at one commit (CC BY 3.0, 13 December 2026); never dati.senato.it |
| it_senato_amendments | dati.senato.it/sparql, api.github.com, raw.githubusercontent.com | API | API | the Senate's AkomaNtosoBulkData repository (12 October 2026): git trees API and raw files; github.com's robots.txt sends programs to the API, both hosts answer 404 for robots.txt |
| ie_debates, ie_questions | api.oireachtas.ie | API | no | |
| ie_division_brief | api.oireachtas.ie, data.oireachtas.ie | API | no | |
| ie_schedule | www.oireachtas.ie | scraper | yes | allowed |
| oireachtas_tv (live_clip, country_clips ie; 1 December 2026) | www.oireachtas.ie (video-on-demand day pages only, never a query string), video.oireachtas.ie, dail./seanad.oireachtas.ie, api.oireachtas.ie (/api/schedule) | scraper | yes | allowed: www Disallow /*? honoured; video. 403 (no rules); dail./seanad. answer the stream (no rules); api. allows all. Read 1 December 2026 |
| member_intel | (see src/member_intel) | API | no | |
| member_service | www.congreso.es, www.parlament.gv.at/person/ | scraper | yes | intermittent (congreso.es); AT also read robots.txt itself |
| member_service | the national APIs | API | API | |
| member_service (ca, 21 Oct 2026) | www.ourcommons.ca/Members/en/<id>/roles/xml | export | yes | allowed (robots.txt disallows only /Embed, /ParlDataWidgets, /PublicationSearch, /Search). Parlinfo (lop.parl.ca) answers a Cloudflare JavaScript challenge (403): never worked around, not read |
| member_service (us, 21 Oct 2026) | unitedstates.github.io/congress-legislators/ | documented | no (DOCUMENTED_APIS) | |
| member_service (eu, 21 Oct 2026) | data.europarl.europa.eu/api/v2/ (meps, corporate-bodies) | API | no (DOCUMENTED_APIS) | Crawl-delay 2 kept as the host throttle |
| member_service (hr, 21 Oct 2026) | www.sabor.hr/hr/zastupnici/<slug> | scraper | yes | allowed; the page's birth date and place are never read into the store |
| nic_gaceta | www.lagaceta.gob.ni | scraper | yes | robots.txt 404 |
| nic_probe | verifica.asamblea.gob.ni | scraper | yes (probe_refusal) | allowed |
| nl_eerstekamer | www.eerstekamer.nl | scraper | yes | allowed |
| party_colours | query.wikidata.org/sparql | API | no | |
| pe_ocr | senado/diputados.congreso.gob.pe uploads | scraper | yes | allowed |
| review_photos | ourcommons, sencanada, ola.org, assembly.ab.ca, legassembly.sk.ca, api.lims.leg.bc.ca, gov.mb.ca, legnb.ca | scraper | yes | allowed; legnb Crawl-delay 10 |
| uy_diario | www.diputados.gub.uy (PDFs) | scraper | yes | allowed |
| us_division_brief | www.govinfo.gov/bulkdata/ | API | API | |
| us_division_brief | clerk.house.gov, www.senate.gov | scraper | yes | allowed |
| us_live (via country_debate_today, 23 Oct 2026) | clerk.house.gov/floor/<date>.xml | scraper | yes | allowed |
| au_live (via country_debate_today, 23 Oct 2026) | live.reps.gov.au/docs/vp/<date> | scraper | yes | robots.txt 404: no rules |
| us_federal_register | www.federalregister.gov/api/ | API | no | |
| us_record | api.govinfo.gov | API | API | |
| us_record | www.govinfo.gov (metadata, content) | scraper | yes | allowed |
| us_schedule | docs.house.gov, www.senate.gov | scraper | yes | allowed |
| us_states | v3.openstates.org, data.openstates.org | API | no | |
| us_states_legiscan | api.legiscan.com (keyed, optional) | API | no | legiscan.com itself answers a Cloudflare challenge: never bypassed |
| us_states_direct | ftp.legis.state.tx.us/bills/ | API (FTP) | no | the Council's Acceptable Use notice asks data users to use the FTP; FTP has no robots.txt |
| us_states_direct | www.kslegislature.gov/li/api/ (KLISS), downloads.leginfo.legislature.ca.gov | open data | yes | robots.txt 404 on both (no rules), 13 October 2026 |
| us_states_routes | www.palegis.us/data (LDPC bill history) | open data | yes | robots.txt has one group, for the UserWay scanner only; /data is open to all, 13 October 2026 |
| us_states_routes | documents.house.mo.gov (House XML exports) | open data | yes | allowed; Crawl-delay 20 honoured |
| us_states_routes | arkleg.state.ar.us (bill, activity and vote pages) | scraper | yes | allowed (only ChatGPT's agents are disallowed) |
| ve_news | www.asambleanacional.gob.ve | scraper | yes | allowed |
| sp_agenda (15 October 2026) | www.parliament.scot (`/chamber-and-committees/whats-on-and-watch-live/whats-on?dateFrom=`) | scraper | yes | allowed: robots.txt disallows only `/sitecore`, `/temp/`, `/upload/`, `/xsl/` and app folders. The old Business Bulletin paths 301 to webarchive.nrscotland.gov.uk (the new site's catch-all for unknown paths); not followed, not used |
| sp_agenda | data.parliament.scot (`/api/MotionsQuestionsAnswersMotionsBusiness?motionfilter=programme`) | open data | yes | robots.txt 404 (no rules); the Parliament's open-data API, asked anyway like the rest of the client |
| sd_agenda (15 October 2026) | business.senedd.wales (`/mgWebService.asmx/`) | API (ModernGov web service) | yes | robots.txt answers the Azure WAF's 403 page (a 4xx: no rules, RFC 9309). The web service's 200s keep `src/http`'s breaker from closing the host (see "Hosts that refuse us"). The web service answers the identified UA with 200 and XML; the host's web pages (calendar, agenda pages) answer that UA and every non-browser client 403, and are not read. The browser UA src/http.py keeps for this host is removed on this client |
| ve_news_crawl, ve_probe | www.asambleanacional.gob.ve (and any probed URL) | scraper | yes (probe_refusal) | allowed |
| uk_petitions (16 October 2026) | petition.parliament.uk (`/petitions.json?state=open` or `closed`, `&page=N`, `/petitions/<id>.json`) | public JSON behind the website (treated as a scraper) | yes | allowed: robots.txt disallows only admin, check, signing, sponsor and thank-you paths |
| govuk_docs (16 October 2026) | www.gov.uk (`/api/search.json`, `/api/content/<path>`) | documented API (not on DOCUMENTED_APIS, so asked) | yes | allowed: robots.txt disallows only `/*/print$` and `/search/all*` |
| govuk_docs | www.ofcom.org.uk (`/consultations-and-statements` and each consultation's page) | scraper | yes | allowed: robots.txt disallows `/episerver/`, `/utils/`, search and filter query strings; see "UK regulators" below |
| govuk_docs | www.england.nhs.uk (`/publication/feed/?paged=N` and each publication page) | scraper (a website's RSS) | yes | allowed: robots.txt disallows only `/wp-admin/` |

## UK regulators (16 October 2026)

The UK edition's regulator consultations (src/ingest/regulators.py) declared
Ofcom, GMC and EHRC as BLOCKED on 7 September 2026: all three answered 403 to
every non-browser client. Re-tried from the laptop on 16 October 2026 with the
identified UA, looking for legitimate alternative routes before keeping the
gap (never a browser UA, a proxy or a challenge bypass):

| Regulator | Tried | Result | What the edition reads now |
|---|---|---|---|
| Ofcom | www.ofcom.org.uk robots.txt, home page, `/consultations-and-statements`, a consultation page; `/rss`, `/feeds/rss` (no feed exists: 404); Ofcom's gov.uk organisation | the site answers 200 to our UA again; robots.txt allows the listing and the pages. Ofcom's gov.uk organisation holds 401 documents (statistics announcements and guidance), not its consultations | tools/govuk_docs.py reads the listing (title, description, site section) and each consultation on our ground's page for its closing date ("Consultation closes: 4 November 2026"), into govuk_docs (source 'ofcom'); its gov.uk organisation is read with the publications. Ofcom left regulators.BLOCKED |
| EHRC | equalityhumanrights.com home page, `/consultations`, `/rss.xml`, `/en/rss.xml`, `/feed`, `/sitemap.xml`; robots.txt; EHRC's gov.uk organisation | every page, feed and sitemap answers 403 (a Cloudflare check); robots.txt itself answers (a managed file that allows `User-agent: *`, disallows AI crawlers by name) but the block is the bot check, which we never pass. EHRC's gov.uk organisation holds 64 documents, among them the Equality Act 2010 Code of Practice for services (5 August 2026) | gov.uk organisation `equality-and-human-rights-commission` read by tools/govuk_docs.py with the publications. Still a declared gap (regulators.BLOCKED) for everything published only on its own site |
| GMC | www.gmc-uk.org home page, robots.txt, `/rss`, `/feed`, `/sitemap.xml`; gmc.citizenspace.com, consultations.gmc-uk.org (do not resolve); gov.uk organisation `general-medical-council` | 403 to everything, robots.txt included; no Citizen Space host; no gov.uk organisation (404) | nothing: declared gap (regulators.BLOCKED). Not yet tried: whether gmc-uk.org answers GitHub's runners (a probe workflow would say; not dispatched from the laptop) |
| NHS England | www.england.nhs.uk robots.txt, `/feed/`, `/publication/feed/` | the WordPress publication feed answers (RSS 2.0, 10 items a page, `?paged=N`), with NHS England's own topic categories; the feed's descriptions are empty, so each page's summary is read | tools/govuk_docs.py, source 'nhs-england' (first read: "Guidance on NHS staff facilities", 15 October 2026, single-sex facilities). Its statistics also reach gov.uk (organisation `nhs-england`). The Citizen Space consultations listing stays in regulators.py |

## Government documents: blocked hosts and the alternatives tried (16 October 2026)

For the gov_docs layer (src/gov_docs.py). Nothing below was bypassed: no
browser user agent, no challenge solved, no token taken from a site's code,
TLS verification never switched off. Each blocked route is a gap or was
replaced by a legitimate alternative.

| Country | Host | Refusal | Alternative |
|---|---|---|---|
| NL | www.internetconsultatie.nl | robots.txt `User-agent: * Disallow: /` | **22 October 2026: written permission** from Logius (KOOP) for the RSS feed of open consultations and for KOOP's SRU search on repository.overheid.nl (see "Written permissions"); gov docs `icrss`, `stb`, `stcrt`, `kst`. **20 October 2026 (branch gaps-europe): found.** KOOP's bulk repository repository.officiele-overheidspublicaties.nl (no robots.txt: 404, asked every run; described by KOOP at /officielepublicaties/ and in its SRU manual) carries the Wetgevingskalender: each draft's internet consultation with its start and, once closed, its end (gov docs 'ic', 'wgk'); the Tweede Kamer's OData prints each voorhang's term (Zaak.Termijn; gov docs 'vh'). Still a gap: an OPEN consultation's closing date (the calendar enters it only after it closes). Still `Disallow: /`: repository.overheid.nl (KOOP SRU), zoekservice.overheid.nl, linkeddata.overheid.nl, open.overheid.nl, wetgevingskalender.overheid.nl (linked for people, never fetched); data.overheid.nl disallows /data/ |
| PL | legislacja.gov.pl | `Disallow: /` | the Council of Ministers' register CSV on www.gov.pl (drafts, no deadlines), Dziennik Ustaw and Monitor Polski through the ELI API; isap.sejm.gov.pl, dziennikustaw.gov.pl, monitorpolski.gov.pl are `Disallow: /` (links only) |
| IE | www.gov.ie | CloudFront 403 "Request blocked", robots.txt included | irisoifigiuil.ie (robots.txt refuses us), data.gov.ie (Disallow /api/; its catalogue search finds statistics, no consultations register), merrionstreet.ie and ncca.ie (403), hse.ie (no consultations page), hiqa.ie, cnam.ie, electoralcommission.ie, lawreform.ie, citizensassembly.ie, tusla.ie (allowed, no list with closing dates), assets.gov.ie (no listing). Read instead: statutory instruments from the Irish Statute Book. Consultations: a gap. GitHub's runners tried 16 October 2026 (probe-hosts.yml run 38899782777, honest UA): robots.txt answered the same 919-byte CloudFront 403 "Request blocked", so the probe stopped the host and the consultations listing was not asked. Blocked from the Mini, the laptop and GitHub alike: no reader built. **20 October 2026: three routes read** (the next section): the Department of Enterprise on its own host (enterprise.gov.ie sitemap and pages), General Schemes at pre-legislative scrutiny (Oireachtas API committee debates), Coimisiún na Meán's RSS feed |
| AT | data.bka.gv.at (RIS OGD API) | was robots.txt `User-agent: * Disallow: /` | **23 October 2026: written permission** from RIS-IT Support (see "Written permissions"): the Bundesgesetzblatt (gov docs `bgbl`) and the Begutachtungsentwürfe (gov docs `begut`) are read under their conditions. www.ris.bka.gv.at (Myra "Security Check", 503) is still never fetched |
| BE | www.ejustice.just.fgov.be (Moniteur belge; also moniteur.be, staatsblad.be) | robots.txt disallows /cgi/, /eli/, /mopdf/, /loi/, /wet/ and the rest | no Moniteur dataset on data.gov.be; news.belgium.be, premier.be, belgiquelex.be answer 403. Read instead: belgium.be news and consultations, FPS Health, FPS Justice, IEFH. Rechecked 20 October 2026: still every listing path disallowed (/eliwet/ is allowed but is only the ELI help page, which documents /eli/arrete/YYYY/MM as the machine listing: ask for exactly that in the permission email); the Council of State's monthly lists of published legislation-section opinions (raadvst-consetat.be ?page=lastmonthWetLeg_MM, allowed) name each royal decree with an opinion, but only by matter, with no title, and only after the decree is published (its texts under /dbx/ are disallowed), so nothing can be tagged and no draft is ever seen: not built. Route: a written permission from the FPS Justice |
| FR | www.vie-publique.fr; www.legifrance.gouv.fr; www.info.gouv.fr; sante.gouv.fr | a JavaScript and cookie wall; 403; Incapsula 403; an F5 bot page | the JORF from DILA's open data (echanges.dila.gouv.fr), the ecology ministry's consultations site, solidarites.gouv.fr RSS. The PISTE Legifrance API needs an account: not created |
| BR | www.in.gov.br (DOU) | `Disallow: /`; INLABS a WAF page and a login | Senado Dados Abertos legislation list (laws, MPs, decrees) |
| MX | www.dof.gob.mx; cofemersimir.gob.mx / conamer.gob.mx | certificate for another host; do not resolve or hostname mismatch | SIDOF's documented web service (sidof.segob.gob.mx); CONAMER's draft regulations: a gap |
| ES | www.juventudeinfancia.gob.es, www.dsca.gob.es | TLS failures under the laptop's LibreSSL 2.8.3 (certificate signature failure; handshake failure) | read as Disallow: / with a gap every run; a Python with a current OpenSSL may read them |
| AU | www.ag.gov.au, www.dss.gov.au, www.infrastructure.gov.au, www.esafety.gov.au | robots.txt unreachable (timeouts): Disallow: / | consultations.health.gov.au (Citizen Space API) and the Federal Register of Legislation; consult.industry/dcceew/education are JavaScript apps with no documented API |
| PT | diariodarepublica.pt | an OutSystems app whose data calls need an anti-forgery token from its scripts | the official RSS feeds on files.diariodarepublica.pt (latest issue only) |
| HR | esavjetovanja.gov.hr | a Blazor Server app, content only over a websocket | the government's open-data copy of the consultations on data.gov.hr (refreshed about monthly) |
| CO | www.diariooficial.gov.co | does not resolve | SUCOP drafts (mirrored) |

## Europe gaps round: hosts classified (20 October 2026, branch gaps-europe)

Every one is asked through `guard()`; none is added to DOCUMENTED_APIS or
PERMISSIONS.

| Reader | Host (paths) | Class | robots.txt | Note |
|---|---|---|---|---|
| tools/eu_committees.py (src/eu_cmte_agenda.py) | emeeting.europarl.europa.eu (/emeeting/plmrep/meeting/events/, /OJ/oj, /organs/) | web backend (undocumented) | 404, no rules; asked every run | the agenda route was found in the service's own JavaScript (AGENDA="OJ/oj"); www.europarl.europa.eu answers an AWS WAF challenge to programs (robots.txt included): never fetched. The tool's client is now guarded (it was a plain HttpClient) |
| src/amendtext_eu.py (21 Oct 2026) | data.europarl.europa.eu/api/v2/plenary-documents/ (API, exempt) and data.europarl.europa.eu/distribution/... -> redmapl3.europarl.europa.eu/RedmapFront/media/ | API + files | robots.txt Allow / (Crawl-delay 2); redmapl3: 404, no rules; every hop asked | the English DOCX of the amendment range the vote names; www.europarl.europa.eu never asked |
| src/amendtext_ar.py (21 Oct 2026) | www.senado.gob.ar/parlamentario/parlamentaria/ordenDelDiaResultadoLink/, /<id>/downloadOrdenDia | web page + PDF | robots.txt shuts out only the Internet Archive's crawlers | the Senate's Orden del Día and its annexes; nothing from HCDN (AR4) |
| tools/eu_committees.py | consilium.europa.eu, register.consilium.europa.eu | refused | 403 Cloudflare challenge | Council agendas: a gap, no route |
| src/secondary_leg_sources/eu.py | data.europarl.europa.eu/api/ | API (exempt, as before) | - | DEA and RPS procedures |
| src/secondary_leg_sources/eu.py | oeil.secure.europarl.europa.eu (/oeil/en/procedure-file) | web page | 404, no rules; asked | read only for procedures on our ground |
| src/secondary_leg_sources/eu.py | webgate.ec.europa.eu/regdel | not read | 404 | its search POST answers 403 to programs; not worked around |
| src/agendas/de.py | www.bundesrat.de (/DE/plenum/to-plenum/, /SharedDocs/TO/) | web pages | allowed; Crawl-delay 30 (honoured) | /SiteGlobals/ (but its RSS), /DE/Service/, /EN/Service/ are disallowed and not used |
| src/gov_doc_sources/nl.py ('ic') | repository.officiele-overheidspublicaties.nl (/wgk/) | KOOP's bulk repository | 404, no rules; asked every run | the Wetgevingskalender's daily event files and fiches |
| src/pq_answers_de.py | dserver.bundestag.de (/btp/) | the Bundestag's open-data XML | 404, no rules; asked | the Plenarprotokoll XML DIP links (fundstelle.xml_url) |
| src/pq_answers_at.py | www.parlament.gv.at (/dokument/XXVIII/NRSITZ/...html) | web pages | allowed for these paths | the Fragestunde's protocol fragments |
| src/pq_answers_es.py (23 Oct 2026) | www.congreso.es (/es/busqueda-de-iniciativas mostrarDetalle record pages; /l15p/ registered question and reply PDFs) | web pages + PDFs | robots.txt disallows only some BOCG Serie B and recruitment PDFs; asked every run; paced 3 s | the written question's record page and the reply the BOCG Serie D lists for it; the Serie D issue itself is not downloaded |
| src/pq_answers_hr.py | edoc.sabor.hr (/Views/ZastupnickoPitanjeView.aspx) | web pages | 404, no rules | the oral question's fonogram |
| src/amendtext_it.py | dati.camera.it/sparql | API (exempt, as before) | - | now the fallback for motion texts |

## gov.ie: the routes tried, 20 October 2026

Chris (20 October 2026): "Find other ways to browse gov.ie". www.gov.ie
still answers `CitizenGO-ParlMonitor/1.0` with the CloudFront 403 ("Request
blocked"), robots.txt included, from the laptop, the Mini and GitHub's
runners. Every candidate below was asked through `src/robots_guard.guard`
(robots.txt read, every redirect hop asked) with the honest user agent and
nothing else: no other user agent, no browser, no archive or third-party
copy, no key from a site's code. What is read is in
`src/gov_doc_sources/ie.py` (sources `dete`, `pls`, `cnam`, beside `isb`).

| Route | Answer | Outcome |
|---|---|---|
| www.gov.ie (consultations, publications, press releases, the Government Legislation Programme) | 403 to robots.txt and to every page | blocked: permission is the only route (email draft below) |
| merrionstreet.ie, www.merrionstreet.ie (Government Information Service) | 302 to www.gov.ie/en/news/, which answers 403 | blocked (the service now lives on gov.ie) |
| Legacy departmental hosts: health.gov.ie, education.ie, justice.ie, taoiseach.gov.ie, agriculture.gov.ie, finance.gov.ie, housing.gov.ie, per.gov.ie, chg.gov.ie, opw.ie, decc.gov.ie, emergencyplanning.ie | 301/302 into www.gov.ie | blocked: the guard follows the hop into the same 403 |
| **enterprise.gov.ie** (Department of Enterprise, Tourism and Employment) | robots.txt allows all but MJ12bot; sitemap.xml (about 5,900 URLs with lastmod) and pages answer | **read** (`dete`): consultations (closing dates from the page), publications, department news |
| assets.gov.ie (gov.ie's file host) | robots.txt allows all but named AI crawlers; a file by its full URL answers 200 (two PDFs cited in Dáil written answers); its root and /sitemap.xml answer 403 | works for a known URL, but nothing lists its files. Dáil written answers 15 September to 16 October 2026 (133 records via the Oireachtas API) cite 26 assets.gov.ie links, none to the Legislation Programme. URLs are never guessed. Not a reader |
| data.gov.ie (CKAN) | robots.txt disallows /api/ and every faceted search; /catalog.rdf (DCAT, 229 pages) and /feeds/*.atom answer | allowed but empty for us: statistics only (CSO tables, departmental registers); the Department of the Taoiseach publishes no dataset, no department publishes consultations or the programme there |
| api.gov.ie, www.transport.gov.ie | resolve to gov.ie's origin load balancers (govie-prod-cms-lb, govie-prod-frontend-lb) | **not asked**: reaching an origin behind the CDN that refuses us would be going round the block; no public gov.ie API is documented |
| citizensinformation.ie, ireland.ie (Foreign Affairs), ncca.ie, ombudsman.ie | CloudFront or WAF 403 to robots.txt | blocked |
| irisoifigiuil.ie (state gazette) | robots.txt `Disallow: /` | not read (unchanged) |
| **api.oireachtas.ie /v1/debates** (documented API) | committee debate records with every section and its text | **read** (`pls`): each "General Scheme of the ... Bill: Discussion" section, the public step after the Government approves a scheme on the Legislation Programme |
| The Legislation Programme in the Oireachtas record | ministers cite it in written answers ("The Autumn Legislative Programme, published on 16 September, sets out the 32 Bills ... prioritised for publication") | never linked or listed there: no reader |
| opac.oireachtas.ie (Library), the docs-laid page | robots.txt disallows; CAPTCHA | not read (unchanged) |
| **www.cnam.ie** (Coimisiún na Meán, the media and online safety regulator) | robots.txt allows; WordPress RSS | **read** (`cnam`): ten newest posts, 'Consultations' category, closing dates from the post text |
| hse.ie, tusla.ie, hiqa.ie, oco.ie, teachingcouncil.ie, electoralcommission.ie, citizensassembly.ie and the other agencies | answer | **read** since 20 October 2026: the next section |
| dataprotection.ie, ncse.ie, housingagency.ie | answer | not read (off our issue areas) |

**Draft email to the gov.ie web team (not sent; Chris's decision).** gov.ie's
contact is the Office of the Government Chief Information Officer's digital
team (the "Contact" link in the gov.ie footer; webmaster address to be
confirmed from a browser, since we cannot read the site):

> Subject: Automated access to gov.ie for a parliamentary monitoring service
>
> Dear gov.ie team,
>
> I run a small parliamentary monitoring service for CitizenGO, a civil
> society organisation, which tracks Irish legislation, Oireachtas business
> and Government consultations and publications. Our client identifies
> itself honestly as "CitizenGO-ParlMonitor/1.0 (contact: <address>)", obeys
> robots.txt and fetches about once a week, a few hundred requests at most,
> throttled to one request a second or slower.
>
> www.gov.ie currently answers this client with a CloudFront 403
> ("Request blocked"), robots.txt included, so we cannot read the
> consultations list, Government press releases, departmental publications
> or the Government Legislation Programme. We have not tried to work round
> the block (no other user agent, no browser automation).
>
> Could you either allow our user agent, or tell us of an official feed or
> API (RSS, a sitemap, a content API) that we may use for the consultations,
> publications, press releases and the Legislation Programme? We would
> follow any rate limit or condition you set, and would record your
> permission in our code alongside the others we hold.
>
> With thanks,
> Chris Joyce, CitizenGO

## Irish agencies, 20 October 2026

Chris (20 October 2026): "Build readers for the other Irish agencies", to
fill what www.gov.ie would have given. Every host was asked through
`src/robots_guard.guard` (robots.txt read, every redirect hop asked, a
Crawl-delay honoured) with `CitizenGO-ParlMonitor/1.0` and nothing else.
The readers are in `src/gov_doc_sources/_ie_agencies.py`, run as sources of
`src/gov_doc_sources/ie.py` inside the existing `bash tools/gov_docs_step.sh
ie` step.

| Host | robots.txt | Route read | Outcome |
|---|---|---|---|
| about.hse.ie (the HSE; www.hse.ie's press release address now lands here) | disallows only /api/v2/download-file/file_based_publications/ and /hcp-publications/ | `/news/?page=N`, `/publications/?page=N` (ten dated items a page, N from 1; page 0 is an empty shell) | **read** (`hse`), at most 30 pages a section |
| www2.hse.ie (health A to Z) | allows | sitemap1.xml (2,716 URLs) | not read: patient information, not documents |
| www.hiqa.ie | Drupal defaults (/admin/, /search/, /core/ ...) | `/hiqa-news-updates?page=N` (twelve dated items a page) | **read** (`hiqa`), at most 12 pages; `/rss.xml` is centre inspection reports only; `/reports-and-publications/consultations` and `/all-publications` answered 503 four times (not retried harder) |
| www.tusla.ie | `User-agent: *` and nothing else | `/news/` (one page, dated lead lines) | **read** (`tusla`); /feed/ 404; sitemap.xml has one lastmod for every URL (regenerated), so no window |
| www.oco.ie (Ombudsman for Children) | WordPress: /wp/wp-admin/ only | `/wp-json/wp/v2/posts`, `/wp-json/wp/v2/library` | **read** (`oco`) |
| www.ihrec.ie | allows `*`; `Content-Signal: search=yes,ai-train=no,use=reference`; disallows named AI crawlers (not us) | `/news-press`, `/publications`, then `/<section>/p2` ... (dated, labelled cards) | **read** (`ihrec`), at most 6 pages a section; /feed/ and sitemap_index.xml 404; sitemap.xml is 15 MB with one lastmod (June 2026) for all |
| www.lawreform.ie | Yoast: `Disallow:` (nothing) | `/wp-json/wp/v2/posts` | **read** (`lrc`); its consultation papers and reports are announced as posts |
| ahrra.ie (Assisted Human Reproduction Regulatory Authority) | WordPress: /wp-admin/ only | `/wp-json/wp/v2/posts` | **read** (`ahrra`); its own name is struck before matching |
| www.decisionsupportservice.ie | Drupal defaults; Crawl-delay honoured (about 10 s a request) | `/news-events` (one page, dated cards) | **read** (`dss`) |
| www.teachingcouncil.ie | WordPress: /wp-admin/ only | `/wp-json/wp/v2/posts` | **read** (`tc`) |
| www.electoralcommission.ie | WordPress: /wp/wp-admin/ only | `/wp-json/wp/v2/posts` (/feed/ answered 500) | **read** (`ec`) |
| citizensassembly.ie | allows (wpforms uploads only) | `/wp-json/wp/v2/posts` | **read** (`ca`); dormant: newest post November 2024 |
| nda.ie | disallows /css/, /fonts/, /js/, /publications/p* | `/news` (one page, dated cards) | **read** (`nda`); sitemap.xml (Screaming Frog) has no lastmod in the window |
| www.hrb.ie | Yoast: `Disallow:` (nothing) | `/wp-json/wp/v2/posts`, `/wp-json/wp/v2/publication` | **read** (`hrb`); /feed/ answers an HTML page |
| www.medicalcouncil.ie | `Disallow:` (nothing) | the press release list (month headings, no day) | **read** (`mc`): the date stored is the month's first day, the status says "month only"; sitemap.xml has no lastmod in the window |
| www.nmbi.ie | allows but /search* | googlesitemap.xml (297 URLs) | not read: section pages, not dated documents (two consultation pages) |
| www.thepsi.ie / www.psi.ie | Drupal defaults | sitemap.xml with lastmod | not read: lastmod is an edit date (a 2023 survey shows October 2026) and pages carry no date |
| ncca.ie (curriculum council: SPHE and RSE) | 403 to robots.txt | none | blocked |
| www.attorneygeneral.ie | 403 to robots.txt | none | blocked (the Statute Book, `isb`, is the AG's and is read) |
| Comhairle na nOspidéal | | | dissolved in 2005 (functions in the HSE): nothing to read |
| The gender recognition register | | | not public (Gender Recognition Act 2015): nothing to read |

WordPress's REST API (`/wp-json/wp/v2/`) is WordPress's own public,
documented interface, served by every WordPress site and disallowed by none
of these robots.txt files; it is still asked through the guard like any
other path (it is not in `DOCUMENTED_APIS`).

## Regional forward agendas (16 October 2026)

`tools/regional_agenda.py <cc>` (src/regional_agenda.py, one module per
country in src/regional_agendas/), a step of each regional weekly through
`tools/regional_agenda_step.sh`. Every request goes through
`src.robots_guard.guard` (robots.txt asked per host per run and on every
redirect hop; documented APIs pass unasked as everywhere else). A refused
route is a region with status `blocked`; a region with no permitted,
readable route is `no-route`, each with its note, printed every run and
kept in `regional_agenda_runs`. The per-region detail is in each regional
scope doc's "Forward agenda (regional_agenda, 16 October 2026)" section.

| Module | Host (path) | Kind | Asks robots.txt | Notes |
|---|---|---|---|---|
| regional_agendas/us | v3.openstates.org (/events) | API | no (documented API) | free key in the X-API-KEY header only; at most 30 a run, 6.5 s apart, written to the uss_api_ledger before sending (225 a UTC day shared with tools/us_states.py) |
| regional_agendas/us | wslwebservices.leg.wa.gov (/CommitteeMeetingService.asmx/) | API | yes | robots.txt 404 (no rules); the Legislature's documented web service, HTTP GET binding |
| regional_agendas/us | capitol.texas.gov (/MyTLO/RSS/RSS.aspx) | scraper | yes | allowed (/MyTLO/RSS/ not disallowed); /TLODOCS/ is disallowed, so meeting notices are linked, never fetched (each meeting a booked slot) |
| regional_agendas/es | www.parlamentodeandalucia.es (/webdinamica/portal-web-parlamento/actividadparlamentaria/agendasemanal.do, calendariodesesiones.do) | scraper | yes | allows all |
| regional_agendas/es | www.parlament.cat (/web/actualitat/agenda/, /web/actualitat/ordre-dia/, /web/composicio/ple-parlament/calendari-anual/) | scraper | yes | allows /web; /apl, /ext, /pls disallowed (never read) |
| regional_agendas/es | www.cortsvalencianes.es (/es/actividad/actualidad/agenda) | scraper | yes | Drupal default; agenda paths allowed |
| regional_agendas/es | www.ccyl.es (/Agenda/Semana, /Agenda/Evento, /Actividad/PlenosPrevistos) | scraper | yes | disallows /*agenda.do*, /*agenda.html*, /*.rss$; these paths allowed |
| regional_agendas/es, es_regions | www.legebiltzarra.eus (/agenda/..., /portal/es/transparencia/open-data), through the Spanish in-country route | scraper + XML | yes | `Disallow: /` but for five named crawlers (10 Dec 2026); read under the 7 December switch |
| regional_agendas/es | www.youtube.com (/feeds/videos.xml, the Parlament de les Illes Balears' own channel) | Atom feed | yes | robots.txt disallows the feed path; not obeyed since 7 Dec 2026 (the feed is published for readers) |
| es_regions | www.cepc.gob.es (the BOPARL page, /sites/default/files/*/BOPARL_*.pdf) | scraper + PDF | yes | Drupal default; these paths allowed (11 Dec 2026) |
| regional_agendas/es | www.parcan.es (/actividad/calendario/, /reuniones/futuras.py, /reuniones/asuntos.py) | scraper | yes | Crawl-delay 3 honoured; /api/, /api2/ disallowed (never read) |
| regional_agendas/es | www.cortesaragon.es (/Semana-actual.2237.0.html, /Proxima-semana.2335.0.html, /Acto-programado.2319.0.html, /fileadmin/_DMZMedia/comunicacion/web/varios/calendario.csv) | scraper + CSV | yes | /*?id=* disallowed (index.php?id= never used; realurl paths instead) |
| regional_agendas/es | parlamento-cantabria.es (/agenda-semana) | scraper | yes | Drupal default; allowed |
| regional_agendas/es | Madrid, Galicia, Navarra, Asturias (bot walls: Sucuri, Akamai, Cloudflare, a bot test); Castilla-La Mancha, Murcia, Extremadura (robots.txt) | - | - | blocked, never bypassed; País Vasco, Illes Balears no answer from the UK; La Rioja no readable route |
| regional_agendas/at | www.wien.gv.at (/politik/rathaus-sitzungstermine, /infodat/suchergebnisse) | scraper | yes | allowed; /infodat/ergli and /infodat/sukri disallowed, never used |
| regional_agendas/at | noe-landtag.gv.at (/sitzungen, /sitzungen/XX/<date>) | scraper | yes | Allow: / |
| regional_agendas/at | www.land-oberoesterreich.gv.at (/60566.htm) | scraper | yes | allowed; landtag.ooe.gv.at (Tagesordnung) not fetched: its certificate does not verify (never bypassed) |
| regional_agendas/at | pallast2.stmk.gv.at (/pallast-p/api/pub/materials/meetings/next/, /pallast-p/pub/meeting) | API/scraper | yes | no robots.txt on the host (no rules) |
| regional_agendas/at | www.salzburg.gv.at (/pol/landtag/lt-termine) | scraper | yes | allowed; service.salzburg.gv.at (LPI) robots.txt answers 503, not used |
| regional_agendas/at | www.tirol.gv.at (/landtag/sitzungen/) | scraper | yes | allowed; lte.tirol.gv.at Disallow: / (not used) |
| regional_agendas/at | vorarlberg.at (/web/landtag/tagesordnungen) | scraper | yes | allowed (/documents/, /o/, /suche/ barred, not used) |
| regional_agendas/at | www.bgld-landtag.at (/landtagssitzungen/) | scraper | yes | allowed |
| regional_agendas/at | www.ktn.gv.at | - | yes | User-agent: * Disallow: / (Google and Bing only): Kärnten blocked |
| regional_agendas/ch | api.openparldata.ch (/v1/meetings, /v1/agendas, /v1/groups) | open data API | yes | allowed; CC BY 4.0 ("Source: OpenParlData.ch"); a third-party republisher, read for fifteen cantons (Aargau left out while its own host refuses us; question with Chris) |
| regional_agendas/ch | parlzhcdws.cmicloud.ch (/parlzh3/cdws/Index/SITZUNGENDETAIL/searchdetails) | API | yes | robots.txt 404 (no rules); the index kantonsrat.zh.ch's own calendar asks |
| regional_agendas/ch | ge.ch (/grandconseil/sessions/seances/, /grandconseil/sessions/seances-odj-lion/) | scraper | yes | no rules |
| regional_agendas/ch | www.vd.ch (/gc/seances-du-grand-conseil) | scraper | yes | allowed |
| regional_agendas/ch | www4.ti.ch (/poteri/gc/attivita/ordine-del-giorno/, /calendario-delle-sedute) | scraper | yes | allowed; the acts search stays disallowed, not used |
| regional_agendas/ch | parlement.vs.ch (/api/fe/v1/parl_sessions, /api/fe/v1/parl_session) | API (the app's JSON) | yes | empty robots.txt (no rules) |
| regional_agendas/ch | kr-geschaefte.zug.ch (/gast/traktandenlisten) | scraper | yes | allowed |
| regional_agendas/ch | www.fr.ch, www.parlinfo.fr.ch | - | yes | /fr/, /search/, ?page and /node/ disallowed (parlinfo redirects to /node/): Fribourg blocked |
| regional_agendas/be | ws.vlpar.be (/e/opendata/verg/komende, /verg/<id>/agd) | API | no (documented API) | DOCUMENTED_APIS; covers the coming week only |
| regional_agendas/be | www.parlement-wallonie.be (/opendata/agenda_od.php) | open data | no (documented API) | DOCUMENTED_APIS |
| regional_agendas/be | nautilus.parlement-wallon.be (/Archives/<ses>/ODJS, ODJC PDFs) | scraper | yes | allowed; orders of the day via pypdf |
| regional_agendas/be | www.parlement.brussels (/agenda/) | scraper | yes | only GPTBot disallowed |
| regional_agendas/be | weblex.irisnet.be (/display_pdf.php?info=convoc_fr) | scraper | yes | allowed; weblex.brussels (the linked host) has a mismatched TLS certificate, never bypassed |
| regional_agendas/be | www.pfwb.be (/agenda, /agendas/*) | scraper | yes | empty Disallow |
| regional_agendas/be | www.parlementfrancophone.brussels (/agenda, /agenda/convocations/*) | scraper | yes | empty Disallow |
| regional_agendas/be | pdg.be | - | yes | Cloudflare 403, robots.txt included: blocked |
| regional_agendas/it | www.consiglio.regione.lazio.it (/, ?vw=homeCommissioni) | scraper | yes | allowed; the Aula odg views (?vw=elencolavoriaula, tbl_lavori_aula_odg2) are disallowed and not read |
| regional_agendas/it | www.cr.campania.it (/atti-e-documenti/DG-attivita/ordine-del-giorno-prossime-sedute, /crccmsintegrationservices/...prendiDocumento) | scraper | yes | allowed; Crawl-delay 10 honoured |
| regional_agendas/it | www.ars.sicilia.it (/agenda/lavori-aula, /agenda/sedute-commissioni, /agenda/{aula,commissione}/YYYYMMDD) | scraper | yes | robots.txt 404 (no rules) |
| regional_agendas/it | www.assemblea.emr.it (/agenda/ics_view) | iCalendar | yes | allowed; only search paths disallowed |
| regional_agendas/it | www.consiglio.regione.toscana.it (/aula/prox-sedute.aspx, /default.aspx?nome=odg_seduta) | scraper | yes | robots.txt 404 (no rules) |
| regional_agendas/it | www.consiglio.marche.it (/attivita/assemblea/sedute/) | scraper | yes | robots.txt 404 (no rules) |
| regional_agendas/it | www.consiglio.provincia.tn.it (/attivita/convocazioni/Pages/Convocazioni-per-data.aspx) | scraper | yes | allowed; /opendata/ and /normattiva/ disallowed, not used |
| regional_agendas/it | www.consiglioregionale.calabria.it (/, /portale/Istituzione/Commissioni/VisualizzaOdG) | scraper | yes | allowed |
| it_regions | arianna.cr.piemonte.it (/iterlegfo/indiceCronoProgetti.do, /iterlegfo/elencoProgetti.do) | scraper | yes | allowed (/allegati/ and /dwd/ disallowed, not read) |
| regional_agendas/it, it_regions | www.consregsardegna.it (/xvii-legislatura/lavori/.../convocazioni/, /convocazione/..., /wp-json/wp/v2/posts) | scraper + JSON API | yes | only /wp-admin/ disallowed (10 Dec 2026) |
| regional_agendas/it | www.consiglio.regione.abruzzo.it (/agenda-sedute-consiliari, /sites/default/files/seduta_consiliare/documenti/*.pdf), through the Italian in-country route | scraper + PDF | yes | Crawl-delay 10 honoured; paths allowed |
| regional_agendas/it, it_regions | giac.consiglio.puglia.it (/web/progetti-legge, /web/mozioni, /web/timeline/N, /web/odg, /web/comm/odg) | scraper | yes | robots.txt not obeyed since 7 Dec 2026 (it is the project's switch, config/robots.yaml) |
| regional_agendas/it, it_regions | atticonsiglio.consiglio.basilicata.it (/AD_Elenco_Atti_Segreteria_Commissioni) | ASP.NET form | yes | robots.txt not obeyed since 7 Dec 2026; www.consiglio.basilicata.it's /consiglio-api is not read |
| it_regions | demetra.regione.emilia-romagna.it (/al/form/, /al/hit-page) | scraper | yes | robots.txt answers a web page, so no rules |
| regional_agendas/it, it_regions | wdd.consiglio.vda.it (/consiglio/ilaweb20.nsf/Atti.xsp, Atto.xsp, Convocazioni.xsp, Convocazione.xsp) | XPages form | yes | robots.txt not obeyed since 7 Dec 2026 |
| regional_agendas/it, it_regions | www.consiglio.regione.fvg.it (/pagineinterne/Portale/IterLeggi/*, /pagineinterne/Portale/Attivita/*, /consreg/documenti/agenda/*.pdf) | ASP.NET form + PDF | yes | robots.txt not obeyed since 7 Dec 2026 |
| regional_agendas/it | www.consiglio.regione.lombardia.it (the agenda page, its meeting search, /wps/wcm/connect/*.pdf) | JSON + PDF | yes | robots.txt not obeyed since 7 Dec 2026 |
| regional_agendas/it | Veneto (Akamai 403) | - | yes | blocked, never bypassed |
| regional_agendas/ca | www.ola.org (/en/legislative-business/house-documents/..., /en/ajax/calendar-month/<date>) | scraper | yes | only /*? disallowed; path URLs only |
| regional_agendas/ca | www.assnat.qc.ca (/fr/travaux-parlementaires/calendrier-travaux.html[?Date=]) | scraper | yes | allowed; /json/ and /scripts/ disallowed and not used (so the calendar JSON is not read) |
| regional_agendas/ca | www.leg.bc.ca (/parliamentary-business/parliamentary-calendar) | scraper | yes | Drupal standard; allowed |
| regional_agendas/ca | www.assembly.ab.ca (/assembly-business/assembly-records/order-papers, /assembly-business/committees), docs.assembly.ab.ca (/LADDAR_files/docs/houserecords/op/) | scraper | yes | sitemap line only |
| regional_agendas/ca | www.legassembly.sk.ca (/api/days, /api/documents), docs.legassembly.sk.ca (/legdocs/Assembly/Orders/) | API (the site's calendar JSON) | yes | robots.txt 404 (no rules) |
| regional_agendas/ca | www.gov.mb.ca (/legislature/business/orderpaper.pdf, sessional_order_<y>.pdf, /legislature/committees/meeting_notices.html and notice PDFs) | scraper | yes | `*` allows /legislature/; named AI crawlers refused, our UA not (as for prov_collect, 2 Oct) |
| regional_agendas/ca | www.legnb.ca (/en/calendar/<y>-<m>) | scraper | yes | Crawl-delay 10, honoured |
| regional_agendas/ca | nslegislature.ca (/get-involved/calendar/ical/legislative-assembly, /ical/committee) | iCalendar | yes | Crawl-delay 10, honoured |
| regional_agendas/ca | www.assembly.nl.ca (/HouseBusiness/OrderPapers/) | scraper | yes | allowed |
| regional_agendas/ca | www.ntassembly.ca (/file/orders, /committees/upcoming-meeting-dates) | scraper | yes | allowed |
| regional_agendas/ca | www.assembly.pe.ca (Radware CAPTCHA), yukonassembly.ca (Cloudflare 403) | - | - | blocked, never bypassed; Nunavut publishes no order paper ahead (no-route) |
| regional_agendas/au | www.parliament.vic.gov.au (/api/calendar/twelve-months) | API (the page's JSON) | yes | names only Facebook crawlers; 2 s throttle |
| regional_agendas/au | dynamic-content-api.parliament.sa.gov.au (/api/documentlibrary, /api/GetFileDownloadLink), prodinterappst.blob.core.windows.net | API | yes | robots.txt 404 (no rules) |
| regional_agendas/au | search.parliament.tas.gov.au (/search/quicksearch/<y>/sittingdays.html, the Notice Papers database search, its .docx files) | scraper (search engine) | yes | robots.txt 404 (no rules) |
| regional_agendas/au | NSW, ACT, NT (Cloudflare 403), QLD, WA (Azure WAF 403) | - | - | blocked, never bypassed; NSW's API host carries only past Hansard |
| regional_agendas/de (NW) | www.landtag.nrw.de (/cms/render/live/.../kalender/contentArea/*, /home/der-landtag/tagesordnungen/) | scraper | yes | allowed (old MM documents, the document search and videos disallowed, not used) |
| regional_agendas/de (BY) | www.bayern.landtag.de (/aktuelles/tagesordnungen/, /webangebot3/views/tagesordnungdirektanzeige/) | scraper | yes | allowed (/webangebot2/Vorgangsmappe, /service/suche, eID disallowed, not used) |
| regional_agendas/de (BW) | www.landtag-bw.de (/resource/calendar/.../terminkalender.ics, /de/aktuelles/tagesordnungen, /resource/blob/) | iCalendar + scraper | yes | allows everything |
| regional_agendas/de (NI) | www.landtag-niedersachsen.de (/fileadmin/calendar_abo/, /rss/, /parlamentsdokumente/) | iCalendar + RSS | yes | allowed |
| regional_agendas/de (HE) | hessischer-landtag.de (/termine/) | scraper | yes | allowed |
| regional_agendas/de (SN) | www.landtag.sachsen.de (/de/aktuelles/plenarsitzungen/, /ausschusssitzungen/) | scraper | yes | lists allowed; /de/aktuelles/sitzungskalender (agendas, ics) disallowed and never fetched; edas.landtag.sachsen.de disallows all: sittings only |
| regional_agendas/de (BE) | www.parlament-berlin.de (/termine/ical/) | iCalendar | yes | allowed (/opendata/, /suche/, Pari2013 disallowed, not used): sittings only |
| regional_agendas/de (BB) | www.landtag.brandenburg.de (/cms/detail.php RSS, /sixcms/detail.php) | RSS + scraper | yes | allows everything |
| regional_agendas/de (HB) | sd.bremische-buergerschaft.de (/termine/ics/, /tops/) | iCalendar + scraper | yes | allowed; *.pdf disallowed, never fetched |
| regional_agendas/de (HH) | www.hamburgische-buergerschaft.de (/aktuelles/termine/...!search, /resource/blob/) | scraper | yes | allowed |
| regional_agendas/de (MV) | www.landtag-mv.de (/plenum-und-ausschuesse/plenum/aktuelle-plenarwoche, /fileadmin/) | scraper | yes | allowed |
| regional_agendas/de (RP) | api.landtag-rlp.de (/api/meeting/filteredList) | API (the site's own) | yes | robots.txt 404 (no rules); dokumente.landtag.rlp.de's robots.txt answers 302s ending on the Landtag's HTML home page: no rules since 16 October 2026 (Chris), so the Einladung PDFs are read |
| regional_agendas/de (ST) | www.landtag.sachsen-anhalt.de (/service/terminuebersichten) | scraper | yes | allowed: plenary dates only |
| regional_agendas/de (SH) | www.landtag.ltsh.de (dayMonthKalenderGetter.jsp, /infothek/wahl20/plenum/, /export/sites/ltsh/) | JSON + scraper | yes | allowed |
| regional_agendas/de (TH) | www.thueringer-landtag.de (/fileadmin/calendar_abo/, /plenum/sitzungstermine/, /uploads/tx_tltcalendar/) | iCalendar + scraper | yes | allowed |
| regional_agendas/de (SL) | www.landtag-saar.de | - | yes | robots.txt unreachable (TCP timeout): nothing fetched (no-route) |
| regional_agendas/br | legis-api-portal-prd.al.sp.gov.br (/sessoes-plenarias/, /colegiado/) | API (the ALESP portal's own JSON) | yes | robots.txt 404 (no rules); www.al.sp.gov.br disallows only /web, /StaticFile and some repositories |
| regional_agendas/br | dadosabertos.almg.gov.br (/api/v2/comissoes/reunioes/pesquisa, /api/v2/plenario/reunioes/) | open data | yes | /api/v2/ allowed since 14 October 2026 at our request; paging and sorting (p=, tp=, ord=, ordenacao=) still disallowed and never built |
| regional_agendas/br | www2.alerj.rj.gov.br (/ordemdodia/, /ordemdodia/pauta/) | scraper | yes | robots.txt answers the home page (no rules); about 30 s a request; 5 s throttle |
| regional_agendas/br | transparencia.assembleia.pr.leg.br (/plenario/pautas/*/ajax), storage2.assembleia.pr.leg.br (PDFs) | scraper (portal JSON + PDFs) | yes | empty Disallow |
| regional_agendas/br | www.alepe.pe.gov.br (/agenda, /ordem-do-dia/ POST; /detalhe-ordem-do-dia/) | scraper | yes | empty Disallow |
| regional_agendas/br | www.al.ce.gov.br (/agenda) | scraper | yes | only /banco-de-imagens/download/ disallowed |
| regional_agendas/br | www.alepa.pa.gov.br (/Home/Page/PautasdoPlenario, /Legislativo/DetalhesPauta) | scraper | yes | allows all |
| regional_agendas/br | sapl.al.{pb,am,al,pi,ro,to,ac}.leg.br (/api/sessao/sessaoplenaria/, /api/sessao/ordemdia/) | API (SAPL REST) | yes | /api/ allowed; Crawl-delay 60 honoured (the seven houses are asked in parallel, one request at a time per house); sapl.al.rr.leg.br answers 403 to robots.txt: blocked |
| regional_agendas/mx | congresoyucatan.gob.mx (/, /gaceta/sesiones-pleno/, /storage/uploadCey/*.pdf) | scraper + PDF | yes | empty Disallow |
| regional_agendas/mx | www.congresojal.gob.mx (/agenda-parlamentaria/mes/) | scraper | yes | Crawl-delay 10 honoured; path allowed |
| regional_agendas/mx | www.congresochihuahua.gob.mx (/sesiones.php, /ordenDia.php) | scraper | yes | names search engines and AI bots only; others allowed |
| regional_agendas/mx | www.congresoqroo.gob.mx (/agenda/, /ordenesdia/) | scraper | yes | robots.txt 404 (no rules) |
| regional_agendas/mx | www.cbcs.gob.mx (/, the Orden del Día category) | scraper | yes | robots.txt 404 (no rules) |
| regional_agendas/mx | congresodurango.gob.mx (/gacetas-de-la-lxx-legislatura/, /comision-permanente/, /Archivos/LXX/GACETAS/*.pdf), through the Mexican in-country route | scraper + PDF | yes | CONTRALORIA paths only disallowed |
| regional_agendas/mx | Puebla (Cloudflare), San Luis Potosí (Sucuri), Campeche (robots.txt Disallow: /) | - | - | blocked, never bypassed; CDMX's certificate names another host (robots.txt unreadable, nothing fetched) |
| regional_agendas/pl | bip.mazovia.pl (/pl/bip/sejmik/sesje-sejmiku/, /komisje-sejmiku/planowane-posiedzenia.html) | scraper | yes | allowed |
| regional_agendas/pl | bip.slaskie.pl (/sejmik_wojewodztwa/sesje_sejmiku/projekty_uchwal/) | scraper | yes | allowed; slow host, 3 s |
| regional_agendas/pl | bip.malopolska.pl (/api/menu/437636/articles, /api/articles/<id>) | the BIP app's JSON | yes | allowed (only admin and listed article pages disallowed) |
| regional_agendas/pl | bip.pomorskie.eu (/api/articles/60421, .docx downloads) | the BIP app's JSON + DOCX | yes | allowed |
| regional_agendas/pl | bip.dolnyslask.pl (/api/articles/107616, /api/articles/99529) | the BIP app's JSON | yes | allowed |
| regional_agendas/pl | sejmik.podkarpackie.pl (/prace-sejmiku/sesje, /prace-sejmiku/posiedzenia-komisji, /images/sesje_7/*.docx) | scraper + DOCX | yes | allowed (Joomla system folders and /api/ disallowed, not used) |
| regional_agendas/pl | bip.kujawsko-pomorskie.pl, bip.lodzkie.pl, bip.warmia.mazury.pl, bip.wzp.pl (sitting notices and porządek obrad pages) | scraper | yes | allowed; *.esesja.pl stays behind a Cloudflare bot check, never bypassed |
| regional_agendas/ar | parlamentaria.legislatura.gob.ar (/webservices/Json.asmx/GetAgendasMesCurso, GetAgendasDiaById, GetSesionesMesCurso) | the site calendar's XML web service | yes | robots.txt 404 (no rules); 3 s |
| regional_agendas/ar | www.hcdiputados-ba.gov.ar (/), intranet.hcdiputados-ba.gov.ar (/reuniones/OD_*.pdf) | scraper + PDF | yes | robots.txt 404 (no rules); 5 s |
| regional_agendas/ar | legislaturacba.gob.ar (/agenda/, /wp-json/wp/v2/eventos) | scraper + WordPress REST | yes | allows all but /wp-admin/; 3 s |
| regional_agendas/pe | www.gob.pe (/institucion/<slug>/informes-publicaciones/tipos/91-agenda-de-sesion-de-consejo-regional, 93- for Lima Metropolitana) | scraper | yes | allowed (/admin/ and ?sheet= disallowed only); 3 s |

## Tests

`tests/test_robots_runtime.py`: the API exemption (a documented API is never
asked about robots.txt, the website beside it is), Crawl-delay, and one
collector per family (`src/agendas/it.py`, `src/petition_sources/fr.py`,
`tools/gt_rollcalls.py`, `tools/hr_chamber.py`) for a disallowed path, a 503
robots.txt and a 404 one. `tests/robots_fakes.guarded_api()` builds a
`guard()`-wrapped fake. `PatientReadTests` (fake client and clocks): a
timeout then success is allowed, three timeouts are Disallow: / with one gap
inside 150 s, the collector's budget caps the retries, a prompt 503 gets one
retry then Disallow: /, a 404 is no rules at once, a saved copy under 24 h is
used when the host is unreachable and one over 24 h is ignored.
`WrittenPermissionTests`: a listed dataset prefix is fetched with no
robots.txt read although robots.txt disallows `/api/`; an unlisted dataset,
the catalogue and every other path on the same host are still asked and
refused; with no permissions passed, the listed prefix is asked too; every
`PERMISSIONS` entry is dated, attributed, dataset-narrow and listed here. `tests/test_sv_rollcalls.py`'s main() test now serves
robots.txt as 404.
