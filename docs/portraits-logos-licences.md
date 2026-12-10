# Member portraits and party logos: licences (12 October 2026)

Chris asked for member portraits and party logos on the country editions and
partner pages, "check photo licences first". This is that check, and the gate
for `src/portraits.py`: a country gets portraits only when its row below says
**OK** (or, since 12 October 2026, "Used on Chris's instruction, licence
unclear") and the code can find the photo from what the store keeps.

How it was checked: each legislature's own legal notice, copyright or
open-data page, read on 12 October 2026 (web fetches through an honest
client, a few requests per host, no bot check bypassed). Where a site refused
us (403, CAPTCHA, certificate error) the row says so and the class is
**unclear** unless a search-engine extract of the official page was clear;
those rows are marked "(extract)". Quotes are verbatim and under 15 words.
This is a reading of published terms, not legal advice.

## Classes

- **OK with attribution**: an open licence or an explicit permission to
  reuse with credit (CC BY, public domain, "free with the source cited").
- **OK internal-only**: reuse allowed only for non-commercial, informational,
  reporting or educational purposes. Chris decided on 12 October 2026 that
  the partner pages (behind the passphrase, shared with partners) count as
  allowed non-commercial/internal use, and enabled Italy, the Netherlands,
  Austria and Switzerland ("Yes for all four"; see "Chris's decisions").
- **Not allowed**: all rights reserved, prior consent required, or the site's
  robots.txt bars us. Never fetched, whatever else changes.
- **Used on Chris's instruction, licence unclear (12 Oct 2026)**: no terms
  found, or the terms could not be read; Chris said on 12 October 2026 "use
  the photos anyway where possible". Every page showing one credits it as
  "Photo: <institution> (official portrait)". `src/portraits.py` class
  `unclear_used`.
- **Unclear**: no terms found, or the terms could not be read, and no
  instruction yet. Empty since 12 October 2026 (all 21 moved to the class
  above).

## Summary

| Class | Count | Legislatures |
|---|---|---|
| OK with attribution | 11 | UK, Ireland (Houses-owned images), US (GPO set), European Parliament, Bundestag (per image), Spain Congreso, Croatia, Brazil (Câmara and Senado), Argentina Diputados, Scottish Parliament, Senedd (CC BY 4.0; its photo host refuses us) |
| OK internal-only | 13 | Canada Senate, Ontario, Quebec, Alberta, Manitoba, New Brunswick, Nova Scotia, Italy (Camera and Senato), Netherlands, Austria, Switzerland, Belgian Senate (IT, NL, AT, CH enabled by Chris, 12 Oct 2026), Northern Ireland Assembly (23 Oct 2026) |
| Not allowed | 8 | British Columbia, PEI, France (AN and Sénat), Slovakia, Bolivia Diputados, Honduras, Dominican Republic (Cámara; Senado by robots.txt), Congreso Visible (CO) |
| Used on Chris's instruction, licence unclear (12 Oct 2026) | 21 | Canada Commons, Saskatchewan, Australia, Spain Senado, Belgian Chamber, Poland (Sejm, Senat), Portugal, Hungary, Argentina Senado, Mexico (both), Chile (Cámara, Senado, BCN), Colombia (both), Peru, Ecuador (site), Bolivia Senado, Uruguay, Guatemala, Panama, El Salvador, Venezuela, Nicaragua |
| Unclear | 0 | (none since 12 Oct 2026) |

**Canada, 22 October 2026: the Senate built, the Commons a recorded gap.**
Senators' official portraits come from sencanada.ca's own bio fragment for the
senator id the store keys (`senator-<id>`; OK internal-only, credited "Senate
of Canada (official portrait; non-commercial informational use)"): 88 of the
179 senators on the vote page on the first run; the other 91 are former
senators whose bio the Senate no longer serves (404, rechecked monthly). House
of Commons portraits are NOT collected: since 21 October 2026
www.ourcommons.ca, www.noscommunes.ca and www.parl.ca refuse our IP (the
laptop, the Mini and Chris's browser share it), so no MP photo is requested,
none is hotlinked (it would fail for anyone on that IP), and each MP is
recorded in data/portraits/ca.json as missing with that reason; the card shows
initials. When the Commons serves us again, the route is the member page's
`img.ce-mip-mp-picture` (tools/review_photos.py), or ask PhotoService@parl.gc.ca.

**Canada, 8 November 2026: the House's official portraits first.** The Mini's
check that day found www.ourcommons.ca answering again (its paths now
case-sensitive: `/Members/`). Chris: "Find and add house portraits for all.
Use Wikimedia and others as the fallback." Each sitting MP's page,
`www.ourcommons.ca/Members/en/<PersonId>`, names the portrait under
`/Content/Parliamentarians/Images/OfficialMPPhotos/45/`; class "Used on
Chris's instruction, licence unclear", credited "House of Commons of Canada
(official portrait; non-commercial use)"; host paced at 2 s and left for the
run at its first refusal. Wikimedia Commons (free licences only, each photo's
own credit) is the fallback; the photos it gave as the only route move to it
and are asked of the House at once (src/member_photos.migrate_manifest).
openparliament.ca's copies are still never used.

**The UK's devolved chambers, 23 October 2026 (Chris, "Find me profile
images for MLAs, MSs and MSPs").** Terms read that day; robots.txt checked
on every host. Built in `src/member_photos.py` under the codes the UK
edition's vote pages use (`sp`, `sd`, `ni`, keyed by each store's
person_id), official portraits first, Wikimedia Commons (free licences only,
each photo's own credit) as the fallback, never guessed.

| Chamber | Photo source | Terms | Class | Credit shown |
|---|---|---|---|---|
| Scottish Parliament (MSPs) | `PhotoURL` in the open data member list, data.parliament.scot/api/members (images on the Parliament's Third Light library, scottishparliament.chorus-mk.thirdlight.com; robots.txt 404 on all three hosts, so allowed) | [Scottish Parliament Copyright Licence](https://www.parliament.scot/about/copyright), "aligned with OGLv3.0"; downloadable images "not to be used in connection with party political purposes" nor advertising endorsement; no suggestion of official status. (The current page names no "Open Scottish Parliament Licence", only this licence.) | OK with attribution | "Scottish Parliament (official portrait). Contains information licensed under the Scottish Parliament Copyright Licence" (the licence's own attribution sentence) |
| Senedd (MSs) | business.senedd.wales/UserData/.../Info0000&lt;id&gt;/bigpic.jpg, named on senedd.wales/people/&lt;id&gt; | [Senedd photo terms](https://senedd.cymru/commission/access-to-information/copyright-and-conditions-of-use-information-photos-of-members-of-the-senedd/): all photos of current and former Members under CC BY 4.0, plus the Senedd's conditions (never used to expose the person to ridicule or contempt, or to shock, insult or offend). Not the OGL. | OK with attribution, but **held**: business.senedd.wales answers our User-Agent with 403 (robots.txt too; the same WAF tools/sd_members.py met), so no official photo is requested. Every MS takes Wikimedia Commons, where the Senedd Commission's 2026 official photos are filed under CC BY 4.0, matched by the TheyWorkForYou ID (P2171, the parlparse number the store keys by), else seat and name | each photo's own (author, licence, via Wikimedia Commons) |
| Northern Ireland Assembly (MLAs) | aims.niassembly.gov.uk/images/mla/&lt;PersonId&gt;_s.jpg (the open data's `MemberImgUrl`, built from the store's key; robots.txt 404) | [Assembly copyright guidelines](https://www.niassembly.gov.uk/about-the-assembly/corporate-information/copyright): photographic images may be reused without permission for non-commercial use; not for advertising, endorsement, commercial gain or party political purposes, nor to bring the Assembly into disrepute. Parliamentary copyright, not the OGL. | OK internal-only (non-commercial staff and partner pages, as decided for the internal class on 12 Oct 2026) | "Parliamentary copyright images are reproduced with the permission of the Northern Ireland Assembly Commission" (the Assembly's own wording) |

Commons fallbacks: Scotland by the Wikidata position "Member of the 7th
Scottish Parliament" (Q139718506; Wikidata keeps no Scottish Parliament
member ID property), seat and name; Wales "Member of the 7th Senedd"
(Q139980843); Northern Ireland "Member of the Legislative Assembly of
Northern Ireland" (Q3272410) in the 7th Assembly (Q115176481), matched by
the Northern Ireland Assembly ID (P5870, the Assembly's PersonId). The vote
pages (sp-, sd-, ni-votes.html) and the Politician Profiles show each photo
with its credit, and photo-credits.html lists every route and Commons file.

Dry run, 23 October 2026 (store sha 170caa6b; the Scottish API and Wikidata
read live, the NI list from the archived open data of 19 September):
Scotland 129 MSPs, 127 with an official portrait, 1 from Commons, 1 none;
Wales 96 MSs, 0 official (held), 92 from Commons (26 matched by the
TheyWorkForYou ID, 69 by seat and name; 3 files not freely licensed), 4
none; Northern Ireland 90 MLAs, 90 official. The Scottish originals are 3-4
MB each (shrunk to 120 px on arrival; only the thumbnail is kept).

**Built (fetching) since 12 October 2026: Brazil and Croatia** (OK with
attribution), **Netherlands, Austria and Switzerland** (internal use, Chris's
decision), **Poland (Sejm) and Portugal** (licence unclear, used on Chris's
instruction): in each the store's member key leads to the official photo.
Enabled but **not mappable yet**: Italy, Spain's Congreso, the Belgian
Chamber, Hungary, Chile, Ecuador, El Salvador (reasons in "Mapping and
expected fill-in"). The other legislatures have no member vote page, or no
members on it yet (Argentina, Mexico, Peru, Guatemala, Colombia, Uruguay, the
Canadian and Australian trackers, the second chambers not stored), and so
get nothing yet.

**Party logos: not used anywhere.** No official source offers a party logo
under an open licence in any of these countries; they are party trademarks.
The pages show a party colour chip instead (below).

## Legislatures

### UK, Ireland, US, EU, Germany (own trackers; not built here)

| Legislature | Photo source | Terms | Quote | robots | Class | Credit |
|---|---|---|---|---|---|---|
| UK Commons and Lords | `members-api.parliament.uk/api/Members/{id}/Thumbnail` | https://www.parliament.uk/site-information/copyright-parliament/use-of-parliamentary-photographic-images/official-portraits-copyright-information/ | "released under an Attribution 3.0 Unported (CC BY 3.0) licence" (extract) | members-api: none (404) | OK with attribution | each portrait's own credit, e.g. "© House of Commons / photographer"; link CC BY 3.0 |
| Ireland Oireachtas | API reports `image: false` for the TDs sampled; photo path unverified | https://www.oireachtas.ie/en/open-data/license/ | "Images credited to others are not covered by the ... PSI Licence" (extract) | 403, unverified | OK with attribution (Houses-owned images; PSI Licence = CC BY 4.0) | "Houses of the Oireachtas" |
| US Congress | `unitedstates.github.io/images/congress/225x275/{bioguide}.jpg` | https://github.com/unitedstates/images | "Government Printing Office, which has assured us that all photos are public domain" | bioguide.congress.gov disallows all generic bots: use the mirror | OK with attribution (public domain) | "U.S. Government Publishing Office" |
| European Parliament | `europarl.europa.eu/mepphoto/{mepId}.jpg` | https://www.europarl.europa.eu/legal-notice/en/ | "the entire item is reproduced and the source is acknowledged" | allowed | OK with attribution | "© European Union, [year], Source: European Parliament" |
| Germany Bundestag | `bilddatenbank.bundestag.de` (per image) | https://www.bundestag.de/bildnutz | "für private und kommerzielle nicht-werbliche Zwecke genutzt werden" (per image) | allowed | OK with attribution, per image; election-campaign use banned | "Deutscher Bundestag/[photographer]" |

Note for the UK: `templates/vote-tracker.html` shows the Members API
thumbnail on `mp-votes.html` (partner and public builds), loaded from
Parliament's server. Since 12 October 2026 the page footer carries the
CC BY 3.0 credit, "Photos: UK Parliament (CC BY 3.0; terms)", linking the
licence and Parliament's portrait terms, and each photo has the same credit
as its title (tests/test_vote_tracker.py, PortraitCreditTests).

### Canada (federal and provinces; not on the new-country pages)

| Legislature | Photo source | Terms | Quote | robots | Class |
|---|---|---|---|---|---|
| House of Commons | `ourcommons.ca/Content/Parliamentarians/Images/OfficialMPPhotos/45/{SurnameGiven}_{Party}.jpg` | https://www.ourcommons.ca/en/important-notices | "does not extend to reproduction, distribution or use for commercial purpose" | allowed | Used, licence unclear (12 Oct 2026) (no photo licence; PhotoService@parl.gc.ca) |
| Senate | `sencanada.ca/media/...` | https://sencanada.ca/en/intellectual-property/ | "educational, private study, research, criticism, review or news reporting" | allowed | OK internal-only |
| Ontario | `ola.org/sites/default/files/member/profile-photo/...` | https://www.ola.org/en/office-assembly/copyright-privacy | "The use must be reasonable, fair and non-commercial" | `Disallow: /*?` (use files without a query) | OK internal-only, credit the Assembly |
| Quebec | `assnat.qc.ca/Media/Process.aspx?...` | https://www.assnat.qc.ca/fr/propos-site/droits-propriete-intellectuelle.html | "l'utilisation est raisonnable, équitable et non commerciale" | grey (case-sensitive rules) | OK internal-only |
| Alberta | `assembly.ab.ca/images/default-source/members/mla-photos/ph-mla{n}.jpg` | https://www.assembly.ab.ca/disclaimer | "personal or public non-commercial use" | allowed | OK internal-only; no political party advertising or election-period use |
| British Columbia | not found | https://www.leg.bc.ca/copyright | "No person may reproduce the material ... other than personal use" | allowed | Not allowed |
| Saskatchewan | `legassembly.sk.ca/media/...` | none found | none | none (404) | Used, licence unclear (12 Oct 2026) |
| Manitoba | `gov.mb.ca/legislature/img/mla/{surname}.jpg` | https://www.gov.mb.ca/legislature/copyright.html | "for non-commercial use only" | bars ClaudeBot and named AI bots | OK internal-only |
| New Brunswick | `legnb.ca/content/members/portraits/61-1/{Given}_{Surname}_sm.jpg` | https://www.legnb.ca/en/disclaimer | "may be reproduced for educational purposes, private study, research, reporting" | allowed, crawl-delay 10 | OK internal-only |
| Nova Scotia | `nslegislature.ca/.../mla-thumbnails/{Name}.jpg` | https://nslegislature.ca/node/121275 | "reproduce material on this site for non-commercial use only" | allowed | OK internal-only |
| Prince Edward Island | `assembly.pe.ca/.../MLA Photos/...` | https://www.assembly.pe.ca/copyright (bot wall; extract) | Speaker's written consent beyond personal use (paraphrase) | bot challenge, not attempted | Not allowed |

Australia (aph.gov.au) refused every fetch (403); secondary sources conflict
(CC BY-NC-ND 3.0 AU on sister sites; AUSPIC wording bars use "for
compensation" without permission). **Used on Chris's instruction, licence
unclear (12 Oct 2026)**, but nothing is built: the Australian pages are their
own tracker and aph.gov.au refuses us. The existing review cards
(`tools/review_photos.py`) embed Canadian portraits for Chris's own review
round only, not on a partner page.

### Europe (the new-country vote pages)

| Legislature | Photo source | Terms | Quote | robots | Class | Credit |
|---|---|---|---|---|---|---|
| Spain Congreso | `congreso.es/docu/imgweb/diputados/{id}_{leg}.jpg` | https://www.congreso.es/es/cem/aviso-legal | "Que se cite la fuente." | allowed | OK with attribution (unaltered, dated) | "Fuente: Congreso de los Diputados" |
| Spain Senado | `senado.es/legis15/senadores/fotos/S{n}.jpg` (extract) | https://www.senado.es/web/avisojuridico/index.html (403) | reuse "en los términos fijados en las condiciones de reutilización" (extract) | 403 | Used, licence unclear (12 Oct 2026) | |
| Italy Camera | `documenti.camera.it/_dati/leg{N}/schededeputatinuovosito/fotoDefinitivo/big/d{id}.jpg` | https://comunicazione.camera.it/policy/avvisolegale | "per finalità non commerciali, garantendo l'integrità degli elementi riprodotti" | allowed | OK internal-only | "Fonte: Camera dei deputati" |
| Italy Senato | senato.it (403 until October 2026; asked again from 22 October 2026, see the end) | https://www.senato.it/guida-al-sito/avviso-legale | CC-BY "nei limiti dell'interesse pubblico all'informazione" (extract) | 403 | OK internal-only (conservative) | source cited, image intact |
| France Assemblée nationale | `assemblee-nationale.fr/dyn/static/tribun/17/photos/carre/{id}.jpg` | https://www.assemblee-nationale.fr/dyn/info-site | "ne peuvent être reproduits sans accord préalable" | allowed, crawl-delay 30 | **Not allowed** (Licence Ouverte covers data, not photos) | |
| France Sénat | `senat.fr/senimg/{slug}_carre.jpg` | https://www.senat.fr/mentions-legales.html | "Les autres contenus sont couverts par le droit d'auteur." | allowed | **Not allowed** | |
| Netherlands Tweede Kamer | gegevensmagazijn OData `Persoon({Id})/resource` (some persons only); the store keys members by that Id | https://www.tweedekamer.nl/applicaties/disclaimer | "mogen worden gebruikt door derden onder de CC-BY-NC 4.0 licentie" | gegevensmagazijn robots.txt answers 500; the OData API is a documented API (`src/robots_guard.DOCUMENTED_APIS`, docs/robots-runtime.md), fetched as the collectors fetch it | OK internal-only (CC BY-NC 4.0); **enabled 12 Oct 2026** | "Tweede Kamer (CC BY-NC 4.0; non-commercial use)" |
| Belgium Chamber | WAF refused every request | none read | none | refused | Used, licence unclear (12 Oct 2026) | |
| Belgium Senate | senate.be | gallery credit line only | "Copyright : Guy Goossens - Sénat de Belgique" | allowed when read; since 28 Oct 2026 a Cloudflare challenge on every request | OK internal-only (press use, credited); signed by Chris 28 Oct 2026, but unreachable: Wikimedia Commons instead (below) | as quoted |
| Austria Parlament | `parlament.gv.at/dokument/bild/{n}/{n}_384.jpg`, named on the member's page `/person/{PAD}` (checked 12 Oct 2026) | https://www.parlament.gv.at/services/hilfe/nutzungsbedingungen/ | "ausschließlich für folgende Zwecke" (reporting, political education, private use) | allowed | OK internal-only; CC BY 4.0 is the data only; **enabled 12 Oct 2026** | "Parlamentsdirektion (official portrait; non-commercial informational use)" |
| Switzerland | `parlament.ch/SiteCollectionImages/profil/portrait-260/{PersonNumber}.jpg` (checked 12 Oct 2026) | https://www.parlament.ch/de/services/mediathek/fotos-nutzungsbedingungen | commercial use "ohne vorgängige schriftliche Genehmigung ... untersagt" | allowed | OK internal-only; **enabled 12 Oct 2026** | "Parlamentsdienste / ParlCH (official portrait; non-commercial use)" |
| Poland Sejm | `api.sejm.gov.pl/sejm/term10/MP/{id}/photo` (checked 12 Oct 2026; https://api.sejm.gov.pl/) | none found (API docs carry no licence) | none | api: none (404); sejm.gov.pl shows a CAPTCHA | Used, licence unclear (12 Oct 2026) | |
| Poland Senat | senat.gov.pl (403) | none found | none | 403 | Used, licence unclear (12 Oct 2026) | |
| Portugal | `app.parlamento.pt/webutils/getimage.aspx?id={BID}&type=deputado` (checked 12 Oct 2026) | https://www.parlamento.pt/Cidadania/Paginas/DadosAbertos.aspx | "podem ser livremente reutilizados por qualquer instituição ou pessoa" (data; photos not named) | none (404) | Used, licence unclear (12 Oct 2026), leaning OK | "Assembleia da República" |
| Croatia Sabor | the member's page names the file: `sabor.hr/sites/default/files/uploads/sabor/{date}/{node}/{Surname, Name}.jpeg` | https://www.sabor.hr/hr/pravne-napomene | "mogu se preuzimati bez posebnog dopuštenja uz navođenje izvora" | allowed | **OK with attribution** (Sabor-authored, unaltered) | "Hrvatski sabor" |
| Slovakia NR SR | `nrsr.sk/web/dynamic/PoslanecPhoto.aspx?PoslanecID={id}` | site footer | "Všetky práva vyhradené." | none | **Not allowed** | |
| Hungary | parlament.hu (CAPTCHA, not attempted) | https://parlament.hu/documents/d/guest/jogi-nyilatkozat (extract: liability only) | none | CAPTCHA | Used, licence unclear (12 Oct 2026) | |

### Latin America

| Legislature | Photo source | Terms | Quote | robots | Class | Credit |
|---|---|---|---|---|---|---|
| Brazil Câmara | API `urlFoto`: `camara.leg.br/internet/deputado/bandep/{id}.jpg` | https://www2.camara.leg.br/termo-de-uso-e-politica-de-privacidade/termos-gerais and the journalists' guide | "podem ser livremente utilizadas, sem custo e sem necessidade de autorização" | bandep allowed (checked) | **OK with attribution** | "Arquivo/Câmara dos Deputados" |
| Brazil Senado | API `UrlFotoParlamentar`: `senado.leg.br/senadores/img/fotos-oficiais/senador{code}.jpg` | https://www12.senado.leg.br/assessoria-de-imprensa/politica-de-uso | "reprodução de matérias e fotografias é livre, mediante a citação da Agência Senado" | none (404) | **OK with attribution** | "Agência Senado" |
| Argentina Diputados | `parlamentaria.hcdn.gob.ar/image/{id}_{ts}_small.png` | https://www.hcdn.gob.ar/diputados/ (footer) | "es de dominio público y puede ser utilizada libremente" | www bars named AI bots; parlamentaria none | OK with attribution | "Fuente: Honorable Cámara de Diputados de la Nación" |
| Argentina Senado | `senado.gob.ar/bundles/senadosenadores/images/fsenaG/{id}.gif` | none found | none | allowed | Used, licence unclear (12 Oct 2026) | |
| Mexico Diputados, Senado | Diputados: `sitl.diputados.gob.mx/LXVI_leg/fotos_lxviconfondo/{n}_foto_chica.jpg`, named on each deputy's curricula page, read through the Mexican in-country route since 10 December 2026 (docs/geo-routes.md); Senado: senado.gob.mx (403 challenge, not read) | none found | none | unverified | Used, licence unclear (12 Oct 2026) | |
| Chile Cámara | `camara.cl/img.aspx?prmID=...` (extract) | https://www.camara.cl/camara/camara_tc.aspx (403) | none | bars AI bots; `ai-train=no` | Used, licence unclear (12 Oct 2026) | |
| Chile Senado | unverified | none found | none | allowed | Used, licence unclear (12 Oct 2026) | |
| Chile BCN reseñas | `bcn.cl/historiapolitica/resenas_parlamentarias/getimagenbiografia/{Name}.jpg` | no licence on bcn.cl; Commons cites VRT permission | Commons: "Creative Commons Attribution-ShareAlike 3.0 Chile" (second-hand) | robots.txt unreadable | Used, licence unclear (12 Oct 2026) (second-hand; metadata says Cámara, "Editorial") | |
| Colombia Cámara | unverified | terms PDF, text not extractable | none | allowed | Used, licence unclear (12 Oct 2026) | |
| Colombia Senado | `senado.gov.co/images/Fotos_Senadores_2022/{Name}.jpg` (2022 cohort) | none found | none | allowed | Used, licence unclear (12 Oct 2026) | |
| Congreso Visible (CO) | no member photos | footer | "Todos los derechos reservados" | not checked | Not allowed | |
| Peru Congreso | WordPress uploads by name, irregular | privacy policy only | none | allowed | Used, licence unclear (12 Oct 2026) | |
| Ecuador Asamblea | Drupal private files with tokens; official Flickr | https://www.flickr.com/photos/asambleanacional | Commons: Flickr files "licensed under the terms of the cc-by-sa-2.0" | allowed, crawl-delay 1 | Used, licence unclear (12 Oct 2026) (site); Flickr per photo OK with attribution | per Flickr page |
| Bolivia Diputados | WordPress uploads, irregular | footer | "Todo los derechos reservados." | none | Not allowed | |
| Bolivia Senado | `apisi.senado.gob.bo` `foto_perfil` | none found | none | allowed | Used, licence unclear (12 Oct 2026) | |
| Uruguay | parlamento.gub.uy (403) | national open-data licence covers catalogue datasets only; no legislators dataset | none | 403 | Used, licence unclear (12 Oct 2026) | |
| Guatemala | congreso.gob.gt (403 everywhere) | none read (Commons' PD claim doubtful) | none | 403 | Used, licence unclear (12 Oct 2026) | |
| Panama | asamblea.gob.pa (certificate error) | not read | none | unreachable | Used, licence unclear (12 Oct 2026) | |
| Honduras | congresonacional.hn (pages by script) | footer | "Todos los derechos reservados." | none | Not allowed | |
| El Salvador | asamblea.gob.sv (certificate error) | not read | none | unreachable | Used, licence unclear (12 Oct 2026) | |
| Dominican Rep. Cámara | `camaradediputados.gob.do/wp-content/uploads/...` | footer (terms link 404) | "© 2024 Todos los derechos reservados" | uploads allowed | Not allowed | |
| Dominican Rep. Senado | `senadord.gob.do` | not read | none | bars ClaudeBot and others site-wide | Not allowed (robots opt-out) | |
| Venezuela | no official portraits found | none | none | allowed | Used, licence unclear (12 Oct 2026) | |
| Nicaragua | `verifica.asamblea.gob.ni/Images/{id}.jpg` | none found | none | none | Used, licence unclear (12 Oct 2026) | |

Wikimedia Commons holds portraits for many of these parliaments under
per-file licences (mostly CC BY or CC BY-SA). It is the realistic fallback
for the unclear and not-allowed countries, but each file must carry its own
author and licence. Built for Canada's House on 22 October 2026 and for
every other chamber the same day (see "Wikimedia Commons for every chamber"
at the end).

## Chris's decisions, 12 October 2026

1. **Internal use.** "Yes for all four": the partner pages (behind the
   passphrase, shared with partners) count as allowed non-commercial/internal
   use, so Italy (Camera and Senato), the Netherlands, Austria and
   Switzerland are enabled. The Belgian Senate (not on a vote page) and the
   Canadian provinces (their own tracker) were not part of the decision and
   stay as they were.
2. **Unclear licences.** "Use the photos anyway where possible": the 21
   unclear legislatures moved to "Used on Chris's instruction, licence
   unclear (12 Oct 2026)", credited "Photo: <institution> (official
   portrait)".
3. **Not allowed stays off.** British Columbia, PEI, France (both houses),
   Slovakia, Bolivia Diputados, Honduras, the Dominican Republic and
   Congreso Visible: their terms forbid reuse or robots.txt bars us. Never
   fetched.

Unchanged rules: robots.txt obeyed through the per-run guard
(`src/robots_guard.py`, `src/prov_fetch.read_robots`; a robots.txt that
answers 5xx or not at all means no fetch from that host, and for photos a
401/403 answer too; documented machine APIs as in docs/robots-runtime.md);
member pages read to find a photo are checked too; no bot check or CAPTCHA
ever bypassed ("where possible" means where the site serves us); the
identified UA "CitizenGO-ParlMonitor/1.0 (contact: cjoyce@citizengo.net)";
the `src/http.py` per-host throttle and any Crawl-delay; at most 150 photos
a country a run; 96 px thumbnails; a credit line on every page that shows
them; never in DMs; party colour chips, no logos.

## Mapping and expected fill-in

Members on each vote page from the store on 12 October 2026. The fetch is
the existing Sunday step (`jobs/editions-session-judge.sh`, 16:45 London on
the Mini), at most 150 photos a country a run, so a page of N members fills
in ceil(N / 150) Sundays; the partner deploy on the Monday after ships them.
The first run is Sunday 18 October 2026. A member with no photo (404, not an
image) is rechecked after 30 days; a fetched photo is refreshed after 180.

| Country | Class | Store key leads to | Members on page | Expected complete |
|---|---|---|---|---|
| Brazil | OK with attribution | API photo by deputy id / senator code | 690 | already running (built 12 Oct) |
| Croatia | OK with attribution | member page names the file | 174 | already running (built 12 Oct) |
| Poland (Sejm) | licence unclear, used | `<term>/<id>` to `api.sejm.gov.pl/sejm/term{t}/MP/{id}/photo` | 461 | 4 Sundays: 8 November 2026 |
| Portugal | licence unclear, used | BID to `app.parlamento.pt/webutils/getimage.aspx?id={BID}&type=deputado` | 232 | 2 Sundays: 25 October 2026 |
| Netherlands | internal (Chris) | Persoon Id to OData `Persoon({Id})/resource` | 168 | 2 Sundays: 25 October 2026 (some persons have no photo) |
| Austria | internal (Chris) | PAD to `/person/{PAD}`, which names `/dokument/bild/.../{n}_384.jpg` (two requests a member) | 242 | 2 Sundays: 25 October 2026 |
| Switzerland | internal (Chris) | PersonNumber to `SiteCollectionImages/profil/portrait-260/{PersonNumber}.jpg` | 266 | 2 Sundays: 25 October 2026 |

**Not mappable yet** (enabled, nothing fetched; the page renders as before):

- **Italy, Camera**: the Camera files a photo by its own deputy id
  (`d{id}.jpg`); the store keys deputies by the Openpolis membership id
  (`C:207`) and `it_members.camera_id` is empty for all 415. Needs the Camera
  id stored (Openpolis identifiers or dati.camera.it).
- **Italy, Senato**: the store keys senators by the dati.senato.it id, but
  senato.it serves us empty pages (no photo path readable); nothing
  bypassed.
- **Spain, Congreso**: the store keys deputies by name ("Abascal Conde,
  Santiago"); the photo needs the Congreso's numeric id.
- **Belgium, Chamber**: the Chamber's firewall refuses every request.
- **Hungary**: parlament.hu answers with a CAPTCHA.
- **Chile, Cámara**: camara.cl answers 403 to the photo service and the
  member pages; **Senado**: the store keeps the PARLID, but no photo route
  from it was found.
- **Ecuador**: the store keys members by name; the site's photos are private
  files with tokens.
- **El Salvador**: asamblea.gob.sv is unreachable (certificate error).
- **No members on a vote page yet**: Argentina (no vote page with members),
  Mexico, Peru, Guatemala, Colombia, Uruguay. Slovakia and the Dominican
  Republic are not allowed.
- **Not on a new-country vote page**: Canada Commons and Saskatchewan (the
  Canadian tracker), Australia (its own tracker; aph.gov.au refuses us),
  Spain Senado, Poland Senat, Argentina Senado, Chile BCN, Bolivia Senado,
  Panama, Venezuela, Nicaragua.

## Party logos

Every research pass came to the same answer: no parliament, electoral body
(TSE, CNE, INE, Servel) or party publishes its logo under an open licence
for reuse. Logos are registered trademarks. Commons hosts some as
"PD-textlogo" (too simple for copyright), but that is Commons' copyright
judgement, not a licence, and trademark rights remain. Identifying a party by
its mark on a factual, non-commercial page is ordinarily defensible
(nominative use), but nothing here requires it and the risk is CitizenGO's
to take, as `partner_site/logos/README.md` already says for the UK. The
Camera dei deputati and the Assemblée nationale also forbid use of their own
institutional logos.

**Decision built: party colour chips everywhere, no logos.**
`config/party-colours.yaml` holds each party or group's colour from Wikidata
(P465, CC0), matched to the store's labels by `tools/party_colours.py`, with
the Wikidata item beside each; a label with no unambiguous colour gets no
chip (about half the labels, mostly parliamentary group abbreviations such
as Spain's GP or France's EPR). A person can add one with its source.

## What is built

- `src/portraits.py`: one `Source` per vote-page country with its class,
  terms URL and credit; only usable classes (OK with attribution, internal,
  used on Chris's instruction) with a photo route fetch.
- `tools/fetch_portraits.py`: members on each usable country's vote page,
  robots.txt checked per host through the per-run guard (an unreadable
  robots.txt means no fetch; member pages read for a photo are checked too),
  `src/http.py` throttle and UA, at most 150 photos a country a run, 96 px
  JPEG thumbnails (sips), cache `data/portraits/<cc>/` (gitignored), manifest
  `data/portraits/<cc>.json` (committed: image URL, page, licence, credit).
- `tools/make_country_votes.py`: copies only on-page thumbnails to
  `partner_site/portraits/<cc>/` (behind the passphrase; never hotlinked),
  shows them on the member card with "Photo: <credit> (source)" and a
  portraits line in the notes; colour chips in the member card and the party
  split table. DMs never carry a portrait.
- A step in `jobs/editions-session-judge.sh` (Sundays 16:45, Mini), before
  the vote pages. No new job.

## Waiting on Chris

1. **Internal-only countries**: decided 12 October 2026 for Italy, the
   Netherlands, Austria and Switzerland (above). The Belgian Senate was
   signed "yes" on 28 October 2026, but its site refuses programs (above), so
   its senators' cards use Wikimedia Commons. Still open: the Canadian provinces if the CA pages
   ever get portraits (Alberta bans party-political use). Italy and Spain
   need the member id stored before their photos can be found.
2. **Unclear countries**: decided 12 October 2026 ("use the photos anyway
   where possible"). Optional: ask the press offices (Poland's Sejm,
   Portugal, Chile, Mexico, Colombia) to firm the licence up, or allow
   Wikimedia Commons as a per-file fallback where a site refuses us.
3. **Party logos**: confirm colour chips only; logos would mean asking each
   party for its brand assets.
4. **UK tracker**: the CC BY 3.0 credit line is on the page (done 12 October
   2026); still to consider: caching the thumbnail instead of loading it
   from Parliament.

## Member photos for every edition's member card (22 October 2026)

Chris, 22 October 2026: "Build the same member cards for every country."
The UK card hotlinks each MP's Members API thumbnail; the other editions'
cards get each sitting member's official portrait through
`src/member_photos.py`, which reuses this document's classes and the routes
above where they exist, and adds the chambers below. Nothing is hotlinked
at view time: a photo is downloaded once, shrunk to a 120 px JPEG, kept in
the raw archive (`data/raw/member-photos/<cc>/`, named by its content) with
a committed manifest (`data/member-photos/<cc>.json`: image and page URL,
date, the route's licence, terms and credit), and packed by the deploy into
one file per country (`partner_site/member-photos/<cc>.json`) so the site
gains about thirty files, not nine thousand. The staff site's sidebar foot
links "Photo credits" (`partner_site/photo-credits.html`) on every page:
each fetched chamber's credit line and terms, and the UK's CC BY 3.0 line.
The card shows the credit beside a photo (`member_photos.photo()["credit"]`).

The staff site is CitizenGO-internal (staff only), which sits inside every
"internal-only" licence above as Chris decided for the partner pages on 12
October 2026.

### New rows (read 22 October 2026)

| Edition | Chamber | Photo source | Terms | Class | Credit |
|---|---|---|---|---|---|
| Canada | Senate | the senator's votes page on sencanada.ca names `/media/.../sen_pho_<name>_official.jpg` (robots.txt empty) | https://sencanada.ca/en/intellectual-property/ | OK internal-only | "Senate of Canada (official portrait; non-commercial use)" |
| United States | House and Senate | `unitedstates.github.io/images/congress/225x275/{bioguide}.jpg` (the GPO's official photos; bioguide.congress.gov bars generic bots) | https://github.com/unitedstates/images | OK with attribution (public domain) | "U.S. Government Publishing Office (public domain), via unitedstates/images" |
| Ireland | Dáil and Seanad | `data.oireachtas.ie/ie/oireachtas/member/id/{memberCode}/image/large` (the documented open-data host) | https://www.oireachtas.ie/en/open-data/license/ | OK with attribution | "Houses of the Oireachtas (Oireachtas Open Data PSI Licence)" |
| European Parliament | MEPs | `europarl.europa.eu/mepphoto/{id}.jpg` (the EP Open Data API's `img`) | https://www.europarl.europa.eu/legal-notice/en/ | OK with attribution | "© European Union, Source: European Parliament" |
| Germany | Bundestag | the Bundestag's sitemap lists each biography page (`/xml/` is closed to robots); the page's JSON-LD names the 3x4 portraits | https://www.bundestag.de/bildnutz | OK with attribution (non-advertising use) | "Deutscher Bundestag (official portrait)" |
| Spain | Congreso | the deputy search on congreso.es gives `codParlamentario` by "Surnames, Name" (the store's key); `docu/imgweb/diputados/{cod}_{leg}.jpg` | https://www.congreso.es/es/cem/aviso-legal | OK with attribution | "Fuente: Congreso de los Diputados" |
| Italy | Camera | `it_members.camera_id` (now stored) to `documenti.camera.it/_dati/leg19/.../d{id}.jpg` | https://comunicazione.camera.it/policy/avvisolegale | OK internal-only | "Fonte: Camera dei deputati" |
| Switzerland | both councils | `portrait-260/{PersonIdCode}.jpg`: the code equals the PersonNumber only for members elected since about 2019, so src/portraits.py found 22 of 150; the documented OData gives every code | as above | OK internal-only | as above |
| Belgium | Chamber | `lachambre.be/site/wwwroot/images/cv/PERSON_ID_56/{key}.jpg` (the Chamber now answers us; robots.txt Crawl-delay 5 honoured) | none found | Used, licence unclear (12 Oct 2026) | "Chambre des représentants / Kamer (official portrait)" |
| Belgium | Senate (since 28 October 2026) | the senator's Wikidata item (`be_senators.senator_key`, tools/be_senators.py) names its P18 file on Wikimedia Commons; www.senate.be answers programs with a Cloudflare challenge, so the Senate's own portraits (internal use signed by Chris on 28 October 2026) are not read | https://commons.wikimedia.org/wiki/Commons:Reusing_content_outside_Wikimedia | OK with attribution (free licences only, each photo's own) | each photo's author and licence |
| Argentina | Senado | `senado.gob.ar/bundles/senadosenadores/images/fsenaG/{id}.gif` | none found | Used, licence unclear (12 Oct 2026) | "Honorable Senado de la Nación (official portrait)" |
| Peru | Diputados and Senado | the member's page (the store's link) `og:image` | as above | Used, licence unclear (12 Oct 2026) | as above |
| Bolivia | Senado | `apisi.senado.gob.bo/page/senadores` gives `foto_perfil` by the API's id (the store's source_id) | none found | Used, licence unclear (12 Oct 2026) | "Cámara de Senadores de Bolivia (official portrait)" |
| Panama | Asamblea | the deputy's page (`/diputados/{slug}`) names `/Uploads/diputado/imagenes/{id}/...jpg` | not read | Used, licence unclear (12 Oct 2026) | "Asamblea Nacional de Panamá (official portrait)" |

### Held (never fetched; each run prints a `[gap]` line with the count)

| Edition | Chamber | Why |
|---|---|---|
| Canada | House of Commons | www.ourcommons.ca, www.noscommunes.ca and www.parl.ca refuse our IP (since 21 October 2026); no other official source files portraits by the Commons PersonId |
| Australia | both Houses | aph.gov.au answers 403 |
| France | both | Not allowed (photographs need prior agreement) |
| Slovakia | NR SR | Not allowed; www.nrsr.sk admits programs to /opendata/ only |
| Hungary | Országgyűlés | parlament.hu answers programs with a CAPTCHA; the W-API's member services carry no photo we have seen |
| Chile | both | camara.cl answers 403 to its photo service; senado.cl a Cloudflare challenge; the open-data services carry no photo |
| Colombia | both | the store keys members by name from datos.gov.co; no route from it to a photo found |
| Ecuador | Asamblea | members keyed by name; the photos are private files with tokens |
| Guatemala, Uruguay | | 403 (Uruguay also keyed by name) |
| El Salvador | | certificate error |
| Dominican Republic, Honduras, Bolivia Diputados | | Not allowed |
| Argentina | Diputados | no sitting deputies stored yet; the hcdn.gob.ar hosts are the Mini's only (AR4) |

The old vote-page portraits (`src/portraits.py`, `partner_site/portraits/<cc>/`,
918 committed files) are untouched: the new shared card reads
`src/member_photos.py`, and once it replaces the vote pages' own portrait
markup the per-member files can go, saving those 918 files.

## Wikimedia Commons for every chamber (22 October 2026)

Chris, 22 October 2026: extend the Canadian House's Commons route to every
chamber with no photo route where the official route is refused or
reserved, and use it as a fallback behind the official routes that leave
members out. France's official photos need prior agreement; Commons files
are independent free works under their own licences, so they are fine.

How (`src/member_photos.py` COMMONS_CHAMBERS, `src/wikidata_members.py`):
one row per chamber names the store's sitting members, the Wikidata
position item(s) (P39), the current term item (P2937) or the current and
previous terms' first days, and the matching key. Matching, best first: the
parliament's own member ID where Wikidata has a property for it and the
store holds it (Assemblée nationale P4123, senat.fr P1808 by the matricule,
APH P10020, Országgyűlés P4966, MEP P1186, bioguide P1157, abgeordnetenwatch
P5355, Senato P2549, Camera P1341), with a word of the name in common; else
the store's area (constituency, department, state) inside the statement's
P768 district label and the name; else the name alone, only for
current-term statements, at least two words, and only when one item fits
one member both ways. Never an area alone, never an ambiguous name. Only
CC0, public domain, CC BY and CC BY-SA files (read from extmetadata's
License code), no restriction but personality rights; each photo credited
to its author with its licence on the card and on photo-credits.html; a
file that loses its licence loses its photo at the next run. One SPARQL
request per chamber, one Commons API request per 50 files (maxlag=5), a
second apart, and none when no member is due.

Fallback order: the official route first; Commons only for the members it
left without a photo, the official route tried again for them every 30
days (its photo then replaces the Commons one). `python3
tools/member_photos.py commons-dry-run` reports what Commons would add,
asking Wikidata and the Commons API but no image.

**Italian Senate.** Asked again: on 22 October 2026 the Senate's webmaster
wrote that our IP was never blocked (their bot control briefly blocked
Google subnets), and dati.senato.it answers again (PR #373). The terms
were settled on 12 October 2026 (OK internal-only, above), so the route is
"internal" as before. dati.senato.it's foaf:depiction gives the photo's
address from the senator's id (`www.senato.it/leg/19/Immagini/Senatori/
<8-digit id>.jpg`). On 22 October 2026 from the laptop www.senato.it still
answered robots.txt and that photo with an empty HTTP 202 (a bot-control
page, not a photo; 3 requests in all), so the route is paced at 2.5 s and
left for the run at its first refusal; Commons covers the senators
meanwhile, and the Senate is tried again monthly.

Dry run on 22 October 2026 (store e322f1a06547, committed manifests):
members on the route, members without a photo, matched to a Wikidata item,
with an image, and freely licensed (the photos the next runs add).

| Edition | Chamber | Members | Without | Matched (key) | Image | Gaining |
|---|---|---|---|---|---|---|
| Australia | House and Senate | 226 | 226 | 222 (218 APH ID, 4 area and name) | 165 | 163 |
| France | Assemblée nationale | 574 | 574 | 569 (P4123) | 536 | 531 |
| France | Sénat | 348 | 348 | 345 (P1808) | 197 | 191 |
| European Parliament | MEPs (fallback) | 746 | 746 | 736 (P1186) | 727 | 311 |
| Italy | Senato (fallback) | 212 | 212 | 206 (203 P2549, 3 name) | 205 | 197 |
| Hungary | Országgyűlés | 199 | 199 | 198 (195 P4966, 3 name) | 50 | 44 |
| United States | Congress (fallback) | 554 | 16 | 16 (bioguide) | 16 | 16 |
| Guatemala | Congreso | 160 | 160 | 9 (2 area and name, 7 name) | 8 | 8 |
| Chile | Senado | 50 | 50 | 4 (name) | 4 | 4 |
| Italy | Camera (fallback) | 415 | 8 | 8 (name) | 8 | 4 |
| Uruguay | Representantes | 350 | 350 | 24 (22 area and name, 2 name) | 4 | 4 |
| Germany | Bundestag (fallback) | 630 | 9 | 9 (P5355) | 4 | 3 |
| Mexico | Diputados | 563 | 563 | 17 (3 area and name, 14 name) | 3 | 3 |
| Dominican Republic | both | 223 | 223 | 2 (1 area and name, 1 name) | 2 | 2 |
| Slovakia | NR SR | 194 | 194 | 3 (name) | 2 | 2 |
| Chile | Cámara | 155 | 155 | 1 (name) | 1 | 1 |
| Colombia | Cámara | 181 | 181 | 5 (name) | 1 | 1 |
| Colombia | Senado | 201 | 201 | 0 | 0 | 0 |
| Bolivia | Diputados | 255 | 255 | 0 | 0 | 0 |
| Ecuador | Asamblea | 151 | 151 | 0 | 0 | 0 |
| Honduras | Congreso | 257 | 257 | 0 | 0 | 0 |
| El Salvador | Asamblea | 60 | 60 | 0 | 0 | 0 |
| Poland | Sejm (fallback) | 460 | 0 | | | 0 |
| Argentina | Diputados | 0 | 0 | | | 0 (no sitting deputies stored; wired for when they are) |

About 1,485 photos in all (at most 400 a country a run, so France's 722
take two weekly runs). Wikidata barely records the current Latin American
chambers (Bolivia's, Honduras's, El Salvador's and the Dominican deputies'
newest position statements are from 2015-2022), so those stay mostly
initials. Of the MEPs' 727 Commons files 311 are freely licensed; in a
sample of 50, 44 carried the European Parliament's own licence template
("European Parliament", no CC licence code): not accepted under the free-licence rule; whether the
EP's terms, which the official route already follows, should admit them
is for Chris. Brazil (full from its official API) and Mexico's Senado and
Uruguay's Senate (no members stored) have no Commons row.

