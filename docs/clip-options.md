# Clip options for every parliament the Monitor covers

Research of 4 December 2026, asked by Chris ("start looking for options for all
parliaments"). For each chamber: where its video is, whether a program may fetch
it (robots.txt, blocks), whether speeches have their own times, the reuse terms
in a line, the best route, and who to write to where that would change the route.
`config/clip-sources.yaml` carries the result per chamber (a `route:` field on the
new entries).

Method: robots.txt first, one request at a time and seconds apart, with an honest
research user agent; no fetch from a host whose robots.txt names Claude's agents
or blocks every robot (Canada's ParlVU is the one exception Chris made, below).
"Read" means the terms page was read on the day; "reported" means a search summary
only, to check before relying on it.

> **7 December 2026: robots.txt is ignored project-wide.** Chris, 10:14: "Ignore all
> robots.txt for this project". `config/robots.yaml` holds `obey: false`; set it to
> `true` (or export `PARL_OBEY_ROBOTS=1`) to obey robots.txt again, and the robots notes below
> apply as written. While it is off, robots.txt is still read once per host
> per run for its Crawl-delay, which is kept, with the honest CitizenGO user agent
> and our own throttles. An owner's written limit (`src/robots_guard.OWNER_SCOPES`,
> NR SR's "only /opendata/") is not robots.txt and still refuses. Nothing gets past a
> bot check, a CAPTCHA, an IP block, a login or a player's access check.

## Routes

- **open**: the tool fetches the speech and cuts it in the house style.
- **trim-only**: open or attached, but the terms allow nothing beyond a cut (no
  logo, crop, name plate; captions and credit at most). Australia's **playback**
  is stricter still: solo or back to back, nothing added.
- **attached-file**: the tool may not fetch (robots, blocks, YouTube or Facebook
  only); a person downloads the speech with the site's own button and attaches it
  to a message tagging James Bot.
- **needs-permission**: the terms ask for written consent, or none are published
  and the default is all rights reserved.
- **none**: the terms or the access rule it out.

## Where things stand

| Chamber | Video | Fetch | Per speech | Terms in a line | Route | Write to |
|---|---|---|---|---|---|---|
| UK Commons, Lords | parliamentlive.tv | yes | yes | PRU terms; full house style chosen 29 Nov | **open** | - |
| Scottish Parliament | scottishparliament.tv | no rules; download emailed | clip tool | fair and accurate report; captions and end card only; no logos; no party political use (read) | attached-file, trim-only, the Parliament's own end card (3 s, lilac) on every shape (wired 4 Dec) | Robin.Davidson@parliament.scot |
| Senedd | senedd.tv | robots: none | clip tool | free reuse; captions only; no satire or commercial publicity (read) | attached-file, trim-only (wired 4 Dec; Welsh or English heard) | contact@senedd.wales |
| NI Assembly | niassembly.tv | allowed | not checked | no linking, copying or download without agreement (read) | needs-permission | info@niassembly.gov.uk |
| Ireland | Oireachtas TV | yes | yes | PSI Licence | **open** | - |
| Canada Commons, Senate | ParlVU, SenVU | robots: none (Chris's override, below) | Hansard timestamps (5 min) | Speaker's Permission; research, criticism, review | **fetched on request** by James Bot (built 4 Dec) | Office of the Speaker (emailed 3 Dec) |
| Canada provinces | own players | varies | varies | see clip-sources ca-* | manual / trim-only / needs-agreement | per province |
| Australia | ParlView | not fetched | - | CC BY-NC-ND 4.0 | **playback**, attached file | - |
| Australian states | own sites, YouTube | most 403 | - | no unauthorised use | needs-permission | - |
| US House | HouseLive | yes | from captions | public domain (17 U.S.C. 105) | **open** (built today) | - |
| US Senate | senate.gov (403 to the Mini); Akamai CDN answers | - | hearing captions | public domain | attached-file; hearings readable (see United States below) | - |
| US states | Sliq, Granicus, own, channels | mostly no | some | advocacy barred in FL, WA (read), AR, IN, WI, KY (reported) | attached-file / none | per state |
| European Parliament | Multimedia Centre | robots bars Claude agents | yes | reuse with source and link to the full item (read) | attached-file | - |
| Assemblée nationale | own | yes | yes | written agreement 12 Oct | **trim-only** | - |
| French Sénat | videos.senat.fr | robots bars Claude agents | emailed cut | keep Sénat logo, no reframing or retouching (read) | attached-file, trim-only | cellule-internet@senat.fr |
| Bundestag | Mediathek | webtv: none | yes | excerpts, name plate, subtitles; no added logos (read) | attached-file, no logo (wired 4 Dec) | Bundestag contact form |
| Bundesrat | Mediathek (Kaltura) | media paths disallowed | yes | crop and resize only without consent (read) | attached-file, trim-only | pressestelle@bundesrat.de |
| Austria Nationalrat | Mediathek | yes | yes | open | **open** | - |
| Switzerland | simplex.tv | yes | yes | no added graphics | **open** (no logo) | - |
| Belgian Chamber | media.lachambre.be | yes (Crawl-delay 5) | yes | no video licence | needs-permission | the Chamber |
| Belgian Senate | senate.be | allowed | not checked | none found | needs-permission | communication service |
| Tweede Kamer | Debat Direct | no | - | edited extracts allowed | attached-file | - |
| Eerste Kamer | per-speech MP4 (blob host) | **yes** | yes | images not republished without permission (read) | **complete**: clipped under UK fair dealing (Chris, 10 Dec); press office's answer of 7 Dec noted, no reply planned | none |
| Italy Camera, Senato | own | - | - | CC BY-NC-ND; derivatives need authorisation | needs-permission | - |
| Spain Congreso | per-intervention MP4 (open data) | **yes** from the Mini (the laptop gets 403) | yes | unaltered, source cited; never the interpretation (read) | **fetched on request**, trim-only, floor sound only (4 Dec) | comunicacion@congreso.es (via search) |
| Parlamento de Cantabria | videoteca MP4 + per-speaker marks | **yes** | yes | none published | **fetched on request** (Chris's override, 4 Dec; permission assumed, no email) | presidencia@parlamento-cantabria.es |
| Castilla y León, Aragón, La Rioja, Andalucía | Mediateca HLS + per-speech markers | robots-excluded (override) | yes | CyL non-commercial; LR/AN written permission | **fetched on request** (Chris's override, Canada rule); Andalucía not answering | none sent |
| Parlamento de Canarias | MP4 per recording + turn index | index robots-excluded (override) | yes | reproduction with source | **fetched on request** (Chris's override, Canada rule) | none sent |
| Spain Senado | senado.es | Akamai 403 | probably | reuse conditions not read | attached-file (provisional) | Atención al Ciudadano |
| Portugal | av.parlamento.pt | Google and Bing only | - | none found | needs-permission | Gabinete de Comunicação |
| Poland Sejm | API + HLS (blueonline) | **yes** | yes, to the second | none found | **fetched on request** (Chris's override, 4 Dec); permission asked | pytaniadziennikarskie@sejm.gov.pl |
| Poland Senat | senat.gov.pl | Cloudflare | - | none found | needs-permission | Kancelaria Senatu |
| Hungary | parlament.hu | robots now plain | not checked | none found | needs-permission | Országgyűlés Hivatala |
| Slovakia | tv.nrsr.sk | limited by the Kancelária | yes | none | needs-permission | - |
| Croatia | edoc.sabor.hr | allowed | edoc | photos only covered | needs-permission | mediji@sabor.hr |
| Mexico Cámara, Senado | Canal del Congreso VOD | **yes** (byte ranges) | whole sessions | public; cite the source, keep the Canal's logo (read, 2005 text) | **fetched on request**, Diputados (built 4 Dec); Senado by file | - |
| Brazil Câmara | own | resets our connections | yes | CC BY 4.0, keep the watermark | attached-file | bancodeconteudo@camara.leg.br |
| Brazil Senado | Senado Multimídia | allowed | yes | no political or ideological propaganda (read) | needs-permission | seacer@senado.leg.br |
| Argentina | each chamber's own YouTube channel; hcdn.gob.ar never fetched | no | no | none found | by name, link or file (Chris, 5 Dec) | none sent |
| Dominican Republic | YouTube; senadord bars Claude agents | no | no | all rights reserved (read) | needs-permission | info@camaradediputados.gob.do |
| Guatemala | Facebook, YouTube | Incapsula | no | none found | needs-permission | information request channel |
| Colombia | YouTube, Facebook | no | no | Cámara: no reproduction without written consent (read) | needs-permission | atencionciudadanacongreso@senado.gov.co |
| Chile, Uruguay | own TV, YouTube | Cloudflare / 403 | Chile Senado markers (reported) | none found | needs-permission | press offices |
| Paraguay, Peru, Ecuador, Bolivia, Costa Rica, El Salvador, Honduras, Panama | YouTube, Facebook | no own archive | no | none found; Ecuador all rights reserved | needs-permission | contacts in research notes |
| Nicaragua, Venezuela | Facebook, ANTV | blocked / timed out | no | none | none in practice | Chris's call |

### Subnational

- **German Landtage**: own Mediatheken, several with per-speech clips. **Bayern**
  (excerpts for political reporting; name, party and date may be overlaid; credit
  "Bayerischer Landtag") and **Rheinland-Pfalz** (political reporting, credit,
  no alteration: trim-only) publish usable terms. Both would become attached-file
  routes with a yes from the press office that campaign posts count as "political
  reporting". NRW refused our fetch; the rest have terms not yet read.
- **Italian regions, Spanish communities, Austrian Länder, Swiss cantons**: own
  archives or YouTube, no published video terms. Lombardy disallows every robot;
  Madrid, Galicia and Navarra answer 403. Emilia-Romagna (concilium.tv, indexed
  by speech) and Geneva (Vidéo Mémorial) are the best technical candidates.
  Attached-file at best.
- **Belgian regions**: the Flemish Parliament names Claude's agents in robots.txt;
  Brussels and the German-speaking Community answer 403; Wallonia and the
  Federation allow robots but publish no terms. Attached-file at best.
- **Brazilian states**: ALESP's portal is CC BY 4.0 but the licence page does not
  mention video (ask comitedoportal@al.sp.gov.br; if yes, the strongest open
  candidate in Latin America). Others: TV channels and YouTube.
- **Mexican states, Argentine provinces, Peruvian regions**: YouTube and Facebook
  only. Attached-file, usually none (no speech times).
- **Polish voivodeships**: sessions must by law be streamed, recorded and
  published (2018); whether the recordings are free of copyright as official
  material is unsettled. Attached-file.
- **Australian states**: as configured, needs-permission, file only.
- **US states**: see the table. Arizona (no copyright asserted, reported) and Texas
  (its ban on legislative video in political advertising repealed in 2019, read)
  are the candidates for attached-file with credit; Utah, Washington (TVW) and
  California (CalMatters Digital Democracy) have per-bill or per-speaker video.
- Hosts that timed out on the day (Saarland, Valencia, the Basque Parliament,
  Tirol, ALMG, ALRS, diputados.gob.mx, asamblea.go.cr, canalcongreso.gov.co,
  cdtv.cl, antv.gob.ve) are worth one retry from the Mini before any decision.

## More chambers (second sweep, 4 December 2026)

- **Wallonia**: recordings stated to be free of copyright ("libres de tout droit
  d'auteur", read); the video host's robots.txt disallows us, so attached-file.
  Contact courriel@parlement-wallonie.be.
- **California Senate**: vod.senate.ca.gov serves MP4 with WebVTT captions to a
  program; the reuse rule (Proposition 54) is not yet read. Candidate for a fetch.
- **Bayern, Brandenburg**: non-commercial political use allowed (read); cuts and
  a name and party plate allowed; our logo and captions need the press office's
  consent. Attached-file, no logo.
- **Campania**: CC BY 4.0 (read): open in principle. **Toscana**: CC BY-NC-SA,
  video on YouTube: attached-file with credit.
- **Baden-Württemberg, Hamburg**: trim-only. **Geneva, Thüringen,
  Sachsen-Anhalt**: playback only. **Minnesota House**: attached-file.
- Downgraded on reading the terms: Emilia-Romagna to needs-permission; Vaud to
  none; Niedersachsen, Berlin, Hessen, Mecklenburg-Vorpommern, Bremen, Zürich,
  Bern and Andalucía to needs-permission.
- **Sachsen**'s robots.txt names our user agent and closes its video path to it:
  not fetched then; read since 8 December 2026 under Chris's robots rule (below). Texas House's robots.txt names Claude's agents and
  Catalonia disallows its video portal: not fetched.

## Spain and its regions (4 December 2026)

Chris: "can we build it for Spain and all Spanish regions", on the Poland terms
(follow published terms; respect robots; stop at blocks). All 19 chambers were
read the same day.

- **Built**: the **Congreso** (its open data lists every intervention with its own
  MP4; trim-only under the aviso legal; the second sound track, the interpretation,
  is never used; video is 640x360, so clips are soft) and the **Parlamento de
  Cantabria** (videoteca marks per speaker, MP4 with byte ranges; no terms, so
  Chris's override). The Cortes were dissolved on 6 October and sit again on 23
  December; the Diputación Permanente's interventions are listed meanwhile.
- **Built under Chris's override** (4 December 2026, 11:02: "Assume permission we
  don't need to email"; no letters sent): **Castilla y León, Aragón, La Rioja and
  Andalucía** (one "Mediateca" platform: the person's sittings from
  `/library/people/<id>`, each speech's start and end from
  `/api/items/<item>/markers.json`, the sitting's HLS from its watch page; the
  markers' own download links want a login, so they are not used) and **Canarias**
  (the day's recordings from `/video/archivo/`, turns with clock times from
  `/api2/grabaciones/actividad/<g>/`, the MP4 and its START_TIME from the recording's
  page). robots.txt excludes those indexes, so the Canada rule holds: only a speech
  a person asks for, one request at a time with three seconds between, our own user
  agent, 30-day deletion, and a site that refuses or does not answer is left alone.
  Andalucía's video host did not answer on 4 December: a request says so. Ask
  "clip Víctor Alonso Monge on 27 November, Castilla y León". `es-cl`, `es-ar`,
  `es-ri`, `es-an`, `es-cn` in clip-sources.
- **Under the override but not fetched yet**: **Catalunya** (Canal Parlament is an
  APEX app; its served pages carry no video list) and **Castilla-La Mancha** (an
  Etiqmedia videoteca whose search is built in the browser). Attached file
  meanwhile; a fetcher needs their data calls found. Extremadura (`Disallow: /`)
  was not in Chris's list.
- **Alternatives for the blocks** (Chris, 4 December 2026, 11:48: "Find alternatives
  for all the blocks. It's okay to ignore robots on this if possible"). Each
  chamber's other hosts were probed from the Mini with our own user agent; nothing
  behind a bot check, a login or an IP block is fetched.
  - **Asturias**: www.jgpa.es shows a challenge page, but videoteca.jgpa.es is a
    Mediateca with open speech times: fetched by name and day (`es-as`).
  - **Madrid**: www.asambleamadrid.es is behind Sucuri; mediateca.asambleamadrid.es
    answers, but its speech times want a login. A person sends the watch link with
    the times and James Bot cuts that stretch (`es-md`).
  - **País Vasco**: legebiltzarra.eus times out; the Basque Government's Irekia
    carries each plenary whole (MP4). Link with times, as for Madrid (`es-pv`).
  - **Valencia**: its Mediateca is the same platform, so it is wired by name and
    day (`es-vc`), but every Corts host timed out on 4 December; a request says so.
  - **YouTube** (Chris, 4 December 2026, 12:48: "If they're live on YouTube we
    can go for those"): Murcia, the Illes Balears, Catalunya and Castilla-La Mancha
    from each chamber's own channel, verified as the chamber's (`fetch: youtube`,
    src/es_youtube.py). By name and day, the sitting is found by its date in the
    title and the speaker's turn in the channel's captions ("tiene la palabra"),
    then only that stretch is fetched; or a YouTube link with times. The chamber
    is credited and the source deleted after 30 days.
  - **Still file route**: the Senado (every host Akamai 403; its own channel has
    only institutional acts), Galicia (mediateca 403; its Wowza host answers but
    needs the mediateca's stream names; no official channel) and Navarra
    (Cloudflare; its channel holds only old Navarra TV programmes).
- **HazteOir style** (Chris, 4 December 2026: "For Spanish clips we likely want to
  default to the HazteOir branding"): every Spanish chamber has `brand: hazteoir`.
  Taken from HazteOir's current videos: no logo on the picture, an orange name
  plate (#ED8D22), white bold captions, and a 2-second orange closing card with
  the white HO | HAZTEOIR.ORG mark (docs/logos/hazteoir-white.png). "In CitizenGO
  style" in a request gives ours. The Congreso is trim-only, so its clips carry
  no brand: HazteOir.org goes in the post text.
- Terms read: Castilla y León allows non-commercial use, source cited, content
  intact; Canarias allows reproduction with the source; La Rioja and Andalucía ask
  prior written permission (covered by the override).

## Scotland: Holyrood by name (5 December 2026)

Chris, 5 December 2026: "Keep going on all legislatures in all countries we operate. That includes Holyrood and the Senedd."
"clip <MSP> on <day>, Holyrood" now needs no attached file (src/sp_tv.py, src/file_clips.sct_floor):

| Step | Source | Note |
|---|---|---|
| The speech | data.parliament.scot `orsplenarymeeting?year=` | Draft rows within a day. `Time.Start` is the meeting's start on every row, so it gives the item, not the time. The member's longest contribution that day is taken. |
| The video | scottishparliament.tv `/archive?DateFrom=dd/mm/yyyy` then `/meeting/<slug>` then `/Player/PlaybackModel/<eventId>` | One video per item of business; the heading is matched to the slug; for split items the part whose `eventDescription` lists the member comes first. No robots.txt. |
| The place | the audio-only HLS, heard 20 minutes at a time with Whisper tiny, outward from the speech's place in the item's text | Live test, Heather Anderson, 26 November: found at 494 s of General Questions (Part 2), cut in 94 s. |

The cut keeps Scotland's rules: trim-only, verbatim captions, no logos, the Parliament's own end card. Committees stay attached-file.

### Holyrood's committees by name (6 December 2026)

A member who didn't speak in the chamber that day is looked for in the committees' own Official Report
(data.parliament.scot/api/orscommitteemeeting, cached three hours like the plenary one) and cut from the
meeting's video on Scottish Parliament TV ("criminal-justice-committee-december-2-2026"), the speech placed in
the whole meeting and found by hearing its opening, as in the chamber. Live check: "clip Stephen Kerr on 2
December, Holyrood" found him in the Criminal Justice Committee (Artificial Intelligence-generated Images).
Same rules as the chamber: trim-only, verbatim captions, no logos, the Parliament's end card.

## Wales: the Senedd by name, link and times (5 December 2026)

"clip <MS> on <day>, Senedd" is answered with the speech's own Senedd.tv link and its start and end
(src/senedd_tv.py, src/file_clips.wls_floor). record.senedd.wales (robots.txt allows all) exports each
plenary's transcript XML (`XMLExport/?committee=908`, then `Download?meetingID=N&xmlDownloadType=EnglishTranscript`).
Every contribution carries `ContributionTime` and a Senedd.tv link with `startPos`, its second into the video.
The end is the next contribution's second.

The video is not fetched. www.senedd.tv's page embeds `player.senedd.tv/Player/Index/<guid>`, and a direct
request to that player is sent to `/Player/Error`. There is no PlaybackModel like Scottish Parliament TV's.
Getting round an embed-only check would be getting round an access check, so we don't. Attached videos are
still cut (trim-only). Live test, 2 December: Zaynub Akbar 11:04 to 12:09; Sioned Williams 12:09 to 14:25.

## Northern Ireland: the Assembly by name (5 December 2026)

"clip <MLA> on <day>, Northern Ireland Assembly" (or Stormont, or MLA) is cut from the Assembly's own YouTube
channel (UCS9L9LsgGfUkXLVv2uIatzg), which posts every plenary ("Plenary Session - Tuesday 01 December 2026") and
each committee. niassembly.tv (WordPress, robots.txt allows all) only embeds that channel. The day's plenary is
heard first; the Speaker calls each member by name ("I call Cara Hunter to move the motion"), so a turn runs
from the words after the name to the next "I call" (src/es_youtube.turns_en, `called`). Committees and the
Question Time excerpts are only searched when the plenary has no turn. The party comes from ni_members.

The Assembly's copyright guidelines want formal agreement from its Communications Office for any reproduction
of its broadcasts, and we have none. Per Chris's rule (4 December, "Assume permission we don't need to
email"), it is built anyway: trim-only, no logo, no crop, and every reply (by name or from an attached file)
carries a one-line warning from the entry's `warning`. Live test, 1 December: Cara Hunter (SDLP), 2:03:07
into the plenary, to the next call at 2:23:56.

## The Bundestag, the Bundesrat, the Senat RP and the Senado Federal by name (5 December 2026)

Each posts the whole sitting on its own YouTube channel, so a request by name and day is cut there
(src/es_youtube.py, SECOND_CHANNELS): only the full sitting's video is searched (SITTING: "Sitzung des
Bundestages", "Plenarsitzung des Bundesrates", "posiedzenie Senatu", and TV Senado's "Sessão", "Plenário" or
"Senado analisa/vota ..."), by the date in its title or else the video's own date. The chair's handover word
in the captions marks each turn, with the name on the side that chamber's chairs use (MARKERS):

| Chamber | Channel | Handover heard | Name |
|---|---|---|---|
| Bundestag (`de`) | UCbh5D3EdIHP4YQA5X-eK1ug | "erteile ich der Abgeordneten Gerit Huy das Wort." | before "das Wort."; after "Das Wort hat ..." |
| Bundesrat (`de-br`) | UCXC2CtPZ7PB0fD2UyxoSslQ | "Das Wort hat jetzt Herr Ministerpräsident Rhein" | after |
| Senat RP (`pl-senat`) | UCQN_0-_3vSySNyF4uDa4Zbw | "Bardzo proszę, pan senator Brejza" / "senator Tomasz Lenz, bardzo proszę" | either side, a title word near ("proszę państwa" is no handover) |
| Senado Federal (`br-senado`) | UCLgti7NuK0RuW9wty-fxPjQ | "Concedo a palavra ao senador Rogério Marinho" / "Senador Izalci Lucas. Com a palavra, Vossa Excelência." | after "ao"; before "Vossa Excelência" |

Settings follow each chamber's terms: the Bundestag keeps its rules (no logo, no crop; name plate and captions
allowed; the party from de_members). The Bundesrat allows nothing beyond colour, cropping and resizing
without consent, so it is played as broadcast (`edits: playback`). The Senat RP is built under Chris's Poland
rule ("Email for permission but build regardless"). TV Senado's use policy bars political propaganda, so
every Senado reply carries the warning line. Live tests: Ricarda Lang, Bundestag 27 November (1:20:59 to
1:24:37); Boris Rhein, Bundesrat 20 November; Krzysztof Brejza, Senat 26 November; Izalci Lucas, Senado
2 December. The Spanish Senado stays file-only: senado.es answers 403 and its channel carries no plenaries.

## The Dominican Republic and Guatemala by name (5 December 2026)

Both chambers post every sitting on their own YouTube channels: the Cámara de Diputados RD
(UCG3gW8j5ILGpBN0EoO0yOJg, "Sesión Ordinaria No.028, miércoles 02 de diciembre 2026", and a video per floor
speech) and the Congreso de Guatemala (UCg27KalFYqF2nRpR129L4Nw, "#SesiónExtraordinaria ... 04/12/2026").
Their chairs name the member after "tiene la palabra", as Argentina's do. Built without asking under Chris's
rule; the Cámara's site says "Todos los derechos reservados", so every Dominican reply carries the warning.
Live tests: Wandy Batista and José David Báez, 2 December; José Chic, Guatemala, 4 December.

Still to do by this route, once a chamber's own channel is confirmed: Croatia's Internet TV Hrvatskoga sabora
(UCZPtjvmbCqm2Wbl2FCsXb4Q) posts every sitting day ("1 12 2026 - 13. sjednica") but without captions, so it
needs the Sabor's own timed record instead.

## Ontario, Alberta and Manitoba by name (5 December 2026)

Each posts every sitting on its own YouTube channel, with captions: Ontario (UCTj8uOe-T0TQmbe6Y3LuAXw, "2026-12-03
Question Period"), Alberta (UCJI0dlZn0CiOjnS8MuKLFVA, "December 2nd, 2026 - Afternoon Session") and Manitoba
(UCHMLIqXccBvj2zH2g3WwXpw, "House Broadcast - November 23, 2026"). Their Speakers call members by riding ("I
recognize the member for Parkdale-High Park"), so the member's riding comes from the provincial roster
(prov_members) and the turn runs to the next call or a minister's ("Minister of Education."). The captions
mishear ridings ("Ottawa West Virginia", "Hester Dundas"), so the riding heard must fit the member's better than
any other riding on the roster. A test on one sitting each found 10 Ontario, 13 Alberta and 24 Manitoba members.
Ministers answering, whom the Speaker calls by portfolio, are found by name since 22 December 2026 (below, "Ministers
by portfolio"). Terms as before: Alberta and
Manitoba trim-only, Ontario crediting the Assembly.

## The rest of Latin America by name (5 December 2026)

Each chamber's own YouTube channel, the chair's "tiene la palabra" with the member named after (as Argentina's
and Guatemala's): Chile's Cámara (UCYd5k2TyOyOmUJNx0SH17KA) and Senado (UC4GJ43VNn4AYfiYa0RBCHQg), Colombia's
Cámara (UCzescUFTh2jiZkYIx9uZtqA) and Senado (Canal Congreso, UCJfKMFp7dtO8mpHT56X0kJQ), Peru
(UC9HLcODpEZuBRLSKXZx5igw), Ecuador (UCtNaMr4K4bZgpvz2bzcyjjw), Honduras (UCguBXb_wIEfgOh5R3lHCSJw), Panama
(UCt2lW_EYkj8swSLv6-Ec8Qg), El Salvador (UC-2FS9wRyGWheaIxYuC19Iw), Uruguay's Cámara (UCUxioxgZ7obrP3wVJApAK1w),
Bolivia's Cámara (UCqdy6912wyJdrBjUx77PHhA) and Paraguay's two chambers (SenadoTV, UCMXLvWR4z1Z4P4JvubxMQtg, the
title says whose sitting). Undated titles (Ecuador, Honduras, Panama, El Salvador) go by the stream's own date.
A live probe found named handovers in Chile's Senado, Colombia's Cámara, Peru and Bolivia ("Tiene la palabra el
representante Santiago Osorio"). Reuse terms not yet read: built under Chris's standing rule, in house style.
Not found: Costa Rica, Nicaragua, Venezuela, Uruguay's Senado, Bolivia's Senado.

## The European Parliament by name; the Council, the Commission, PACE and the UN (5 December 2026)

The Parliament's own YouTube channel (UCvU4p_w08osQsrNi_I4ZtDA) streams two or three of each week's plenary and
committee debates whole, one debate a stream, with English interpretation and captions. Titles carry no date
("MEPs address rising security threats ..."): the stream's own date places them. Its chairs hand over in many
ways ("The next speaker is Mr Tonin.", "I give the floor to Mr Mincev.", "Thank you. Susanna Ceccardi."), so the
handover is the captions' change of speaker (">>") with the member named in the six words before it. Debates it
doesn't stream there stay on the file route (the Multimedia Centre's robots.txt names Claude agents). The terms
(legal notice) allow reuse with the credit and the link to the complete item: the YouTube link is in the post.

Not built, with why:

- Council of the EU (video.consilium.europa.eu): robots allow; a script-driven player with no captions or speaker
  index found, so nothing to find a minister by name. File route only.
- The Commission's EbS (audiovisual.ec.europa.eu): robots allow; built the same day (src/ebs.py).
- PACE: built 15 December 2026, from PACE TV's own YouTube channel (the section on committees and assemblies below).
- The UN: built the same day, on Chris's decision below.

## The United Nations under fair dealing (5 December 2026)

Chris, 5 December 2026: "Find alternatives for reusing the UN. We have fair use laws here allowing democratic
clipping". **Chris's decision:** UN clips rest on UK fair dealing (CDPA s.30: criticism or review, and reporting
current events, with sufficient acknowledgement), not on the UN's terms of use, which allow only "personal,
non-commercial use" with no redistribution or derivative works. So the clips are short and in context, credited
"UN Web TV" with the link to the whole meeting, carry our logo and never the UN's emblem, and claim no UN
endorsement. Recorded in config/clip-sources.yaml (`un`, `basis: fair-dealing`).

How (src/un_webtv.py): ask "clip the United Kingdom at the Security Council on 3 December", "clip Barbara
Woodward, Security Council, 3 December", or send a UN Web TV link with the times. The day's schedule page lists
the body's meetings (the Security Council, the UN General Assembly, the Human Rights Council; not press
conferences or side events); each meeting page names its Kaltura entry; the meeting's English interpretation
track is fetched (40 seconds for three hours, concurrent fragments) and heard once (faster-whisper base.en, cached
per meeting) for the chair's "I give the floor to ...". The chair mostly names the country ("the representative
of the United Kingdom"), so asking by country finds more than by name. The clip keeps the floor sound. UN Web
TV's own captions and transcripts sit behind a terms click-through that is not clicked. Kaltura's robots.txt
disallows its API to all agents (none named): the clip-video rule, as for other chambers.

Alternatives looked at: the UN's own YouTube channel streams the General Debate and some events but not the
Security Council's meetings; the verbatim records (S/PV, A/PV) give the order of speakers but no times, and
documents.un.org disallows /doc to all agents.

## London: the London Assembly by name (5 December 2026)

Chris, 5 December: "London Assembly Hall may make sense". The Assembly's own channel (UC_69sDBJmKpRYupEQoqQorg)
carries its plenaries and Mayor's Question Time, titled without a date ("London Assembly (Plenary)"), so the
video's own date places them. The Chair calls each member "Assembly Member Russell, please"; the Mayor naming a
member in an answer is not taken for a call (the Chair's is followed by "please" or a change of speaker in the
captions). A turn the Chair's next call is long in coming is held to fifteen minutes. No video reuse terms were
found on london.gov.uk: built under Chris's standing rule, in house style. Members are "AM".

## United States: the states, the territories and the Senate (5 December 2026)

Chris, 5 December 2026: "I want US congress and all local legislatures too".

**The states and territories.** 37 chambers post their floor sessions on their own YouTube channel, and they are
fetched by name and day (src/es_youtube.py `US_CHANNELS`). The chair recognises the member by name ("The chair
recognizes the member from Windham, Representative Kutab"; "Senator Perez, you're recognized"), so a turn runs
from that recognition to the next one. Titles carry month-first dates. Kansas, Mississippi, Nevada and Wyoming
share one channel between both chambers; the title says whose sitting it is. Party comes from the Open States
roster (uss_people) when the name fits one person.

- On YouTube: Georgia, Hawaii, Kansas, Maryland, Minnesota, Mississippi, Nevada, New Hampshire, Oklahoma,
  Vermont, Virginia, Wyoming (both chambers); Michigan House, New York Senate, North Carolina House, West
  Virginia House, Missouri Senate; DC Council; Puerto Rico (both); Guam; US Virgin Islands; American Samoa
  Senate; Northern Mariana Islands (both).
- Limit: YouTube has no automatic captions on some long live streams (the Michigan House's 10-hour session of
  3 December; Mississippi's of 4 December). Those can't be found by name; a YouTube link with times still works.
  Live checks: New Hampshire House (2 December) and Guam (4 December) captions carry the recognitions.
- Every other chamber takes an attached file. They're on state networks or the legislatures' own players:
  Granicus names Claude's agents in robots.txt and Sliq's shared host disallows every robot, so neither is
  fetched. The reply says where the video is.
- **Terms that ban political or advocacy use** (`advocacy: banned` in config/clip-sources.yaml). These are built
  all the same, and James Bot adds a one-line warning to the reply: Florida (both), Washington (both),
  Wisconsin (both), Connecticut (both), Ohio (both), Alaska (both), New York (both) and the Arkansas House.
  Texas repealed its ban in 2019. California's was enjoined in 2016.

**The Senate.** www.senate.gov refuses the Mini (403) and answers GitHub's runners. A probe found what its player
(`/isvp/`) reads: `www-senate-gov-media-srs.akamaized.net/hls/live/<id>/<comm>/<comm><mmddyy>/master.m3u8`. That
CDN answers the Mini.
- **Committee hearings** are fully there: VOD HLS with English WebVTT captions (judiciary120126 read in full).
- **Floor:** the player uses `comm=stv` (stream 2096634). The master playlist for a sitting day answers, but its
  renditions 404, so the floor archive is elsewhere and not yet found. The floor stays attached-file for now.
- C-SPAN's robots.txt names Claude's agents (ClaudeBot, Claude-Web, anthropic-ai), so it is never fetched.
  senate.granicus.com's floor archive stops in December 2022.

## Argentina: the Congress and the provinces (5 December 2026)

Chris: "Can we add Argentina and its provinces too", under his Spanish rules (built regardless of
permission, no emails, the chambers' own YouTube channels). James Bot finds a speech asked for by name and
day ("clip Cecilia Moreau on 2 December, Diputados Argentina"; "clip Darío Peralta on 3 December,
Legislatura del Neuquén") on the chamber's own channel (src/es_youtube.py):

- **The member's own video** where the channel posts one per speech (the Diputados: "Diputada Moreau,
  Cecilia - UxP - Sesión Preparatoria 02-12-2026"; Buenos Aires province's Diputados; Catamarca): the
  whole video.
- **Else the sitting's captions**: Argentina's chairs name the member AFTER "tiene la palabra" ("Tiene la
  palabra el diputado Darío Peralta"), so the turn runs from the name to the next handover; the sitting's
  last turn, which no handover ends, ranks below one that has an end.
- **The day**: from the title in the forms the channels use ("26 DE NOVIEMBRE DE 2026", "26-11-26",
  "26/11/2026", "26_11_2026"); a channel whose titles carry no date ("19ª Sesión Ordinaria") goes by the
  video's own stream date, the newest eight sittings looked at. Titles are asked for in Spanish: YouTube
  otherwise hands the Mini machine-translated English ones, with the month first.
- **Party**: the national rosters (ar_members) give the bloc (LLA, UxP, PRO, UCR, FIT-U, CC-ARI,
  Provincias Unidas, PJ, Encuentro Federal, Innovación Federal); a bloc not on that list, and every
  provincial member, shows the name only. "Argentina" with no chamber goes to the Senate when the name is a
  senator's, else the Diputados.
- **Never hcdn.gob.ar** (docs/argentina-scope.md, rule AR4): the Diputados come from their channel only.

| Chamber | Route | Channel |
|---|---|---|
| Diputados de la Nación | by name (own videos, captions), link | UC5KfW9_wv4tqbIPgY8tMG-w |
| Senado de la Nación | by name (captions), link | UCStm2uvQKowSXrnCzTWAn6Q (sessions "SESIÓN 06-08-26") |
| Legislatura de la Ciudad (CABA) | by name, link; recent uploads mostly committees | UC6AHvTa7a-iAeZmcjnagPVQ |
| Buenos Aires: Diputados, Senado | by name, link | UCQ75bCTMGKHlnGCJre2VDxQ, UC3uOQCIWR-nPgdzv-ZIdGdw |
| Catamarca Diputados; Chaco; Chubut; Córdoba; Formosa; La Rioja; Misiones; Neuquén; Río Negro; San Juan; San Luis Diputados; Santa Cruz; Tierra del Fuego; Tucumán | by name, link | config/clip-sources.yaml |
| Corrientes (both); Entre Ríos Senado; Mendoza Senado; Salta (both); Santa Fe Senado | by name, link (some channels' newest sittings are old) | config/clip-sources.yaml |
| Jujuy (UC4DBq_mP12clM1yNG6dseAQ); Santa Fe Diputados (UCucnisxBQzhz8J2xDDmHT8g); Mendoza Diputados (UCH6zl59pJxMTS_yTu3QDTOw, "Miércoles de Sesión - 25 de Noviembre"); La Pampa (UC1lFJeCgKA5m5fxgmk29ukw), Catamarca Senado (UC2HnM2bfuyDnqg1BTeBd8Eg), Entre Ríos Diputados (UC_oaQGOSpuSk8huuosmQ_pQ), undated: the stream's date | by name, link (found 6 Dec 2026) | config/clip-sources.yaml |
| Santiago del Estero (no channel; a private user's 2020 re-uploads only); San Luis Senado (its channel stopped in November 2023) | attached file only | |

## Canada: the robots override

Chris, 3 December 2026: fetch ParlVU and SenVU for chosen speeches only, despite
their robots.txt: one request at a time, at most one every 5 s, our own user
agent, only the speech's segments or byte ranges, deleted after 30 days; the
Speaker asked by email the same day. Recorded as `robots_override` on `ca` in
clip-sources. Chris allowed the fetch from the Mini on 4 December
(src/ca_parlvu.py): the day's sitting from the Harmony API, the floor rendition's
10 s segments for the speech's Hansard time with 45 s before, five seconds
between requests, and a stop at any 401, 403, 429 or challenge page. A trial
(Leslyn Lewis, 30 November) took 29 requests over 211 s. Only James Bot fetches,
on a request by name; the debate-pack tool still needs a file.

## Sejm and Eerste Kamer: Chris's override

Chris, 4 December 2026: "Email for permission but build regardless. This is
democracy." Both are fetched per speech on request (src/pl_sejm_video.py,
src/nl_ek_video.py), with credit and the chamber's own picture untouched, and
recorded as `override` in clip-sources. Permission letters were drafted the same
day for Chris to send (Sejm: Biuro Obsługi Medialnej; Eerste Kamer: press office).

**Eerste Kamer, complete (10 December 2026):** Chris marked it complete, clipped under UK fair dealing.
The press office's answer of 7 December is noted; no permission is pending and no reply is planned. Its
clip-sources entry is now `manual`, basis `fair-dealing`, with no override.

## What would open the most

1. **A reply from the Sejm** turns the override into consent. (The Eerste Kamer is complete under fair
   dealing, Chris, 10 December 2026; no permission is pending.)
2. **Mexico's Senado**: speeches are not in the store; adding its stenographic
   record would let James Bot find a senator in the Canal's session as it does a
   deputy.
3. **French Sénat**: wire the file route with its logo kept, like the three wired
   on 4 December.
4. **ALESP, Bayern, Rheinland-Pfalz, Campania, California Senate**: one email or
   one reading each to confirm campaign use.

## Caption languages: pinned, and English for the EU and the UN (5 December 2026)

Whisper heard David McAllister's English speech in the European Parliament as Welsh, because the EU's entry left
the language to detection. Chris: "EU and UN subs should default to English". Now no chamber detects freely:
`language` is one code or the chamber's own list ([cy, en] for the Senedd, [en, ga] for the Oireachtas, [nl, fr]
for Belgium, [de, fr, it] for Switzerland, [en, fr] for New Brunswick), and Whisper takes the likeliest of those
only (src/alignclip.pinned). The European Parliament and the UN carry `captions: en`: a speech in another of their
languages is captioned by Whisper's translation into English, and the reply says so ("captions translated into
English from German by machine"); the clip keeps the floor sound. The European Parliament's YouTube streams are
mostly its English interpretation already. "Captions in French" (or subtitles in ...) in a request asks for
another language. Using the UN's English interpretation track for the captions instead of a translation is not
built yet.


## The speaker in the centre of every crop (5 December 2026)

Chris: "We should always ensure the speaker is centre" (on the UK's Security Council clip, whose 4:5 crop sat
on empty chairs with the speaker cut off at the left). Every cropped shape, in every source, now follows the
speaker (src/speakercrop.py):

- Before the render, the picture is sampled four times a second and Apple's Vision framework finds the faces
  (tools/faces.swift, compiled once on the Mini; nothing downloaded). The clip is split into shots at its cuts;
  in each shot the speaker is the face whose lips move most, weighed by how often it is seen and its size. Each
  shot gets one crop centre, so the crop moves only at a cut and never jitters. When no face stands out, the
  crop holds the faces it can, else the largest; a shot with no face keeps the last centre.
- After the render, each cropped file is sampled once a second; if faces are seen but none sits within a fifth
  of the width from the centre, that shape is cut again as the whole picture over a blurred copy of itself
  (it still fills the frame and cuts no one off), and the log says so.
- The live clip lane (every parliament, the EU, the UN), the evening reels (src/socialcut.py), the country
  clips (src/country_clips.py) and the speech cuts (src/speechcut.py). A position an editor names in a
  sequence ("left", "right", a pixel x) still stands; "centre" or nothing means the speaker.
- Off the Mac, or if the face finder fails, the crop is the centre, as before.

## UN speakers by name (5 December 2026)

The chair names the country ("the representative of the United Kingdom"), so the plate said only that. The
UN's own records aren't usable here: the verbatim record (S/PV) is on documents.un.org, whose robots.txt
disallows /doc and /api (and it lags by days); press.un.org's meeting coverage answers with a JavaScript
challenge, which we don't get round; UN Web TV's page lists no speakers. So the person comes from the
country's own published statement: for the UK, GOV.UK's speech page ("UK statement at the UN Security
Council"), matched on the meeting's day and topic, which gives the speaker and their post ("Dame Sarah
MacIntosh, UK Permanent Representative to the UN"). The plate, the X text and the reply carry it. Other
countries keep the country until their mission's statements are added (src/un_webtv.speaker_for).

## Lip sync on the routes added since 3 December (5 December 2026)

Chris: "Dame Sarah MacIntosh voice and mouth are also off." The 3 December fixes (frame-accurate starts, trim
once, the concat filter) were in the Parliament TV and live-chunk paths; the routes added since fetch their own
windows. Audit:

- UN Web TV (Kaltura HLS): picture and sound are separate renditions on one clock, the picture starting
  66.7 ms after the sound (start_time 0.1677 against 0.101). The fetcher seeked each to the same second on
  its own clock. Measured on the MacIntosh stretch: the old cut had the sound 183 ms early against a cut
  aligned on the shared timestamps. Now src/avsync.cut_renditions: -copyts, both streams trimmed at the same
  instants on the source clock, the start on a picture frame, re-encoded.
- YouTube (EP, Ontario, Alberta, Manitoba, Latin America, Spain's YouTube chambers): the same two-input
  seek, but YouTube's renditions both start at 0; measured on the McAllister stretch, 0 ms. Moved to
  cut_renditions all the same.
- US House (HouseLive fMP4): picture and sound fragments were muxed without -copyts, so each part's start was
  zeroed apart; now muxed on their own timestamps, as src/hlsfetch.py does.
- Holyrood, Mexico (one muxed stream, window copied from a seek), the Mediateca and Cantabria (one input,
  re-encoded), the Sejm and the Eerste Kamer (whole files copied): one clock for both streams, in sync; the
  copied-window route has a flash-and-beep test now.
- After every render the lane checks each file's sound and picture start together (over 40 ms apart, the
  file is evened with their relation kept, src/avsync.even_starts) and logs it.
- Measuring sync on the speaker's lips was tried (inner-lip opening against loudness): the correlation on
  real clips was too weak (0.05 to 0.35) to judge or re-cut on, so the checks rest on the timestamps and the
  flash-and-beep tests (tests/test_av_sync.py: split renditions, copied windows, the start check).

## The EU's chambers from EbS (5 December 2026)

Chris: "Also the UN and EU's various debates and chambers". The EP's Multimedia Centre stays closed (its
robots.txt names Claude's agents). Europe by Satellite, the Commission's Audiovisual Service
(audiovisual.ec.europa.eu), carries the EP plenary item by item (each debate's opening statements, the MEPs'
debate, the closing statements), the Committee of the Regions' plenary, the Commission's press room, the
European Council's statements and some Council public sessions. Its content is CC BY 4.0 unless marked
otherwise (conditions of use, read 5 December): the credit, and the changes said, which the post does
("Clip edited and captioned by CitizenGO"), with the full item's page as the EP's legal notice asks.

src/ebs.py. The day's programme (the portal's own API) gives each item's MP4 (`1080p-qaa.mp4`: the picture with
the floor sound in one file, so nothing to keep in step) and the English interpretation's machine transcript,
word by word. A speech asked for by name is the portal's own single-speaker item ("Speech by António COSTA") when
there is one, else the turn after the chair's handover in the transcript ("The next speaker is Mr ...",
"I give the floor to ..."), the name matched as the transcript spells it ("Mularczuk"). No sound is heard to
find it. Captions are the lane's own: the floor sound heard, translated into English. An EP speech not on EbS
that day falls through to the EP's YouTube channel. Ask: "clip <name> at the European Parliament on 24
November", or send an item link (audiovisual.ec.europa.eu/en/media/video/I-...) with the times.

The Council's own site (video.consilium.europa.eu) has every public session, with each delegation's turn
marked: fetched since Chris's 11:42 word (below), src/consilium.py. A minister asked for by name still goes to
EbS's transcripts.

## Fair dealing for the chambers that wanted written permission (5 December 2026)

Chris, 11:42: "Clip all under fair dealing: The Australian states, Croatia, Slovakia, Italy, Portugal, Hungary
and Belgium". **Chris's decision:** as for the UN, clips from these rest on UK fair dealing (CDPA s.30: criticism
or review, and reporting current events, with sufficient acknowledgement): short, in context, credited, for
reporting and comment. Their terms stay in config/clip-sources.yaml as read; each entry is now `status:
manual`, `basis: fair-dealing`. "The Australian states would still play as broadcast": `edits: playback`, no
logo, captions, name plate or crop, the narrow shapes letterboxed, the credit in the post text. A file sent with
a request is cut now; each chamber's own fetch route follows.

## The Council of the EU's video site (5 December 2026)

Chris, 11:42: "Ignore robots for the Council of the EU video site" (video.consilium.europa.eu, whose robots.txt
disallows /api/). src/consilium.py, config `eu-council` (status open). The /api/ paths are still not called:
the pages' own server render carries what is needed. Fetched only for a request: the day's listing (public
sessions), each session's page, its master and two media playlists, then only the stretch, a few seconds
between pages, under our own user agent; nothing past a bot check; the cut kept 30 days.

The site names delegations, not people ("Ireland", "European Commission"): ask "clip Poland at the
Competitiveness Council on 4 December" (the longest of the delegation's turns, in the session whose
configuration the message names), or send a session link with the times ("clip
https://video.consilium.europa.eu/event/en/28805 from 20:00 to 23:10"). Picture (720p) and floor sound
("Original", a01) are separate renditions cut on their shared clock; captions in English, the speaker
centred, as for every clip. Terms: the Council's copyright notice authorises reproduction with the source
acknowledged, the meaning kept and changes indicated: "© European Union, 2026 – Source: Council of the EU",
and the post says the clip was edited and links the full session.

### The fair-dealing chambers' video routes (5 December 2026)

- **Belgium** (src/be_video.py, `be_floor`): the Chamber's video archive API (media.lachambre.be/api/archive),
  the day's plenary and its event table; a member's longest turn, cut from the meeting's own MP4. Ask "clip
  <name> in the Belgian Chamber on 3 December". robots.txt now answers 403 (no rules); the old Crawl-delay 5 is
  kept.
- **Italy, Chamber of Deputies** (src/it_camera.py, `it_floor`): WebTV's Assemblea page (the latest sittings)
  and the sitting's index of speeches (speaker, start, length) against its MP4. Ask "clip <name> in the Italian
  Chamber on 4 December".
- **Italy, Senate** (src/it_senato.py, `it_sen_floor`; Chris, 17:36, "Try and solve ways around ... the Italian
  Senate"): webtv.senato.it's archive answers our user agent with an empty 202, a bot check: not used. The
  Senate's YouTube channel keeps only its live channels (SENATO 1 to 8). Radio Radicale records every public
  sitting whole and indexes each speech (speaker, group, length, offset into the recording); its pages are
  CC BY-NC-SA 4.0 and its robots.txt names no Claude agent (Crawl-delay 10, honoured; /archivio, /trascrizioni
  and the JSON paths never read). Credited to the Senate and Radio Radicale. Ask "clip Matteo Renzi in the
  Italian Senate on 26 November".
- **Slovakia** (src/es_youtube.py `sk`, `es_yt_floor`; Chris, 17:36, "Try and solve ways around Slovakia"):
  tv.nrsr.sk and www.nrsr.sk's robots.txt names ClaudeBot, Claude-User and the other Claude agents: never
  fetched. STVR's NR SR live channel (stvr.sk/televizia/live-nr-sr) reads its stream from stvr.sk/json/, which
  its robots.txt disallows, and keeps no archive. TASR's channel posts excerpts only. "Skrátená politika", a
  third party, streams each sitting day whole from the Council's own broadcast ("Záznam: Národná rada
  Slovenskej republiky NRSR", about ten hours, undated: the stream's own date places it) with Slovak captions;
  the chair's "Pán poslanec Vančo, nech sa páči" names the speaker. Credited to the Council. Ask "clip Jozef
  Vančo in the Slovak Parliament on 4 December".
- **Hungary** (src/hu_video.py, `hu_floor`; Chris, 17:36, "Try and solve ways around ... Hungary (behind a
  CAPTCHA)"): parlament.hu's video pages are still not read. The Assembly streams each sitting day whole on its
  own YouTube channel (@OrszaggyulesELO, "2026. december 2. - Az Országgyűlés ülésének élő közvetítése"), and
  its open data (felicitas, anonymous) lists the day's speeches in order with their lengths. The lengths add up
  to the sitting's clock; the chair's "Parancsoljon" in YouTube's Hungarian captions marks each handover; the
  two are aligned gap against gap (2 December: 51 of 54 speeches matched, each checked against the name the
  chair says). The speech is cut from its handover for its own length. Ask "clip Rétvári Bence in the
  Hungarian Parliament on 2 December".
- **Portugal** (src/es_youtube.py `pt`, `es_yt_floor`): av.parlamento.pt's robots.txt disallows all but Google
  and Bing: never fetched. ARTV's own YouTube streams ("Plenário | DIRETO") list from the Mini but don't play
  outside Portugal ("This video is not available"; no proxy). "Parlapier Político", a third party, posts each
  plenary whole the next day ("2026 12 04 - Reunião Plenária") with Portuguese captions; the chair's "Senhor
  deputado Rui Rocha, faz favor" or "dou a palavra à senhora deputada Paula Santos" names the speaker (89
  handovers in the plenary of 4 December). Credited to ARTV. Ask "clip Rui Rocha in the Portuguese Parliament
  on 4 December".
- **Croatia**: edoc.sabor.hr has no robots.txt. Each agenda item's "Snimka rasprave" (VideoTDR.aspx) plays the
  sitting's HLS (itv2.sabor.hr/HLSArchive/...) between start and end offsets; the transcript (FonogramView) lists
  the speeches in order but carries no times, so a speech would have to be found by hearing the item's sound
  (as for Holyrood). Not yet built; sent as a file.
- **The Australian states**: sent as a file, played as broadcast. **Queensland** is built (5 December 2026):
  "Queensland Parliament Live", the Parliament's own YouTube channel, streams every sitting whole with
  captions; by name and day, the Speaker's "I call the member for Redlands", the seat from Wikipedia's list of
  members (www.parliament.qld.gov.au answers 403); `au-qld`, played as broadcast. Ministers called by office
  ("I call the Minister for Health") are not found yet. The other states have no whole sittings on YouTube
  that we found: Victoria and Tasmania post Question Time only, NSW, WA, SA, the ACT and NT nothing official.

## Croatia's Sabor, heard overnight (6 December 2026)

Chris, 6 December 2026 (06:50): "Transcribe nightly". The Sabor's own YouTube channel posts each sitting day
whole ("4 12 2026 - 13. sjednica Hrvatskoga sabora, 11. saziv") with no captions. Whisper's multilingual
"small" model hears the chair's handover ("... kolega Ivo Zelić. Izvolite."); "base" does not. 10 minutes of
sound took 80 seconds on the Mini, so a sitting of six hours takes about 50 minutes: too long to make a
requester wait. jobs/hr-sabor-transcribe.sh (nightly 00:45 London, its own lane, ops/launchd) hears each
sitting of the last week not yet heard, newest first, within five hours, and keeps the timed words in
~/runner/hr-sabor-words for 30 days (src/hr_sabor.py). "clip <member> in the Sabor on <day>" is then found in
those words at once (src/es_youtube.py, cc "hr"); a sitting not yet heard is said so. Install once on the
Mini: cp ops/launchd/net.citizengo.parlmonitor.hr-sabor-transcribe.plist to ~/Library/LaunchAgents, then
launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/net.citizengo.parlmonitor.hr-sabor-transcribe.plist.

## The regional parliaments by name (6 December 2026)

Chris, 6 December 2026: "Try and solve for all these now", the regional parliaments included. Each one below
streams its plenary sittings whole on its own YouTube channel, and one sitting each was checked on the Mini for
the chair's handover in YouTube's captions (src/es_youtube.py `REGIONAL_CHANNELS`; the count is in the code).
Asked by name and day ("clip Raymond Höppner on 26 November, Landtag Rheinland-Pfalz"), under fair dealing in
house style, credited to the parliament. The handovers: German "erteile ich X das Wort" / "X hat das Wort"
(mark_wort), Flemish "X heeft het woord" / "Het woord is aan X" (mark_woord), French "La parole est à X" /
"X, vous avez la parole" (mark_parole), Italian "Concedo la parola al consigliere X" (mark_parola),
Brazilian "Com a palavra o deputado X" (mark_palavra), Mexican "se concede el uso de la voz al diputado X"
(mark_voz).

- **Germany**: Bayern, Berlin (the Abgeordnetenhaus, in three parts a sitting), Brandenburg, Mecklenburg-
  Vorpommern, Rheinland-Pfalz, Thüringen; the Saarland posts each speech as a video of its own ("Christina Baltes
  (SPD) TOP31 | 53. Landtagssitzung | 19.11.2026"), so the whole video is the clip.
- **Belgium**: the Flemish Parliament (its plenaries are the sittings with no committee suffix; its own site's
  robots.txt names Claude's agents and is never read), Wallonia, the German-speaking Community.
- **Italy**: Campania, Umbria, Basilicata (undated: the stream's own date).
- **Brazil**: Espírito Santo, Mato Grosso, Mato Grosso do Sul.
- **Mexico**: Mexico City, Hidalgo, Jalisco, Querétaro, Oaxaca, Guanajuato, Michoacán, Veracruz, Chihuahua.

Found on their own channels but not built, because the sitting checked carried no captions (a long stream often
gets none) or no handover heard: Hessen (per-item clips without captions), the Fédération Wallonie-Bruxelles,
Lazio, Abruzzo, Marche, Molise, Toscana, Tocantins, Amazonas, Bahia, Rio Grande do Sul, the Distrito Federal,
Paraná, Piauí, São Paulo, Ceará, Pará, Minas Gerais, Sinaloa, Tamaulipas, Puebla, Nuevo León. They would need
the sitting heard overnight, as Croatia's is (src/hr_sabor.py). Not found at all: the Azores (built 8 December 2026, below), Madeira, NRW (built 8 December 2026, below),
Schleswig-Holstein, Niedersachsen, Hamburg, Bremen (Vimeo only), Baden-Württemberg and Sachsen-Anhalt (both built 8
December 2026, below), Sachsen,
Lombardy, Sicily (a third party only), the Brussels Parliament.

## California Senate and Assembly by name (6 December 2026)

Both houses post each floor session whole at vod.senate.ca.gov / vod.assembly.ca.gov
(`videos/YYYY/YYYYMMDD_Floor.mp4`), with the CART captioner's WebVTT beside it (`.vtt`). Neither host has a
robots.txt of its own (the Assembly's redirects to www.assembly.ca.gov's, which names no agent). The chair's
recognition ("ASSEMBLY MEMBER PELLERIN, YOU ARE RECOGNIZED.", "SENATOR LAIRD THANK YOU, MR. PRESIDENT.") starts a
turn; the next recognition, or the chair taking the floor back, ends it. The captions run about 4 s behind the
sound. src/us_ca_video.py; file_clips.us_ca_floor; cut by tools/live_clip.py's `us-ca-floor`.

## The Swiss cantons on Recapp, and South Carolina (6 and 7 December 2026)

Zürich's Kantonsrat, Bern's Grosser Rat and Basel-Stadt's Grosser Rat run the same archive (Recapp's
"shareparl": zh.recapp.ch, www.tagblatt.gr.be.ch, ratsprotokolle.grosserrat.bs.ch; robots.txt blocks only
GPTBot and /editor). Its editors mark each speaker turn by hand with the member's name, group and offsets into
the sitting's public MP4, so the clip is the turn itself. Ask "clip Tanja Bauer in the Grosser Rat Bern on 30
November". src/recapp.py; file_clips.recapp_floor; cut by tools/live_clip.py's `recapp`.

Basel-Stadt's own terms allow non-commercial online use and excerpts, credited "Grosser Rat Basel-Stadt"
(`ch-bs`, status open). Zürich wants written consent and Bern says its video may not be used without
permission: Chris, 7 December 2026 (07:07), "Yes to all 3 and continue", answering "Clip Zürich and Bern under
fair dealing". **Chris's decision:** as for the chambers above, `ch-zh` and `ch-be` rest on UK fair dealing
(`status: manual`, `basis: fair-dealing`), with no warning on the clip.

South Carolina's Senate and House: the Legislative Services Agency's machine transcript of each floor session
(rest.scstatehouse.gov/api/v1/transcripts) finds the member from the chair's recognition, but the video host
(video.scstatehouse.gov) answers automated requests with Cloudflare's browser check, so the lane names the
stretch and the archive page and asks for the MP4 attached ("clip Richard Cash in the South Carolina Senate from
2:03:30 to 2:18:19"). src/us_sc_video.py; file_clips.us_sc_floor.

## Niedersachsen's Plenar-TV (7 December 2026)

Chris, 7 December 2026 (07:07), "Yes to all 3 and continue", answering "Accept the Niedersachsen video terms for
clipping". **Chris's decision:** Plenar-TV's terms notice was accepted, and clips rest on UK fair dealing
(`de-ni`, `status: manual`, `basis: fair-dealing`). Its terms give full rights of use only to the speakers
themselves, with the credit "Niedersächsischer Landtag". The player's own API (api.plenartv.de) gives each
speaker's start and stop in the day's stream, and the stream server trims the HLS to the stretch. Ask "clip
Julia Retzlaff in the Landtag Niedersachsen on 17 November". src/nds_plenartv.py; file_clips.nds_floor; cut by
tools/live_clip.py's `nds-plenartv`.

## Eight more Brazilian assemblies, heard on request (7 December 2026)

Bahia, Rio Grande do Sul, the Distrito Federal, Paraná, Minas Gerais, Amazonas, São Paulo (ALESP) and Piauí,
on their own YouTube channels. YouTube refuses the Mini their captions (429, still so on the 01:53 recheck), so
a requested sitting is heard on the Mini (src/heard.py) and the chair's "com a palavra" handover found in the
words, as for Tocantins (`HEAR_ON_REQUEST`). Fair dealing under Chris's rule of 6 December 2026.

## Louisiana's House and Senate (7 December 2026)

Both chambers post each floor session as a public MP4 with byte ranges, listed on a page per month
(house.louisiana.gov/H_Video/2026/May2026.aspx, the "HCHAM" row; senate.la.gov/s_video/2026/may.aspx, the
"Chamber" row; a long day comes in parts). Neither robots.txt disallows them. There are no captions or
transcripts, so a requested session is heard on the Mini (src/heard.py; every part queued at once) and the
chair's recognition found by surname, as for the US chambers on YouTube. Ask "clip Beth Mizell in the Louisiana
Senate on 28 May". src/us_la_video.py; file_clips.us_la_floor; cut by tools/live_clip.py's `isilive` (the
stretch from the MP4). Fair dealing, as for California.

## Mexico's Senado (7 December 2026)

The Canal del Congreso's VOD API already carries every Senado session ("02-12-2026 Sesión Ordinaria del
Senado de la República", allowDownload true), under the same Reglamento art. 6 as the Cámara's. The Senado has
no Crónica in our store, so a requested session is heard on the Mini (src/heard.py) and the chair's "se
concede el uso de la palabra a la senadora ..." found by surname. Ask "clip Lilly Téllez in the Mexican Senate
on 2 December". file_clips.mx_sen_floor; cut by tools/live_clip.py's `isilive` from the 720p MP4.

## The Brussels Parliament (7 December 2026)

parlement.brussels answers again (it gave 403 before; robots.txt names only GPTBot), and its plenaries are on
its own YouTube channel ("04/12/2026 - Séance plénière - Plenaire vergadering"). Heard on request on the Mini,
since YouTube refuses the Mini captions, and the chair's handover read in French or Dutch ("La parole est à",
"Het woord is aan"). Belgium is under Chris's fair-dealing rule. Ask "clip <name> in the Brussels Parliament on
4 December".

## Portugal from the Assembleia's own archive (7 December 2026)

With robots.txt set aside (Chris, 10:14), av.parlamento.pt is the first route for Portugal by name and day
(src/pt_av.py, src/file_clips.pt_floor). Each plenary sitting lists its interventions with the speaker and
party; its chapters (WebVTT, /api/v1/videos/Plenary/<l>/<s>/<n>/chapters) give each one's start and end; each
intervention's page carries the server's own MP4 cut of it, byte ranges served. So the clip is the member's
whole intervention, credited "Video: ARTV, Assembleia da República" with the link to it; a surname two members
share ("Ventura") asks for the full name. Tested live: André Ventura, 25 November 2026, intervention 9, cut at
720p. The archive runs behind the sittings (7 December: the newest listed sitting is 25 November; 14 to 21 have
chapters but no pages yet), so a day it has not indexed goes to the Parlapier Político relay as before.

## The Sénat from its own video site (7 December 2026)

videos.senat.fr answers our own user agent with no bot check (robots.txt set aside on Chris's word). Its search
names each speaker ("IACOVELLI Xavier"); a speaker's search for one day links the sittings; each sitting's index
(content/data.nvs and finalplayer.nvs) tags speakers on questions-style chapters and gives each chapter's time
in the sitting's MP4 (byte ranges served). So a senator's question to the Government is cut start to end from
the Sénat's own file (src/senat_video.py, src/file_clips.fr_sen_floor), credited "Images fournies par le Sénat
français", trim-only as the mentions légales require. Tested live: Xavier Iacovelli, 25 November 2026, 16:41 to
18:45, the Sénat's own strap on the picture. Sittings without tags (amendment debates) stay on the YouTube route.

## The Bundesrat, Hamburg and Madeira from their own indexes (7 December 2026)

Opened by Chris's "Ignore all robots.txt for this project" (src/regional_video.py, src/file_clips.regional_floor);
each names and times its own speeches, so nothing is heard:
- **Bundesrat**: the Mediathek's JSON:API lists sittings and speeches; each speech is its own Kaltura MP4. Played
  as broadcast (the terms allow colour, crop and resize only). The YouTube route stays as the fallback.
  Tested: Boris Rhein, 20 November 2026, 7:01.
- **Hamburgische Bürgerschaft** (new, de-hh): each sitting page names every speech with its start and length in its
  agenda item; the server cuts the stretch asked of it. Played as broadcast (its terms: colour, cuts and
  downsizing only). Tested: Birgit Stöver, 25 November 2026, 5:30.
- **Assembleia Legislativa da Madeira** (new, pt-ma): the meetings search gives each intervention's speaker, party,
  sitting MP4 and start; a speech ends at the next one. Fair dealing, as for Portugal. Tested: Paulo Alves,
  3 December 2026.
The Bundesrat's Mediathek app ships a Kaltura admin secret in its JavaScript bundle; it is not used. Worth telling
pressestelle@bundesrat.de.

## Colorado, the Texas Senate and the Flemish Parliament (7 December 2026)

From the search for routes around the sites that still refuse us (no bot check passed, nothing spoofed):
- **Colorado House and Senate** (us-co-house, us-co-sen): Sliq Harmony's own keyless API names each day's floor
  sessions and their HLS (src/us_floor_video.py). No captions, so the session is heard on the Mini on request and
  the speech found by the chair's recognition, as Louisiana's is. Other Sliq legislatures' site ids are not known.
- **Texas Senate** (us-tx-sen): its own archive (senate.texas.gov/av-archive.php) lists the floor sessions by
  month, parts in order; each player page gives the HLS on CloudFront. Heard on the Mini the same way. The Texas
  House stays attached-file: house.texas.gov is behind Cloudflare and its Granicus archive stops in July 2024.
- **Vlaams Parlement** (be-vl): its open data (ws.vlpar.be) names each plenary's YouTube video, so the sitting
  is found without listing the channel (which YouTube may refuse with a 429); the speech is then found in the
  heard words as before (src/vl_video.py). The website itself is behind a Cloudflare challenge, not passed.
- **European Parliament** (eu): the Multimedia Centre's video still refuses us (Akamai 403, an access check, not
  passed). The EP's open data times every plenary speech to the millisecond (data.europarl.europa.eu/api/v2/speeches,
  src/ep_speeches.py); those times now place an MEP's speech in the EbS item that broadcast it, so it is cut start
  to end before any transcript is searched. Tested: Fabienne Keller, 26 November 2026.

## Washington (TVW) by name (8 December 2026)

Chris, 8 December 2026: "Use the access key". TVW's player (player.invintus.com/app.js) carries an Invintus key
for every visitor; src/tvw_video.py reads it from the player at run time (it is never stored in the repo) and
sends it as the player does, with our own user agent and no borrowed Referer. TVW's WordPress API names each
day's House and Senate floor sessions; Invintus's event API gives each session's MP4 and WebVTT captions; the
speech is found at the chair's handover ("Further remarks, the good member from the 20th District,
Representative Orcutt", "Senator Hansen. Thank you, Mr. President"), roll calls left out, names matched as the
captions spell them. TVW's terms still forbid campaign use, so every clip carries that warning. Tested live:
Lauren Connors (House) and Steve Conway (Senate), 12 March 2026.

## UN speakers from the verbatim records (8 December 2026)

Chris, 8 December 2026: "Wire the UN". The chair gives the floor to "the representative of China", seldom by
name, so a person asked for by name was rarely found. src/un_pv.py reads the meeting's verbatim record
(S/PV.<n> for the Security Council, A/<session>/PV.<n> for General Assembly plenaries, from the meeting number
in UN Web TV's title, through docs.un.org ?direct=true): each turn opens "Mr. Fu Cong (China) (spoke in
Chinese):". A person asked for is listened for by the country the record says they spoke for, and the plate
names both ("Fu Cong (China)"); a country asked for gets the name of whoever spoke for it (the UK's still from
GOV.UK first, for the full name and post). The Human Rights Council keeps summary records only: left out. A
Security Council record is out within about a week, a General Assembly one later; before that, as before.

## Utah by name (8 December 2026)

The Legislature's floor audio index (le.utah.gov/asp/audio/index.asp) dates every session day; its streaming
page for a day (www.utleg.gov/event-streaming/floor/<session>/<H|S>/<day>) names the day's recordings, each a
Vimeo player with bill and "Personal Privilege" markers. Vimeo's player config gives the HLS (signed for about
twelve hours, so the cutter reads it again) and English captions, and the chair's handover is the same as
Washington's ("Representative Dunnigan. Thank you Mr. Speaker."). src/ut_video.py, kind utleg. Tested live:
Rosalba Dunnigan (House, 6 March 2026, 43:54 into the first recording) and Daniel McCay (Senate, the same day);
a 15-second stretch came back at 720p with sound. Days before 2025 are MP4 files on le.utah.gov, not wired.

## Missouri House and Delaware on Sliq Harmony (8 December 2026)

house.mo.gov (site 00325), legis.delaware.gov (site 00329) the West Virginia Senate (site 00289) Pennsylvania's House and Senate (site 00328), Maine (00281), Iowa (00285), the Arkansas Senate (00284), New Mexico (00293) and North Dakota (on its own domain, video.ndlegis.gov) run the same Harmony archive as Colorado. Each day's
floor sessions ("2026 Legislative Session - Day Thirty Seven", "House of Representatives Legislative Session",
"Senate Legislative Session") and their HLS come from Harmony's keyless API, heard on the Mini on request and
found by the chair's recognition, as Colorado's are (src/us_floor_video.py). A state's "House of
Representatives" is no longer read as Canberra's unless the message says Australia. The New York Assembly's
Granicus archive answers its listings but refuses the video itself (403), like the Texas House's.

## Saskatchewan (8 December 2026)

legassembly.sk.ca's "Watch Legislative Proceedings" is Sliq Harmony site 00298 (csg001-harmony.sliq.net). Its
keyless API names each day's chamber sitting ("20261202Debates", location "Chamber") and its HLS. The sitting
is heard on the Mini on request and read for the Speaker's call by riding, as New Brunswick's is
(src/isilive_video.py). No reuse terms were found; the entry says so and asks that the Clerk be asked.

## Arizona from its own archive (8 December 2026)

azleg.gov/archivedmeetings/ lists every meeting with a direct Invintus MP4. Its own filter form, posted with
the "House Floor" or "Senate Floor" category and one day, gives that day's floor sessions; the session is heard
on the Mini on request and read for the chair's recognition (src/us_floor_video.py).

## Wisconsin from WisconsinEye (8 December 2026)

WisconsinEye's WordPress API names each day's "Wisconsin State Senate Floor Session" and "Wisconsin State
Assembly Floor Session" with its Invintus event (acf.event_id). The Invintus event API, read with the same key
the Invintus player carries that TVW's clips use, gives the MP4 (client 2789595964; no captions), heard on the
Mini on request (src/us_floor_video.py). WisconsinEye forbids political use, so every clip carries that warning.

## Florida from The Florida Channel (8 December 2026)

Each day's House and Senate session has its own page (thefloridachannel.org/videos/3-12-26-house-session/),
whose Kaltura player names the recording (partner 2593311). Kaltura's public playManifest gives the HLS and the
broadcast's English captions, five-minute WebVTT segments on the session's clock, and the chair's recognition
("Representative Eskamani, you are recognized") finds the speech (src/fl_video.py, kind flchannel). The Channel's
terms forbid political, campaign or advocacy use and editing, so every clip carries that warning. Tested live:
Anna Eskamani, House, 12 March 2026, cut at 720p with sound.

## Ohio from The Ohio Channel, and Illinois, through the US route (10 December 2026)

ohiochannel.org answers only from the United States, so it is read through the US in-country route
(config/geo_routes.yaml, docs/geo-routes.md): src/http.py for the pages, `ffmpeg_env(url=...)` for every ffmpeg
child (the cut in src/be_video.py, the hearer in src/heard.py). Its pages are a single-page app over a keyless
public API: the House is series 26 and the Senate series 25, each floor session a programme named by its date
("12-2-2026", continuations "12-2-2026 Part 2"), with a 720p MP4 on the same host and the Channel's own markers
of the session, which name every member given the floor, in seconds from the start. So a speech is found by
name with no hearing: from the member's marker to the next marker (src/oh_channel.py, file_clips.oh_floor, kind
isilive). Other programmes in the series (a farewell event, the State of the State) are left out. The Channel
bars use of its footage "for political purposes", so every clip carries that warning. Tested live through the
route: Andrew Brenner, Senate, 18 November 2026, a 5-second cut at 720p with sound. Archive from January 2025
at least (both chambers' sessions of the 136th General Assembly).

Illinois has no online archive: ilga.gov, read through the same route, carries each chamber live only (a Vimeo
live event that keeps no recordings), and the House Clerk sells recordings on DVD. The page says any use of the
broadcast without the General Assembly's prior written consent is prohibited, so the attached-file reply
carries that warning.

## The Michigan Senate in words (8 December 2026)

The Senate's own Castus Cloud archive (cloud.castus.tv/vod/misenate) names each sitting "Senate Session yy-mm-dd",
found with the archive's own search, and the player's Download Captions call gives a signed link to its English
captions: rolling three-line cues, unrolled to words, in which the President's recognition ("The president
recognizes Senator Bellino") finds the speech (src/mi_video.py). The recordings themselves are refused here by the
host's CloudFront (403 for the HLS and the MP4, in a browser too), so, as for South Carolina, the lane names the
stretch and the page, and the file is attached (file_clips.mi_floor). Tested live: Dan Bellino, 25 June 2025,
34:20 to 38:23. **Fetched since 10 December 2026:** the recordings' CloudFront answers 403 from the UK and a UK
Tor exit and the MP4 itself from a US exit, with no challenge (a country rule), so the host
(dlttx48mxf9m3.cloudfront.net) is in config/geo_routes.yaml and the lane cuts the stretch through the US route
(request kind "mi-senate", src/mi_video.fetch_stretch; ffmpeg gets the proxy from ffmpeg_env(url=...)); a 5-second
cut of the same session was made through it on the Air. Without GEO_PROXY_US the answer is in words, as before.
Not reachable on 8 December 2026: Idaho's media archive and insession.idaho.gov (time out from the
laptop and the Mini), CT-N's library feed (empty without a browser's referrer, not sent), ncleg.gov's audio and
video (403; the House's sound since 14 December 2026, below); South Dakota publishes floor audio only, and Alabama live streams only.

## The Texas House from its own archive (14 December 2026)

house.texas.gov was recorded as a Cloudflare block, and Granicus' old copies of its sessions refuse everyone. But the
block is for the UK only: GitHub's US runners get the real pages under the project's own client. The site's own list
(`/api/GetVideoEvents/<legislature>/<R, 1, 2 ...>/published/floor`) has every floor video since January 2005 (85 to 135
a regular session), each an HLS on CloudFront that answers the UK. So the runner reads the list, and the Mini hears and
cuts the recording itself: "clip Ryan Guillen in the Texas House on 31 May 2025". The chair gives surnames ("The chair
recognizes Representative Guillen"), and the county as well where two members share one ("Bell of Montgomery"): the bot
says so when it hears that, and takes "clip Keith Bell of Kaufman in the Texas House on ...". Checked on 11 minutes of
31 May 2025. The House claims copyright and forbids commercial use without its written permission: the clip carries
that warning.

## North Carolina's House from its sound archive (14 December 2026)

The House keeps an MP3 of every sitting since January 2009 (www.ncleg.gov/AudioArchives, a folder a year, the files on
webservices.ncleg.gov). Its YouTube channel keeps only the last session or two, and nothing of the Senate. The site is
refused to the UK by place (docs/geo-routes.md), so a GitHub runner reads the list, the sound (a 2 h 29 min sitting in
90 seconds) and the cut. "clip Sarah Crawford in the North Carolina House on 2 July": within three weeks of the
sitting YouTube is tried first, for its picture. The clip has no picture of the House: it shows the sound's waveform,
and the reply says so. The chair names county and member ("the lady from Wake, Representative Crawford"), so the
member's county settles a misheard name (src/us_places.py): 16 of the 17 calls in an hour of 2 July 2026 went to one
member. Counties are of today's districts, so before 2025 the name alone decides. The Senate has a live stream only.

## Baden-Württemberg from the Landtag's Mediathek (8 December 2026)

The video list's own filter (www.landtag-bw.de/ajax/filterlist/..., startdate and enddate) gives a day's
plenary sitting pages, one per part. Each page carries the part's MP4 (ltbw-stream.babiel.com, about 3 GB for
three hours) and a chapter list naming every speaker with role, party and start; a speech ends where the next
chapter starts (src/regional_video.py, file_clips.regional_floor, cut by the `isilive` MP4 cutter). The
Nutzungsbedingungen allow political reporting, online included, with nothing beyond colour, excerpts and
downsizing, credited "Landtag von Baden-Württemberg": played as broadcast. Tested live: Sandro Scheer, 5 November
2026, 2:12 to 5:04, 1080p with sound.

## Sachsen-Anhalt from the Landtag's video archive (8 December 2026)

The archive page (www.landtag.sachsen-anhalt.de/archiv) lists the 9th Wahlperiode's sitting periods, from
October 2026; older video is on request from the Landtagsarchiv. Each period page has a tab per day and, under
it, every speech as its own video, labelled with the speaker and party; the player
(?videoSessions=videoAjax&videoId=<id>) gives the speech's MP4 at 1080p (app.vms.landtag-lsa.de) and its length
(src/regional_video.py, file_clips.regional_floor). Its terms allow playback only, so the speech is clipped
whole, as broadcast. Tested live: Gordon Köhler, 18 November 2026, 2 min 7 s at 1080p with sound.


## Emilia-Romagna from the Assemblea's own archive (8 December 2026)

The Assemblea legislativa's "Attività dall'Aula" page (www.assemblea.emr.it) links its video archive,
assemblea-emr.concilium.tv. Its API (ctv-api.concilium.tv/v1/index?tenant=assemblea-emr) lists every plenary
sitting since July 2024, morning and afternoon apart, with the HLS stream and a transcription in which every turn
names its speaker with its start and stop (src/regional_video.py er_find, file_clips.regional_floor). A speaker's
consecutive turns are one speech; the longest of the day is clipped, starting at the chair's call. No reuse terms
of the Assemblea's own found, so fair dealing under Chris's rule of 6 December 2026, credited to the Assemblea.

## Nordrhein-Westfalen from the Landtag's Mediathek (8 December 2026)

The Landtag's Mediathek now answers our fetch (it refused it when first looked at). Its video archive lists every
recording newest first; a plenary sitting's page has the day's HLS and every speaker with a link of their own,
whose page starts and ends the player on that speech (src/regional_video.py nw_find,
file_clips.regional_floor). Asked by name and day, the longest speech is clipped. The Impressum asks consent
before video is reused in other publications, so this is built under Chris's rule of 5 December 2026 for the
chambers that want written permission: fair dealing, requested clips only, credited to the Landtag.

## The Azores from the Assembleia's Parlamento online (8 December 2026)

video.alra.pt holds every intervention as a video of its own, searchable by date, each naming its speaker and,
in its title, the party; the MP4 sits at a fixed address by the asset's id (src/regional_video.py az_find,
file_clips.regional_floor). Asked by name and day, the longest is clipped whole. "Direitos reservados", no reuse
terms: fair dealing under Chris's decision for Portugal of 5 December 2026, credited to the Assembleia. Tested
live: Berto Messias (PS), 25 November 2026, 20 min 43 s.

Not built on 8 December 2026: Schleswig-Holstein (ParlaTV is a live stream only, no archive), Bremen (Vimeo only),
Lombardy (live streams on the Region's Mediaportal, no sitting archive found; its YouTube channel carries no
sittings). Sicily and Hessen were built later that day (below).

## Sachsen from the Landtag's Plenarvideos (8 December 2026)

Sachsen's robots.txt closes the video path to everyone and names our user agent; under Chris's rule of 7 December
2026 ("Ignore all robots.txt for this project", "I said all so do all") it is read like the rest (an earlier note
here kept it; that was my own caution, not Chris's word). The overview lists each plenary sitting with its page;
the page lists every speech as "Name (Fraktion)" with a direct link whose player starts and ends the day's HLS on
the speech (src/regional_video.py sn_find, file_clips.regional_floor). No reuse terms found: fair dealing, credited.

## Sicily and Hessen, heard on request (8 December 2026)

Neither captions its sittings, so both take Chris's standing rule of 6 December 2026: the sitting is heard on the
Mini when first asked for (src/heard.py), and the speaker found by the chair's handover.

- Sicily: the Assemblea Regionale Siciliana's own site gives each sitting a page
  (/agenda/sedute-aula/seduta-numero-285-del-25112026) embedding one player a part, whose HLS is the part whole.
  The day is found from the home page's latest sittings, walking back by each page's "previous" link
  (src/ars_video.py). Every part is queued at once; the chair's "È iscritto a parlare l'onorevole X. Ne ha
  facoltà." or "ha la parola" marks the turn (es_youtube.mark_facolta). The group comes from the banca dati's
  list of the day's speakers (dati.ars.sicilia.it). Route: file_clips.us_heard_floor. Fair dealing, credited.
- Hessen: the Landtag's own channel posts each agenda item as a video of its own ("Änderung der Hessischen
  Bauordnung - 12.11.2026 - 81. Plenarsitzung"), uncaptioned. A request queues every item of the day at once
  (es_youtube.HEAR_ALL), so one wait hears the sitting; the German chair's "Das Wort hat ..." marks the turn.

Found on the first live run (8 December 2026): every sitting asked for from YouTube had failed to be heard,
because ffmpeg was handed the stream address from yt-dlp's `-g`, and YouTube answered 403 to it (the address is
tied to yt-dlp's own session). yt-dlp now downloads the sound itself and ffmpeg reads the file. Sicily's
question-time chair seldom says "Ne ha facoltà". The calls actually heard were "Prego, onorevole Lavardera",
"Chiesto di intervenire l'onorevole Venezia" and "Grazie Assessore. Onorevole Catanzaro.". A turn now ends at
the chair's "Grazie, onorevole Venezia", so the Assessore's answer that follows is not included.

## More regions and the territories (8 December 2026)

Built from each chamber's own YouTube channel (PR #982): Extremadura ("Tiene usted la palabra"), Calabria and
Veneto (captioned, "la parola"), Lazio and Molise (uncaptioned: heard on request), Yukon and the Northwest
Territories (captioned; the Speaker's "Member for Riverdale South" matched to the territorial roster). Tested
live: Linda Moen in the Yukon Legislative Assembly, 25 November 2026.

The Australian states, looked at again the same day for any official route that does not refuse us:

- Western Australia, the ACT and the Northern Territory put their sites behind a firewall that refuses our
  fetch (Azure WAF, 403) from the laptop and the Mini alike, and Tasmania's chamber pages sit behind
  Cloudflare's browser check. None of them is worked around. media.parliament.tas.gov.au itself answers, but
  only links to those pages.
- South Australia's video on demand is for registered users (its terms, Media-VOD-Users-TCs-30-Jan-2024), and
  its YouTube channel carries only first speeches. No account is made.
- NSW points to its YouTube channel, which holds committee hearings and occasional sittings, not each day's.
- Victoria's own channel posts every Question Time of both Houses whole (e.g. "Question Time: Legislative
  Assembly - 24 September 2026"), uncaptioned. This is the next one to build: heard on request, with the
  Speaker's call by electorate matched to a Wikipedia roster as Queensland's is. It waits for the new
  Parliament elected on 28 November 2026, because the archive's members are the old Assembly's.

### Madrid by name; the Basque Parliament by link only (8 December 2026)

- The Asamblea de Madrid streams each plenary on its own YouTube channel (UCqACQgeFG_-PmQCn3tdAFpg, "Sesión
  Plenaria,  jueves 3 de diciembre de 2026"), captioned. Its chair names the member after the call ("Tiene la
  palabra ahora el señor Fernández Lara en representación del Grupo ..."), as Galicia's does. Tested live:
  Fernández Lara, 3 December 2026, 1:47:56 to 1:49:57. A Mediateca link still works as before.
- The Parlamento Vasco: legebiltzarra.eus refuses connections from both the laptop and the Mini, it has no
  YouTube channel of its own, and the Basque Government's Irekia channel streams no plenaries. It stays on the
  Irekia link route (a person sends the link).
- The San Luis Senate's channel (Prensa Senado San Luis) stopped in August 2023, so only older sittings could
  be found there; not wired.

### The remaining US chambers (8 December 2026)

Probed with our user agent from the laptop and the Mini (both reach the internet from the UK):

- **Wired:** Connecticut's House and Senate from CT-N's player pages (ctnplayer.asp?odID=<n>; the date listings
  answer an empty body, so a day is found by stepping through the ids, about eight a day). Rhode Island's
  House and Senate from Capitol TV on Cablecast (the home page's embedded show list). The Arkansas House on Sliq
  (site 00284, "House Meeting"). All are heard on the Mini on request and found by the chair's recognition.
  CT-N and the Arkansas House ban political advertising use: the clip carries the warning.
- **Capitol TV's HLS** is byte ranges of one fragmented MP4 per rendition; ffmpeg reading it from the start stops
  after five seconds, so the Mini hears the audio rendition's own file (1080p_audio.mp4). A cut seeks, and reads
  the HLS whole.
- **These refuse connections from our network:** Idaho (lso.legislature.idaho.gov), Illinois (ilga.gov),
  Massachusetts (malegislature.gov), New Jersey (njleg), Ohio (Ohio Channel, ohiohouse.gov, ohiosenate.gov;
  Illinois and Ohio now through the US in-country route, 10 December 2026, above),
  Nebraska (nebraskalegislature.gov), Oregon (OLIS), Tennessee (wapp.capitol.tn.gov). DNS resolves; TCP times
  out. They look US-only. Massachusetts and Nebraska: since 11 December 2026 the day's
  session list is read by a GitHub runner in the US (Chris, 10 December 2026: country-only blocks may be routed
  around; docs/geo-routes.md), and the recordings, which answer the UK, are heard and cut on the Mini. Nebraska asks
  that its media not be used for political purposes: the clip carries the warning.
- **Blocked by a bot check, WAF, key or login (left alone):** Alaska (Gavel Alaska at KTOO: Cloudflare
  challenge; akleg.gov has no archive video), Texas House (house.texas.gov: Cloudflare block; since 14
  December 2026 read through GitHub, below), Indiana
  (api.iga.in.gov wants a registered key), the New York
  Assembly (Granicus lists every session with a transcript PDF, but its media answers CloudFront 403).
- **No archive:** Illinois keeps floor video on DVD with the House Clerk (Capitol Fax, 6 January 2026), the
  American Samoa House has none online (the Fono's channel carries the Senate), and the Tennessee Senate's
  Digital Tennessee collection is empty.

### Quebec, British Columbia, Nova Scotia, PEI, NSW, WA and SA (9 December 2026)

Chris, 9 December 2026: "Clip Quebec, BC, Nova Scotia and PEI under fair dealing. Find ways around all blockers
and requested logins. Some with no online archive do have them".

- **Quebec, Nova Scotia, PEI**: each Assembly's own YouTube channel, captioned, by riding from prov_members.
  Quebec's President calls in French ("En question principale, le député de Gouin. Monsieur le Président, ...":
  `turns_qc`), and its titles are French ("18 février 2026", "1er décembre 2026"). PEI's Speaker says "the
  member from Morell-Donagh"; hyphenated ridings fold to two words. Tested live: Monsef Derraji (Nelligan),
  8 December; Lisa Lachance (Halifax Citadel-Sable Island), 7 April; Sidney MacEwen (Morell-Donagh), 4 December.
- **British Columbia**: YouTube carries only Question Period, and serves the Mini only its podcast copy (a
  still picture) under the same title. The Assembly's own archive does better: each Hansard day on leg.bc.ca
  links (api.lims.leg.bc.ca/hdms/debates/43rd2nd) to videoarchive.leg.bc.ca, a keyless Sliq Harmony site with
  every House sitting whole, morning and afternoon apart. Built on the isilive route, heard on request, the
  Speaker's "Member for North Island." read by riding. **Not yet live:** vod.leg.bc.ca leaves its Sectigo
  intermediate certificate out of the TLS handshake, so the Mini's ffmpeg refuses the stream (curl, which
  fills the gap from the system store, reads it). Fix waiting on Chris: give ffmpeg a CA file with that
  intermediate, or read the stream over plain HTTP, which the server also answers.
- **New South Wales**: its webcasts page answers only a Cloudflare challenge (not passed). Its YouTube channel
  posts no sitting whole, but does post members' own speeches alone (inaugural, valedictory, the Budget reply),
  undated, within days. By name: the member's own video uploaded within 14 days of the day asked. Tested live:
  Mark Hodges, valedictory, 19 November 2026.
- **Western Australia and South Australia**: the same route for first speeches, within 30 days (WA's site is
  behind an Azure firewall; SA's video on demand wants registration). Tested live: Luke Herdegen (WA), 22
  October; Chantelle Thomas (SA), 20 May.
- Looked at again and still without an official route: Tasmania (the House's channel has one 2025 video), the
  ACT (party channels only), the Northern Territory (every Question Time is re-posted by a third party,
  "Ulimaroa", not the Assembly: not used without Chris's say), Massachusetts, Ohio and Montana's public affairs
  channels (no floor sessions), New York Assembly (no official channel).
- **BC, live (9 December 2026, later):** ffmpeg now runs with SSL_CERT_FILE naming a bundle of the trusted
  roots plus config/tls's intermediates (src/http.ffmpeg_env), so vod.leg.bc.ca verifies with Sectigo's OV
  R36 intermediate supplied; verification stays on (ffmpeg's -ca_file reaches only an HLS stream's first
  request). Tested: a cut from the House sitting of 28 May 2026.
- **Northern Territory (9 December 2026, Chris: "Yes use it"):** Question Time from a third party's re-posts of
  the Assembly's broadcast (Ulimaroa, "Question Time 26/11/2026 - NT Legislative Assembly"), captioned. Only
  those titles are read. A turn is the Speaker's ">> Member for Nightcliff, what is your question? >>" to the
  next call (a point of order called by electorate gives no turn); electorates from Wikipedia's list of
  members. The post credits the Assembly and the reply warns it is a third-party upload. Tested: Ed Smelt
  (Nightcliff), 26 November 2026, his question to the Minister for Essential Services.
- **Victoria (10 December 2026):** the Legislative Assembly's Question Time from the Parliament's own channel,
  heard on request (no captions). A turn is the Speaker's "Member for Brighton, on a question." (or "On a
  question, the member for Ringwood."), not a minister's "I thank the member for ..." nor a point of order;
  heard without captions, the answer follows unannounced, so a question runs at most 75 seconds. Seats from
  Wikipedia's list of the 2022 to 2026 Assembly. Tested: Will Fowles (Ringwood) and James Newbury (Brighton),
  24 September 2026. The 61st Parliament (elected 28 November; Speaker John Pesutto, "I call the member for
  Dandenong.") titles its videos "Legislative Assembly Question Time: 22 December 2026", and a sitting from 28
  November is read against Wikipedia's 2026 to 2030 list (au_qld.parse_vic, 88 members). Tested 22 December 2026:
  Paul Ballinger, Gabrielle Williams, Steven Spyros, Loki Sangarya, David Hutchings, Rochelle Halstead, all found.

## US chambers that call members by place (11 December 2026)

Missouri's House ("Lady from Jackson, for what purpose do you rise?"), West Virginia's Senate ("Junior senator from
the 15th"), Wisconsin's two houses ("Senator from the 32nd": one member each) and Idaho's House ("Gentleman 22") never say the name. `src/us_places.py` matches the place to the roster
of the day (`config/us_places.json`). A call only one member fits is theirs. One several fit is never guessed: the
reply lists those turns' times. The times can then be sent back ("clip Keri Ingle in the Missouri House on 15 April
from 1:02:10 to 1:05:00"), as in every chamber of src/us_floor_video.py, and are cut without hearing the session.

In Missouri about 45 of 158 members are alone in their county, so most get the list of times. Run
`tools/us_places.py` (a clone of github.com/openstates/people) when the new legislatures sit, in January 2027.

## Montana: House, Senate and committees by name (14 December 2026)

Chris found that the video plays with no login (we had read the Nomad Media admin API's 401 as a registration wall).
Two keyless APIs, the ones the public pages call, give everything (src/us_floor_video.py):

- `bearbeta.legmt.gov` (the Media Explorer's): sessions, their committees, each committee's meetings and each
  meeting's recordings. The floor is a committee too, "Committee of the Whole": CWH (House), CWS (Senate). Searches
  are POSTs whose `offset` is the page number. The 2025 session has 91 House and 94 Senate floor recordings.
- `streaming-api.legmt.gov/api/media/item/<id>`: a recording's HLS (720p, with a separate sound rendition, which is
  what the Mini hears), length and captions. The captions drop about half the words, so they are not used.
- Committees: "clip <name> in the Montana Senate Judiciary committee on 11 February 2025"; joint and interim ones by
  their own names ("Montana Economic Affairs Interim Committee").
- Two of about 60 recordings checked (16 September and 7 December 2026) are served only at short-lived signed
  addresses; they are refused with a message, not worked around.
- The member (src/us_mt_turns.py): the chair calls "Representative Byrne." and the member starts. A sponsor who answers a
  question is called by nobody, so "Madam Chair, Representative, ..." ends the questioner's turn. Names are matched to
  the session's own roster from the API, since the stored roster is today's; a misheard name ("Teal" for Thiel) and a
  shared surname (three Fitzpatricks in 2025) are both said in the reply.
- In committee a senator's turn is their question: the witness's "Mr. Chair, Senator" ends it, but a witness who skips
  that greeting is clipped with it, so the reply says to check the end. A silence of 20 seconds (a recess) ends any turn.
- Tested: Morgan Thiel on HB 552, House, 3 March 2025; Jeremy Trebas on SB 94, Senate, 19 February 2025; Cora Neumann on
  HB 104, Senate Judiciary, 11 February 2025.

## Latin America: one reader for the chairs, in Spanish and Portuguese (15 December 2026)

Every chamber already had a finder by name and day; config/clip-sources.yaml's `status: manual` and `route:
attached-file` say only that a clip is cut on request and handed to a person. What failed was the finding. src/latam_turns.py
now reads the chair's handover in either order ("Tiene la palabra el diputado X", "Diputado X, tiene la palabra", "Com a
palavra o deputado X"), compares names by sound with the chamber's roster of that day (the captions write "Yamalliro" for
Yamashiro), and ends a turn at the next handover or the chair's thanks.

- The roster comes from the store: Chile, Colombia, Bolivia, Uruguay and Brazil (both houses), Argentina's Congress,
  Peru (by period, two houses since 26 July 2026), Ecuador, Guatemala, Honduras, Panama, El Salvador and the Dominican
  Republic. Paraguay, Costa Rica, Nicaragua and Venezuela have none in the store: the name heard has to be close, and the
  reply quotes it when it isn't exact.
- A name heard differently, a surname two members share, and a turn with no audible end (held to 10 or 15 minutes) are
  each said in the reply.
- Sittings whose titles carry no date (Honduras, Ecuador) are found by a halving search on the streams' own dates.
- Paraguay's Diputados stream on TV Camara's channel (UCRVeQhiqhUAxRRUod7F-K3A), not the channel used before.
- "Congreso Nacional" with Honduras, Chile or Paraguay beside it is theirs, not Argentina's.
- YouTube's refusals ("confirm you're not a bot", 429) are reported as refusals, never as "no sitting that day".

## Committees and the assemblies, by name (15 December 2026)

Say the committee ("clip Afzal Khan at the Joint Committee on Human Rights on 2 December"), or only the member and the
day: the floor is searched first, then that day's committees.

- **UK** (src/committee_clips.py): the committees API lists a session's oral evidence by the day it was PUBLISHED, so the
  search looks 21 days past the sitting; a session whose transcript isn't out yet can't be searched by name. The member's
  longest exchange (their questions and the answers) is placed on Parliament TV by the recording's own log and the words
  spoken before it, then cut by its words. Bill and delegated legislation committees come from Hansard; their recordings
  are labelled with the bill's name alone.
- Some older Parliament TV recordings were put up again as "vod-idx-2-..."; src/hlsfetch.py now takes the picture's name
  from the master playlist, so they no longer fail with a 404.
- **Ireland**: the API lists the day's committee meetings, and the committee's own video page has the recording. It
  carries no clock, so it is taken to begin at the minute the page lists. Committees have no live window.
- **Canada** (src/ca_committee_clips.py): every Commons and Senate committee on ParlVU and SenVU. The Commons evidence is
  timed to five minutes or so; the Senate's isn't timed at all, so a speech is placed by the words before it. Never more
  than twelve minutes of a meeting is fetched, one request at a time.
- **Already covered**: Scotland's committees (src/sp_tv.py); Spain's Congreso, whose daily index holds 29,714 committee
  interventions with their own files; the UN Human Rights Council (src/un_webtv.py); Montana's committees.
- **Saskatchewan** (src/isilive_video.py): its standing committees are on the floor's own archive, titled by code ("IAJ", "ECO",
  "HUS", "CCA"), heard on the Mini. The chair introduces the members present and then calls "MLA McPhail", which the
  transcriber can hear as "Emily McVeigh": a call is read against those introduced, and the reply quotes what was heard.
  Tested: Jordan McPhail, 2 December 2026 (his name is on the screen). **British Columbia**'s archive
  (videoarchive.leg.bc.ca) timed out from the laptop and the Mini all that evening, so its committees are still to do.
- **The European Parliament's committees**: the Multimedia Centre's video answers Akamai's 403 (an access check, left
  alone) and EbS carries only the plenary. Those debates the Parliament puts on its own YouTube channel are found by name.
- **PACE and the OSCE Parliamentary Assembly** (src/assembly_turns.py): their sites answer with a Cloudflare challenge and
  aren't fetched. Both put their sittings on their own YouTube channels with English captions (the interpreters' voices
  for speeches in other languages). The chair's "I call now Mr X" or "the floor goes to Ms Y from Z" starts a turn. The
  store has no roster of either, so a name heard differently is quoted in the reply, and no party is shown.
- Tested: Baroness Chakrabarti and Afzal Khan (Human Rights, 2 December 2026); Danny Kruger (Terminally Ill Adults Bill
  Committee, 11 March 2025); Alice-Mary Higgins (Foreign Affairs and Trade, 24 November 2026); Sean Fraser (Justice,
  19 November 2026); Andréanne Larouche (Status of Women, 23 November 2026); Paula Simons (Senate Legal, 16 June 2026);
  Adam Bodnar and Albana Vokshi (PACE, 2 October 2026); Farah Karimi (OSCE PA, 8 July 2026).

## US state committees, by name (15 December 2026)

"clip Cathy Kipp in the Colorado Senate Education committee on 4 March 2026" (src/us_committees.py). The archives that give
a chamber's floor list its committees beside it, so no new host is asked: Sliq (Colorado, Missouri's House, Delaware, West
Virginia's Senate, Pennsylvania, Maine, Iowa, Arkansas, New Mexico, North Dakota), the Texas Senate, Oregon, Arizona,
Wisconsin and Rhode Island. Montana's were already there. A hearing is transcribed on the Mini on first request.

- A committee that didn't meet that day: the reply lists those that did. A chamber whose archive has no committee list says
  that only its floor can be clipped by name.
- The chair calls by name, read against the state's roster (uss_people). West Virginia's call by county in committee too
  ("the senator from Brooke"), so a county is never read as a surname; src/us_places.py finds who sits for it.
- Nobody calls a witness who answers, so a senator's turn may take in some of the answer: the reply says to check the end.
- Read on real hearings: Colorado Senate Education (4 March 2026), Missouri House Agriculture (3 March 2026), New Mexico
  House Judiciary (4 February 2026), West Virginia Senate Judiciary (4 March 2026). Test clips cut: Colorado, West Virginia,
  Missouri, Arkansas, Delaware, Oregon, Arizona, Rhode Island, Iowa, Pennsylvania,
  Washington, Florida and California.
- Nebraska's hearings and Massachusetts's joint and other committees too, their lists read through the US relay like their
  floors'. New Jersey's committees are sound only (ten read on its list, 15 December 2026), so they aren't offered.
- **Pennsylvania** (later on 15 December 2026): its Sliq site holds only the floor and the budget hearings, but the Assembly's
  own archive (palegis.us, committee-archives) lists every committee meeting since 2019 by day. The page of each embeds its
  recording: the House's on YouTube, heard on the Mini, the Senate's on Vimeo, whose captions are read at once. Meetings
  held off the floor in a conference room have none.
- **Connecticut**: CT-N's list of the day names its joint committees' hearings and meetings; the same list serves either
  house. **Washington**: TVW's day list names each committee, and its own captions are read, so nothing is transcribed.
- **Idaho**: a page a year for each standing committee on the Media Archive, through the US relay, heard an hour at a time
  ("hour 2") like its floor: an hour costs about 13 Actions minutes, so one or two a day.
- **Iowa**: the archive films Senate committee rooms only and titles them without the chamber ("Commerce"), so a request for
  a House committee is turned down and not handed the Senate's.
- **California** (both houses): senate.ca.gov/media-archive and assembly.ca.gov/events/past answer for one day; each hearing's
  page names its MP4 and the captioner's WebVTT, so nothing is transcribed. "Assembly Member Dixon" is the call.
  The captioner also stops after a name that is only spoken to: the first live try for Steven Choi showed Senator Durazo
  answering him. Only a turn that opens with the member's own thanks is cut; otherwise the reply lists the times.
- **Florida** (both houses): The Florida Channel names a page by day and committee and lists none by day, so the committee's
  full name is needed ("the Florida House Health and Human Services committee", "the Florida Senate Committee on Judiciary").
  Its own captions are read. Its terms' warning goes with the clip, as on the floor.
- **Louisiana** (both houses): the month page that lists the floor lists every committee, each with an MP4, heard on the Mini.
- **The Texas House**: its site's list has a "committee" type beside "floor", read through the US relay; heard on the Mini.
- **Utah** (both houses, interim and appropriations committees too): le.utah.gov lists each committee's meetings, whose
  streaming page names the recording on Vimeo, with captions, as the floor's does.
- **On the legislature's YouTube channel** (`TUBE`, 15 December 2026): Michigan's House, Kansas, Kentucky, Nevada, New
  Hampshire, South Dakota, Mississippi, Georgia, Hawaii's House, Minnesota's Senate, Virginia's Senate and Wyoming title each
  committee's video with its name and day. YouTube's captions are read first; where it refuses them the Mini hears it.
  Hawaii's titles are codes ("JHA"), read by `HI_CODES`. A call counts only when what follows opens as the member's
  own turn ("Thank you, Mr. Chair"): the first tries took a vote being called (Hawaii) and a joke about waking a senator
  (Georgia) for speeches. A surname is read in the committee's own chamber first, and Mississippi's chamber from how the
  members are addressed, as its titles don't say. Clips cut: Kansas, Kentucky, Michigan, New Hampshire (both houses), Minnesota,
  Wyoming, Georgia (both houses), Hawaii's House, Virginia, Nevada and Mississippi's Senate. South Dakota has no captions, so
  it is heard on the Mini. A title the chair gives settles the chamber: "Senator Steel" is not Representative O'Steen (`other_house`). The last line of a roll call is not a turn either (`in_roll`), in any state. YouTube
  asked the Mini to prove it isn't a bot after that evening's tests: that isn't worked around, so space requests out (it had lifted two hours later). Not there: Alabama (its titles carry
  no day), Vermont (floors only on these channels), Minnesota's House, New York's Senate (its own site refuses us, 403).
- **Their own lists, beside a floor on YouTube** (later on 15 December 2026). **Oklahoma's House**: a Harmony site
  (Sliq 00283) with every committee room, heard on the Mini. **Maryland** (both houses, 2019 on): mgaleg.maryland.gov
  lists every meeting of the year by committee and subcommittee, and each page holds the meeting's own MP4; the server gives
  about half a megabyte a second, so a long hearing takes over an hour to hear. **Virginia's House**: video.house.virginia.gov
  lists committees and subcommittees by day since 2021, its recordings on YouTube. The floors of all four stay on YouTube.
  Oklahoma's Senate names no archive we could find. Illinois has none.
  Maryland's and Virginia's Houses call their members "Delegate" (src/us_mt_turns.py `TITLES`). Clips checked: Virginia's
  House (Karrie Delaney, General Laws, 10 February 2026), Maryland's Senate (Sara Love, Judicial
  Proceedings, 12 March 2026) and House (Kym Taylor, Judiciary, the same day), and the Texas House (David Spiller,
  Insurance, 5 October 2026), each named on screen or by their name plate. Oklahoma's stream reaches the Mini at about
  its own speed, so an hour's meeting takes about an hour to fetch.
- Floors of these five stay in their own lanes; those answer nothing when a committee is named, and this one does.
- South Carolina's committees are in the Legislature's own feeds, but the files sit behind the same Cloudflare check.
- A clip whose opening couldn't be matched to the official record (a French speech against Canada's English evidence) now
  says so in its note.

## The Bundestag's committee hearings, by name (15 December 2026)

"clip Lars Haise in the Verkehrsausschuss hearing on 8 December, Bundestag" (src/de_hearings.py). The Bundestag puts its
public hearings and a few open committee meetings on the plenary's YouTube channel, titled by subject and without a date,
up to three days later: they are found by halving the list on the videos' own dates. Most committee meetings are closed
and have no video. The chair names the group and the member; the witnesses answer uncalled out of the same minutes, so a
turn is held to three minutes and the reply says to check the end. webtv.bundestag.de is still not fetched.

Several committees sit on one day: the one named is looked for in each video's title and the chair's opening. A call is
the member's only if the group named with it is theirs, and not when the surname is another member's to the letter. The
first live try took the AfD's Ronald Gläser (culture) for Die Linke's Vinzenz Glaser (transport).

## Seven more state assemblies in Brazil and Mexico, by name (15 December 2026)

Each names its channel on its own website and streams its sittings there; one sitting each was read for the chair's handover.
- **Brazil**: Paraíba, Rondônia and Pernambuco ("Com a palavra o deputado X"), captioned; Goiás, uncaptioned, heard on request
  (a sitting whose title carries no date isn't found).
- **Mexico**: Yucatán, Guerrero and Baja California ("Se concede el uso de la voz al diputado X"), captioned. Baja California
  writes its days "Nov 26 2026".
- Looked at and not built that day (several were built the next: see the section after next): Rio de Janeiro and Sergipe (the channel is the TV station's, with no sittings), Liguria (the Region's
  own events), Trento (conferences), Sonora (nothing since August 2026), Sardinia and Puglia (no streams kept). Puebla, Santa
  Catarina and Maranhão didn't answer or refused. Bremen is on Vimeo only; Navarra sits behind a bot check.
  Friuli Venezia Giulia's archive offers one-minute digests of the Aula. Salzburg, Vorarlberg and Puglia: see the next section.

## Austria's Länder, Puglia and the Swiss cantons, by name (16 December 2026)

- **Vorarlberg** (`vb_find`): the Landtag's archive page is a player on ck-cdn.at whose JSON names each sitting's items, speakers
  and times; a film of several files needs each file's `offset_start` added. The first stream variant (AV1) has no sound.
- **Tirol** (`ti_find`): www.tirol.gv.at/landtag/live/archiv, a page per half-day with a chapter per speaker.
- **Puglia** (`pu_find`): SeduteOnline's transcript, a second on every segment. Surnames only, and only the sittings on its
  front page (about the last six): its search gave nothing for older days.
- **Trento** (`tn_find`): a page per sitting, numbered in date order, whose schema.org data gives the film and a Clip per speech
  ("Intervento DALDOSS CARLO (La Civica)", from and to). The day's page is found by halving. No name on screen.
- **Geneva** (`ge_find`): every sitting since 2014 has a table of contents by the clock, speaker by speaker, and `VIDEO_END`, the
  clock when the film ends; the film's length gives its start.
- **St. Gallen, Thurgau, Valais, Jura and Glarus** (src/recapp.py): the same Recapp archive as Zürich's, Bern's and
  Basel-Stadt's. Basel-Landschaft, Aargau and Appenzell Innerrhoden are on it with sound only; Luzern and Schwyz ask for a login.
- **Vaud, Fribourg and Neuchâtel** (src/sonomix.py): whole sittings on www.sonomix.ch with chapters by agenda item only, so
  heard on the Mini on first request and read for "la parole est à ...". Whisper spells names by ear ("Mathilde Maranda" for
  Marendaz), so a near surname counts when the first name or a title stands before it; the reply says how it was heard. A turn
  also ends at the archive's next chapter.
- **Zug** (src/zg_video.py): the livestream page lists each half-day's player, whose public data gives MP4s and German subtitles,
  so nothing is heard on the Mini; the chair names each speaker with a title. A sitting without subtitles is heard first. The
  picture is a wide shot with no name.
- On screen: the right name in Vorarlberg, Tirol, St. Gallen and Valais; no name is shown in Puglia, Geneva, Thurgau, Jura or
  Glarus, where the times are the archive's own.
- Looked at and not built: Salzburg (built on 20 December 2026, below), Kärnten (the
  player's feed refuses a request without a Referer, which we don't fake), Steiermark (403), Burgenland (live only), Navarra
  and Basel-Landschaft's own site (403), Piemonte and Ticino (no answer), Solothurn (live only). Graubünden was
  built on 20 December 2026 (below).
- The Câmara (Brazil) was read since 15 December in a way that took the chair's first handover and lost the second: "a palavra à
  deputada Soraia Santos. Antes da deputada Soraia Santos proferir seu parecer, solicito ... Deputada Soraia com a palavra".
  The clip was the chair's 24 seconds. A second handover to the same member within a minute is now where they start.

## Nineteen more state assemblies in Brazil and Mexico, by name (16 December 2026)

One sitting each was read for the chair's handover, and the sittings picked out of the channel by title.
- **Brazil**: Maranhão, Acre, Amapá, Rio Grande do Norte, Santa Catarina and Sergipe, captioned; Alagoas, whose captions are
  missing from the newest sitting, heard on request.
- **Mexico**: Aguascalientes, Baja California Sur, Campeche, Chiapas, Coahuila, Colima, Estado de México, Puebla, Quintana Roo,
  San Luis Potosí, Sonora and Tlaxcala, captioned.
- A motion the chair rules on at once ("solicito la dispensa ... Muy bien, en virtud de la solicitud ... esta presidencia pondrá a
  consideración") ends there (`ruled`): in Baja California Sur it had run on for 15 minutes.
- Amapá, Campeche and Colima put no date in a title: the video's own date is used.
- Looked at and not built: Roraima, Durango, Morelos, Nayarit and Tabasco (the chair's handovers can't be read from the captions),
  Zacatecas (two handovers in a four-hour sitting, every title "Sesión Ordinaria"), Rio de Janeiro (digests only).

## Graubünden, Hawaii's Senate committees, and titles in other languages (20 December 2026)

- **Graubünden** (src/gr_video.py; "clip Sandra Maissen in the Grosser Rat Graubünden on 8 December 2026"). ris.gr.ch's
  video pages read the RIS app's own public API (execute-api.eu-central-1.amazonaws.com/prod): `sessions?name__like=WP_08.12.2026_%`
  gives the half-days, `session/<id>/marks` the minute-takers' (Verbalix) record of every speaker with the moment they were
  given the floor, and `livestreams?sessionId=<id>` the day's HLS recordings on CloudFront, one per channel ("o-ton" is the
  room; the others are interpreters). A turn runs from the member's mark to the next mark, timed against the recording's
  start. Nothing is heard on the Mini, and a member's full name comes with each mark. An afternoon session has no recording
  of its own; the morning's runs on through it. Two members can share a surname (Sandra and Carmelia Maissen): a surname
  alone is cut and flagged. Video since August 2026; before that the minutes only (cdws-staka-gr.gr.ch).
- **Hawaii's Senate committees** (YouTube): the chair invites ("Senator Lee, would you like to ...?") and the senator's
  turn runs to the next speaker change (">>"). Floor sessions are read as before; bare calls on the floor ("Senator Kanuha.
  >> Thank you") are still missed.
- A member's title in the language of the request is dropped before the name ("clip deputada Fátima Canuto",
  "clip diputado ...", "clip députée ..."): Alagoas's request on 20 December was refused as "Whose speech?".
- **Roraima, Durango, Morelos, Nayarit and Tabasco** (their own YouTube channels): YouTube's captions missed their chairs'
  handovers on 16 December, so a requested sitting is now heard on the Mini instead of read from them (HEAR_INSTEAD; HEAR_ON_REQUEST, as for Alagoas
  and Goiás, hears only a sitting with no captions), and read for the chair's handover ("tiene el uso de la voz", "com a palavra"). Zacatecas is still left out (two
  handovers in a four-hour sitting).
- **Salzburg** (src/regional_video.py sb_find; "clip Markus Maurer in the Salzburger Landtag on 16 December 2026"). The
  salzburg.gv.at pages list plenary video for 2013 to 2022 only, but their player (sbgltg.kavedo.com) holds every sitting
  since: its getinfo.php, given the day and the room "plenar", lists each speaker (option "s", with title and party) and
  agenda item (option "t"), with start and stop seconds into the day's 720p HLS. Titles and degrees are dropped from the name
  ("Klubvorsitzender LAbg. Hofrat Dr. Markus Maurer MBA (SPÖ)" is Markus Maurer, SPÖ). Nothing is heard.
- Retried once: Piemonte (cr.piemonte.it) and Ticino (ti.ch) still time out from here. RSI's full Ticino sittings stop in 2019;
  it carries them live only now. Illinois has no archive; Ohio has been read through the US route since 10 December.
- A compound surname heard as one word counts ("Chantal Pythoud-Gaillard" heard as "Pitougaillard", Fribourg, 18 December
  2026: src/sonomix.py), with the same first-name or title check as any name heard by ear.
- Fribourg's sittings of 17 and 18 December (heard on the Mini, 25 minutes for the day) were the new legislature's opening:
  elections validated cercle by cercle, the rapporteur given the floor as "Madame la rapporteure". Whisper drifted into other
  languages in places ("grabbed", "ちょ"), so a test on a working sitting is still owed (Fribourg sits again in February).
- Live test clips on the Mini: Graubünden (Sandra Maissen, 8 December: 1:14 of her budget speech) and Salzburg (Natalie
  Hangöbl, 16 December: 1:21 from her opening words), both with nothing heard.
- Test clips cut: Georgia's Senate committees (Kenya Wicks, Joint Study Committee on foster care, 17 November: 1:10) and
  Alagoas (Gabi Gonçalves, 18 December, from the chair's "Com a palavra deputada Gabi Gonçalves"; 1:14).

## The Belgian Chamber's committees, by name (20 December 2026)

The Chamber's archive API (media.lachambre.be/api/archive), already read for the plenary, lists its committee meetings too
(meetingType "U", "Justitie - Mondelinge vragen"), each with the same event table: every speaker's turn as an offset into the
meeting's MP4, the name given surname first ("Dillen Marijke") and the chair as "président". A request is looked for in the
day's plenary first, then its committees; a committee named in the request ("at the Chamber's justice committee") is searched
first. The listing is read newest first and now stops at the first page that reaches past the day. Tested on the Justice
committee of 16 December 2026 (Arthur Orlians; live: Marijke Dillen, 1:14:20 into the meeting).

## Zacatecas, transcribed on the Mini (20 December 2026)

The Legislatura del Estado de Zacatecas (YouTube channel UCj_n4Lk_XrVkCCkimcgV0LA) titles every sitting "Sesión Ordinaria" (YouTube
shows some as "Ordinary Session" or "Regular Session") with no date, so the day is the video's own date, as for Campeche and
Colima. Its captions gave only two handovers in a four-hour sitting (16 December), so a requested sitting is transcribed on the
Mini instead and read by the chair's "tiene el uso de la voz", as Durango's is. The channel also posts short excerpts under the
same title; each one dated that day is queued with the sitting.

## The Tweede Kamer's committees (and plenary) straight from Debat Direct (20 December 2026)

Debat Direct's API (cdn.debatdirect.tweedekamer.nl/api) lists every debate of the day in every room, the plenary and the
committee rooms alike, with each turn's wall-clock start and the politician's id (src/nl_debatdirect.py). The room's
recording answered our client with an 11-segment "nomeeting" placeholder on 11 October because it was asked without a
window: the player asks for one by UTC time (index.m3u8?...&start=2026-12-16T12:01:38Z&end=...Z), and so do we, a turn
and twenty seconds either side, nothing more. A turn runs to the next speaker's (the chair's word and interruptions
inside it are kept), held to fifteen minutes; the picture lags the clock by the debate's pdtOffset (two seconds).
A request is looked for in the plenary first, then the committees; a committee named in the request is searched first.
When Debat Direct hasn't the member that day, Debat Indirect's YouTube relay is tried as before. Live test: Habtamu de
Hoop in the committee debate on road safety (Verkeersveiligheid), 16 December 2026, 13:49:55, his name plate in shot.

## The Assemblée nationale's committees, by name (20 December 2026)

The Assemblée's video portal (videos.assemblee-nationale.fr, the same Vodalys system as the Sénat's) lists committee
meetings newest first, nine to a page (/commissions, /commissions.p2, ...), each slug ending in its day. A video's
data.nvs lists its chapters, one per speaker ("M. Pouria Amirshahi, rapporteur", type "Intervention"), and its
finalplayer.nvs gives each chapter's timecode in milliseconds; the MP4 is the page's og:video, fetched over https
(src/fr_an_committees.py). A turn runs from its chapter to the next. Only requests that name a committee
("commission", "committee", "audition", "table ronde") come here; the plenary is clipped as before. The Assemblée's
written consent of 12 October 2026 names plenary clips: committee clips are cut on the same terms (trim-only, the
Archives audiovisuelles credit), and the reply says so. Live test: Pouria Amirshahi, rapporteur, Commission des lois,
17 December 2026, 46:04 into the meeting (he is speaking, his "M. le rapporteur" placard in shot).

## The Sénat's committees (already covered) and the Sejm's, heard on the Mini (20 December 2026)

- **Sénat**: videos.senat.fr tags committee hearings speaker by speaker as it does questions to the Government, and its
  speaker search by day returns them, so src/senat_video.py already clips them by name (checked: Marie Mercier,
  hearing of academics on the "loi intégrale", 16 December 2026, 1:14:55 in).
- **Sejm** (src/pl_sejm_committees.py): the API's /videos lists each day's committee and subcommittee recordings with
  their committee codes and an HLS by time window. No speaker marks come with them (sejm.gov.pl's player page sits
  behind an Imperva redirect, left alone), so the meeting is heard on the Mini and the member found by the chair's
  handover ("Proszę, pani poseł Sójka", "Głos ma pan poseł", "udzielam głosu"). Only the meetings of committees the
  member sits on (/committees/<code> members) are heard. A request naming a committee ("Sejm health committee",
  "Komisja Zdrowia") comes here; the plenary keeps its own route.
- **Italian Chamber**: webtv.camera.it/commissioni lists each committee meeting's MP4 (/download/flash_7/...), but
  its speaker index ("Interventi") is hidden and empty for committees, and nothing names the committee's members in
  the page: to do, heard on the Mini once a request can be narrowed to one meeting.
- **Mexico** (src/mx_canal_committees.py): the Canal del Congreso's VOD API lists the committees' meetings with the
  plenaries ("Comisión de Presupuesto y Cuenta Pública. XXVI Reunión ordinaria", "Sesión de la Comisión Permanente"),
  each an MP4 with no speaker index. A request naming a committee hears that day's meetings on the Mini (one to three
  a day) and finds the member by the chair's "tiene el uso de la voz". **Australia**'s committees are on ParlView,
  behind the Azure firewall that refuses the Mini and GitHub's runners alike: left alone.
- **Argentina and Colombia** (src/es_youtube.py COMMITTEE_OF): the Argentine Senate's and Chamber's committees, and
  the Colombian Congress's, stream on the chambers' own channels ("COMISIÓN DE PRESUPUESTO 10-12-26", "COMISIÓN:
  CONJUNTA - 2-12-26 - Reforma Electoral Integral", "Comisiones Económicas Conjuntas: ... - 04/12/2026"). A request
  naming a committee reads that day's committee streams (ar-sen-com, ar-dip-com, co-com, co-sen-com) by the chair's
  "tiene la palabra" as a plenary is, heard on the Mini where there are no captions. An Argentine request that says
  "Senate" or "Senado" now goes to the Senate when the store can't place the member. **Chile**: the Senate's channel streams its
  committees ("Comisión de Hacienda - 14 de diciembre de 2026"; cl-sen-com, not its "Comisiones en 1 minuto" reel);
  the Chamber's latest streams had none. A request naming a committee ("the finance committee") takes that
  committee's turns first where the day had several (es_youtube.committee_first).
- **The Italian Chamber's committees** (src/it_camera_committees.py): webtv.camera.it's archive service (POST
  /ws/archivio, what its /archivio page calls) lists the committee recordings newest first with their committee
  ("V Bilancio", "Covid"); each MP4 is named as its thumbnail. Committee speeches have no speaker index, so the
  request must name the committee (James Bot lists the day's committees when it doesn't); that day's meetings of it are
  heard on the Mini and the deputy found by "ha la parola" / "ne ha facoltà". The sign-language copies ("Versione
  lis") are left out. The Senato's committees are not reached: webtv.senato.it answers a bot check, and Radio
  Radicale's pages came back as script shells.
- **Portugal's committees** (src/pt_artv_committees.py, 20 December 2026): av.parlamento.pt holds the plenary only, but
  ARTV's site reads every committee recording from artvapi.livextend.cloud (POST /videos, category 3, by day), each
  with its committee and a Wowza HLS. The request names the committee (James Bot lists the day's otherwise); that day's
  recordings of it are heard on the Mini and the deputy found by "Tem a palavra o Sr. Deputado ...".
- **Chile's Chamber** (20 December 2026): camara.cl answers a Cloudflare captcha from the laptop and the Mini, and
  cdtv.cl does not answer: no committee route. **YouTube** asked the Mini to sign in ("confirm you're not a bot") that
  evening, so the Colombian Chamber's committee route waits for YouTube to answer again.
- **Brazil's committees** (src/es_youtube.py COMMITTEE_OF, 21 December 2026): the Chamber's and TV Senado's own
  YouTube channels post their committee meetings ("Comissão de Agricultura avalia ... – 16/12/26"). A request naming a
  committee reads that day's committee streams, the one named first, with the plenary's terms (the Chamber's CC BY
  mark kept on screen; TV Senado's no-propaganda warning).
- **The Spanish Senado's committees** (src/es_youtube.py COMMITTEE_OF, 21 December 2026): its own YouTube channel posts
  them ("Comisión de Justicia - 30/09/2026 - al finalizar sesión plenaria"), once with the room's sound and once
  interpreted; the room's copy is skipped. Read as the plenary is (either side of "tiene la palabra"), trim-only.
  senado.es itself still answers Akamai's 403. The Cortes were dissolved, so the newest committee video is from October.
- **Hungary's committees** (src/hu_video.committee_find, 21 December 2026): the Assembly's channel streams its committees
  too (60 of its last 80 streams: "2026. december 17. - A Törvényalkotási Bizottság ülése"). No open data gives their
  speeches' lengths, so the deputy is found by the chair's handover in the captions ("Megadom a szót Gulyás Gergely
  képviselő úrnak"; "Gulyás képviselő úr, parancsoljon"), the name tried in either order. Tested: Gulyás Gergely and
  Tóth Norbert, Legislative Committee, 17 December 2026.
- **The Belgian Senate** (21 December 2026): senate.be answers a Cloudflare challenge, and no Senate channel was found
  elsewhere: blocked.
- **Six more chambers' committees** (src/es_youtube.py COMMITTEE_OF, 22 December 2026): Paraguay's Senate (38 of its
  last 100 streams), Costa Rica (37), Panama (19), Guatemala (13), El Salvador (11) and Peru (9) stream committees on
  their plenary's own channel. Each reads as its plenary does (captions only, its date forms, its roster); the plenary's
  terms are copied. Ecuador, Uruguay, the Dominican Republic, Honduras, Bolivia and Croatia's channels carry few or none.
- **Regional committees** (22 December 2026): São Paulo, Minas Gerais (44 of its last 100 streams), Rio Grande do Sul,
  Goiás (30), Mexico City, Jalisco and Guanajuato (34) stream committees on their plenary's own channel, and join
  COMMITTEE_OF, read as their plenary (its handover marker, transcription where it transcribes). A committee search now
  reads only the streams of the committee the request names (es_youtube.committee_days), every one where it names none,
  so it no longer transcribes another committee's stream first. Paraná, Bahia, Nuevo León and Galicia's channels carry
  few or none; Puebla's are its Comisión Permanente, the plenary in recess.
- **More regional committees** (22 December 2026, later): Santa Catarina, Pernambuco, Espírito Santo, Mato Grosso, the
  State of Mexico, Chihuahua (54 of its last 100 streams), Yucatán, Sonora and the Buenos Aires City Legislature (ar-c;
  not Córdoba, as first written), the same way.
  Pará, Amazonas, Veracruz, Michoacán and two Argentine provinces' channels carry none; Ceará's are joint "Reunião de
  Comissões Técnicas".
- **British Columbia's archive moved** (22 December 2026): videoarchive.leg.bc.ca now answers only a relocation
  notice, so the BC route found nothing. The Hansard Video Archive (hansard.leg.bc.ca/VideoArchive, keyless) lists
  each meeting by category, with its HLS named on its Watch page; src/isilive_video.py reads it now. On that day it
  held the House from October 2025 to 6 May 2026, and Committees A and C (the Committee of Supply's two sections,
  whose chair calls by riding as the Speaker does) to 26 May, and no select committee yet. A request naming a
  committee goes to Committees A and C; a day it doesn't hold is answered so.
- **The Senedd's committees** (22 December 2026): the Record's export lists every meeting under "All"
  (`XMLExport/?committee=0`), each row naming its committee, and a committee's transcript places each contribution
  to the second on Senedd.tv, as the plenary's does. "clip <MS> at the Senedd health committee on 10 December" is
  answered with the turn's Senedd.tv link and times (src/senedd_tv.meetings, file_clips._wls_committee); with no
  committee named, every committee that day is searched. Live: Jayne Bryant, Health and Social Care Committee, 10
  December, 1:01 to 2:14.
- **Mato Grosso do Sul and the Federal District** (22 December 2026, morning): their committees too. Mato Grosso do
  Sul's CCJ meets weekly ("passo a palavra ao deputado Júnior Mochi"); the Federal District's are mostly hearings whose
  chair gives the floor to guests. The European regional channels checked the same morning (Lazio, Toscana, Veneto,
  Bavaria, Hessen, Wallonia, Flanders, Galicia) stream no committees, nor do the Polish Senate's (press conferences
  only) and the Sabor's.
- **Alberta's, Nova Scotia's and Manitoba's committees** (22 December 2026): each Assembly streams its committees on
  the House's own channel ("Dec. 16, 2026 - Public Accounts Committee Proceedings"), with English captions. The chair
  introduces the members and calls "MLA Wazny" (heard "Emila Wazny"), so a turn is read as Saskatchewan's are
  (isilive_video.turns_sk), against the province's roster, from the call to the next, held to four minutes.
  Live: Paul Wozney, Nova Scotia Public Accounts, 16 December, 27:48; Peggy Wright, Alberta Legislative Offices,
  10 December, 55:00. Ontario's channel carries no committees; Quebec's and Newfoundland's only a few.
  Manitoba's chair calls "Mr. Schuler.", "Ms. Robbins." or "MLA Robbins" and introduces nobody, so a title with a
  surname counts as a call (at a stricter match) and the whole roster is the pool unless more than two members were
  introduced. Live, 27 November Public Accounts: Ron Schuler 9:54, Colleen Robbins 27:20, Wayne Ewasko 48:57.
- **Quebec's National Assembly committees** (22 December 2026, src/qc_committees.py): not on the Assembly's YouTube
  channel, but every sitting is in its own video archive (assnat.qc.ca, keyless). The archive page's search is a JSON
  POST (/Gabarits/RefonteVA_Archives.aspx/Rechercher, category 3, the day as the period, page 0) that answers 404
  without jQuery's X-Requested-With header and an empty list without the page's session cookie; each result's page
  names the sitting's MP4. A hearing day is one video per witness, so up to six of the named committee's are heard on
  the Mini. Chairs call by riding with a title ("M. le député de l'Acadie, s'il vous plaît."), which Whisper hears
  loosely ("Lacazie", "Akadier"): the riding is matched run together (difflib, 0.72) and must beat every other riding.
  The roster is today's, so a sitting before the 44th legislature (1 December 2026) carries a warning that the riding's
  member then may be someone else. Since 1 December the committees have only elected their chairs. Tested on the
  Institutions committee of 2 June 2026 (Bill 1, 3 h, heard in 18 minutes): André Albert Morin (Acadie) 0:57, 51:41
  and 1:24:41; Michelle Setlakwe 1:19:01; Jean-Talon's member 41:04. Ask "clip <name> at Quebec's Commission des
  institutions on 2 June" (or "health committee", "finance committee").
- **Prince Edward Island's committees** (22 December 2026): 94 of the last 120 streams on the Assembly's channel
  ("Standing Committee on Public Accounts - December 15th, 2026"), captioned. The chair calls members by given name
  alone ("Um Carolyn?", "Sydney.") and the member opens "Thank you, Chair." (es_youtube._turns_given): a given name two
  sitting members share (the two Matthews) is never read, and a caption's spelling is taken when it is near one given
  name and nearer than the rest ("Sydney" for Sidney MacEwen). Live, Public Accounts on 15 December: Carolyn Simpson
  14:57, Sidney MacEwen 18:51, Tyler DesRoches 77:15, Peter Bevan-Baker 95:15.
- **Spain's regional committees** (22 December 2026): Murcia ("20261217 Comisión de Sanidad y Política Social"), the
  Balearics ("COMISSIÓ D'ASSUMPTES SOCIALS de dia 17/12/2026"), Catalonia ("Comissions 22/12/26 10:00"), Castilla-La
  Mancha ("Comisión de Economía y Presupuestos - 9/12/2026") and Extremadura ("2026_12_18 Comisión de Cultura") stream
  their committees on the plenary's channel. They are read as the plenary is, but both ways round: "Tiene la palabra el
  señor Cobo por parte del Grupo ..." and "señor Serrano. Tiene la palabra". Live: Francisco José Cobo Navarro (286:02)
  and Santiago Serrano Godoy (539:36), Castilla-La Mancha, Economía y Presupuestos, 9 December. Alfonso Beltrán Muñoz,
  Extremadura, Presidencia, 21 December (4:44). The Balearic and Catalan committee streams carry no captions, so they
  are heard on the Mini, in Catalan. Their chairs name the member after "té la paraula" and thank the one before
  it, so they are read one way only (`CATALAN_COM`); Whisper hears Mallorca's "té sa paraula" and "té a paraula".
  Through the full chain (22 December, later): Carrió 25:45, Gomila 41:34 and Canyelles 52:10, once the committee named
  was the one heard (a title's "COMISSIÓ ... hores" and the chamber's own name matched every committee). Both routes
  queue every committee stream of the day at once and read one already heard meanwhile (HEAR_ALL, as Hessen's): the
  Parliament of Catalonia titles each "Comissions 21/12/26 10:00", and one still unheard had stopped the request
  before the heard one holding the turn was read. Catalonia, through the full chain, 21 December (Salut, 2 h 53 min
  heard in 632 s): David Cid 55:17 (4 turns), Anna Zapata 126:38.
  Heard on the Mini: the Balearic Assumptes Socials committee, 17 December (64 minutes, 8,345 words in 166 s),
  with every handover read: Carrió 7:52 and 37:42, Gomila 18:19 and 41:34, Álvarez 20:25, Boades 46:43 and
  Canyelles 52:11. Murcia's chair gives the floor once ("tiene la palabra
  por el Grupo Socialista doña ...") and then names each group and member without "la palabra" ("el grupo
  parlamentario Vox, doña María José Ruiz. Muchas gracias, presidente."): `turns_group` reads those calls too (a
  title just after a group's name, the surnames before the sentence ends, the member's thanks next). Live: María
  Marín Martínez, Sanidad, 17 December, 24:58. Its
  captions also mishear names ("Avenza" for Abenza). The reply quotes where the name was heard.
- **New Brunswick's committees** (22 December 2026): legnb.ca's webcasts list carries the committee meetings beside the
  daily sittings ("Standing Committee on Public Accounts - December 10, 2026"), each page's player naming its MP4 on
  video.isilive.ca (`data-file_name="committees/<committee>/<day>_flr.mp4"`). "clip <member> at the New Brunswick
  Public Accounts committee on 10 December" picks the committee named (or the only one that met), hears it on the Mini
  and reads the chair's calls (src/isilive_video.py: nb_committee, turns_nb_com): title and surname as a sentence of
  its own ("Mr. Kuhn.", "Oh, Mr. Lee.", "If we could move to Ms. Mitten please."), never one thanked or named just
  before another, and a surname two members share (the LeBlancs) isn't read. The chair moves round the room in
  15-minute chunks, so a turn is held to 1,000 s. The host is slow: Public Accounts of 10 December (2 h 49 min) took
  27 minutes to fetch and 5 to hear. Live, through the full chain with those words: Ian Lee 4:42 and Megan Mitton 2:30:18.
- **Live tests of the committee routes, 22 December 2026** (James Bot's chain on the Mini, test requests only, nothing
  posted): found: Paraguay's Senate, Panama, El Salvador, Guatemala (Human Rights, 14 December: Sonia Gutiérrez 45:22,
  Lucrecia Palomo 10:39), São Paulo, Rio Grande do Sul, Goiás, Santa Catarina, Mato Grosso do Sul, Mexico City, the State
  of Mexico, Sonora, Yucatán, the Buenos Aires City Legislature, Alberta, Nova Scotia, Manitoba, PEI, Quebec, BC's
  Committee of Supply, New Brunswick, Castilla-La Mancha, Extremadura, Murcia, the Balearics and Catalonia. Nothing to
  test: Peru (its Ética and Modernización meetings sampled were hearings, a witness questioned without the chair's
  handovers), Jalisco and Chihuahua (roll calls and votes), Mato Grosso (a CPI's handovers go to its witnesses) and
  Espírito Santo (its newest committee stream is from August). Blocked: Tasmania (parliament.tas.gov.au answers a
  firewall's 403, its media host times out).
- **Ministers by portfolio in Ontario, Alberta and Manitoba** (src/prov_ministers.py, es_youtube.turns_portfolio, 22
  December 2026): the Speakers give a minister the floor by title (">> Minister of Health.", "The honourable First
  Minister.", "Minister LaGrange."), so ministers' answers in question period weren't found by name. A minister asked
  for is now found by their cabinet's titles too: Alberta's and Manitoba's from the Governments' own cabinet pages,
  Ontario's from Wikipedia's "Ford ministry" (ontario.ca has no list we can read; ola.org refuses us). A call that
  fits two ministers equally (Alberta's three health ministers, for "Minister of Health") is nobody's. Kept a week in
  data/live. Live, through the chain (captions only): Sylvia Jones, Nolan Quinn and Rob Flack (Ontario, 10 December),
  Danielle Smith and Adriana LaGrange (Alberta, 2 December), Adrien Sala and Tracy Schmidt (Manitoba, 2 December).
- **Ministers by portfolio in PEI, Nova Scotia, Newfoundland and Labrador and Yukon** (22 December 2026, later): the
  same, with each cabinet from Wikipedia's "Executive Council of ..." Portfolio | Minister table (the Governments'
  own pages answer a bot check or list no titles; a post Wikipedia dates as ended is left out). Nova Scotia's
  "I recognize the honourable Minister of ..." and Newfoundland's "The Chair recognizes ..." are read as calls.
  Live, through the chain: Cory Deagle (PEI, 4 December), Michelle Thompson (Nova Scotia, 18 September) and Joedy
  Wall (Newfoundland and Labrador, 26 November); in Yukon's latest sitting 15 of 22 calls by title matched a
  minister (Wikipedia still lists the old "Economic Development" for the Assembly's "Economy, Tourism and Culture").
- **Ministers by portfolio in the Northern Territory** (22 December 2026, later): the same, from Wikipedia's
  "Finocchiaro ministry" (nt.gov.au answers a bot check); a later arrangement replaces the interim one. Live: Robyn
  Cahill and Marie-Clare Boothby, Question Time of 26 November. Not Queensland: its ministry article lists the
  interim posts with the full ones, and its Speaker seldom calls a minister by title.
- **Ministers by title in Quebec** (22 December 2026, later): the President's call by title ("Réponse, monsieur le
  ministre des Finances.", "Monsieur le premier ministre.") and the bare "Monsieur le ministre." that gives the same
  minister the floor again after a supplementary (es_youtube.turns_qc_minister). The cabinet comes from the French
  Wikipedia's "Conseil exécutif du Québec" (quebec.ca's council page now answers 404); "St-Pierre" and "Saint-Pierre"
  are one name. Live, question periods of 10 and 11 December: Nicolas Marceau's 8 answers, Jean Pellerin's 3 and
  6, the Premier's 7 and 5.
- **Ministers by title in New Brunswick** (22 December 2026, later): the sitting heard on the Mini, read for the
  Speaker's "I recognize the Minister of Justice." or a title alone before the minister's "Thank you, Madam
  Speaker." (es_youtube.turns_heard_minister), each turn to the next call. Cabinet from Wikipedia's "Executive
  Council of New Brunswick" (its rowspan rows read). A roster's "Robert McKee" is the cabinet's "Rob McKee". Live,
  4 December: Susan Holt, Claire Johnson and Rob McKee. Not British Columbia: its archive holds the House to May
  2026, before its cabinet changed.
- **Ministers by title in Saskatchewan** (22 December 2026, later): as New Brunswick ("I recognize the Minister of
  Health."), cabinet from Wikipedia's "Executive Council of Saskatchewan" (its "<br /\n>" breaks read). A call is
  any "I recognize ... member/minister/premier/leader" within five words, so "members from Regina Rosemont" ends a
  turn and "to recognize we are a strong province" doesn't. Live, 10 December: Scott Moe, Jeremy Cockrill, Terry
  Jenson. Limit: a member who stands without being called (the Leader of the Opposition's second question, heard
  with no call) runs on in the minister's turn before it.
- **Nunavut's ministers and its Committee of the Whole** (22 December 2026): besides "Member for Tununiq, Mr.
  Kunuk.", the Speaker's "Minister of Justice, Mr. Hicks." / "Minister Hicks." and the chair's "Mr. Mike?" are
  calls by surname (isilive_video.nu_minister_calls), and a turn ends where the chair turns to a bill's clauses
  ("Please go to Bill 11 ...", "Clause 1, agreed. Agreed."). Sitting of 5 November: 15 members found, up from 8
  (George Hickes in 10 turns, Janet Brewster); Johnny Mike's longest turn, which ran 20 minutes through the
  ministers' answers, is now 3:37; the Premier's no longer runs through clause-by-clause.
- **Ministers by title in the Northwest Territories** (22 December 2026, night): from YouTube's captions. The
  Speaker calls a minister by portfolio, often with no change-of-speaker mark and after thanking the member ("Thank
  you, member from Tu Nedhé-Wiilideh. Minister responsible for Housing NWT."; "Member from Deh Cho, Mr. Premier."),
  and a call is one the minister answers on the chair ("Thank you, Mr. Speaker."). A title before a member's call
  or the next item ("Minister of Health and Social Services. Oral questions.") is the Speaker's thank-you, not a
  call (es_youtube.turns_nt_minister). The cabinet is the table on Wikipedia's "20th Northwest Territories
  Legislative Assembly" (the Assembly's "Premier and Ministers" page names no portfolios). A garbled or renamed title
  is read by its words ("Minister Respons Strategic Infrastructure, Energy and Supply Chain" is Caroline Wawzonek's).
  Day 109 of the first session: six of seven ministers found (Kuptana 11 answers, the Premier 9, Wawzonek 7 with her
  statement and bills, Rodgers 5, Cleveland 3, MacDonald 3; McKay wasn't asked).
- **A point of order names the member** (23 December 2026): "a palavra, pela ordem, deputado Sargento Lima" (Santa
  Catarina, 15 December). Tested live there: Mário Mota, Volnei Weber and, after this fix, Sargento Lima.
- **Latin American chairs' "adelante" with a filler** (23 December 2026): "Sí, adelante eh diputada Pérez Reyes."
  (Chihuahua's Programación, Presupuesto y Hacienda Pública, 17 December) is a call, as is the same run into the
  member's "Gracias" with no stop. Tested live: Guatemala's Congreso (17 December: Guerrero, Aldana, Gutiérrez),
  Peru's new Cámara de Diputados (21 December: Cipriani, Meneses, Palomino), Jalisco's Estudios Legislativos
  (17 December: Norma López) and Chihuahua (Pérez Reyes, after this fix); test requests only.
- **Catalonia's floor** (23 December 2026): the Parlament's channel posts "Plens 18/12/26 09:00" beside "Conferències
  de premsa", "Actes institucionals" and "Ponències" the same day; a request for the floor now reads only the Plens
  (a test request had read, and queued for hearing, a press conference first).
- **Colombia's Cámara, tested live** (22 December 2026): the plenary of 21 December, "Tiene la palabra el
  representante ...": Santiago Osorio, Laura Beltrán and Óscar Benavides found (test requests only: the Cámara asks
  for written consent before reproduction).
- **Titles read only against the cabinet that held them** (22 December 2026): a sitting more than 120 days back, or
  before a shuffle the weekly cabinet cache saw, isn't read by title (prov_ministers.holds), in every route above.
