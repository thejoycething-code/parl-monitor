# In-country routes for geo-blocked parliament sites

**Rule (Chris, 10 December 2026, project instructions):** a geographic
(country-only) block on a public parliamentary site may be routed around with a
VPN or proxy in that country. It does not extend to bot checks, CAPTCHAs, WAF
challenges, logins or IP blocks aimed at us. Free routes first; Chris decides
any spending.

**No paid routes and no VPNs for now (Chris, 10 December 2026, 23:13 UTC):** only
the free in-country routes below are used. A host they cannot reach is a gap;
do not propose a paid proxy or a VPN for it.

## How a host qualifies

`tools/geo_probe.py` asks each host in `config/geo_probe_hosts.tsv` once from
three places: our own connection (UK), a Tor exit in the UK (same country,
different address), and a Tor exit in the host's own country. Verdicts:

| verdict | meaning | action |
|---|---|---|
| geo | UK and UK exit refused; home exit got a real page, no challenge | route it |
| ip-block | UK exit answered, our address did not | left alone |
| challenge | a challenge page on any route | left alone |
| open | answers us directly now | nothing needed |
| down-everywhere | home exit failed too | recheck later; may need another in-country route |

Only "geo" hosts go into `config/geo_routes.yaml` (a host covers its
subdomains). Anything that shows a challenge through the route later is a
refusal like any other: the fetcher records the gap and stops.

## The route

- `tools/geo_tor.sh` runs one Tor per country (`ExitNodes {cc}`,
  `StrictNodes 1`, data in `~/pm-tor/<cc>`): SocksPort 9150+i, HTTPTunnelPort
  9250+i, i = ar 0, us 1, mx 2, it 3, es 4, ca 5, au 6, ve 7, ni 8, gb 9.
  Argentina's (9150/9250) is shared with the HCDN collector.
- `tools/mini_run.sh` runs `geo_tor.sh ensure` before every job and exports
  `GEO_PROXY_<CC>=127.0.0.1:<HTTPTunnelPort>` for each exit that is up.
  `GEO_ROUTES=0` in `~/runner/settings` turns it off.
- `src/http.py` sends a routed host's requests through that proxy with
  CONNECT (TLS end to end, verified against the real host); same honest
  User-Agent, throttle, retry and raw archive. Without the variable the host
  is asked directly, as before. A client built with its own opener (the
  Mexican collectors', for the Chamber's missing intermediates) is routed
  only when it passes `route_context=` (its TLS context); without it the
  first routed Mini run asked SITL directly (10 December 2026).
- ffmpeg, curl and yt-dlp children: `ffmpeg_env(url=...)` adds the proxy as
  `http_proxy`/`https_proxy` for a routed URL.
- Tor is slow (a few seconds a request) and its exits change; keep requests
  at the normal per-host pace. Where a country has no Tor exits, the
  only fallback is GitHub's US runners (US hosts only, minutes permitting);
  otherwise the host is a gap.

## Probe results (10 December 2026, the Air)

**20 December 2026 (the Air):** www.hansard.act.gov.au is "geo" (plain IIS 403 from
the UK and a UK exit, the 2026 Debates (PDF) index from an AU exit, no challenge; the
Assembly told us on 17 December it restricts access from outside Australia), so it is
routed. www.parliament.act.gov.au (Cloudflare), broadcast., questions. and epetitions.
(Azure WAF JavaScript check, also from Sydney) stay challenges, as do Tasmania's
www.parliament.tas.gov.au pages (Cloudflare on every route).

Routed (geo): Illinois (ilga.gov), the Ohio Channel, Ohio House, Ohio Senate,
Michigan Legislature, www.senate.gov (Akamai "Access Denied" from both UK
routes, the real page from a US exit: a country rule, not a challenge),
gaceta.diputados.gob.mx and sitl.diputados.gob.mx (X9), and on a recheck the same day cronica.diputados.gob.mx (the Crónica, read by tools/mx_chamber.py) and web.diputados.gob.mx (UK and UK exit time out, the Mexican exit gets the page; micrositios.diputados.gob.mx:4001 answers 403 from the UK and times out from Mexico, so it is not routed), the Durango Congress
(Wordfence geo page), the Puebla state gazette, the Abruzzo regional council.

Left alone (challenge or WAF on every route, including in-country): the Mexican Senate (403 challenge; redirect loop from
Mexico), ACT and NT (Cloudflare), Western Australia (Azure WAF from Australia
too), aph.gov.au (Azure WAF's block page from the UK and, on 14 December 2026, from Australia over three fresh circuits: not a
country block). North Carolina was on this list until 14 December 2026: see GitHub, below.

Open from the UK now (old notes out of date): Florida Senate, NY Open
Legislation (key still needed), bases.cortesaragon.es, alumbria.it (refuses
Tor exits), asambleanacional.gob.ve.

Down from the UK and every Tor exit, a retry included: Idaho (US exit: Apache 403), Massachusetts,
New Jersey (both hosts), Nebraska, Oregon OLIS, Tennessee (both; next section for these), Georgia web
services, Valle d'Aosta (consiglio.vda.it), the Balearic parliament
(parlamentib.es), Piemonte's www.cr.piemonte.it (answers rarely), www.diputados.gob.mx (79-byte stub). Most refuse Tor
exits themselves. They stay gaps: no paid routes or VPNs for now.

Found on 10 to 11 December 2026: the Basque parliament (legebiltzarra.eus) answers through a
Spanish exit, some of which are dropped mid-handshake, so an occasional gap. Sardegna's own site,
www.consregsardegna.it, answers the UK (consiglio.regione.sardegna.it is an old name). Piemonte's
bills, arianna.cr.piemonte.it, answer the UK when requests are spaced.

Puglia (giac.consiglio.puglia.it), Basilicata (atticonsiglio.consiglio.basilicata.it, https only), Friuli Venezia
Giulia, Emilia-Romagna (demetra.regione.emilia-romagna.it) and Lombardia's council answer the UK directly and are
now read: they had been left for robots.txt or their forms, not for a country block.

No Tor exits: Argentina, Venezuela, Nicaragua. Venezuela's Supreme Tribunal is read from the Wayback Machine instead
since 14 December 2026 (tools/ve_rulings.py; docs/venezuela-scope.md).

Exit countries are Tor's own GeoIP; other lookups sometimes disagree. The
verdicts above rest on the pages the sites served.

No route is needed for these any more (11 December 2026): Valle d'Aosta's acts database is at
wdd.consiglio.vda.it, which answers the UK; the Balearic parliament's agenda comes from its own YouTube channel
and its bills from the monthly bulletin at www.cepc.gob.es (src: tools/es_regions.py, `boparl`), which also covers
Madrid, Galicia, Navarra, Murcia, Extremadura, Asturias, Aragón, Cataluña and both Castillas a month at a time.
The Mexican Chamber (gaceta and sitl.diputados.gob.mx) timed out through a working Mexican exit at 09:00 on 11
December 2026, and again at 07:02 on 13 December and 20:45 on 14 December; the Mexico weekly asks again by itself.
Sicilia's bill search on dati.ars.sicilia.it is stopped, a fault and not a block; its bills are read since 13 December
2026 from the page each has in "eDemocracy" on the same host (tools/it_regions.py, `sic`).

## US-only sites that answer GitHub (11 December 2026)

Massachusetts, Nebraska, New Jersey, Idaho and Oregon's OLIS refuse the UK and Tor's US exits and
answer GitHub's US runners. One short GitHub run per clip request reads the day's session list
(`src/us_relay.py`, `.github/workflows/us-relay.yml`; only the hosts under `github:` in
config/geo_routes.yaml, about half a minute a run, kept six hours). Then:

- **Massachusetts, Nebraska**: wired (`src/us_floor_video.py`). Their recordings answer the UK.
- **New Jersey**: wired. The list and the recordings (5b73e41adb3b9.streamlock.net) both answer GitHub only, so
  the runner also makes the sound the Mini hears (a few minutes) and the cut. It sits about ten days a year.
- **North Carolina's House**: wired (14 December 2026). Cloudflare's block page ("Sorry, you have been blocked") meets
  the UK, an ordinary browser included, and Tor; a GitHub runner with the project's own User-Agent gets the real pages
  with no challenge, so the rule is the address's country and not a bot check. www.ncleg.gov lists the House's MP3s,
  webservices.ncleg.gov holds them: the list, the sound (90 seconds for a sitting) and the cut are made on the runner.
- **The Texas House**: wired (14 December 2026). The same block page for the UK, an ordinary browser included, and real
  pages for a GitHub runner. Only its list of floor videos is read there; the recordings (CloudFront) answer the UK.
- **Idaho's House**: wired (11 December 2026). lso.legislature.idaho.gov/MediaArchive lists each day's MP4
  (insession.idaho.gov) to GitHub. An hour's sitting takes the runner 13 minutes, so one hour is heard per request:
  the first, or the one asked for ("hour 2"). Keep it to one or two requests a day (60 Actions minutes in all).
  The chair calls members by seat ("Good lady from 18"): src/us_places.py. The archive asks not to be used for
  political purposes: the clip carries that warning. **The Senate** is wired the same way: the same archive, its
  chair gives names ("Senator Cook, you have the floor"), and 20 minutes of sound took the runner a minute.
- **Oregon**: wired without the relay. Chris approved the Invintus player's key on 11 December 2026, as for
  Washington; the Legislature's event list and recordings there answer the UK (`src/us_floor_video.py`).
- **Tennessee Senate**: Granicus lists every session to the UK, but its media answers CloudFront 403, as
  for the New York Assembly. Left. Both asked again on 15 December 2026 from GitHub's US runner: 403 there too, so it
  isn't a country block and there is no route to take.

## What uses the routes

- **US weekly**: the Senate half runs on the Mini when senate.gov answers
  through the US route; GitHub only when it does not. Michigan's check goes
  through the route; New Jersey and Massachusetts still send the states half
  to GitHub.
- **Mexico weekly**: with the Chamber answering through the Mexican route, the
  Mini queues `tools/mini_run.sh mx-collect` and does the work itself
  (MX_ON_MINI=0 for the old GitHub dispatch).
- **Clips**: Ohio's House and Senate from The Ohio Channel (src/oh_channel.py:
  the API through src/http.py, the MP4 cut and any hearing through
  `ffmpeg_env(url=...)`, in src/be_video.py and src/heard.py). Illinois
  (ilga.gov) has no recordings online, live only: attached files.
- **Regional agendas** (10 December 2026): Durango's Congress
  (`src/regional_agendas/mx.py`, "dgo": the gaceta tables and each gaceta's
  contents) and the Abruzzo council (`src/regional_agendas/it.py`, "abr":
  the convened sittings and their convocations) are read through the
  Mexican and Italian routes; neither showed a challenge. Abruzzo's bills
  come from its bill app, iter.crabruzzo.it, which answers the UK directly
  (tools/it_regions.py).
- Everything through `src/http.py` (state readers, agendas, clips via
  `ffmpeg_env(url=...)`) follows the routes with no change.

## What the routes filled

- **Mexico member photos** (10 December 2026): the Diputados photo route in
  `src/member_photos.py` was held because only GitHub reached SITL. It now
  reads each sitting deputy's curricula page through the Mexican route and
  takes the photo it names (the number is not the dipt). The Mini's
  member-photos run picks it up; nothing to install.
- **Mexico registers stay a gap**: the declaraciones are on
  www.diputados.gob.mx (a 79-byte stub through the Mexican exit, down on
  every route) and senado.gob.mx (a challenge). Not routed.
- **Michigan Senate recordings** (10 December 2026): the Castus archive's
  CloudFront (dlttx48mxf9m3.cloudfront.net) answered 403 from the UK and a UK
  exit and the MP4 (206, real bytes) from a US exit, no challenge: routed to
  us, and file_clips.mi_floor now returns a request the lane fetches.
- **Left alone on the same probe**: the New York Assembly's Granicus
  (nystateassembly.granicus.com robots.txt: `User-agent: *` / `Disallow: /`,
  so its media was not asked; its clips are barred for advocacy anyway),
  insession.idaho.gov (times out from the UK, a UK exit and a US exit).
