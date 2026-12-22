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
3. Combined authorities and mayors (Greater Manchester, West Midlands...): most
   run Modern.gov on their own domains; add their hosts as overrides.
4. Video: council YouTube channels and Public-i webcasts, so a moment gets a
   start time and James Bot can cut a clip.
5. A CMIS reader (Birmingham, Glasgow, Essex, Cambridgeshire...).
6. The rest by population: Edinburgh, Belfast and the other Scottish and
   Northern Irish councils first.
