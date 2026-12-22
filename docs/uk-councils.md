# UK council meetings

Chris, 22 December 2026: "Build cities and councils for the UK only for now".
This replaces the 5 December rule of no city or county councils, for the UK
only. Other countries' councils stay out.

## What runs

- `tools/uk_councils_survey.py` finds each council's committee system and
  writes `config/uk_councils.yaml` (generated; hand overrides go in
  `config/uk_councils_overrides.yaml`). Sources: mySociety's register of
  current UK local authorities, GOV.UK's local-authority API for homepages,
  and a probe of likely democracy hosts for the Modern.gov web service.
- `tools/uk_councils_pull.py` reads every Modern.gov council daily
  (`jobs/uk-councils.sh`, 06:20 London on the Mac Mini, pipeline "UK
  councils"). For each wanted committee it lists the last three weeks'
  meetings, and for each meeting whose minutes are out and not yet read it puts
  every agenda item's minute through the issue filter. Passages on our ground
  become rows in `uk_council_moments`; the James Bot top-three alerts
  (`src/sitting_alerts.py`) read them, three per sitting (council + meeting).
- `tools/uk_councils_video.py` runs after the pull in the same job. For each
  meeting read that was webcast or has moments it finds the recording: the
  Modern.gov meeting page's media list (YouTube, Vimeo, Public-i) and Public-i's
  link for every agenda item; where the page refuses us (hosted
  `*.moderngov.co.uk` sites answer 403 to pages, not to the web service) or names
  nothing, the council's YouTube channel, by the meeting's date and a word of the
  committee's name. A page's YouTube video is used only if it was streamed or
  posted within days of the meeting. Minutes moments get a start time (Public-i:
  their agenda item's; YouTube: the first time a matched term is heard). On
  YouTube every ~40 seconds of automatic captions goes through the filter too;
  a passage on our ground becomes a `video_captions` moment with its start
  second and, when the chair named "Councillor <surname>" in the three minutes
  before and one attendee has that surname, its speaker and party.
- `jobs/uk-councils-backfill.sh` reads earlier months by hand (UKC_FROM, UKC_TO).

Modern.gov answers the same public web service on every council:
`mgWebService.asmx/GetCommittees`, `GetMeetings?lCommitteeId=&sFromDate=&sToDate=`
(dd/mm/yyyy) and `GetMeeting?lMeetingId=`, which carries the attendees (name,
party, role, ward) and each agenda item's minute as HTML. No PDF is read.

Committees read: full council (motions), cabinet or executive, scrutiny,
health and wellbeing, children, schools, SACRE, equalities, communities,
licensing policy. Skipped: planning, audit, pensions, staffing, appeals,
standards and licensing hearings.

## Survey, 22 December 2026 (398 current councils)

| | Councils |
|---|---|
| Modern.gov, read daily from today | 205 (about 55% of England's district and unitary population) |
| Modern.gov host that refuses the cloud (Leeds, Camden, Surrey, Cheshire East...) | 24, tried from the Mini |
| CMIS (Birmingham, Glasgow, Cambridgeshire...) | 9 |
| Linked to Modern.gov but host not found | 5 |
| Other systems or not found (most of Scotland and Northern Ireland, combined authorities) | 155 |
| Homepage links a YouTube channel | 150 |

## Rollout order (proposed)

1. The 205 Modern.gov councils, daily, minutes only (done).
2. The 24 that refuse the cloud, from the Mini (automatic; refusals there are gap rows).
3. Video (done 22 December 2026, above).
4. Mayors and combined authorities (done 22 December 2026): Greater Manchester,
   West Midlands, West Yorkshire, Liverpool City Region, South Yorkshire, North
   East, West of England, Tees Valley, Cambridgeshire and Peterborough, East
   Midlands, York and North Yorkshire; plus BCP and St Helens, which GOV.UK names
   no homepage for. Hosts in `config/uk_councils_overrides.yaml`. Not found yet:
   Lancashire, Greater Lincolnshire, Devon and Torbay, Hull and East Yorkshire,
   Dorset.
5. CMIS (built 22 December 2026, `tools/uk_councils_cmis.py`, in the daily job
   and the backfill): Birmingham, East Suffolk, Castle Point, South Derbyshire and
   Midlothian, listed in the overrides with `platform: cmis` and `cmis_meetings:`.
   No web service, but every CMIS site has the same calendar: the month's meetings
   are in the Telerik scheduler's client state; the previous month is its own
   postback ({"Command":"NavigateToPreviousPeriod"}); a meeting's page is the
   click postback ({"Command":"Click","AppointmentID":<internalID>}). Read from a
   meeting's papers: minutes, motions, amendments, written questions and answers
   (PDFs, pdftotext). A meeting's pack holds the previous meeting's minutes, so
   moments are keyed on the passage alone and counted once. Birmingham's first
   60 days: 32 meetings, 17 moments (single-sex spaces questions, grooming gangs
   motion). Still to add: Essex (cmis.essex.gov.uk, another layout), Glasgow
   (403 to the cloud), Cambridgeshire, North Ayrshire, Moray, West Dunbartonshire
   (hosts not found yet). Added later on 22 December: Essex (CalendarofMeetings.aspx),
   Cambridgeshire (MeetingsCalendar.aspx), West Dunbartonshire, Hull (answers the
   Mini only), South Lanarkshire, North Lanarkshire, Dudley and Stirling (found by
   probing <name>.cmis.uk.com). Lancashire, Devon and Torbay and Greater Lincolnshire combined county
   authorities meet on their county council's Modern.gov site ("Combined County
   Authority" now counts as wanted).
   Glasgow (built 22 December, `tools/uk_councils_coins.py`): Northgate .asp pages,
   allCommittees -> allBodyMeetings per year -> Agenda.asp -> viewPack (needs the
   agenda as Referer) -> viewSelectedPack PDF.
   Not built: Armagh Banbridge Craigavon and Fermanagh Omagh publish through
   public-minutes.com, whose data comes from a decisiontime.online API answering only
   its own site's pages; reading it from here was refused, so they stay a gap.
   Councils with only web pages (built 22 December, `tools/uk_councils_pages.py`,
   `platform: pages` with `pages_list`, `pages_meeting`, `pages_skip`): a list page
   of meetings, each meeting's page with its PDFs. Causeway Coast and Glens first
   (its list shows the latest 20). Newry Mourne and Down added the same day
   (`pages_flat`: one page per committee with every meeting's PDFs, dated by file name;
   90 days: 7 moments, DUP motion on the EU migration pact). Seen but not yet configured: Fife (403 to
   the cloud), North and South Lanarkshire, Derry and Strabane (Public-i webcasts).
6. The rest by population: Edinburgh, Belfast and the other Scottish and
   Northern Irish councils first.

## Hosts the cloud cannot see (22 December 2026)

The first survey ran in the cloud, and many council hosts give the cloud no answer
at all (not a refusal), so the survey called them "unknown". Re-run from the Mini
(`tools/uk_councils_survey.py --redo-unfound`), it found Modern.gov at 253 councils
instead of 192. Added the same day: Oxfordshire, North Yorkshire, Wiltshire, Coventry,
Nottingham, Bromley, Lambeth, Newcastle, Stockport, Westminster, Plymouth, Trafford,
Medway, Dorset, Central Bedfordshire (PR 1966); 26 more from the survey, plus
Leicestershire (moved to democracy.leics.gov.uk), Shropshire, Bath and NE Somerset,
and Walsall and Sunderland on CMIS (PR 1970); Norfolk (CMIS, CalendarofMeetings.aspx),
West Lothian and Falkirk (the same Northgate system as Glasgow) (PR 1973). Probe
from the Mini with Python, not the system curl: macOS LibreSSL fails the handshake
with some hosts that Python reaches.

Later the same morning: Highland and Dundee (pages reader: `pages_more` for a paged list, `pages_doc` for
document addresses without .pdf, `pages_self` where the meeting page is the minutes, `pages_titles` for lists
of bare dates), Moray, Derby, Colchester and Mid Ulster (CMIS; Mid Ulster on cmis-ni.org), Bury and Basildon
(Modern.gov), Neath Port Talbot, Suffolk (its own ASP.NET papers site, `tools/uk_councils_suffolk.py`, front
page only, about three months, no backfill) and Ards and North Down (Word minutes on one page a year, the
committee a code in the folder name: `pages_codes`).

Left out: Southampton (Incapsula bot check), Aberdeen (TLS handshake refused),
hosted nottinghamshire and barnsley.moderngov.co.uk (time out to the Mini), Fife
(403 to both).

## The rest of 22 December 2026 (to about 375 of 397)

The web-pages reader (`tools/uk_councils_pages.py`, `src/ingest/uk_councils_pages.py`) gained one option per new
site shape. Each is in config/uk_councils_overrides.yaml:

- `qualigraf` (Canterbury: a JSON list per month, minutes per item); `tribe` (North East Lincolnshire: the
  WordPress Events Calendar API); `ical: {feed: committee}` (Orkney: a calendar feed per committee).
- `pages_sitemap` (Chelmsford: the list shows only coming meetings, the sitemap has them all; the day comes from
  each page's "Date").
- `pages_rows` with `pages_titles` (East Ayrshire: one table per committee, dates like "26 Nov 26"; its papers
  redirect is unwrapped and the file is asked for over https).
- `pages_is_doc` (Stafford: each listed link is the minutes file); `pages_yymmdd` and `pages_doc_own` (Vale of
  Glamorgan); `pages_flat` with compact file dates (Wyre Forest).
- `pages_minutes_later` (Angus, East Staffordshire, Rossendale, Pendle, Orkney): minutes are put up with a later
  meeting's papers and filed back under the meeting they record. A meeting's own copy beats the later one.
- Amber Valley has its own reader (`tools/uk_councils_ambervalley.py`, its public DemocracyJSON service, documents
  not marked confidential only).

Some hosts send their certificate without its intermediate. For those, the issuer's own published intermediate
goes in config/tls (Let's Encrypt Generation Y for East Lindsey, Boston, South Holland and Flintshire; Thawte TLS
RSA CA G1 for Torridge; GlobalSign GCC R3 EV TLS CA 2025 for Hull's CMIS; GeoTrust TLS RSA CA G1 for Plymouth).
Verification stays on.

Later the same day:
- Tees Valley Combined Authority: its Modern.gov host holds only a test committee. Its Cabinet and Overview and
  Scrutiny papers are read from its own site (`pages_flat`, one page per committee).
- Barnsley's real host is barnsleymbc.moderngov.co.uk. Nottinghamshire runs CMIS under /dms with a month list
  instead of the calendar; the CMIS reader turns its month picker back a month at a time (list view).
- The Modern.gov pull records a gap when a host answers with no committees (and says so when the answer looks
  like a bot check), so a blocked council no longer looks like a quiet one. That is how Surrey's Incapsula check
  was found; Surrey is set aside.
- A sweep of every Modern.gov host from the Mini (313) found only Plymouth failing (certificate), now fixed.

Still not read:
- Blocks, left alone: Surrey, South Tyneside and Great Yarmouth (bot checks); Leeds, Camden, Cherwell, Elmbridge,
  Hillingdon, Luton, Rugby, Sefton, Pembrokeshire, Lancaster (403); Southampton, Aberdeen, Fife, Perth and Kinross,
  East Renfrewshire, North Ayrshire, South Ayrshire, Eilean Siar.
- No list to read: Norwich (loose files), Mole Valley (SharePoint folder), Stratford
  (current meetings only), Cannock Chase (full papers packs only), Derry and Strabane (meetings host dead).
- Armagh Banbridge Craigavon and Fermanagh Omagh (decisiontime.online, keyed to its own site).
