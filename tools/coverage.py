"""Is every source still being tracked? -- the watcher nobody had.

    python3 tools/coverage.py            # report; exit 1 if a source is overdue
    python3 tools/coverage.py --quiet    # report only what is overdue

Christopher, 2026-09-04: "What else needs building to ensure we're
properly tracking". This is the answer to how the last failure went
unseen. On 3 September the UPR monthly harvested 1,218 new
recommendations, published them, and had its store overwritten three
hours later by a hand push from a laptop holding an older copy. Both
runs were green. Nothing anywhere said "this source has not refreshed in
19 days", so the loss surfaced a day later only because someone thought
to measure it.

Two questions, because they fail differently:

  1. IS THE PIPELINE RUNNING?  source_runs, stamped by db_state.py --push
     at the end of every workflow. Answers "did the Sunday pull run?",
     which no amount of reading Westminster's tables could -- they carry
     no captured_at at all.
  2. IS THE SOURCE ANSWERING?  the newest last_seen / captured_at in each
     table. A pipeline can run green while one feed inside it 403s.

Recess is not failure. A chamber that is not sitting produces no
divisions, so this never judges freshness by the DATE OF THE BUSINESS --
only by when we last SAW the source. Feeds that are written once per
item and never re-stamped are listed as such and never fail the run.
"""

from __future__ import annotations

import datetime
import json
import os
import sqlite3
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

# workflow -> (expected cadence in days, grace, why)
PIPELINES = {
    "Sunday pull": (7, 3, "Westminster: roster, events, divisions"),
    "Monday publish": (7, 3, "the edition, the pages, the briefs"),
    "Holyrood weekly": (7, 4, "Scotland"),
    "Senedd weekly": (7, 4, "Wales"),
    "NI Assembly weekly": (7, 4, "Northern Ireland"),
    "EU weekly": (7, 3, "the EU edition and its collectors"),
    "Germany weekly": (7, 4, "Bundestag and the sixteen Land parliaments"),
    # Nightly, and it stamps a heartbeat whether or not the Parliament sat:
    # most nights it records "did not sit" and publishes nothing else, which
    # is exactly the signal we want -- silence here means the workflow died,
    # not that Brussels is quiet. Grace of 2 covers a cancelled slot.
    "EU day sweep": (1, 2, "the EP swept per sitting day (roll calls and adopted texts)"),
    "UPR monthly": (31, 7, "UN Universal Periodic Review"),
    # Unpaused 13 October 2026 (Chris), every weekday: the Mac Mini runs it
    # (jobs/un-weekday.sh) and stamps this when it publishes the store. Cadence 1
    # with a grace of 3, as the Day sweep: Friday to Monday is the longest
    # legitimate gap. GitHub's backup is stateless, so it stamps nothing.
    "UN calls weekday": (1, 3, "UN first signs and calls for input, DM to Chris"),
    # 18 December 2026: the UN Blue Book (missions, diplomats) and Wikidata's
    # envoys' careers, Sundays on the Mac Mini (jobs/un-people.sh).
    "UN people weekly": (7, 3, "UN missions, envoys and delegations"),
    # Missing until 2026-09-04, like EU weekly was from the alert list:
    # it pulls service history, party spells and contact details for
    # every chamber, and nothing would have said if it stopped.
    # MONTHLY since 40c07189 (22 Sept 2026, on the 10th, to save CI minutes),
    # which left this at 7 and failed the watch every day from 28 Sept.
    "Member profiles": (31, 7, "service history, party spells, contacts"),
    # Since 2026-09-09 this is the ledger's PRIMARY source of speeches; the
    # Sunday pull only repairs what it missed. Cadence 1 with a grace of 3
    # because it runs on sitting weekdays only: Friday evening to Monday
    # morning is the longest legitimate gap.
    "Day sweep": (1, 3, "the day's speeches on our issues, and the radar"),
    # The regional daily sweeps (16 December 2026, jobs/sweep-*.sh): every
    # day; grace 2, so one missed night is not yet an alarm.
    "Daily sweep Europe": (1, 2, "European parliaments' new votes, speeches and agendas, daily"),
    "Daily sweep Americas": (1, 2, "the Americas' new votes, speeches and agendas, daily"),
    "Daily sweep Asia-Pacific": (1, 2, "Australia's new votes, speeches and agendas, daily"),
    # UK council meetings (22 December 2026, jobs/uk-councils.sh): every day,
    # Mini only; grace 2 as for the daily sweeps.
    "UK councils": (1, 2, "UK council minutes on our ground (Modern.gov councils), daily"),
    # Scheduled 26 September 2026, Tuesdays. Grace 4 as for the other weeklies.
    # 16 October 2026 (branch ca-gaps): also the week ahead (country_agenda,
    # cc='ca'), member profiles (profiles/ca/) and the vote briefs after the
    # collectors; the vote pages come with the Sunday editions-session-judge.
    "Canada weekly": (7, 4, "Parliament of Canada: House, Senate, petitions, Gazette, week ahead, member profiles, vote briefs"),
    "US weekly": (7, 4, "US Congress: bills, House and Senate roll calls"),
    # Scheduled 9 October 2026, Fridays (au-weekly.yml; the Mac Mini first).
    "Australia weekly": (7, 4, "Australia's Federal Parliament: bills, House and Senate divisions"),
    # Scheduled 9 October 2026, Fridays (ie-weekly.yml; the Mac Mini first).
    "Ireland weekly": (7, 4, "the Oireachtas: Dail, Seanad and committee divisions, bills, members"),
    # Scheduled 9 October 2026, Saturdays (at-weekly.yml; the Mac Mini first).
    "Austria weekly": (7, 4, "Austria's Parliament: Nationalrat and Bundesrat items and Klub votes, and the Austrian edition; campaign brief drafts"),
    # Scheduled 9 October 2026, Thursdays (nl-weekly.yml; the Mac Mini first).
    "Netherlands weekly": (7, 4, "Tweede Kamer: fracties, members, votes and positions, and the Dutch edition; campaign brief drafts"),
    # Scheduled 9 October 2026, Sundays (pl-weekly.yml; the Mac Mini first).
    "Poland weekly": (7, 4, "Polish Sejm: prints, processes, recorded votes, and the Polish edition; campaign brief drafts"),
    # Scheduled 10 October 2026, Wednesdays (hu-weekly.yml; the Mac Mini first).
    "Hungary weekly": (7, 4, "Hungary's Magyar Közlöny (what became law) and, since 20 October 2026, the Országgyűlés's W-API (members, sitting days, votes and positions, papers), and the Hungarian edition; campaign brief drafts"),
    # Scheduled 9 October 2026, Saturdays (it-weekly.yml; the Mac Mini first).
    "Italy weekly": (7, 4, "Italy's Parliament: bills, Senate and Camera votes, and the Italian edition; campaign brief drafts"),
    # Scheduled 9 October 2026, Saturdays (ch-weekly.yml; the Mac Mini first).
    "Switzerland weekly": (7, 4, "Swiss Federal Assembly: businesses, Nationalrat and Staenderat votes, and the Swiss edition; campaign brief drafts"),
    # Scheduled 9 October 2026, Saturdays (be-weekly.yml; the Mac Mini first).
    "Belgium weekly": (7, 4, "Belgium's federal Chamber: dossiers and recorded votes, and the Belgian edition; campaign brief drafts"),
    # Scheduled 9 October 2026, Saturdays (fr-weekly.yml; the Mac Mini first).
    "France weekly": (7, 4, "France's Assemblee nationale: dossiers, scrutins, deputies, and the French edition; campaign brief drafts"),
    # Scheduled 9 October 2026, Saturdays (pt-weekly.yml; the Mac Mini first).
    "Portugal weekly": (7, 4, "Portugal's Assembleia da Republica: initiatives, votes, deputies, and the Portuguese edition; campaign brief drafts"),
    # Scheduled 9 October 2026, Tuesdays (sk-weekly.yml; the Mac Mini first).
    "Slovakia weekly": (7, 4, "Slovakia's Národná rada: prints, votes, positions, interpellations, and the Slovak edition; campaign brief drafts"),
    # Scheduled 9 October 2026, Saturdays (hr-weekly.yml; the Mac Mini first).
    "Croatia weekly": (7, 4, "Croatia's Sabor: agendas and recorded votes, and the Croatian edition; campaign brief drafts"),
    # Scheduled 9 October 2026, Saturdays (es-weekly.yml; the Mac Mini first).
    "Spain weekly": (7, 4, "Spain's Congreso de los Diputados: initiatives, plenary votes, deputies, and the Spanish edition; campaign brief drafts"),
    # Scheduled 9 October 2026, Saturdays (br-weekly.yml; the Mac Mini first).
    "Brazil weekly": (7, 4, "Brazil's National Congress: Câmara and Senado nominal votes, and the Brazilian edition; campaign brief drafts"),
    # 22 November 2026, Saturdays 08:30 (jobs/br-agenda-weekly.sh, Mac Mini only):
    # the state assemblies' forward agendas, out of the Brazil weekly's hour.
    "Brazil state agendas": (7, 4, "Brazil's state assemblies: upcoming plenary and committee agendas for the countdown"),
    # Scheduled 9 October 2026, Thursdays (cl-weekly.yml; the Mac Mini first).
    "Chile weekly": (7, 4, "Chile's National Congress: bills, Cámara and Senate votes; campaign brief drafts"),
    # Scheduled 9 October 2026, Sundays (do-weekly.yml; the Mac Mini first).
    "Dominican Republic weekly": (7, 4, "Dominican Republic: Camara de Diputados iniciativas, sessions, votes; campaign brief drafts"),
    # Scheduled 9 October 2026, Sundays (sv-weekly.yml; the Mac Mini first).
    "El Salvador weekly": (7, 4, "El Salvador's Asamblea Legislativa: recorded votes, dictámenes, piezas, deputies; campaign brief drafts"),
    # Scheduled 9 October 2026, Saturdays (pe-weekly.yml; the Mac Mini first).
    "Peru weekly": (7, 4, "Peru's Congress: Senado and Diputados members, proyectos, plenary votes; campaign brief drafts"),
    # Scheduled 9 October 2026, Saturdays (ec-weekly.yml; the Mac Mini first).
    "Ecuador weekly": (7, 4, "Ecuador's Asamblea Nacional: plenary votes, members; campaign brief drafts"),
    # Scheduled 9 October 2026, Saturdays (gt-weekly.yml; the Mac Mini first).
    # Fortnightly since 10 October 2026 (X9): a 14-day cadence.
    "Guatemala weekly": (14, 4, "Guatemala's Congreso: initiatives, plenary votes, deputies; campaign brief drafts"),
    # Scheduled 9 October 2026, Saturdays (mx-weekly.yml; the Mac Mini is the
    # clock, GitHub does the work: diputados.gob.mx refuses UK addresses).
    # Fortnightly since 10 October 2026 (X9): a 14-day cadence.
    "Mexico weekly": (14, 4, "Mexico's Chamber of Deputies: iniciativas, votes, positions, and the fortnightly Mexican edition; campaign brief drafts"),
    # Scheduled 9 October 2026, Saturdays (ar-weekly.yml; the Mac Mini first).
    "Argentina weekly": (7, 4, "Argentina's National Congress: expedientes, Senate roll calls, and the Argentine edition; campaign brief drafts"),
    # Scheduled 9 October 2026, Thursdays (co-weekly.yml; the Mac Mini first).
    "Colombia weekly": (7, 4, "Colombia's Congress: both chambers' bills, attendance, Senate roll calls; campaign brief drafts"),
    # Scheduled 9 October 2026, Sundays (bo-weekly.yml; the Mac Mini first).
    "Bolivia weekly": (7, 4, "Bolivia's Asamblea: Diputados and Senado members and proyectos de ley; campaign brief drafts"),
    # Scheduled 10 October 2026, Saturdays (pa-weekly.yml; the Mac Mini first).
    "Panama weekly": (7, 4, "Panama's Asamblea Nacional: bills, stages, orden del dia, deputies; campaign brief drafts"),
    # Scheduled 9 October 2026, Sundays (hn-weekly.yml; the Mac Mini first).
    "Honduras weekly": (7, 4, "Honduras's Congreso Nacional: agendas, expedientes, press, Gaceta; campaign brief drafts"),
    # Scheduled 9 October 2026, Saturdays (uy-weekly.yml; the Mac Mini first).
    "Uruguay weekly": (7, 4, "Uruguay: Cámara de Representantes roll, pedidos de informes, Diario index; IMPO laws; campaign brief drafts"),
    # Scheduled 10 October 2026, the 1st of each month (latam-monthly.yml; the
    # Mac Mini first). Monthly, so a month plus a week's grace, as the UPR.
    "Latam monthly": (31, 7, "Latam monitor: Venezuela's Assembly news, Nicaragua's La Gaceta, the edition"),
    # Scheduled 3 October 2026, Wednesdays (prov-weekly.yml). Grace 4 as for
    # the other weeklies.
    "Provinces weekly": (7, 4, "Canada's provincial legislatures: AB SK BC MB ON NB NL QC NS"),
}

# Pipelines deliberately not running. Listed so a PAUSE never reads as a
# failure, and a pause nobody remembers never reads as health.
# "UN calls weekly" was paused here from 17 August 2026 until Chris unpaused
# it, as "UN calls weekday", on 13 October 2026.
PAUSED = {}

# table -> (freshness column, expected days, grace, note)
FEEDS = [
    ("bill_amendments", "last_seen", 7, 3, "amendments to watched Bills (Sunday pull)"),
    # MEASURED (22 September 2026), not assumed: de_documents writes with
    # INSERT OR IGNORE and de_divisions SKIPS votes it already holds, so
    # neither re-stamps and both belong in ONCE_EVER. de_vorgaenge is the
    # one German table that really is a heartbeat: its upsert sets
    # last_seen=excluded.last_seen, and the weekly term sweep asks DIP for
    # every tier-1 term over a 120-day window, so a live run re-sees the
    # recent ones whether or not anything new appeared.
    ("de_vorgaenge", "last_seen", 7, 4, "Bundestag Vorgänge from DIP (Germany weekly)"),
    # The Tagesordnungen feed re-stamps every sighting, so this IS a
    # heartbeat -- and a loud one: it is a rolling window with no archive,
    # so a week the collector does not run is a week of agendas nobody can
    # ever recover.
    ("de_agenda", "last_seen", 7, 4, "Bundestag committee and plenary agendas (Germany weekly)"),
    # All four re-stamp on every sweep, so each is a real heartbeat.
    ("de_petitions", "last_seen", 7, 4, "Bundestag e-petitions open for co-signature (Germany weekly)"),
    ("de_petition_snapshots", "captured_at", 7, 4, "German petition signature snapshots"),
    # The Petitionsausschuss's Sammelübersichten from DIP (29 October 2026,
    # tools/de_petition_decisions.py): the whole list is re-read and every
    # row re-stamped each run, recess or not; a week's grace for a DIP outage.
    ("de_petition_lists", "last_seen", 7, 7, "Bundestag petitions decided, the Sammelübersichten (Germany weekly)"),
    ("de_judgments", "last_seen", 7, 4, "Bundesverfassungsgericht cases listed for decision"),
    ("de_amendments", "last_seen", 7, 4, "Änderungsanträge to bills (Germany weekly)"),
    ("de_committee_reports", "last_seen", 7, 4, "Bundestag committee reports and laid papers (Germany weekly)"),
    ("judge_verdicts", "captured_at", 7, 3, "the judge evaluation bank (Sunday pull)"),
    ("dv_petitions", "last_seen", 7, 4, "Senedd and Holyrood petitions (devolved weeklies)"),
    ("dv_petition_snapshots", "captured_at", 7, 4, "devolved petition signature snapshots"),
    ("petitions", "last_seen", 7, 3, "e-petitions on our ground (collated, not published)"),
    ("petition_snapshots", "captured_at", 7, 3, "e-petition signature snapshots"),
    # The UK edition's civic layer (16 October 2026), two steps of the Sunday
    # pull: both upserts re-stamp last_seen on every sighting, and a live run
    # always re-sees something (open petitions on our ground never run out;
    # consultations closed in the last three months, Ofcom's and NHS
    # England's listings keep a few on our ground), so both are heartbeats.
    ("uk_petitions", "last_seen", 7, 3, "UK e-petitions on our ground for the edition (Sunday pull)"),
    ("uk_petition_counts", "captured_at", 7, 3, "UK e-petition signature counts per sweep"),
    ("govuk_docs", "last_seen", 7, 7, "GOV.UK consultations and publications, Ofcom, NHS England "
                                     "on our ground (Sunday pull)"),
    # Official statistics (22 October 2026, tools/stats_watch.py): every
    # sighting re-stamps last_seen, and the three calendars always list
    # something on our ground months ahead (on 22 October 2026: 43 releases,
    # DHSC's abortion statistics among them), so it is a heartbeat too.
    ("stats_releases", "last_seen", 7, 3, "official statistics release calendars on our topics "
                                          "(GOV.UK, PHS, NRS; Sunday pull)"),
    ("sp_items", "last_seen", 7, 4, "Holyrood questions and motions"),
    ("sp_divisions", "last_seen", 7, 4, "Holyrood divisions"),
    ("sp_members", "last_seen", 7, 4, "MSP roster"),
    ("sd_items", "last_seen", 7, 4, "Senedd questions"),
    ("sd_divisions", "last_seen", 7, 4, "Senedd divisions"),
    ("sd_members", "captured_at", 7, 4, "MS roster"),
    ("member_aliases", "captured_at", 7, 4, "the Welsh name bridge"),
    ("ni_items", "last_seen", 7, 4, "NI questions and motions"),
    ("ni_divisions", "last_seen", 7, 4, "NI divisions"),
    ("ni_members", "last_seen", 7, 4, "MLA roster"),
    ("dg_consultations", "last_seen", 7, 4, "devolved consultations"),
    ("sp_events", "last_seen", 7, 4, "Holyrood events"),
    ("sp_bills", "last_seen", 7, 4, "Holyrood bill register"),
    ("sp_committees", "last_seen", 7, 4, "Holyrood committees"),
    ("sd_events", "last_seen", 7, 4, "Senedd events"),
    ("sd_bills", "last_seen", 7, 4, "Senedd bill register"),
    ("sd_committees", "last_seen", 7, 4, "Senedd committees"),
    # Forward agendas (15 October 2026): re-stamped every weekly run that
    # finds the item still listed, so a stale table means the step stopped.
    ("sp_agenda", "last_seen", 7, 4, "Holyrood forward agenda (Chamber and committees)"),
    ("sd_agenda", "last_seen", 7, 4, "Senedd forward agenda (Plenary and committees)"),
    ("ni_committees", "last_seen", 7, 4, "NI committees"),
    ("la_members", "last_seen", 7, 4, "London Assembly members (Sunday pull)"),
    ("eu_cmte_meetings", "last_seen", 7, 3, "EP committee meetings"),
    ("dv_post", "last_seen", 31, 7, "devolved members' posts"),   # Member profiles is monthly
    ("dv_contact", "last_seen", 31, 7, "devolved members' contacts"),   # Member profiles is monthly
    ("eu_agenda", "last_seen", 7, 3, "EP forward agenda"),
    ("eu_texts", "last_seen", 7, 3, "EP adopted texts"),
    ("eu_pqs", "last_seen", 7, 3, "EP written questions"),
    ("eu_cmte_docs", "last_seen", 7, 3, "EP committee documents"),
    ("eu_ecis", "last_seen", 7, 3, "European Citizens' Initiatives"),
    ("un_missions", "last_seen", 7, 3, "UN missions (Blue Book)"),
    ("un_diplomats", "last_seen", 7, 3, "UN diplomats (Blue Book)"),
    ("un_people", "last_seen", 7, 3, "UN envoys' careers (Wikidata)"),
    ("eu_consultations", "last_seen", 7, 3, "Commission consultations"),
    ("eu_meps", "last_seen", 7, 3, "MEP roster"),

    ("upr_recommendations", "captured_at", 31, 7, "UPR recommendations"),
    # Canada (26 September 2026). MEASURED which re-stamp: the division and
    # bill lists are re-read whole every run and their upserts set
    # last_seen, and tools/ca_hansard.py refreshes the roster, so these three
    # move every week even in recess. ca_petitions re-stamps only what it
    # fetches (new, open, or ours awaiting a response), so it gets a week's
    # extra grace for a quiet stretch.
    ("ca_divisions", "last_seen", 7, 4, "House and Senate divisions (Canada weekly)"),
    ("ca_bills", "last_seen", 7, 4, "LEGISinfo bills (Canada weekly)"),
    ("ca_members", "last_seen", 7, 4, "House of Commons roster (Canada weekly)"),
    ("ca_petitions", "last_seen", 7, 7, "House petitions, presented and open (Canada weekly)"),
    # The SCC feed always lists 100 items and every one is re-stamped, so
    # this moves every week, recess included (tools/ca_courts.py).
    ("ca_judgments", "last_seen", 7, 4, "Supreme Court judgments feed (Canada weekly)"),
    # The Ministry, parliamentary secretaries and the PMO's titles (28 October
    # 2026, tools/pull_ca_ministers.py): each list is re-read whole and
    # re-stamped every run it answers, recess or not. A week's extra grace:
    # the House's hosts refuse the Mini on and off (a refused week is a gap
    # that keeps the rows), and two refused weeks in a row should say so.
    ("ca_gov_posts", "last_seen", 7, 7, "Ministry and parliamentary secretaries (Canada weekly)"),
    ("ca_gov_pm_roles", "last_seen", 7, 7, "Prime Minister's Office titles (Canada weekly)"),
    ("ca_shadow_posts", "last_seen", 7, 7, "Official Opposition shadow cabinet, conservative.ca (Canada weekly)"),
    # Every general-election row is re-stamped each run (tools/ca_elections.py,
    # 28 October 2026), so this moves weekly whatever Elections Canada says.
    ("ca_elections", "last_seen", 7, 4, "Elections: federal vacancies and by-elections, fixed dates (Canada weekly)"),
    # The House's sitting calendar (29 October 2026, tools/pull_ca_house_calendar.py):
    # each year read is replaced whole and re-stamped, recess or not. A week's
    # grace, as the Ministry's: the House's hosts refuse the Mini on and off.
    ("ca_house_calendar", "last_seen", 7, 7, "House of Commons sitting calendar (Canada weekly)"),
    # The Senate's calendar PDF (17 December 2026, tools/pull_ca_senate_calendar.py),
    # re-read and re-stamped weekly as the House's.
    ("ca_senate_calendar", "last_seen", 7, 7, "Senate sitting calendar (Canada weekly)"),
    # US Congress (9 October 2026). The BILLSTATUS zips are re-read whole
    # every run and the crosswalk too, so bills and members move every week,
    # recess included. Divisions are new rows only (a vote is final), and
    # Congress is out for long stretches: the House cast no vote between
    # 16 September 2026 and the 3 November midterms, about eight weeks. So a
    # month expected plus a month's grace, or every election recess cries wolf.
    ("us_bills", "last_seen", 7, 4, "Congress bills (US weekly)"),
    ("us_members", "last_seen", 7, 4, "Congress members crosswalk (US weekly)"),
    # The US Ministers page (29 October 2026, tools/pull_us_ministers.py): the
    # Cabinet page and congress-legislators are re-read whole and re-stamped
    # every run they answer, recess or not.
    ("us_gov_posts", "last_seen", 7, 7, "Cabinet and congressional party leadership (US weekly)"),
    ("us_divisions", "last_seen", 31, 31, "House and Senate roll calls (US weekly)"),
    # The Constituencies pages (29 October 2026, tools/pull_us_seat_results.py):
    # the Clerk's roll is replaced whole and congress-legislators' current
    # terms re-stamped every run they answer.
    ("us_house_roll", "last_seen", 7, 4, "the House Clerk's roll of districts (US weekly)"),
    ("us_seat_terms", "last_seen", 7, 4, "House terms by district number, congress-legislators (US weekly)"),
    # Australia (9 October 2026). MEASURED which re-stamp: the OpenAustralia
    # member lists are re-read whole every run, and every bill that became an
    # Act is re-stamped from the Federal Register's listing every run, so
    # members and bills move every week, recess included. Divisions move only
    # when a Hansard day file is new or re-parsed, and Canberra sits in
    # blocks (no sitting day between 17 September and 9 October 2026, nor
    # between 2 July and 11 August): a month plus a month's grace, as for
    # the US. au_offices, au_votes and au_hansard_files carry no sighting
    # column.
    ("au_members", "last_seen", 7, 4, "Federal Parliament members (Australia weekly)"),
    ("au_bills", "last_seen", 7, 4, "Federal bills, from Hansard and the Register of Legislation (Australia weekly)"),
    ("au_divisions", "last_seen", 31, 31, "House and Senate divisions (Australia weekly)"),
    # Australia's week ahead (tools/au_schedule.py, 9 October 2026). MEASURED
    # on that day's live run, in a recess: the Register listed 277
    # instruments open for disallowance and every one is re-stamped each run,
    # and the Handbook's Parliaments are re-read whole, so both move weekly.
    # A sitting day is re-stamped only while some open instrument's clock
    # still ends on it; in the summer recess (early December to early
    # February) instruments registered then are not yet tabled and carry no
    # last day, so the days ahead can thin out: a month plus two months'
    # recess grace.
    ("au_instruments", "last_seen", 7, 4, "instruments open for disallowance (Australia week ahead)"),
    ("au_parliaments", "last_seen", 7, 4, "the Handbook's Parliaments, for a dissolution (Australia week ahead)"),
    ("au_sitting_days", "last_seen", 31, 62, "sitting days ahead, from the Register's disallowance clock (Australia week ahead)"),
    # The Ministry and the shadow ministry (29 October 2026,
    # tools/pull_au_ministers.py): the current one's records are re-read whole
    # and re-stamped every run the Handbook answers, recess or not; a week's
    # grace, as Canada's ministers.
    ("au_gov_posts", "last_seen", 7, 7, "Ministry and shadow ministry, Parliamentary Handbook (Australia weekly)"),
    ("au_ministries", "last_seen", 7, 7, "the Handbook's lists of Ministries and shadow ministries (Australia weekly)"),
    # Ministers of the EU and the European editions (29 October 2026,
    # tools/pull_intl_ministers.py, one shared table): every list is re-read
    # whole each weekly; a week's grace, as Canada's and Australia's.
    ("gov_posts_intl", "last_seen", 7, 7, "Ministers of the EU and European editions, the governments' own lists (weeklies)"),
    # Committees (tools/au_committees.py, 29 October 2026): the Handbook's
    # committees every run; members up to the step's budget, longest-read
    # first, so a week's grace more; the Hansard's days re-stamped every run,
    # an item written only when its day is read (the speeches' month plus two).
    ("au_committees", "last_seen", 7, 7, "current committees, Parliamentary Handbook (Australia weekly)"),
    ("au_committee_members", "last_seen", 7, 14, "committee members and seats, Parliamentary Handbook (Australia weekly)"),
    ("au_committee_days", "last_seen", 7, 4, "Hansard day files read for committee business (Australia weekly)"),
    ("au_committee_events", "last_seen", 31, 62, "committee reports, responses, referrals and reporting dates from the Hansard (Australia weekly)"),
    # Australian debates (tools/au_debates.py, 9 October 2026). Every run
    # re-stamps each day file the listing still names, so au_debate_days
    # moves weekly, recess included. A speech is written only when its day is
    # read (new or re-parsed), and Canberra's summer recess runs from early
    # December to early February: a month plus two months' recess grace.
    ("au_debate_days", "last_seen", 7, 4, "Hansard day files read for debates (Australia debates)"),
    ("au_speeches", "last_seen", 31, 62, "House and Senate speeches and motions on our ground (Australia debates)"),
    # Elections (29 October 2026, tools/pull_au_elections.py): every event in
    # the Tally Room's index is re-stamped each run it answers, so this moves
    # weekly between elections too.
    ("au_elections", "last_seen", 7, 4, "Elections: the AEC Tally Room's federal elections and by-elections (Australia weekly)"),
    # Australian petitions from the Hansard (tools/au_petitions.py, 29 October
    # 2026). Every run re-stamps each day of the six-month window the listing
    # still names; a ministerial response is written only when its House day
    # is read (about monthly while sitting), so the speeches' month plus two.
    ("au_petition_days", "last_seen", 7, 4, "Hansard day files read for petitions (Australia weekly)"),
    ("au_petition_responses", "last_seen", 31, 62, "House ministerial responses to petitions (Australia weekly)"),
    # The week ahead (tools/us_schedule.py, 9 October 2026). MEASURED on the
    # live run of that day, in the election recess: us_schedule_weeks gains
    # or re-stamps a row for every week and source ASKED, 404 or not, so it
    # moves every run. us_schedule moves every run too: when no week ahead
    # is listed, the latest list the House posted (14 September) is read
    # again. Committee meetings are only re-stamped while they are posted,
    # and the House posts none in recess, so a month plus a month's grace,
    # as for the roll calls.
    ("us_schedule_weeks", "last_seen", 7, 4, "the week ahead, one row per week and source asked (US weekly)"),
    # The US Elections page (29 October 2026, tools/us_elections.py): the
    # general-election rows are re-stamped every run and the seats replaced
    # whole, so this moves weekly whatever the Clerk lists.
    ("us_elections", "last_seen", 7, 4, "Elections: House vacancies, Senate seats up, the general election (US weekly)"),
    ("us_schedule", "last_seen", 7, 7, "bills scheduled for the floor or a committee (US weekly)"),
    ("us_meetings", "last_seen", 31, 31, "House and Senate committee meetings (US weekly)"),
    # House hearing witnesses (tools/us_schedule.py, 24 November 2026): the
    # week just gone is re-read each run, so they move while the House sits;
    # a month plus a month's grace for recess, as for the meetings.
    ("us_witnesses", "last_seen", 31, 31, "House committee hearing witnesses (US weekly)"),
    # Members' election ad spend (tools/pull_ad_spend.py, 24 November 2026):
    # every matched advertiser is re-stamped each run from Google's weekly report.
    # Members lobbied (tools/pull_ie_lobbying.py, 24 November 2026): the open
    # period and the one before are re-read whole and every match re-stamped.
    ("lobbying", "last_seen", 7, 7, "members named in lobbying returns, Ireland's register (Ireland weekly)"),
    ("ad_spend", "last_seen", 7, 7, "members' election ad spend on Google, by FEC-linked committee (US weekly)"),
    # The executive and the Court (9 October 2026). Each Federal Register run
    # re-reads the last fourteen days of publication and re-stamps what it
    # sees, and the Register publishes every working day, so this moves every
    # week. The slip-opinion pages of the current and last term are re-read
    # whole, like the SCC feed, so us_court_cases moves every week too.
    ("us_fr_documents", "last_seen", 7, 4, "Federal Register: orders and rules (US weekly)"),
    ("us_court_cases", "last_seen", 7, 4, "Supreme Court opinions and grants (US weekly)"),
    # The Congressional Record (tools/us_record.py, 9 October 2026). Every
    # run lists the Congress's days and re-stamps those it holds, and the
    # Record publishes pro forma days through a recess, so us_record_days
    # moves every run that has the key. Speeches are only written when a day
    # with one on our ground is read, and both chambers go home for weeks
    # (no floor debate between 18 September and the midterms): a month plus
    # a month's grace, as for the roll calls.
    ("us_record_days", "last_seen", 7, 4, "Congressional Record days listed and read (US weekly)"),
    ("us_record_speeches", "last_seen", 31, 31, "floor speeches on our ground (US weekly)"),
    # The fifty state legislatures (tools/us_states.py, 9 October 2026).
    # Every run re-stamps every session Open States lists (two keyed
    # requests), and the people file of each state it reaches, so both move
    # weekly. A stored bill or vote is re-stamped only when it MOVES, and
    # most legislatures are out for months (in October 2026 only seven had
    # a session open by Open States' dates, and 33 of the 50 had no bill
    # with an action in the week): but the full-time legislatures (New
    # Jersey, Pennsylvania, Michigan, Massachusetts, New York, Ohio) move
    # all year, so a month plus a month's grace, as for the roll calls,
    # covers the Christmas lull without crying wolf.
    ("uss_sessions", "last_seen", 7, 4, "state legislative sessions, as Open States lists them (US weekly)"),
    ("uss_people", "last_seen", 7, 7, "sitting state legislators (US weekly, by rotation)"),
    ("uss_bills", "last_seen", 31, 31, "state bills on our ground that moved (US weekly)"),
    ("uss_votes", "last_seen", 31, 31, "state recorded votes on those bills (US weekly)"),
    # Alternative state sources (13 October 2026): a row is re-stamped only
    # when its source shows a change (Kansas's revision, a California daily
    # file, a Texas file, a LegiScan change_hash), so recess can be quiet for
    # weeks: a month plus a month's grace, as for the bills.
    ("uss_bill_sources", "last_seen", 31, 31,
     "state bills from LegiScan and the KS, CA and TX feeds (US weekly)"),
    # Ireland (9 October 2026). MEASURED which re-stamp: tools/ie_rollcalls.py
    # re-reads both rosters, every bill with an event since the Dail first
    # met, and every division of both Houses whole on each run, and all three
    # upserts set last_seen. So unlike the US divisions these move every
    # week, recess included (the Dail divided on no day between 15 July and
    # 16 September 2026 except a recall on 28 August).
    ("ie_members", "last_seen", 7, 4, "Dail and Seanad rosters (Ireland weekly)"),
    # The Ministers page (29 October 2026, tools/pull_ie_ministers.py): both
    # Houses' offices and the front-bench articles are re-read whole and
    # re-stamped every run they answer, recess or not.
    ("ie_gov_posts", "last_seen", 7, 4, "Government and Ministers of State, Oireachtas API (Ireland weekly)"),
    ("ie_spokespeople", "last_seen", 7, 7, "Opposition spokespeople, Wikipedia front benches (Ireland weekly)"),
    ("ie_bills", "last_seen", 7, 4, "Oireachtas bills (Ireland weekly)"),
    ("ie_divisions", "last_seen", 7, 4, "Dail, Seanad and committee divisions (Ireland weekly)"),
    # Every row is re-stamped each run (tools/ie_elections.py, 29 October 2026).
    ("ie_elections", "last_seen", 7, 4, "Elections: the next Dáil general election and by-elections (Ireland weekly)"),
    # Ireland phase 2 (9 October 2026). MEASURED which re-stamp: questions
    # and debates are read a week at a time and the last fourteen days are
    # read again every run, so ie_windows moves every run, recess included;
    # the schedule page is read whole every run, so ie_schedule_days does
    # too. A question or speech on our ground is re-stamped only while its
    # week is re-read, and a schedule line only while it is posted; the Dail
    # rose on 16 July and returned on 16 September 2026 (62 days), so a month
    # plus a month's grace, the US rule, covers a summer recess less the
    # fortnight the re-read keeps them fresh.
    ("ie_windows", "last_seen", 7, 4, "Oireachtas question and debate weeks read (Ireland weekly)"),
    ("ie_schedule_days", "last_seen", 7, 4, "Oireachtas schedule days, as the page lists them (Ireland weekly)"),
    # The Constituencies pages (29 October 2026, tools/pull_ie_seat_history.py):
    # the current Dáil's memberships and every article's revision check are
    # re-stamped each run; the results themselves only when an article changes.
    ("ie_seat_holders", "last_seen", 7, 4, "Dáil seat holders since 1919, Oireachtas API (Ireland weekly)"),
    ("ie_seat_articles", "last_seen", 7, 7, "Constituency results articles checked, Wikipedia (Ireland weekly)"),
    ("ie_schedule", "last_seen", 31, 31, "Dail, Seanad and committee business scheduled (Ireland weekly)"),
    ("ie_questions", "last_seen", 31, 31, "parliamentary questions on our ground (Ireland weekly)"),
    ("ie_speeches", "last_seen", 31, 31, "Oireachtas debate speeches on our ground (Ireland weekly)"),
    # Committee witnesses (28 October 2026): re-stamped as ie_speeches are,
    # while their week is re-read; quiet in recess, as the speeches are.
    ("ie_testimony", "last_seen", 31, 31, "Oireachtas committee witnesses on our ground, internal only (Ireland weekly)"),
    # Austria (9 October 2026). MEASURED which re-stamp: both chambers' item
    # lists and both member lists are re-read whole every run, so items and
    # members move every week, recess included. A division is re-stamped only
    # when its item's history page is read again, which happens only when the
    # item moved; the Nationalrat's summer recess runs from early July to
    # mid-September. A month plus a month's grace, as for the US. at_votes
    # carries no sighting column.
    ("at_items", "last_seen", 7, 4, "Nationalrat and Bundesrat items (Austria weekly)"),
    ("at_members", "last_seen", 7, 4, "Nationalrat and Bundesrat members (Austria weekly)"),
    ("at_divisions", "last_seen", 31, 31, "Klub votes on our ground (Austria weekly)"),
    # Austria's Landtage (AT6, 12 October 2026; tools/at_landtage.py, a step
    # of the Austria weekly). Every run re-stamps the rows its lists return,
    # and Vorarlberg's list is the whole Landtagsperiode, so atl_items moves
    # every week, recess included; atl_reads is stamped for all nine Länder
    # every run (Kärnten and Tirol with the reason they are not read).
    ("atl_items", "last_seen", 7, 4,
     "Landtag documents of seven Länder and Vienna's Gemeinderat (Austria weekly)"),
    # Land votes, phase 2 (28 October 2026): re-stamped when a decision page
    # is re-read, so they move with the sittings, not every week; a month
    # plus a month's grace, as for at_divisions.
    ("atl_votes", "last_seen", 31, 31,
     "Land votes by Klub, Oberösterreich and Steiermark (Austria weekly)"),
    # Netherlands (9 October 2026). MEASURED which re-stamp: the fracties and
    # the 150 current seats are re-read whole every run, so they move every
    # week, recess included. Votes are re-stamped whenever they fall in the
    # six-week window the collector re-reads, so they stop moving about six
    # weeks into the summer recess (the Kamer did not vote between 2 July and
    # 3 September 2026): a month plus a month's grace, as for the US. A zaak
    # is re-stamped with its vote, so it gets the same.
    # The new countries' week ahead (10 October 2026, src/agenda.py): one
    # table, written by a step of each country's weekly (NL, PL, CH, BR, IT,
    # FR, AT, ES, AR; BE, PT, SK from 11 October 2026; Canada, House and Senate,
    # from 16 October 2026). Every point a run reads is re-stamped, and the Dutch and
    # French agendas are never empty (procedure meetings, study groups), so
    # the table moves every week whatever the councils do.
    # Germany from 16 October 2026 (src/agendas/de.py, a step of the Germany
    # weekly; de_agenda, the edition's own committee table, is watched above).
    ("country_agenda", "last_seen", 7, 4, "Week-ahead agendas of the country editions "
     "(a step of each country's weekly)"),
    # Regional parliaments' forward agendas (16 October 2026,
    # src/regional_agenda.py): one table, written by a step of fourteen
    # weeklies (DE, AT, CH, BE, ES, IT, PL, AR, PE, BR, AU, US, the provinces',
    # Mexico's). Every item still listed is re-stamped, and a sitting
    # calendar's booked dates are rows too, so the table moves every week
    # whatever the parliaments do.
    ("regional_agenda", "last_seen", 7, 4, "Regional parliaments' forward agendas "
     "(a step of each regional weekly)"),
    # The new countries' petitions and consultations (11 October 2026,
    # src/petitions.py): one table, written by a step of eleven weeklies (FR,
    # AT, CH, IT, PT, PL, BE, NL, BR, AR, CO). Every item a run lists is
    # re-stamped, and the French, Belgian, Brazilian and Austrian lists are
    # never empty (petitions stay open for years), so it moves every week.
    ("country_petitions", "last_seen", 7, 4, "Petitions and consultations of the country "
     "editions (a step of each country's weekly)"),
    # Government consultations and publications (16 October 2026,
    # src/gov_docs.py, a step of 23 country weeklies): only documents on our
    # ground are stored, and each run re-stamps every one still listed, so
    # across the 23 countries the table moves every week; a month without a
    # sighting means the step stopped everywhere. Each source's own runs and
    # gaps are in gov_doc_runs and the coverage line.
    ("gov_docs", "last_seen", 31, 31, "Government consultations and publications of the "
     "country editions (tools/gov_docs_step.sh, a step of each country's weekly)"),
    # Secondary legislation (19 October 2026, src/secondary_leg.py, a step of
    # 22 country weeklies after gov docs): instruments on our ground,
    # re-stamped each run while in the year's window; a month without a
    # sighting means the step stopped everywhere. Each source's runs and gaps
    # are in sec_leg_runs and the editions' coverage line.
    ("sec_leg", "last_seen", 31, 31, "Secondary legislation of the country editions "
     "(tools/secondary_leg_step.sh, a step of each country's weekly)"),
    ("nl_members", "last_seen", 7, 4, "Tweede Kamer members (Netherlands weekly)"),
    ("nl_fracties", "last_seen", 7, 4, "Tweede Kamer fracties (Netherlands weekly)"),
    ("nl_divisions", "last_seen", 31, 31, "Tweede Kamer votes (Netherlands weekly)"),
    ("nl_zaken", "last_seen", 31, 31, "Zaken voted on in the Tweede Kamer (Netherlands weekly)"),
    # The Eerste Kamer (NL4, 10 October 2026): votes are re-stamped while
    # they sit in the two weeks the collector re-reads behind its newest, so
    # a recess stops them as it stops the Tweede Kamer's.
    ("nl_ek_divisions", "last_seen", 31, 31, "Eerste Kamer votes, from its web pages (Netherlands weekly, NL4)"),
    # A bill is re-stamped with its vote, so the same.
    ("nl_ek_bills", "last_seen", 31, 31, "Bills the Eerste Kamer voted on (Netherlands weekly, NL4)"),
    # Poland (9 October 2026). MEASURED which re-stamp: the deputy list, the
    # print list and every process page are re-read whole on every run, so
    # those move every week, recess included. Votes move only when a sitting
    # is re-read (the newest two every run, so a recess week still re-stamps
    # them, but the Sejm's summer break runs late July to early September):
    # a month plus a month's grace, as for the US. pl_votes carries no
    # sighting column.
    ("pl_members", "last_seen", 7, 4, "Sejm deputies (Poland weekly)"),
    ("pl_prints", "last_seen", 7, 4, "Sejm prints, the whole term's list (Poland weekly)"),
    ("pl_processes", "last_seen", 7, 4, "Sejm legislative processes (Poland weekly)"),
    ("pl_divisions", "last_seen", 31, 31, "Sejm recorded votes (Poland weekly)"),
    # Poland's voivodeship assemblies (tools/pl_regions.py, 13 October 2026),
    # a step of the Poland weekly. MEASURED which re-stamp: plr_reads is
    # stamped for every source on every run (failures included, with their
    # status); plr_acts.last_seen for every act the journals' current and
    # previous months and the four registers still list, so both move weekly.
    ("plr_reads", "last_seen", 7, 4, "Polish sejmiki, sources read (Poland weekly)"),
    ("plr_acts", "last_seen", 7, 4, "Polish sejmiki's resolutions: 15 journals, 4 registers (Poland weekly)"),
    # Hungary (10 October 2026). MEASURED which re-stamp: every issue the RSS
    # feed still shows (its newest 100 journals, about eleven weeks of the
    # Magyar Közlöny) is re-stamped on every run, so the issues move every
    # week. Entries are written once per issue: a week with no new issue
    # (the gazette has never gone a week without one this term) cannot move
    # them, so they get a month plus a month's grace.
    ("hu_gazette_issues", "last_seen", 7, 4, "Magyar Közlöny issues (Hungary weekly)"),
    ("hu_gazette_entries", "last_seen", 31, 31, "Magyar Közlöny contents entries (Hungary weekly)"),
    # The W-API (20 October 2026, tools/hu_rollcalls.py). MEASURED which
    # re-stamp: kepviselok (the sitting members), iromanyok (every paper of
    # the term) and ulesnap (the sitting days) are re-read whole every run, so
    # all three move every week, recess included. Votes move only when the
    # House sits (ONCE_EVER below says so).
    ("hu_members", "last_seen", 7, 4, "Országgyűlés members from the W-API (Hungary weekly)"),
    ("hu_papers", "last_seen", 7, 4, "Országgyűlés papers (irományok) from the W-API (Hungary weekly)"),
    ("hu_sittings", "last_seen", 7, 4, "Országgyűlés sitting days from the W-API (Hungary weekly)"),
    # The committees (21 October 2026, UK-parity package 7): bizottsagok and
    # every bizottsag re-read whole every run, so they move every week.
    ("hu_committees", "last_seen", 7, 4, "Országgyűlés committees and seats from the W-API (Hungary weekly)"),
    # Italy (9 October 2026). MEASURED which re-stamp: every bill reading of
    # the legislature is re-read whole from dati.senato.it every run, and so
    # are the 212 senators, so bills and members move every week, recess
    # included. Divisions move only when the chambers vote (the last two
    # Senate sittings and 14 Camera days are re-read): a month plus a
    # month's grace, as for the US, for the summer and election recesses.
    # it_votes carries no sighting column.
    ("it_bills", "last_seen", 7, 4, "Bill readings of both chambers, from dati.senato.it (Italy weekly)"),
    ("it_members", "last_seen", 7, 4, "Senators and Camera deputies (Italy weekly)"),
    ("it_divisions", "last_seen", 31, 31, "Senate and Camera votes (Italy weekly)"),
    # IT3 regional councils (12 October 2026). MEASURED which re-stamp: Lombardia's
    # legislature and Trento's four open-data files are re-read whole every
    # run, and Campania's and Marche's lists to the legislature's first act,
    # so the table moves every week, recess included.
    ("it_reg_acts", "last_seen", 7, 4, "Regional councils' bills and motions: Lombardia, Lazio, Campania, Toscana, Marche, Trento (Italy weekly)"),
    # The Senate's amendment texts (12 October 2026, tools/it_senato_amendments.py).
    # MEASURED which re-stamp: an act's folder is read when it has a vote on our
    # ground in the last 90 days or its last read is 28 days old, and every read
    # (changed or not) re-stamps the act and its files. So the newest last_seen
    # moves at least every 28 days, and weekly while the Senate votes on our
    # ground: a month plus a fortnight's grace.
    ("it_senate_amendments", "last_seen", 31, 14, "Senate amendment and order-of-the-day texts, from the Senate's AkomaNtosoBulkData repository (Italy weekly)"),
    ("it_senate_amend_acts", "last_seen", 31, 14, "Senate acts whose amendment folders are read (Italy weekly)"),
    # Results by collegio (29 October 2026, tools/pull_it_seat_results.py):
    # each chamber read is re-stamped every run the step completes, so this
    # watches the step; the results themselves are quiet between elections (EXEMPT).
    ("it_seat_events", "last_seen", 7, 7, "Results by collegio: the Ministero dell'Interno's 2022 files read (Italy weekly)"),
    # Switzerland (9 October 2026). MEASURED which re-stamp: members and the
    # legislature's sessions are re-read whole every run; businesses only when
    # the service has modified them, which it did to 4,018 between 1 September
    # and 9 October 2026, recess weeks included. Divisions move only while a
    # session is open or within 21 days of its end, and the longest gap
    # between sessions is the summer (Sommersession ends mid-June, the
    # Herbstsession starts mid-September: 66 days after the 21): a month plus
    # 45 days' grace. ch_votes carries no sighting column.
    ("ch_members", "last_seen", 7, 4, "Federal Assembly members (Switzerland weekly)"),
    ("ch_sessions", "last_seen", 7, 4, "Federal Assembly sessions (Switzerland weekly)"),
    ("ch_businesses", "last_seen", 7, 7, "Federal Assembly businesses, DE and FR (Switzerland weekly)"),
    ("ch_divisions", "last_seen", 31, 45, "Nationalrat and Staenderat votes (Switzerland weekly)"),
    # CH7 (13 October 2026): the cantonal parliaments (tools/ch_cantons.py).
    # MEASURED which re-stamp: Bern's two daily exports, Vaud's pending lists,
    # Ticino's order of the day and Geneva's searches are re-read whole every
    # run, recess included, so both tables move every week.
    # Results by canton (29 October 2026, tools/pull_ch_seat_results.py): each
    # file read is re-stamped every run the step completes, so this watches
    # the step; the results themselves are a past election's (EXEMPT).
    ("ch_seat_events", "last_seen", 7, 7, "Results by canton: the BFS's election files read (Switzerland weekly)"),
    ("ch_canton_acts", "last_seen", 7, 4, "Cantonal parliaments' business: Zürich, Bern, Geneva, Vaud, Ticino (Switzerland weekly)"),
    ("ch_canton_divisions", "last_seen", 7, 4, "Grosser Rat Bern votes with tallies (Switzerland weekly)"),
    # Belgium (9 October 2026). MEASURED which re-stamp: both member lists and
    # all 39 pages of the dossier index are re-read whole every run, so
    # be_members and be_dossiers move every week, recess included. Divisions
    # move only when a sitting is new or among the three re-read: the Chamber
    # breaks from late July to mid-September, so a month plus a month's grace,
    # as for the US. be_sittings and be_votes carry no sighting column.
    ("be_members", "last_seen", 7, 4, "Chamber members (Belgium weekly)"),
    # The Senate's roster (28 October 2026, tools/be_senators.py, a step of
    # the Belgium weekly): the whole list is re-read and re-stamped every run.
    ("be_senators", "last_seen", 7, 4, "Senate roster via the Dutch Wikipedia (Belgium weekly)"),
    ("be_dossiers", "last_seen", 7, 4, "Chamber dossier index (Belgium weekly)"),
    ("be_divisions", "last_seen", 31, 31, "Chamber recorded votes (Belgium weekly)"),
    # Belgium's communities and regions (13 October 2026; tools/be_regions.py,
    # a step of the Belgium weekly). MEASURED which re-stamp: the Flemish
    # documents of the legislature, the Walloon publications and the Brussels
    # dossier file are re-read whole every run, so ber_docs moves every week,
    # recess included.
    ("ber_docs", "last_seen", 7, 4,
     "Flemish, Walloon, FWB, Brussels and COCOM parliaments' documents (Belgium weekly)"),
    # France (9 October 2026). MEASURED which re-stamp: every dossier and
    # every sitting deputy is re-read whole from the AN's nightly zips on
    # every run, recess included. Scrutins are written once, then re-read for
    # 30 days (mises au point), so they move only when the Assemblee votes:
    # none between 22 July and late September 2026. A month plus a month's
    # grace, as for the US. fr_groups and fr_votes carry no sighting column.
    ("fr_dossiers", "last_seen", 7, 4, "Assemblee nationale dossiers legislatifs (France weekly)"),
    ("fr_members", "last_seen", 7, 4, "Assemblee nationale deputies (France weekly)"),
    ("fr_divisions", "last_seen", 31, 31, "Assemblee nationale scrutins (France weekly)"),
    # The Senat (FR5, 10 October 2026): every active dossier is re-stamped
    # each time the Dosleg dump is read, which is at most weekly and only
    # when it changed (it is regenerated nightly), so about every seven days.
    ("fr_senat_dossiers", "last_seen", 14, 7, "Senat dossiers, from the Dosleg dump (France weekly, FR5)"),
    # Portugal (9 October 2026). MEASURED which re-stamp: the Assembleia's
    # dumps are per legislature and re-read whole every run, and every
    # initiative, vote and deputy in them is upserted, so all three move every
    # week, recess included. pt_authors, pt_group_votes and pt_votes carry no
    # sighting column.
    ("pt_members", "last_seen", 7, 4, "Assembleia deputies (Portugal weekly)"),
    ("pt_initiatives", "last_seen", 7, 4, "Assembleia initiatives (Portugal weekly)"),
    ("pt_divisions", "last_seen", 7, 4, "Assembleia plenary votes (Portugal weekly)"),
    # X8 (10 October 2026): every acórdão on the court's landing page is
    # re-stamped when listed (tools/pt_courts.py register()), so it moves weekly.
    ("pt_rulings", "last_seen", 7, 4, "Tribunal Constitucional acórdãos (Portugal weekly)"),
    # Slovakia (9 October 2026). MEASURED which re-stamp: the open data's
    # member, print, vote and interpellation lists are each one call that
    # returns the whole term, and tools/sk_rollcalls.py upserts every row with
    # last_seen on every run, recess included. So all four move weekly.
    # sk_votes carries no sighting column.
    ("sk_members", "last_seen", 7, 4, "Národná rada members (Slovakia weekly)"),
    ("sk_bills", "last_seen", 7, 4, "Národná rada prints (Slovakia weekly)"),
    ("sk_divisions", "last_seen", 7, 4, "Národná rada votes (Slovakia weekly)"),
    ("sk_interpellations", "last_seen", 7, 4, "Národná rada interpellations (Slovakia weekly)"),
    # Slov-Lex (21 October 2026, tools/sk_slovlex.py): every listed material is
    # re-stamped each run, and the Národná rada's stage list is never empty.
    ("sk_slovlex", "last_seen", 7, 4, "Slov-Lex bills at the Národná rada (Slovakia weekly)"),
    # Croatia (9 October 2026). MEASURED which re-stamp: the member list is
    # re-read whole every run, and the two latest sessions' agendas are
    # re-read every run, so hr_members and hr_items move every week, recess
    # included (the latest session's agenda stays up through the summer).
    # hr_divisions is in ONCE_EVER; hr_votes carries no sighting column.
    # hr_transcripts and hr_party_seen (X6 party history, 10 October 2026,
    # tools/hr_party_history.py) carry no sighting column either: the walk
    # drains under a clock and adds rows only when the Sabor has debated, so
    # a recess week adds none. The weekly log's "hr-party-history:" line
    # says what each run read. Member profiles (profiles/<cc>/, every new
    # country's weekly job) are files, not tables: their job's log line
    # ("member-profiles <cc>:") and the commit are the record.
    ("hr_members", "last_seen", 7, 4, "Sabor members (Croatia weekly)"),
    ("hr_items", "last_seen", 7, 4, "Sabor agenda items (Croatia weekly)"),
    # Spain (9 October 2026). MEASURED which re-stamp: the deputies and
    # legislative-initiative files are re-read whole every run, so both move
    # every week. Divisions move only when a voting day is new or within the
    # fortnight re-read, and the Cortes were DISSOLVED on 6 October 2026: no
    # plenary vote after 30 September, the XVI legislature convenes on
    # 23 December and its first votes are unlikely before mid-January. A
    # month plus three months' grace covers that gap; tighten it to the US's
    # 31 + 31 once the XVI is voting. es_votes and es_vote_days carry no
    # sighting column.
    ("es_members", "last_seen", 7, 4, "Congreso deputies (Spain weekly)"),
    ("es_initiatives", "last_seen", 7, 4, "Congreso legislative initiatives (Spain weekly)"),
    ("es_divisions", "last_seen", 31, 92, "Congreso plenary votes (Spain weekly)"),
    # Spain's regional layer (tools/es_regions.py, 12 October 2026), a step
    # of the Spain weekly. MEASURED which re-stamp: esr_reads is stamped for
    # every source on every run (failures included, with their status), and
    # esr_bills.last_seen for every bill the four Spanish lists and the Corts
    # Valencianes' page still show, so both move weekly. esr_laws moves only
    # when a community's act reaches the BOE (5 in September 2026, 9 in
    # August, never under 5 a month in 2026), so it gets a month plus a
    # month's grace, as the US's votes do.
    ("esr_laws", "last_seen", 31, 31, "Spanish regional laws in the BOE (Spain weekly)"),
    ("esr_reads", "last_seen", 7, 4, "Spanish regional layer, sources read (Spain weekly)"),
    ("esr_bills", "last_seen", 7, 4, "Spanish regional parliaments' bills in passage (Spain weekly)"),
    # Re-stamped on every read for each region read (tools/esr_members.py, 4 December 2026).
    ("esr_members", "last_seen", 7, 4, "Spanish regional deputies and parties (Spain weekly)"),
    # Australia's states and territories (tools/au_states.py, 13 October
    # 2026), a step of the Australia weekly. MEASURED which re-stamp:
    # aus_reads is stamped for every source on every run (failures included,
    # with their status); aus_bills.last_seen for every bill the Victorian,
    # Queensland, South Australian, Tasmanian and Northern Territory lists
    # still show, aus_acts.last_seen for every Act the WA, Tasmanian and
    # Queensland feeds still show, and aus_members.last_seen for South
    # Australia's session members: all four move weekly whatever sat.
    # aus_divisions (NSW) carries no sighting column: new rows only.
    ("aus_reads", "last_seen", 7, 4, "Australian states and territories, sources read (Australia weekly)"),
    ("aus_bills", "last_seen", 7, 4, "Australian state and territory bills (Australia weekly)"),
    ("aus_acts", "last_seen", 7, 4, "Australian state and territory Acts (Australia weekly)"),
    ("aus_members", "last_seen", 7, 4, "NSW and South Australian members (Australia weekly)"),
    # Brazil (9 October 2026). MEASURED which re-stamp: the member lists of
    # both houses are re-read whole every run, and every nominal vote of the
    # current year (and every bill it links) is re-upserted from the
    # Câmara's yearly file and the Senate's yearly list every run. Divisions
    # nonetheless get a month plus a month's grace, as for the US: in
    # January the new year's file is empty until Congress returns in
    # February. br_votes and br_orientations carry no sighting column.
    ("br_members", "last_seen", 7, 4, "Câmara and Senado members (Brazil weekly)"),
    # The Ministers of State (29 October 2026, tools/pull_br_ministers.py):
    # the Planalto's list is re-read whole and re-stamped every run it
    # answers; a week's grace, as Canada's and Australia's ministers.
    ("br_gov_posts", "last_seen", 7, 7, "Ministers of State, the Planalto's list (Brazil weekly)"),
    ("br_bills", "last_seen", 7, 4, "Proposições the nominal votes are about (Brazil weekly)"),
    # Elections (29 October 2026, tools/pull_br_elections.py): every stored
    # year is re-stamped each run, read or not due, so this moves weekly
    # between elections too; a week's grace, as Australia's.
    ("br_elections", "last_seen", 7, 7, "Elections: the TSE's general election results, 2018-2026 (Brazil weekly)"),
    # Brazil's state assemblies (13 October 2026, tools/br_states.py, a step
    # of the Brazil weekly). brs_reads is re-stamped for every source each
    # run, read or not. brs_bills moves whenever any source lists a bill
    # again: ALESP's open-data file re-lists every bill of the legislature
    # each run, so it moves weekly even through a recess.
    ("brs_reads", "last_seen", 7, 4, "state assembly reads, one row per source (Brazil weekly)"),
    ("brs_bills", "last_seen", 7, 4, "state assembly bills: ALESP, ALMG, ALERJ, the SAPL houses, ALRN, ALECE, ALEPE, ALEPA, PR and GO laws (Brazil weekly)"),
    ("br_divisions", "last_seen", 31, 31, "Câmara and Senado nominal votes (Brazil weekly)"),
    # Results by state (29 October 2026, tools/pull_br_seat_results.py): each
    # year read is re-stamped every run the step completes, so this watches
    # the step; the results themselves are quiet between elections (EXEMPT).
    ("br_seat_events", "last_seen", 7, 7, "Results by state: the TSE's files read (Brazil weekly)"),
    # Results by circonscription (29 October 2026, tools/pull_fr_seat_results.py):
    # each year read is re-stamped every run the step completes, so this
    # watches the step; the results themselves are final (EXEMPT).
    ("fr_seat_events", "last_seen", 7, 7, "Results by circonscription: the Ministry's files read (France weekly)"),
    # Results by Wahlkreis (29 October 2026, tools/pull_de_seat_results.py):
    # each election read is re-stamped every run the step completes, so this
    # watches the step; the results themselves are read once (EXEMPT).
    ("de_seat_events", "last_seen", 7, 7, "Results by Wahlkreis: the Bundeswahlleiterin's files read (Germany weekly)"),
    # Chile (9 October 2026). MEASURED which re-stamp: the deputy and senator
    # lists are re-read whole every run, and so are the bills introduced this
    # year and last, so members and bills move every week, district week
    # included. Divisions move only when a chamber votes: a month plus a
    # month's grace, as for the US. cl_party_spells and cl_votes carry no
    # sighting column. Senators' spells in cl_party_spells come from the BCN
    # (tools/cl_senate_parties.py, X6, 10 October 2026), replaced whole each
    # run for each senator the BCN answers for.
    ("cl_members", "last_seen", 7, 4, "Deputies and senators (Chile weekly)"),
    ("cl_bills", "last_seen", 7, 4, "Bills by boletín (Chile weekly)"),
    ("cl_divisions", "last_seen", 31, 31, "Cámara and Senate votes (Chile weekly)"),
    # 23 October 2026: the Cámara's resolutions (tools/cl_resolutions.py),
    # this year's and last year's lists re-read and re-stamped every run.
    ("cl_resolutions", "last_seen", 7, 4, "Cámara resolutions from the Open Data (Chile weekly)"),
    # 22 December 2026 (tools/cl_tc_rulings.py): the weekly re-reads the whole
    # judgment index and re-stamps every row.
    ("cl_rulings", "last_seen", 14, 4, "Tribunal Constitucional judgments (Chile weekly)"),
    # Dominican Republic (9 October 2026). MEASURED which re-stamp: the whole
    # 2024-2028 iniciativa list and the legislator list are re-read every
    # run, so bills and members move every week, recess included. Sessions
    # and votes are written when the Chamber sits, and it breaks between
    # legislatures (late July to mid-August, and the January recess): a
    # month plus a month's grace, as for the US. do_votes carries no
    # sighting column.
    ("do_bills", "last_seen", 7, 4, "Camara de Diputados iniciativas, SIL (Dominican Republic weekly)"),
    ("do_members", "last_seen", 7, 4, "Legislators in the Chamber's SIL (Dominican Republic weekly)"),
    ("do_sessions", "last_seen", 31, 31, "Chamber plenary sessions (Dominican Republic weekly)"),
    ("do_divisions", "last_seen", 31, 31, "Chamber recorded votes (Dominican Republic weekly)"),
    # El Salvador (9 October 2026). MEASURED which re-stamp: the deputies page
    # is re-read whole every run, so sv_members moves every week. Votes,
    # dictámenes and piezas move only when the Asamblea sits; it sits most
    # weeks but recesses (Semana Santa, August holidays, Christmas), so a
    # month plus a month's grace, as the US divisions.
    ("sv_members", "last_seen", 7, 4, "Asamblea deputies (El Salvador weekly)"),
    ("sv_divisions", "last_seen", 31, 31, "Asamblea recorded votes (El Salvador weekly)"),
    ("sv_dictamenes", "last_seen", 31, 31, "Asamblea committee reports (El Salvador weekly)"),
    # Peru (9 October 2026). MEASURED which re-stamp: both chambers' member
    # lists and every proyecto of the period are re-read whole every run, so
    # members and bills move every week, recess included. A vote is written
    # only when a vote record PDF is new, and the Congress breaks for weeks
    # at a time (mid-December to March): a month plus a month's grace, as for
    # the US. pe_votes and pe_vote_files carry no sighting column.
    ("pe_members", "last_seen", 7, 4, "Senado and Diputados members (Peru weekly)"),
    ("pe_bills", "last_seen", 7, 4, "Proyectos de ley, Sistema de Proyectos de Ley (Peru weekly)"),
    ("pe_divisions", "last_seen", 31, 31, "Plenary votes from the chambers' vote records (Peru weekly)"),
    # X8 (10 October 2026): the press-note listing's first page is re-stamped
    # every run (tools/pe_courts.py), new notes or not.
    ("pe_rulings", "last_seen", 7, 4, "Tribunal Constitucional press notes (Peru weekly)"),
    # PE4 (12 October 2026): the fortnight's gazette norms and each
    # institution's first gob.pe page are re-read and re-stamped every run
    # (tools/pe_regions.py), new norms or not.
    ("pe_regional_norms", "last_seen", 7, 4, "Regional governments' and Lima Metropolitana's council acts, El Peruano and gob.pe (Peru weekly)"),
    # Every request of the current period is re-listed and re-stamped every
    # run (tools/pe_questions.py, 20 October 2026).
    ("pe_questions", "last_seen", 7, 4, "Written requests for information, both chambers (Peru weekly)"),
    # The Latam edition's ministers (29 October 2026, tools/pull_latam_ministers.py):
    # Peru's from the Peru weekly, Uruguay's from the Uruguay weekly, every
    # listed post re-stamped each read; a week's grace, as Canada's ministers.
    ("latam_gov_posts", "last_seen", 7, 7, "Peru's and Uruguay's ministers, gob.pe and gub.uy (Peru and Uruguay weeklies)"),
    # Ecuador (9 October 2026). MEASURED which re-stamp: the register and the
    # roster are re-read whole every run, and the vote list is re-read from
    # the last stored vote's date less a fortnight, so the latest votes are
    # re-stamped every run even in a recess. ec_votes has no sighting column.
    ("ec_members", "last_seen", 7, 4, "Asamblea member register (Ecuador weekly)"),
    ("ec_roster", "last_seen", 7, 4, "Asamblea sitting roster (Ecuador weekly)"),
    ("ec_divisions", "last_seen", 7, 4, "Asamblea plenary votes (Ecuador weekly)"),
    # X8 (10 October 2026): the Court's posts of the 30 days before the newest
    # held are re-read and re-stamped every run (tools/ec_courts.py).
    ("ec_rulings", "last_seen", 7, 4, "Corte Constitucional judgments and bulletins (Ecuador weekly)"),
    # Guatemala (9 October 2026). MEASURED which re-stamp: the deputy cards,
    # the 500-initiative listing and the session list are re-read whole every
    # run, so those three move every week. Divisions move only when a session
    # is new or within the fortnight re-read, and the Congreso's ordinary
    # periods run 14 January to 15 May and 1 August to 30 November: the
    # mid-year recess is 77 days, hence a month plus two months' grace.
    # gt_votes carries no sighting column.
    ("gt_members", "last_seen", 14, 4, "Congreso deputies (Guatemala weekly)"),
    ("gt_initiatives", "last_seen", 14, 4, "Congreso initiatives (Guatemala weekly)"),
    ("gt_sessions", "last_seen", 14, 4, "Congreso plenary sessions (Guatemala weekly)"),
    ("gt_divisions", "last_seen", 31, 62, "Congreso plenary votes (Guatemala weekly)"),
    # Mexico (9 October 2026). MEASURED which re-stamp: the deputies list and
    # every Gaceta iniciativas list are re-read whole each run, and every
    # vote SITL lists is re-stamped when its period page is read, so all
    # three move weekly, recess included. mx_votes has no sighting column.
    ("mx_members", "last_seen", 14, 4, "Chamber of Deputies members (Mexico weekly)"),
    ("mx_iniciativas", "last_seen", 14, 4, "Gaceta iniciativas lists (Mexico weekly)"),
    ("mx_divisions", "last_seen", 14, 4, "SITL recorded votes (Mexico weekly)"),
    # Mexico's state congresses (12 October 2026, tools/mxs_collect.py, a
    # step of the Mexico weekly). mxs_reads is re-stamped for every state
    # each run, read or not; mxs_items only when a listing names an item
    # again (each reader re-lists from 30 days back), so both move each
    # fortnight while any state congress sits.
    ("mxs_reads", "last_seen", 14, 4, "state congress reads, one row per state (Mexico weekly)"),
    ("mxs_items", "last_seen", 14, 31, "state congress items, from each readable state's listing or its official gazette (Mexico weekly)"),
    # Argentina (9 October 2026). Both rosters are re-read whole every run,
    # and the Diputados register is re-read from 45 days back, so members and
    # expedientes move every week, recess included (HCDN publishes a Tramite
    # Parlamentario through the summer recess too). Senate actas are new rows
    # only, and the Senate sits in bursts (no acta between 24 September and
    # 9 October 2026; none in January): a month plus a month's grace.
    ("ar_members", "last_seen", 7, 4, "Congress members, both chambers (Argentina weekly)"),
    ("ar_bills", "last_seen", 7, 4, "Diputados register and Senate expedientes (Argentina weekly)"),
    ("ar_divisions", "last_seen", 31, 31, "Senate roll calls (Argentina weekly)"),
    ("ar_news", "last_seen", 7, 4, "Congress headlines from Parlamentario.com (Argentina weekly)"),
    # Argentina's provincial layer (tools/ar_regions.py, 13 October 2026), a
    # step of the Argentina weekly. MEASURED which re-stamp: arp_reads is
    # stamped for every source on every run (failures included, with their
    # status); arp_laws.last_seen for every law in SAIJ's newest 200 rows
    # (about two months of laws) and arp_bills.last_seen for every expediente
    # the eight lists still show (CABA re-lists four months), so all move weekly.
    ("arp_reads", "last_seen", 7, 4, "Argentine provincial layer, sources read (Argentina weekly)"),
    ("arp_laws", "last_seen", 7, 4, "Argentine provincial laws, SAIJ and normas.gba (Argentina weekly)"),
    ("arp_bills", "last_seen", 7, 4, "Argentine provincial legislatures' bills (Argentina weekly)"),
    # Colombia (9 October 2026). MEASURED which re-stamp: both chambers'
    # registers, the Cámara attendance file and the Senate roll-call file are
    # each re-read whole every run and upserted, so all three move every week,
    # recess included. co_divisions moving means only that the Senate's file
    # still answers: its newest roll call is 25 September 2024 (see
    # docs/colombia-scope.md). co_attendance and co_votes carry no sighting
    # column.
    ("co_bills", "last_seen", 7, 4, "Cámara and Senate bill registers (Colombia weekly)"),
    ("co_members", "last_seen", 7, 4, "Cámara attendance roster and Senate roll-call names (Colombia weekly)"),
    ("co_divisions", "last_seen", 7, 4, "Senate roll calls: open data to 2024-09-25, then the Gaceta's plenary actas, months late (Colombia weekly)"),
    # X8/CO4 (10 October 2026): the exhortations file is re-read whole and
    # every row re-stamped each run (tools/co_courts.py).
    ("co_rulings", "last_seen", 7, 4, "Corte Constitucional exhortations, datos.gov.co (Colombia weekly)"),
    # Bolivia (9 October 2026). MEASURED which re-stamp: both chambers' member
    # lists, the current legislative year's Diputados bills and every Senado
    # stage list are re-read whole every run, so members and bills move every
    # week, recess included. bo_bill_changes is new rows only and carries no
    # sighting column. There are no vote tables: none is published.
    ("bo_members", "last_seen", 7, 4, "Diputados and Senado members (Bolivia weekly)"),
    ("bo_bills", "last_seen", 7, 4, "Proyectos de ley, both chambers (Bolivia weekly)"),
    # BO4 (10 October 2026): the newest three pages of each chamber's
    # questions are re-read and re-stamped every run (tools/bo_questions.py).
    ("bo_questions", "last_seen", 7, 4, "Written questions, both chambers (Bolivia weekly)"),
    # Panama (9 October 2026). MEASURED which re-stamp: the deputies list and
    # every segLegis bill row are re-read whole every run, so both move every
    # week. The orden del dia list (its 25 newest documents) is re-read and
    # re-stamped every run too, so it moves in recess as well.
    ("pa_members", "last_seen", 7, 4, "Asamblea deputies (Panama weekly)"),
    ("pa_bills", "last_seen", 7, 4, "Asamblea bills, segLegis (Panama weekly)"),
    ("pa_agenda", "last_seen", 7, 4, "Asamblea orden del dia (Panama weekly)"),
    # Every run re-reads the actas of the month under the newest stored one
    # and restamps them (tools/pa_tallies.py, 20 October 2026).
    ("pa_tallies", "last_seen", 7, 4, "Plenary vote tallies from the actas, Legispan (Panama weekly)"),
    # Honduras (9 October 2026). MEASURED which re-stamp: the deputies, the
    # sessions list and the four "recent expedientes" lists are re-read whole
    # every run, so all three move every week; press releases arrive at about 150 a month. Agenda
    # items move only when a session is new or within the three-week re-read,
    # and the Congreso's ordinary sessions end on 31 October (extendable):
    # a month plus two months' grace covers the recess. La Gaceta's current
    # and previous month are re-read every run.
    ("hn_members", "last_seen", 7, 4, "Congreso Nacional deputies (Honduras weekly)"),
    ("hn_bills", "last_seen", 7, 4, "Congreso Nacional expedientes (Honduras weekly)"),
    ("hn_news", "last_seen", 7, 4, "Congreso Nacional press releases (Honduras weekly)"),
    ("hn_gazette", "last_seen", 7, 4, "La Gaceta issues (Honduras weekly)"),
    ("hn_sessions", "last_seen", 7, 4, "Congreso Nacional sessions list (Honduras weekly)"),
    ("hn_agenda_items", "last_seen", 31, 62, "Congreso Nacional session agendas (Honduras weekly)"),
    # Uruguay (9 October 2026). MEASURED which re-stamp: the roll, the
    # pedidos de informes and the Diario index are re-read whole every run,
    # so all three move every week. Laws move only when IMPO has a new one
    # (about two a week, fewer in the January recess): a month plus a month.
    ("uy_members", "last_seen", 7, 4, "Cámara de Representantes roll (Uruguay weekly)"),
    ("uy_questions", "last_seen", 7, 4, "Pedidos de informes (Uruguay weekly)"),
    ("uy_sittings", "last_seen", 7, 4, "Diario de Sesiones index (Uruguay weekly)"),
    ("uy_laws", "last_seen", 31, 31, "Laws promulgated, from IMPO (Uruguay weekly)"),
    # Decrees asked of IMPO (20 October 2026, src/secondary_leg_sources/uy.py):
    # every run asks at least the three numbers past the newest decree and
    # re-stamps them, so the table moves every week the step runs.
    ("uy_decrees", "last_seen", 7, 4, "Decrees asked of IMPO (Uruguay weekly, secondary legislation)"),
    # Venezuela (10 October 2026). MEASURED: every run re-stamps each item the
    # list pages show back to a week before the newest stored, so the table
    # moves every month even when nothing is on our ground.
    ("ve_news", "last_seen", 31, 7, "Asamblea Nacional Legislativa news (Latam monthly)"),
    # Canada's provinces (3 October 2026). MEASURED which re-stamp, writer by
    # writer: Alberta, BC and Newfoundland upsert their whole roster on every
    # run (Quebec's when a week old, and prov-weekly re-reads it weekly), and
    # Alberta, BC, Manitoba and Quebec re-store every bill on the session's
    # listing on every run, recess included -- so these two move every week.
    # The watch is per TABLE, not per province: one province dying shows as
    # its own failed step (and the failure alert), not here.
    ("prov_members", "last_seen", 7, 4, "provincial rosters (Provinces weekly)"),
    ("prov_bills", "last_seen", 7, 4, "provincial bills, from each session's listing (Provinces weekly)"),
]

# What was said and asked in the chamber, new country editions (parity layer
# 5, 10 October 2026; tools/<cc>_chamber.py, src/chamber_store.py). MEASURED
# which re-stamp: every run lists the last three weeks of reports and
# re-stamps each one it lists in <cc>_record_reads, read again or not, so the
# table moves every run while the chamber sits and for three weeks after.
# Swiss sessions are three weeks a quarter (2 October to 30 November 2026 is
# 59 days) and the Dutch, Polish and Austrian summer recesses run about ten
# weeks, so a month plus a month's grace, the Irish rule. The speeches and
# questions themselves are rows on our ground only (ONCE_EVER below).
from src import chamber_store as _chamber  # noqa: E402

# Member intelligence (11 October 2026, tools/member_intel.py): committees,
# cross-party groups and registers of interests for BR, NL, CH, PL, FR, IT and
# AT, a step of each of those weeklies before the profiles. mi_runs is
# stamped by every source read in full, whatever the parliament did, so it
# moves every week; the newest stamp over all seven is what this watches. Each
# source's own stamp is in mi_runs (cc, source, last_seen) and the weekly log's
# "member-intel <cc>:" line says what it read.
# Germany joined on 16 October 2026 (branch de-ca-gaps): the Bundestag's
# committee seats, a step of the Germany weekly.
# Parity package 6 (21 October 2026): the constitutional and supreme courts
# of sixteen more editions (tools/country_courts.py, src/court_sources/).
# Each weekly run re-reads a four-week window (or, for Slovakia, the whole
# year's register, and for Hungary, Ireland and Mexico the source's whole
# list) and re-stamps every row it sees, so a live run moves last_seen
# whenever the court decided anything in the last four weeks. Courts with
# long recesses or few decisions (Austria, Poland, Slovakia) get a month.
FEEDS += [("{0}_rulings".format(cc), "last_seen", days, 4,
           "{0} rulings, tools/country_courts.py ({1})".format(court, weekly))
          for cc, days, court, weekly in (
              ("fr", 14, "Conseil constitutionnel", "France weekly"),
              ("es", 14, "Tribunal Constitucional", "Spain weekly"),
              ("it", 7, "Corte costituzionale", "Italy weekly"),
              ("nl", 7, "Hoge Raad", "Netherlands weekly"),
              ("be", 14, "Cour constitutionnelle", "Belgium weekly"),
              ("at", 31, "Verfassungsgerichtshof", "Austria weekly"),
              # Germany (22 December 2026): only NEW decisions are written,
              # and the Court publishes some most weeks; a month for recess.
              ("de", 31, "Bundesverfassungsgericht", "Germany weekly"),
              ("ch", 7, "Bundesgericht", "Switzerland weekly"),
              # Poland 92 (5 December 2026): the Tribunal published no
              # judgment from 22 September to 5 December; the reader was
              # checked live that day (12 judgments parsed on page 1).
              ("pl", 92, "Trybunał Konstytucyjny", "Poland weekly"),
              ("sk", 31, "Ústavný súd", "Slovakia weekly"),
              ("hr", 14, "Ustavni sud", "Croatia weekly"),
              ("hu", 7, "Alkotmánybíróság", "Hungary weekly"),
              ("ie", 14, "Supreme Court and Court of Appeal", "Ireland weekly"),
              ("br", 7, "Supremo Tribunal Federal", "Brazil weekly"),
              ("ar", 14, "Corte Suprema", "Argentina weekly"),
              ("mx", 21, "Suprema Corte", "Mexico weekly, fortnightly"))]
FEEDS += [("mi_runs", "last_seen", 7, 4,
           "member intelligence: committees, groups, interests (BR NL CH PL FR IT AT DE weeklies)")]

# France's HATVP declarations of interests (11 October 2026, tools/fr_hatvp.py,
# src/fr_hatvp.py), a step of the France weekly: at most every four weeks it
# asks whether declarations.xml changed (a conditional request) and stamps
# mi_downloads.last_seen whether it changed or not, so the stamp moves every
# four weeks; a month plus a fortnight's grace. Its rows are mi_interests
# (source 'fr-hatvp'), whose mi_runs stamp moves only when the file changed.
FEEDS += [("mi_downloads", "last_seen", 31, 14,
           "France: HATVP declarations of interests checked (FR weekly, monthly step)")]

# Length of service (11 October 2026, tools/member_service.py): every period
# each member has sat, for 18 countries, a step of each weekly before the
# profiles. Sources read weekly (CH, NL and the six store-only countries)
# stamp ms_runs every week; the rest are re-read every four weeks
# (src/member_service.STALE_DAYS), each with its own stamp in ms_runs (cc,
# source, last_seen). The newest stamp over all of them is what this watches.
FEEDS += [("ms_runs", "last_seen", 7, 4,
           "length of service: members' periods and dated groups (18 country weeklies)")]
# Attendance (11 October 2026, tools/country_attendance.py, src/attendance.py):
# committee and plenary attendance for BR, FR, CL, NL and CO, and (from the
# same day, branch pt-attendance) Portugal's plenary roll, a step of each of
# those weeklies before the profiles. att_runs is stamped by every source read,
# whatever the parliament did, so it moves every week; the newest stamp over
# the six is what this watches, and the weekly log's "attendance <cc>:" line
# says what each read.
FEEDS += [("att_runs", "last_seen", 7, 4,
           "attendance: committee and plenary sittings (BR FR CL NL CO PT weeklies)")]

FEEDS += [("{0}_record_reads".format(cc), "last_seen", 31, 31,
           "{0} chamber reports and question batches read ({0} weekly)".format(cc.upper()))
          for cc in _chamber.COUNTRIES]

# Which feeds each pipeline is responsible for. This drives the check
# that actually catches a CLOBBER: a pipeline that ran yesterday whose
# data is weeks old did not fail -- it succeeded and its work was thrown
# away, or it stored nothing while reporting success. That is exactly
# what happened to the UPR monthly on 2026-09-03: green run, 1,218
# recommendations harvested, and a store 19 days stale afterwards.
# Feeds a human has confirmed are legitimately empty, and why. Keep it short:
# every entry here is an alert somebody decided not to hear.
ALLOWED_EMPTY = {
    # de_documents is filled by tools/de_documents.py --mode WINDOW, which
    # sweeps /drucksache by date and body-matches. The Germany weekly runs
    # --mode TERMS, which drives /vorgang from the tier-1 German terms and
    # writes de_vorgaenge only. So this table is empty because of a mode
    # choice, not a broken collector, and the day someone adds a window step
    # to de-weekly.yml this entry must come straight back out.
    "de_documents": "the weekly runs --mode terms, which writes Vorgänge "
                    "only; --mode window is what fills this table",
}

# Write-once feeds belonging to a pipeline that is deliberately stopped: an
# empty table there is the pause, not a wipe.
PAUSED_TABLES = {"un_votes", "un_documents", "un_calendar"}


PIPELINE_FEEDS = {
    "UN people weekly": ["un_missions", "un_diplomats", "un_people"],
    "Holyrood weekly": ["sp_items", "sp_divisions", "sp_members",
                        "sp_events", "sp_bills", "sp_committees"],
    "Senedd weekly": ["sd_items", "sd_divisions", "sd_members",
                      "member_aliases", "sd_events", "sd_bills",
                      "sd_committees"],
    "NI Assembly weekly": ["ni_items", "ni_divisions", "ni_members",
                           "ni_committees"],
    # eu_judgments is deliberately ABSENT, for the same reason the German
    # once-ever tables are: PIPELINE_FEEDS drives the CLOBBER check -- a
    # pipeline that ran but whose data is stale -- and a table written once
    # per item cannot pass it during a quiet month. Listed here it reported
    # "LOST WORK" for eleven days while nothing was lost and the Strasbourg
    # court had simply not ruled on our issues since 16 July.
    "EU weekly": ["eu_agenda", "eu_texts", "eu_pqs", "eu_cmte_docs",
                  "eu_ecis", "eu_consultations", "eu_meps",
                  "eu_cmte_meetings"],
    # de_vorgaenge only: PIPELINE_FEEDS drives the CLOBBER check (a pipeline
    # that ran but whose data is stale), and the other three German tables
    # legitimately never move -- the Bundestag takes recorded votes in
    # bursts, so listing them here would cry clobber every quiet month.
    "Germany weekly": ["de_vorgaenge", "de_agenda", "de_petitions",
                       "de_petition_snapshots", "de_petition_lists", "de_judgments",
                       "de_amendments", "de_committee_reports"],
    "UPR monthly": ["upr_recommendations"],
    # "EU day sweep" is deliberately absent. PIPELINE_FEEDS drives the clobber
    # check -- a pipeline that ran but whose data is stale -- and the EP sits in
    # blocks with weeks of recess between them, so its feeds age legitimately
    # and every recess would raise a false alarm. Its heartbeat in PIPELINES is
    # the honest signal: the workflow runs nightly even when nothing sat.
    "Member profiles": ["dv_post", "dv_contact"],
    "Day sweep": ["sweep_log"],
    # The three that move every run whatever Parliament did; petitions and
    # the Gazette can legitimately be quiet, which would cry clobber.
    "Canada weekly": ["ca_divisions", "ca_bills", "ca_members"],
    # Divisions are left out: new rows only, so a recess week cannot move them.
    "US weekly": ["us_bills", "us_members", "us_schedule_weeks", "us_schedule",
                  "us_fr_documents", "us_court_cases", "us_record_days"],
    # Divisions left out for the same reason as the US: a recess week cannot move them.
    "Australia weekly": ["au_bills", "au_members"],
    # All three are re-read whole and re-stamped every run (see FEEDS).
    # ie_windows and ie_schedule_days move every run too (see FEEDS); the
    # questions, speeches and schedule lines do not in a recess.
    "Ireland weekly": ["ie_members", "ie_bills", "ie_divisions", "ie_windows", "ie_schedule_days"],
    # Divisions left out for the same reason: a recess week cannot move them
    # (Land votes, atl_votes, too: they move only when a Landtag decides).
    "Austria weekly": ["at_items", "at_members", "atl_items"],
    # Re-read whole every run; votes are left out for the US's reason.
    "Netherlands weekly": ["nl_members", "nl_fracties"],
    "Poland weekly": ["pl_processes", "pl_members", "plr_reads"],
    # The feed's issues, and the W-API's members, papers and sitting days
    # (re-read whole every run since 20 October 2026).
    "Hungary weekly": ["hu_gazette_issues", "hu_members", "hu_papers", "hu_sittings"],
    # Divisions left out for the same reason as the US: a recess week cannot move them.
    "Italy weekly": ["it_bills", "it_members"],
    # The two Swiss tables re-read whole every run; divisions move only in session.
    "Switzerland weekly": ["ch_members", "ch_sessions"],
    # Divisions left out for the same reason as the US: a recess week cannot move them.
    "Belgium weekly": ["be_dossiers", "be_members"],
    # Divisions left out for the same reason as the US: a recess week cannot move them.
    "France weekly": ["fr_dossiers", "fr_members"],
    # All three are re-stamped on every run (the whole legislature is re-read).
    "Portugal weekly": ["pt_initiatives", "pt_divisions", "pt_members"],
    # Every Slovak list is re-read whole and re-stamped each run.
    "Slovakia weekly": ["sk_bills", "sk_members", "sk_divisions"],
    # Votes left out: new rows only, so a recess week cannot move them.
    "Croatia weekly": ["hr_items", "hr_members"],
    # Divisions left out as for the US: a recess (or a dissolution) cannot move them.
    "Spain weekly": ["es_initiatives", "es_members", "esr_reads", "esr_bills"],
    # Members only: bills and divisions are re-stamped from the current
    # year's votes, and in January the new year holds none, so a clean run
    # cannot move them until Congress returns in February.
    "Brazil weekly": ["br_members"],
    # Divisions left out for the same reason as the US.
    "Chile weekly": ["cl_bills", "cl_members"],
    # Sessions and votes left out: a recess week cannot move them.
    "Dominican Republic weekly": ["do_bills", "do_members"],
    # Only the roster is re-read whole; a recess week cannot move the rest.
    "El Salvador weekly": ["sv_members"],
    # Votes left out for the same reason as the US: a recess week cannot move them.
    "Peru weekly": ["pe_bills", "pe_members"],
    # All three re-stamp every run (see FEEDS).
    "Ecuador weekly": ["ec_divisions", "ec_members", "ec_roster"],
    # Divisions left out as for the US: a recess cannot move them.
    "Guatemala weekly": ["gt_initiatives", "gt_members", "gt_sessions"],
    "Mexico weekly": ["mx_members", "mx_iniciativas", "mx_divisions"],
    # Divisions left out for the same reason as the US: a recess week cannot move them.
    "Argentina weekly": ["ar_bills", "ar_members", "arp_reads", "arp_bills"],
    "Colombia weekly": ["co_bills", "co_members"],
    "Bolivia weekly": ["bo_bills", "bo_members"],
    # All three are re-read whole each run; the orden del dia list is too,
    # whether or not a sitting added a document.
    "Panama weekly": ["pa_bills", "pa_members", "pa_agenda"],
    # Agenda items left out as for US divisions: a recess cannot move them.
    "Honduras weekly": ["hn_members", "hn_bills", "hn_gazette", "hn_sessions"],
    # Laws left out: new rows only, so a quiet week cannot move them.
    "Uruguay weekly": ["uy_members", "uy_questions", "uy_sittings"],
    "Latam monthly": ["ve_news"],
    # The two provincial tables re-stamped on every run; prov_divisions is
    # write-once in practice (ONCE_EVER) and cannot support this check.
    "Provinces weekly": ["prov_members", "prov_bills"],
}

# A pipeline that has never run yet: its tables exist (db.init_db creates
# every table in db.TABLES) but are empty, and an empty watched table is a
# fault -- except here, and only until the pipeline's first heartbeat. The
# excuse expires by itself: once source_runs holds the pipeline, an empty
# table is OVERDUE again, so this entry can never hide a later wipe.
AWAITING_FIRST_RUN = {
    "UN people weekly": (("un_missions", "un_diplomats", "un_people"),
                         "built 18 December 2026; its tables fill on its first run"),
    "Ireland weekly": (("ie_members", "ie_bills", "ie_divisions"),
                       "scheduled 9 October 2026; its tables fill on its first run"),
    "US weekly": (("us_bills", "us_members", "us_divisions"),
                  "scheduled 9 October 2026; its tables fill on its first run"),
    "Australia weekly": (("au_members", "au_bills", "au_divisions"),
                         "scheduled 9 October 2026; its tables fill on its first run"),
    "Austria weekly": (("at_items", "at_members", "at_divisions"),
                       "scheduled 9 October 2026; its tables fill on its first run"),
    "Netherlands weekly": (("nl_members", "nl_fracties", "nl_divisions", "nl_zaken"),
                           "scheduled 9 October 2026; its tables fill on its first run"),
    "Poland weekly": (("pl_members", "pl_processes", "pl_divisions", "pl_prints"),
                      "scheduled 9 October 2026; its tables fill on its first run"),
    "Hungary weekly": (("hu_gazette_issues", "hu_gazette_entries"),
                       "scheduled 10 October 2026; its tables fill on its first run"),
    "Italy weekly": (("it_members", "it_bills", "it_divisions"),
                     "scheduled 9 October 2026; its tables fill on its first run"),
    "Switzerland weekly": (("ch_members", "ch_sessions", "ch_businesses", "ch_divisions"),
                           "scheduled 9 October 2026; its tables fill on its first run"),
    "Belgium weekly": (("be_members", "be_dossiers", "be_divisions"),
                       "scheduled 9 October 2026; its tables fill on its first run"),
    "France weekly": (("fr_dossiers", "fr_members", "fr_divisions"),
                      "scheduled 9 October 2026; its tables fill on its first run"),
    "Portugal weekly": (("pt_members", "pt_initiatives", "pt_divisions", "pt_rulings"),
                        "scheduled 9 October 2026; its tables fill on its first run"),
    "Slovakia weekly": (("sk_members", "sk_bills", "sk_divisions", "sk_interpellations"),
                        "scheduled 9 October 2026; its tables fill on its first run"),
    "Croatia weekly": (("hr_members", "hr_items", "hr_divisions"),
                       "scheduled 9 October 2026; its tables fill on its first run"),
    "Spain weekly": (("es_members", "es_initiatives", "es_divisions"),
                     "scheduled 9 October 2026; its tables fill on its first run"),
    "Brazil weekly": (("br_members", "br_bills", "br_divisions"),
                      "scheduled 9 October 2026; its tables fill on its first run"),
    "Chile weekly": (("cl_members", "cl_bills", "cl_divisions"),
                     "written 9 October 2026; its tables fill on its first run"),
    "Dominican Republic weekly": (("do_bills", "do_members", "do_sessions", "do_divisions"),
                                  "scheduled 9 October 2026; its tables fill on its first run"),
    "El Salvador weekly": (("sv_members", "sv_divisions", "sv_dictamenes", "sv_sessions", "sv_piezas"),
                           "scheduled 9 October 2026; its tables fill on its first run"),
    "Peru weekly": (("pe_members", "pe_bills", "pe_divisions", "pe_rulings", "pe_regional_norms",
                     "pe_questions"),
                    "scheduled 9 October 2026; its tables fill on its first run"),
    "Ecuador weekly": (("ec_members", "ec_roster", "ec_divisions", "ec_rulings"),
                       "scheduled 9 October 2026; its tables fill on its first run"),
    "Guatemala weekly": (("gt_members", "gt_initiatives", "gt_sessions", "gt_divisions"),
                         "scheduled 9 October 2026; its tables fill on its first run"),
    "Mexico weekly": (("mx_members", "mx_iniciativas", "mx_divisions"),
                      "written 9 October 2026; its tables fill on its first run"),
    "Argentina weekly": (("ar_members", "ar_bills", "ar_divisions"),
                         "scheduled 9 October 2026; its tables fill on its first run"),
    "Colombia weekly": (("co_bills", "co_members", "co_divisions", "co_rulings"),
                        "scheduled 9 October 2026; its tables fill on its first run"),
    "Bolivia weekly": (("bo_members", "bo_bills", "bo_questions"),
                       "scheduled 9 October 2026; its tables fill on its first run"),
    "Panama weekly": (("pa_members", "pa_bills", "pa_agenda"),
                      "scheduled 10 October 2026; its tables fill on its first run"),
    "Honduras weekly": (("hn_members", "hn_bills", "hn_news", "hn_gazette", "hn_sessions",
                         "hn_agenda_items"),
                        "scheduled 9 October 2026; its tables fill on its first run"),
    "Uruguay weekly": (("uy_members", "uy_questions", "uy_sittings", "uy_laws",
                        "uy_diario_votes"),
                       "scheduled 9 October 2026; its tables fill on its first run"),
    "Latam monthly": (("ve_news", "nic_gazette_items"),
                      "scheduled 10 October 2026; its table fills on its first run"),
    "Provinces weekly": (("prov_members", "prov_bills", "prov_divisions", "prov_sittings"),
                         "scheduled 3 October 2026; its tables fill on its first run"),
    # A STEP heartbeat, as "Provinces speeches" below: tools/us_schedule.py
    # stamps "US schedule" at the end of every stored run. Keyed on the step,
    # not on "US weekly", whose heartbeat already exists and would leave
    # these new tables crying wipe until the step first ran.
    # A STEP heartbeat: tools/au_schedule.py stamps "AU week ahead" after
    # every run that read the Register's list.
    # A STEP heartbeat: tools/au_debates.py stamps "AU debates" after every
    # run with no gap.
    "AU debates": (("au_speeches", "au_debate_days"),
                   "debates step added to Australia weekly 9 October 2026; its tables "
                   "fill on the step's first run"),
    "AU week ahead": (("au_instruments", "au_sitting_days", "au_parliaments"),
                      "week-ahead step added to Australia weekly 9 October 2026; its "
                      "tables fill on the step's first run"),
    "US schedule": (("us_schedule", "us_meetings", "us_schedule_weeks"),
                    "week-ahead step added to US weekly 9 October 2026; its tables "
                    "fill on the step's first run"),
    # A STEP heartbeat, not a workflow's: tools/prov_speeches.py stamps
    # "Provinces speeches" into source_runs at the end of every stored run.
    # Keyed on the workflow it would have expired at the first vote backfill
    # dispatch, which runs no speeches step, and the empty speech tables
    # would have cried wipe until the next Wednesday. Once the step has run,
    # an empty table here is a wipe again.
    # STEP heartbeats, as for Provinces speeches: tools/us_federal_register.py
    # and tools/us_courts.py stamp their own source_runs rows, so the new US
    # tables are excused only until their own step has run once -- the US
    # weekly itself had run before they existed.
    "US Federal Register": (("us_fr_documents",),
                            "executive actions added to US weekly 9 October 2026; "
                            "the table fills on the step's first run"),
    # tools/us_states_direct.py stamps "US states direct" after every run.
    "US states direct": (("uss_bill_sources",),
                         "LegiScan and the KS, CA and TX feeds added to US weekly 13 October "
                         "2026; the table fills on the step's first run"),
    # tools/us_states_routes.py stamps "US states routes" after every run.
    "US states routes": (("uss_bill_sources",),
                         "the PA, MO and AR routes added to US weekly 13 October 2026; "
                         "the table fills on the step's first run"),
    # tools/us_states_github.py stamps "US states GitHub" after every run
    # (GitHub's runners only: inline on GitHub's US weekly, or the half the
    # Mini asks GitHub for; 13 October 2026).
    "US states GitHub": (("uss_bill_sources",),
                         "the NJ, MA and MI GitHub-side step added to US weekly 13 October "
                         "2026; the table fills on the step's first run"),
    # tools/us_states.py stamps "US states" at the end of every stored run.
    "US states": (("uss_sessions", "uss_people", "uss_bills", "uss_votes"),
                  "state legislatures added to US weekly 9 October 2026; "
                  "their tables fill on the step's first run"),
    # STEP heartbeat: tools/mxs_collect.py stamps "MX states" after every
    # stored run, so the state tables are excused only until then.
    "MX states": (("mxs_items", "mxs_reads"),
                  "state congresses added to Mexico weekly 12 October 2026; "
                  "their tables fill on the step's first run"),
    "US Supreme Court": (("us_court_cases", "us_court_orders"),
                         "Supreme Court added to US weekly 9 October 2026; "
                         "its tables fill on the step's first run"),
    # STEP heartbeat: tools/us_record.py stamps "US record" after a run
    # with no gap, so its tables are excused only until then.
    "US record": (("us_record_days", "us_record_speeches", "us_record_bills"),
                  "Congressional Record step added to US weekly 9 October 2026; its "
                  "tables fill on the step's first run"),
    # STEP heartbeats for Ireland's phase 2 (9 October 2026): each of
    # tools/ie_schedule.py, ie_questions.py and ie_debates.py stamps its own
    # source_runs row ('IE schedule' after every stored run, the other two
    # after a run with no gap), because the Ireland weekly had its heartbeat
    # before these tables existed.
    "IE schedule": (("ie_schedule", "ie_schedule_days"),
                    "week-ahead step added to Ireland weekly 9 October 2026; its tables "
                    "fill on the step's first run"),
    # ie_windows too: the question and debate weeks are written only by
    # these steps, which first ran after the 9 October weekly (11 October).
    "IE questions": (("ie_questions", "ie_windows"),
                     "questions step added to Ireland weekly 9 October 2026; its tables "
                     "fill on the step's first run"),
    "IE debates": (("ie_speeches",),
                   "debates step added to Ireland weekly 9 October 2026; the table "
                   "fills on the step's first run"),
    # STEP heartbeats for the parity phases of 10 October 2026: each step
    # stamps its own source_runs row after a stored run, because the weekly
    # it belongs to had its heartbeat before these tables existed.
    # tools/nl_eerstekamer.py (NL4) stamps "NL Eerste Kamer"; tools/fr_senat.py
    # (FR5) stamps "FR Senat" after it has read the dump into the store.
    "NL Eerste Kamer": (("nl_ek_divisions", "nl_ek_bills"),
                        "Eerste Kamer step (NL4) added to Netherlands weekly 10 October "
                        "2026; its tables fill on the step's first run"),
    "FR Senat": (("fr_senat_dossiers",),
                 "Senat step (FR5) added to France weekly 10 October 2026; the table "
                 "fills on the step's first run"),
    "Provinces speeches": (("prov_speeches", "prov_speech_sittings"),
                           "Hansard speeches step added to Provinces weekly 2 October 2026; "
                           "its tables fill on the step's first run"),
}
# STEP heartbeats for the chamber collectors (parity layer 5): each
# tools/<cc>_chamber.py stamps '<CC> chamber' after a run with no gap, and its
# first run reads from 1 September 2026 so the tables do not start empty.
AWAITING_FIRST_RUN.update({
    _chamber.heartbeat(cc): (_chamber.tables(cc),
                             "chamber step (speeches and questions) added to the {0} weekly "
                             "{1}; its tables fill on the step's first run"
                             .format(cc.upper(), "11 October 2026" if cc in ("hr", "sk")
                                     else "21 October 2026" if cc in ("it", "ar", "hu")
                                     else "23 October 2026" if cc == "mx"
                                     else "13 November 2026" if cc == "do"
                                     else "19 November 2026" if cc == "gt"
                                     else "10 December 2026" if cc == "pe"
                                     else "10 October 2026"))
    for cc in _chamber.COUNTRIES})

# Tables carrying a sighting column that are DELIBERATELY not watched,
# each with its reason. The structural test allows only what is declared
# here, so a new source cannot arrive unwatched AND unexplained -- which
# is exactly how EU weekly stayed off the failure alert from the day it
# was written, and how Member profiles was missing from this file.
EXEMPT = {
    # 13 December 2026 (thread "Fill all remaining UK gaps"): written once per
    # meeting, question or amendment; a quiet week (recess) adds nothing, so a
    # date check would cry wolf. la_members above is the London heartbeat.
    "la_speeches": "London Assembly Members' words on our ground from meeting transcripts, published with a "
                   "later meeting's papers; recess weeks add none (la_members is the heartbeat)",
    "la_items": "London Assembly written answers, one row per question when a Mayor's Question Time report is "
                "published; recess weeks add none (la_members is the heartbeat)",
    "la_divisions": "London Assembly plenary votes, one row per vote read from published minutes; weeks "
                    "without a plenary add none (la_members is the heartbeat)",
    "bo_divisions": "rolls called aloud in the Bolivian Diputados, read with the monthly Redactor (tools/bo_chamber.py); "
                    "months pass with none, so an old last_seen is not a fault",
    "uy_named_divisions": "the few votes the Uruguayan Cámara called by name, read with its Diario (tools/uy_diario.py); "
                          "years pass with none, so an old last_seen is not a fault",
    "hn_divisions": "the Honduran Congreso's voting board of 2012 and 2013, read once from archived copies "
                    "(tools/hn_votes.py); nothing later was ever published",
    "hn_att_sittings": "the Honduran Congreso's conference reports of 2012 to 2018 (who logged in), read once "
                       "from archived copies (tools/hn_attendance.py); nothing later was ever published",
    "la_votes": "members' names on London Assembly votes, written with their la_divisions row",
    "uk_council_meetings": "UK council meetings read by tools/uk_councils_pull.py, one row per meeting; "
                           "holiday weeks add none (the UK councils heartbeat is the pipeline's own)",
    "uk_council_moments": "passages of UK council minutes on our ground, written once per meeting read; "
                          "weeks pass with none, so an old last_seen is not a fault",
    "uk_court_rulings": "Scottish and NI court rulings and employment tribunal decisions, one row per decision, "
                        "written once when the Sunday pull (tools/uk_courts.py, tools/uk_tribunals.py, tools/ni_tribunals.py, tools/uk_tra.py, tools/uk_pfd.py, tools/uk_judiciary.py) first lists it; "
                        "a week without a published decision adds none",
    "ni_marshalled": "Stormont Marshalled Lists of Amendments, one row per amendment, written once when a list "
                     "is published (ni-weekly); weeks without a Bill's amending stage add none",
    # 11 December 2026 (src/votes_set_aside.py): nothing reads a source into it.
    "prov_divisions_set_aside": "Prince Edward Island's leftover halves of page-split divisions, moved out of the "
                                "live table by hand (jobs/votes-set-aside.sh) and kept; their dates are those of "
                                "the stored rows",
    "pe_divisions_set_aside": "Peru's vote records of 2017 stored twice, the totals-only copies moved out of the live "
                              "table by hand (jobs/votes-set-aside.sh) and kept; their dates are those of the stored rows",
    "pe_votes_sheets": "Peru's votes of 2011 stored whole from a sheet read by eye (jobs/pe-votes-correct.sh), one line "
                       "per vote with the record as it stood; no source writes it",
    "pe_votes_corrections": "Peru's listed vote positions put right from the sheet by hand (jobs/pe-votes-correct.sh), "
                            "one line per change with what stood before; no source writes it",
    "ch_canton_divisions_set_aside": "Bern's votes stored more than once, moved out of the live table by hand "
                                     "(jobs/votes-set-aside.sh) and kept; their dates are those of the stored rows",
    # 25 December 2026: bill articles for Italian votes, read by hand on the
    # Mini (jobs/it-article-texts-backfill.sh, ON_DEMAND "Italy article texts").
    "it_bill_articles": "the articles of the Senate's bill prints that Italian votes name "
                        "(tools/it_article_texts.py), a by-hand read on the Mac Mini; a print "
                        "is read once, so no staleness to watch",
    "it_article_votes": "which article each Italian vote names and the print it is read from "
                        "(tools/it_article_texts.py), a by-hand link on the Mac Mini; no cadence",
    # 25 November 2026: past state legislators, read by hand on the Mini
    # (jobs/us-states-voter-link-backfill.sh, ON_DEMAND "US states voter links").
    "uss_people_past": "past state legislators from Open States' people repository "
                       "(tools/us_states_past_people.py), a by-hand link of older positions "
                       "on the Mac Mini; no cadence, so no staleness to watch",
    # 25 November 2026: the Mexican Senate's roll calls from SIL, read by hand
    # on the Mini (jobs/mx-senate-backfill.sh, ON_DEMAND "Mexico Senate backfill").
    "mx_sen_members": "senators named in the Senate's roll calls on Gobernación's SIL "
                      "(tools/mx_senate.py), a by-hand history backfill on the Mac Mini; "
                      "last_seen is the latest vote's date, quiet between runs by design",
    # 29 October 2026: the Ministère de l'Intérieur's final results by
    # circonscription, read once per election; fr_seat_events, re-stamped
    # weekly, is watched.
    "fr_seat_results": "the Ministry's results by circonscription and candidate, 2017-2024, read once per election "
                       "(tools/pull_fr_seat_results.py); final, quiet between elections",
    "fr_seat_totals": "the Ministry's registered, voters and votes cast by circonscription, read with "
                      "fr_seat_results; quiet between elections",
    # 29 October 2026: the BFS's Nationalrat and Ständerat results by canton,
    # read once per election; ch_seat_events, re-stamped weekly, is watched.
    "ch_seat_parties": "the BFS's Nationalrat seats and party strength by canton, 1991-2023, read once per election "
                       "(tools/pull_ch_seat_results.py); quiet between elections",
    "ch_seat_results": "the BFS's 2023 Nationalrat members elected and Ständerat candidates by canton, read with "
                       "ch_seat_parties; quiet between elections",
    # 29 October 2026: the Ministero dell'Interno's 2022 results by collegio,
    # read once; it_seat_events, re-stamped weekly, is watched.
    "it_seat_results": "the Ministero dell'Interno's 2022 results by collegio uninominale and candidate, read once "
                       "per election (tools/pull_it_seat_results.py); quiet between elections",
    "it_seat_lists": "the 2022 list votes and seats by collegio, read with it_seat_results; quiet between elections",
    # 29 October 2026: the Bundeswahlleiterin's results by Wahlkreis, every
    # election since 1949, each read once; de_seat_events, re-stamped weekly, is watched.
    "de_seat_areas": "the Bundeswahlleiterin's results by Wahlkreis, read once per election "
                     "(tools/pull_de_seat_results.py); quiet between elections",
    "de_seat_results": "the Bundeswahlleiterin's first and second votes by Wahlkreis and party, read with "
                       "de_seat_areas; quiet between elections",
    "de_seat_list": "2025's list members by the Wahlkreis they stood in, read with de_seat_areas; "
                    "quiet between elections",
    # 29 October 2026: the TSE's results by state, re-read only until an
    # election's results settle; br_seat_events, re-stamped weekly, is watched.
    "br_seat_results": "the TSE's results by state and candidate, read once per election "
                       "(tools/pull_br_seat_results.py); quiet between elections",
    "br_seat_parties": "the TSE's federal-deputy votes and seats by state and party, read with "
                       "br_seat_results; quiet between elections",
    # 29 October 2026: the TSE's results, aggregated; a past year is read once
    # and the current cycle until its diplomação; br_elections, re-stamped
    # weekly, is watched.
    "br_election_results": "the TSE's results by party and candidate, read once a year after the diplomação "
                           "(tools/pull_br_elections.py); quiet between elections",
    "br_election_totals": "the TSE's turnout, blank and null votes, read with br_election_results; quiet between elections",
    # 26 October 2026, the Parliament & Government pages: reference sets the
    # Sunday pull refreshes whole each week; a quiet week adds no rows, so a
    # sighting gap is not a failure. Each run's gaps are recorded, and the
    # Data health page (src/coverage_page.py) shows each table's newest date.
    "committee_business": "Westminster committee business, refreshed whole by tools/pull_committees.py each Sunday; "
                          "a week with no new inquiry adds nothing",
    "committee_calls": "Select committees' open calls for evidence (tools/pull_calls_for_evidence.py); weeks with "
                       "no call on our issues are normal",
    "gov_departments": "UK Government departments from the Members API (tools/pull_ministers.py); changes only at "
                       "a machinery-of-government change",
    "gov_posts": "Ministerial posts from the Members API (tools/pull_ministers.py); changes only at a reshuffle, "
                 "and gone_seen records departures",
    "statements": "Ministerial statements on our issues (tools/pull_statements.py); a recess week brings none, "
                  "so no new rows is not a fault",
    "uk_sis": "Statutory instruments on our issues or under a board Act (tools/pull_sis.py); weeks with none "
              "laid are common",
    # 23 October 2026 (Chris, 'Try everything here now'): Mexico's seat changes
    # from the Gaceta's actas (tools/mx_gaceta.py). An oath, a leave or a
    # return comes every month or two (30 from October 2024 to October 2026),
    # and only the actas of the walk's ten days are re-read, so the table can
    # rightly stand still for months; the step's own health is the MX chamber
    # heartbeat and mx_record_reads.
    "mx_seat_events": "seat changes the Gaceta's actas narrate, every month or two; the "
                      "tools/mx_gaceta.py step is watched by its MX chamber heartbeat and "
                      "mx_record_reads",
    # 23 October 2026 (Chris, "backfill everyone back to 2010"): earlier
    # sessions' UK bills, written only by the by-hand history backfill
    # (tools/uk_bills_history.py), never by a scheduled job.
    "uk_bills_history": "written only by the by-hand history backfill (tools/uk_bills_history.py); "
                        "no cadence: its progress is history_backfill_progress",
    "ni_speeches": "written only by the by-hand history backfill (tools/ni_speeches.py); no "
                   "cadence: its progress is ni_speech_reads and history_backfill_progress",
    "ni_speech_reads": "the sittings tools/ni_speeches.py has read (by-hand history backfill); "
                       "no cadence",
    # 23 October 2026 (Chris, "source the data where we are short"): also
    # the Spanish weekly's questions step (es_history.py --recent), which
    # keeps only questions on our ground: a week may add none.
    "es_hist_questions": "the Spanish weekly's questions step and the by-hand history backfill "
                         "(tools/es_history.py) keep only questions on our ground; no cadence",
    "es_hist_interventions": "written only by the by-hand history backfill (tools/es_history.py); "
                             "no cadence",
    "esr_speeches": "the regional parliaments' speeches on our ground, written only by "
                    "tools/esr_chamber.py (by hand on the Mini until a weekly step is added); no cadence",
    "esr_record_reads": "the regional transcripts tools/esr_chamber.py has read; no cadence",
    "esr_questions": "the regional parliaments' questions on our ground, written by tools/esr_questions.py "
                     "(the Spanish weekly's step and its Mini backfill); a week may add none",
    "es_senators": "the Senado's senators, written only by tools/es_senado.py (the Wayback "
                   "Machine's copies of its vote files, by hand on the Mini); no cadence",
    "es_hist_reads": "what tools/es_history.py has read (by-hand history backfill); no cadence",
    "uk_committee_pubs_history": "written only by the by-hand history backfill "
                                 "(tools/uk_committees_history.py); no cadence",
    # 21 October 2026 (UK-parity package 7): read in the same W-API step as
    # hu_committees (watched); a row exists only while a committee has an
    # invitation out (3 of 28 bodies on 21 October), so a quiet week is not a stale feed.
    "hu_committee_meetings": "read in the same step as hu_committees (watched); the W-API shows a "
                             "committee's next invitation only, so a week with none is the source's horizon",
    # 20 October 2026 (branch gaps-europe): the committee agenda points come
    # with the meetings in the same eu_committees step (eu_cmte_meetings is
    # watched), and the source lists a meeting only 1-3 weeks ahead, so a
    # week with none published is not a stale feed.
    "eu_cmte_agenda": "read in the same step as eu_cmte_meetings (watched); eMeeting publishes "
                      "a meeting's points only 1-3 weeks ahead, so an empty week is the source's horizon",
    # The EP's DEA/RPS procedures already read (src/secondary_leg_sources/eu.py):
    # a cache, refreshed only when a new procedure appears; the step's health is
    # sec_leg_runs and the eu-secleg gaps rows.
    "eu_dea_seen": "a read-once cache of the EP's delegated-act procedures; the secondary "
                   "legislation step's own runs (sec_leg_runs) say whether it read",
    # 29 October 2026: the AEC's results, read once per event (a final
    # result does not move); au_elections, re-stamped weekly, is watched.
    "au_election_results": "the AEC's results for each election and by-election, read once when the Tally Room "
                           "lists the event (tools/pull_au_elections.py); quiet between elections",
    # 20 October 2026: the House's Daily Program and Notice Paper lines
    # (tools/au_schedule.py from HouseLive) exist only from the afternoon
    # before a sitting to the sitting: empty for weeks in a recess. Read in
    # the same step as au_sitting_days (watched: the House's calendar days
    # are refreshed every run), whose staleness already reports the step.
    "au_house_business": "the House's Daily Program and Notice Paper, up only around a sitting "
                         "(empty in a recess); read in the same step as au_sitting_days, "
                         "which is watched",
    # 29 October 2026: the AEC's division results, read once per event (a
    # final result does not move), again only when the Tally Room lists a new
    # election or by-election: quiet between elections.
    "au_seat_results": "the AEC's division results, read once per election or by-election "
                       "(tools/pull_au_seat_results.py); quiet between elections",
    # 13 October 2026: Belgium's regional members (tools/be_regions.py) are
    # read in the same step as ber_docs, which is watched; the member lists
    # are a side read (a failure there is a [gap] line of that step), so a
    # stale ber_members is the same failure ber_docs already reports.
    "ber_members": "read in the same step as ber_docs (watched): the Flemish and Walloon "
                   "member lists are a side read of tools/be_regions.py, whose failure is "
                   "already a gap line and shows as a stale ber_docs",
    # 11 October 2026: one row per petition per run (src/petitions.py), the
    # history behind "passed a threshold this week". Its parent,
    # country_petitions, is watched; a snapshot table that stopped moving
    # would mean the parent stopped too.
    "country_petition_snapshots": "per-run signature snapshots of country_petitions, "
                                  "which is watched (FEEDS)",
    # 13 October 2026: Brazil's state assemblies (tools/br_states.py). Votes
    # are new rows only, and a recess or an election campaign cannot move
    # them; members are re-stamped only when a source names them again
    # (ALESP's list every run, but ALMG's and SAPL's only through new bills).
    # Both parents' freshness is brs_reads and brs_bills, which are watched.
    "brs_votes": "state assembly votes: new rows only, a recess cannot move them; "
                 "brs_reads and brs_bills are watched (FEEDS)",
    "brs_members": "state assembly members, re-stamped only when a source names them; "
                   "brs_reads and brs_bills are watched (FEEDS)",
}

# Not watched, because they write no table and run on no clock: the manual
# footage tools. The UK's (tools/social_cut.py, tools/speech_cut.py) and the
# new countries' speech clips (tools/country_clips.py, 11 October 2026: CH, AT
# open; NL manual; FR, BE awaiting the parliaments' agreement) read the store
# read-only and write files into a pack folder for a person; nothing to miss.
# The new countries' debate report (tools/country_debate_report.py, 11 October
# 2026: NL, CH, AT, FR, BE) is the same: manual, the store read-only, files in
# data/debate-reports/ and a DM and canvas for Chris alone; no table, no clock.
# Likewise the words since the last vote (tools/country_since_vote.py, 11
# October 2026: NL, CH, AT, FR, BE) and its optional profile section
# (tools/member_profiles.py --since-vote): read-only, by hand, no table.

# Workflows that write the store but run ONLY when a human dispatches
# them. They cannot "stop dead" -- there is no cadence to miss -- so they
# get no heartbeat expectation. They still stamp one when they run, which
# is what makes the clobber check work for them too.
ON_DEMAND = {
    "Area scores import": "Mac Mini only, by hand (jobs/area-scores-import.sh, 22 December 2026): speech scores "
                          "issue by issue into stance_area (tools/import_area_scores.py), from the profiles review",
    "Captions backfill": "Mac Mini only, by hand (jobs/captions-backfill.sh, 13 December 2026): the provisional "
                         "record of sitting days from the chambers' broadcast captions (Hungary, Portugal, Yukon)",
    "IE judgments daily": "Mac Mini only, by hand until the Courts Service says yes (jobs/ie-judgments.sh, 23 "
                          "December 2026): judgments.courts.ie's new judgments, switched off (src/court_sources/"
                          "ie_official.py)",
    "Votes set aside": "Mac Mini only, by hand (jobs/votes-set-aside.sh, 11 December 2026): duplicate vote rows "
                       "moved to their side tables (src/votes_set_aside.py), or put back",
    "Peru votes corrections": "Mac Mini only, by hand (jobs/pe-votes-correct.sh, 15 December 2026): listed positions "
                              "put right from the scanned sheet (src/pe_votes_corrections.py), or put back",
    "Italy regions backfill": "Mac Mini only, by hand (jobs/it-regions-backfill.sh, 13 December 2026): the first read "
                              "of a regional council (tools/it_regions.py), or of those the Italy weekly, which "
                              "reads them every Saturday, had no time for",
    "Spain BOE regional laws backfill": "Mac Mini only, by hand (jobs/es-boe-backfill.sh, 22 December 2026): "
        "every autonomous community's act in back issues of the BOE since January 2022, into esr_laws.",
    "Spain regional earlier deputies backfill": "Mac Mini only, by hand (jobs/esr-prev-members-backfill.sh, "
        "22 December 2026): the regional deputies of the legislatures since January 2022 (current=0) and the "
        "regional speeches linked to one deputy (tools/esr_members_prev.py).",
    "Spain regional bills backfill": "Mac Mini only, by hand (jobs/es-regions-backfill.sh, 22 December 2026): "
        "one of the Spain weekly's bill and motion sources read again when the weekly had no time for it.",
    "Spain BOPARL backfill": "Mac Mini only, by hand (jobs/es-boparl-backfill.sh, 11 December 2026): back issues of "
                             "the monthly bulletin of regional bills and motions (tools/es_regions.py --sources "
                             "boparl), each new issue of which the Spain weekly then reads",
    "Spain regional speeches backfill": "Mac Mini only, by hand (jobs/esr-chamber-backfill.sh, 11 December "
                                        "2026): the regional parliaments' Diarios of the current legislatures "
                                        "(tools/esr_chamber.py), which the Spain weekly then reads each week",
    "Spain regional questions backfill": "Mac Mini only, by hand (jobs/esr-questions-backfill.sh, 11 December "
                                         "2026): every list page of the regional parliaments' questions "
                                         "(tools/esr_questions.py), which the Spain weekly then reads each week",
    "Spain regional deputies backfill": "Mac Mini only, by hand (jobs/esr-members-backfill.sh, 4 December "
                                        "2026): the first read of Spain's regional deputies and parties "
                                        "(tools/esr_members.py), which the Spain weekly then reads each week",
    "Live clips": "Mac Mini only (jobs/live-clip.sh, weekdays 09:15, 28 November 2026): clips speeches "
                  "from the live stream on days flagged in config/debate_watch.yaml; never publishes the store",
    "Sabor transcripts": "Mac Mini only (jobs/hr-sabor-transcribe.sh, nightly 00:45, 6 December 2026): hears "
                         "the Croatian Sabor's new sittings for the clip lane; never publishes the store",
    "Clip requests": "Mac Mini only (jobs/clip-requests.sh, daily 07:30 to 23:30, 29 November 2026): cuts "
                     "the clips staff ask for on the Key debate today page; never publishes the store",
    "Argentina Diputados diarios backfill": "Mac Mini only, by hand (jobs/ar-wayback-diarios.sh, "
                                            "16 December 2026): Diputados speeches from Wayback "
                                            "copies of the Diario de Sesiones, 2010 on",
    "Argentina JGM informes backfill": "Mac Mini only, by hand (jobs/ar-jgm-backfill.sh, "
                                       "15 December 2026): the Jefe de Gabinete's informes 77 "
                                       "(2010) on from the Jefatura's own list",
    "Argentina Senate backfill": "Mac Mini only, by hand (jobs/ar-senate-backfill.sh, "
                                 "13 December 2026): the Senate roll calls of 2010 to 2021, "
                                 "the walk the Argentina weekly makes a year at a time",
    "Argentina Diputados backfill": "Mac Mini only, by hand (jobs/ar-argdatos-backfill.sh, "
                                    "27 November 2026): the Diputados roll calls from "
                                    "ArgentinaDatos, the read the Argentina weekly also runs",
    "Panama tallies backfill": "Mac Mini only, by hand (jobs/pa-tallies-backfill.sh, 11 December 2026): "
                               "Panama's plenary and committee vote totals back to 2010 from Legispan's "
                               "actas (tools/pa_tallies.py --back-to)",
    "Colombia rulings backfill": "Mac Mini only, by hand (jobs/co-rulings-backfill.sh, 13 December 2026): "
                                 "the Corte Constitucional's rulings since 2010 by the Court's own "
                                 "subject headings (tools/co_rulings.py)",
    "Venezuela rulings backfill": "Mac Mini only, by hand (jobs/ve-rulings-backfill.sh, 14 December 2026): "
                                  "the Sala Constitucional's rulings held by the Wayback Machine "
                                  "(tools/ve_rulings.py --all)",
    "Uruguay Diarios backfill": "Mac Mini only, by hand (jobs/uy-diario-backfill.sh, 13 December 2026): "
                                "the Cámara's vote totals of February 2020 to February 2025 from its Diarios "
                                "(tools/uy_diario.py --since)",
    "Italy Senate open data backfill": "Mac Mini only, by hand (jobs/it-senato-dump-backfill.sh, "
                                       "13 December 2026): the Senate's bills, votes and positions of "
                                       "2008 to 2018 from its files on GitHub (tools/it_senato_dump.py)",
    "Italy Senate amendments backfill": "Mac Mini only, by hand (jobs/it-senato-amend-backfill.sh, "
                                        "21 December 2026): the Senate's amendment texts for every "
                                        "Senate vote with a verdict, legislatures 13 to 18 included "
                                        "(tools/it_senato_amendments.py)",
    "Italy questions backfill": "Mac Mini only, by hand (jobs/it-allegato-b-backfill.sh, 13 December 2026): "
                                "the Camera's questions of 2008 to now from its sittings' Allegato B "
                                "(tools/it_allegato_b.py)",
    "Italy deputy persons backfill": "Mac Mini only, by hand (jobs/it-people-backfill.sh, 13 December "
                                     "2026): the Openpolis person behind each Camera membership, joining "
                                     "a deputy's keys across legislatures (tools/it_people.py)",
    "Italy sitting records backfill": "Mac Mini only, by hand (jobs/it-stenografici-backfill.sh, "
                                      "11 December 2026): the Camera's roll calls of 2008 to 2018 from "
                                      "its sitting records (tools/it_stenografici.py)",
    "Peru SICR votes backfill": "Mac Mini only, by hand (jobs/pe-votes-backfill.sh, 9 December 2026): "
                                "Peru's plenary votes 2006-2026 read from the SICR's scanned PDFs "
                                "(tools/pe_sicr_votes.py, Tesseract)",
    "Dominican Senate actas backfill": "Mac Mini only, by hand (jobs/do-senate-actas-backfill.sh, 11 December "
                                       "2026): every acta read again by parser 3",
    "Dominican Senate vote boards backfill": "Mac Mini only, by hand (jobs/do-senate-boards.sh, "
                                             "10 December 2026): per-senator positions read from the "
                                             "Senate's broadcast vote board, every sitting since April 2022",
    "Argentina Wayback votes backfill": "Mac Mini only, by hand (jobs/ar-wayback-votes-backfill.sh, "
                                        "6 December 2026): Diputados roll calls 2019-20 from the Wayback "
                                        "Machine's copies of the Chamber's vote pages",
    "Argentina votaciones backfill": "Mac Mini only, by hand (jobs/ar-votaciones-backfill.sh, "
                                     "18 December 2026): Diputados roll calls 2019 on from the Chamber's "
                                     "own vote pages, now answering the Mini",
    "ACT Wayback backfill": "Mac Mini only, by hand (jobs/au-act-wayback-backfill.sh, "
                            "16 December 2026): ACT Assembly divisions 2010 on from the Wayback "
                            "Machine's copies of the Assembly's daily Hansard PDFs",
    "Tasmania Wayback backfill": "Mac Mini only, by hand (jobs/au-tas-wayback-backfill.sh, "
                                 "2 December 2026): Tasmanian divisions from the Wayback Machine's copies "
                                 "of the Parliament's Votes and Proceedings and Hansard",
    "Social posts backfill": "Mac Mini only, by hand (jobs/social-backfill.sh through "
                             "tools/social_backfill_loop.sh, 22 November 2026): the X and Facebook backlog in "
                             "batches that each save",
    "Social posts": "Mac Mini only (jobs/social-posts.sh, Tuesdays 15:20, 22 November 2026): members' X and "
                    "Facebook posts, found and read one at a time",
    "Bluesky posts": "Mac Mini only (jobs/bluesky-posts.sh, Wednesdays 10:40, 22 "
                     "November 2026): members' own Bluesky posts on our ground for the "
                     "said-versus-voted record; a 30-day look back, so a missed week "
                     "loses nothing and no cadence is enforced.",
    "Colombia Gaceta backfill": "Mac Mini only (jobs/co-gaceta-backfill.sh, nightly "
                                "20:45, 13 November 2026): reads the Senate plenary "
                                "actas in the Gaceta del Congreso that the Colombia "
                                "weekly finds; a night with nothing owed publishes "
                                "nothing, so no cadence is expected.",
    "EU second pass": "Mac Mini only (jobs/eu-second-pass.sh, Saturdays 17:00 "
                      "after the EU weekly, 25 October 2026): re-asks the EU "
                      "reads a refused or failed morning run left empty; a week "
                      "the morning run was not refused publishes nothing, so no "
                      "cadence is expected; mini_run.sh DMs its failures.",
    "Mexico Senate backfill": "Mac Mini only (jobs/mx-senate-backfill.sh, every two hours "
                              "since 5 December 2026): the Senate's roll calls from "
                              "Gobernación's SIL, 2009 onwards; SIL's block page ends a run "
                              "early and the rest stays owed, so no cadence is expected.",
    "Mexico history": "dispatched by the Mac Mini by hand (jobs/mx-history-backfill.sh "
                      "-> .github/workflows/mx-history.yml, 13 November 2026): "
                      "the Chamber of Deputies' LXV and LXIV, on GitHub because "
                      "diputados.gob.mx refuses UK addresses; runs only when "
                      "Chris asks, so no cadence is expected.",
    "Colombia rulings history": "dispatched by the Mac Mini by hand (jobs/co-rulings-github-backfill.sh "
                                "-> .github/workflows/co-rulings-history.yml, 21 December 2026: Chris, "
                                "\"Use github this month\"): the Corte Constitucional's rulings since 2010, "
                                "on GitHub because the Court's gateway refuses the Mini; runs only "
                                "until the history is read, so no cadence is expected.",
    "Guatemala history": "dispatched by the Mac Mini weekly, Thursdays 14:00 London "
                         "(jobs/gt-history-backfill.sh -> .github/workflows/gt-history.yml, "
                         "15 November 2026: Chris, \"Once a week\"): the Congreso's sessions "
                         "and roll calls back to 2010, on GitHub because congreso.gob.gt "
                         "challenges the Mini; unloaded once the history is read, so no "
                         "cadence is expected.",
    "Historic backfill": "workflow_dispatch only: a sweep run by hand "
                         "when the taxonomy or the cutoff changes.",
    "Score stance": "workflow_dispatch only: scores outstanding refs "
                    "when someone asks for it.",
    "Provinces session judge": "Mac Mini only (jobs/prov-session-judge.sh, "
                               "Wednesdays after the Provinces weekly): Claude "
                               "Code scores pending provincial items, then the "
                               "Canada federal judge's (since 16 October 2026), on "
                               "the plan allowance; no GitHub workflow, and a run with "
                               "nothing pending or claude signed out publishes "
                               "nothing, so no cadence is expected; mini_run.sh "
                               "DMs its failures.",
    "US session judge": "Mac Mini only (jobs/us-session-judge.sh, Fridays "
                        "19:30 after the US weekly): Claude Code scores pending "
                        "US items on the plan allowance; no GitHub workflow, and "
                        "a run with nothing pending or claude signed out "
                        "publishes nothing, so no cadence is expected.",
    "Ireland session judge": "Mac Mini only (jobs/ie-session-judge.sh, Fridays "
                             "18:30 after the Ireland weekly): Claude Code scores "
                             "pending Irish items on the plan allowance; no GitHub "
                             "workflow, and a run with nothing pending or claude "
                             "signed out publishes nothing, so no cadence is expected.",
    "Australia session judge": "Mac Mini only (jobs/au-session-judge.sh, Fridays "
                               "03:10 after the Australia weekly): Claude Code "
                               "scores pending Australian items on the plan "
                               "allowance; no GitHub workflow, and a run with "
                               "nothing pending or claude signed out publishes "
                               "nothing, so no cadence is expected.",
    "Europe session judge": "Mac Mini only (jobs/europe-session-judge.sh, Mondays "
                            "14:30 after the EU and Germany weeklies): Claude Code "
                            "scores the German judge's, the EU judge's and the German "
                            "stance pass's pending rows on the plan allowance (paid AI "
                            "off since 16 October 2026); no GitHub workflow, and a run "
                            "with claude signed out publishes nothing, so no cadence is "
                            "expected; mini_run.sh DMs its failures.",
    "UK session judge": "Mac Mini only (jobs/uk-session-judge.sh, Sundays 12:30 "
                        "between the Sunday pull and the Monday publish): Claude Code "
                        "scores the UK weekly's pending items, devolved rows and 5CA "
                        "stances on the plan allowance (paid AI off since 16 October "
                        "2026); no GitHub workflow, and a run with claude signed out "
                        "publishes nothing, so no cadence is expected; mini_run.sh "
                        "DMs its failures.",
    "Brief narratives": "Mac Mini only (jobs/brief-narratives.sh, Sundays 18:15 "
                        "before the German weekly and the Monday publish build the "
                        "briefs): Claude Code drafts Campaigns Brief narratives on the "
                        "plan allowance (paid AI off since 16 October 2026), at most 6 a "
                        "week; no GitHub workflow, and a week with no new brief subject "
                        "drafts nothing, so no cadence is expected; mini_run.sh DMs its "
                        "failures.",
    "Editions session judge": "Mac Mini only (jobs/editions-session-judge.sh, "
                              "Sundays after the country weeklies): Claude Code "
                              "scores pending items of the fifteen country "
                              "editions and the Latam monitor on the plan "
                              "allowance; no GitHub workflow, and a run with "
                              "claude signed out publishes only the rule-made "
                              "vote meanings, so no cadence is expected; "
                              "mini_run.sh DMs its failures. It stores the new countries' rule-made vote "
                              "meanings, and after the scores gives what is "
                              "left of the 100 items to the vote-meaning queue "
                              "(src/vote_meanings.py). "
                              "It first drafts the new countries' 5CA stance "
                              "readings, rewrites their sign-off guides, "
                              "sheets and what-to-sign-first shortlists, and "
                              "sends the weekly stances-awaiting-"
                              "sign-off digest, led by each country's top 5 "
                              "(tools/country_5ca.py, src/shortlist5ca.py, "
                              "tools/stance_digest.py), and writes the 5CA "
                              "tracker and gated partner sheet "
                              "(tools/make_country_5ca_web.py) and refreshes "
                              "the 5CA canvases shared with Chris alone whose "
                              "confirmed readings changed "
                              "(tools/country_5ca_post.py --refresh): no "
                              "table written. Then it puts the new countries' "
                              "briefs and real debate packs on Drive "
                              "(tools/country_drive.py; its record is the file "
                              "data/country-drive.json, not a table). The daily "
                              "health summary watches this and every other "
                              "new-country job by its Mini log "
                              "(src/country_health.py), cadence from its plist. "
                              "After the judge it rebuilds the new countries' "
                              "vote pages, vote tracker and bill timelines in "
                              "partner_site/ (tools/make_country_votes.py, "
                              "records only, no verdict before sign-off), "
                              "which Monday's deploy ships.",
    "Vote verdicts judge": "Mac Mini only (jobs/vote-verdicts-judge.sh, daily "
                           "05:05 London, 20 October 2026): the rule verdicts, then "
                           "Claude Code reads at most VOTE_VERDICTS_DAILY_MAX (100) "
                           "queue items of the automatic vote verdicts on the plan "
                           "allowance (src/vote_verdicts.py); no GitHub workflow, and "
                           "a run with claude signed out publishes nothing, so no "
                           "cadence is expected; mini_run.sh DMs its failures.",
    "Vote verdicts recheck": "Mac Mini only, by hand (jobs/verdict-recheck.sh, 22 December 2026): a "
                             "second reading of stored YES/NO vote verdicts (Haiku first, Opus 5.6 "
                             "referee on disagreements; src/verdict_recheck.py); no schedule, so no cadence.",
    "Vote verdicts apply": "Mac Mini only, by hand (jobs/vote-verdicts-apply.sh with "
                           "VERDICTS_FILE under ~/runner/, 20 October 2026): applies a "
                           "batch of vote verdicts scored elsewhere, strictly, and "
                           "publishes the store; no schedule, so no cadence.",
    "Daily vote briefs": "Mac Mini only (jobs/vote-briefs-daily.sh, 21:40 "
                         "Mon-Fri and 06:40 Tue-Sat London): the Netherlands, "
                         "Poland, Switzerland, Brazil, Italy and (since 16 "
                         "October 2026) Canada's House of Commons read directly "
                         "into a throwaway store; it never publishes the "
                         "store, so it stamps no heartbeat, and each "
                         "country's weekly step is its backstop; mini_run.sh "
                         "DMs its failures. Since 11 October 2026 the same "
                         "run sweeps new bills, motions, questions and agenda "
                         "points for those five, Austria, France (agenda "
                         "and new dossiers, once a day) and Spain (from 23 "
                         "December), and since gaps-day-sweep Belgium, "
                         "Portugal, Croatia, Slovakia, Argentina, Chile, "
                         "Peru, Ecuador, Bolivia, the Dominican Republic, "
                         "Panama, Honduras and Uruguay (the Latam ones "
                         "through the Latam alerts' ledger) "
                         "(src/country_day_sweep.py), one DM for both; the "
                         "weekly collections remain its backstop. Germany "
                         "since 16 October 2026: the Bundestag's recorded "
                         "votes (abgeordnetenwatch), DIP's Vorgänge and the "
                         "Bundestag's agenda.",
    "Edition publish": "Mac Mini only (jobs/edition-publish.sh, 06:31 and "
                       "21:10 London daily): sends the new country editions "
                       "and the Latam monthly whose review window has ended "
                       "(src/edition_review.py, config/edition-review.yaml), "
                       "then the week's one combined Asana reading task. It "
                       "reads the store and never publishes it, so it stamps "
                       "no heartbeat; an edition left unsent waits in "
                       "data/edition-reviews/ for the next run; mini_run.sh "
                       "DMs its failures.",
    "Provinces backfill": "run by hand on the Mac Mini (jobs/prov-backfill.sh): "
                          "a province's earlier sessions or Hansard days, read "
                          "until nothing is owed; never the weekly's heartbeat.",
    "SI steps backfill": "run by hand on the Mac Mini (jobs/si-steps-backfill.sh, "
                         "18 October 2026): refreshes stored SIs from Parliament's "
                         "procedure record; the Sunday pull keeps them current.",
    "Canada backfill": "run by hand on the Mac Mini (jobs/ca-backfill.sh): "
                       "earlier sessions, the Gazette, federal backfills and "
                       "repairs; the Tuesday weekly does the routine reads.",
    "Canada Zenodo backfill": "run by hand on the Mac Mini "
                              "(jobs/ca-zenodo-backfill.sh, 31 October 2026): "
                              "the House's history before 2010 from Zenodo "
                              "record 21502545; survey first, no store writes yet.",
    "Amendment text backfill": "run by hand on the Mac Mini "
                               "(jobs/amendtext-backfill.sh, 16 October 2026): "
                               "the stored backlog of country votes whose "
                               "amendment or motion text is unread; rerun until "
                               "nothing is left, so no cadence is expected.",
    "Colombia Congress results": "run by hand on the Mac Mini "
                                 "(jobs/co-congress-hf.sh, 22 November 2026): "
                                 "the March 2026 Senate and House results from "
                                 "the Hugging Face copy of the Registraduria's "
                                 "escrutinio file; a one-off.",
    "Slovakia steno backfill": "run by hand on the Mac Mini "
                               "(jobs/sk-steno-backfill.sh, 16 November 2026): "
                               "the 9th term's speeches December 2024 to January "
                               "2026 from the Hugging Face dataset "
                               "PiotrSty/nrsr-steno-slovak; a one-off.",
    "Slovakia export backfill": "run by hand on the Mac Mini "
                                "(jobs/sk-export-backfill.sh, 17 November 2026): "
                                "the 9th term's speeches from Parlament SR's "
                                "export endpoint; a one-off before the weekly's "
                                "updated_since syncs.",
    "Slovakia documents backfill": "run by hand on the Mac Mini "
                                   "(jobs/sk-docs-backfill.sh, SK6): the term's "
                                   "backlog of bill documents, rerun until no print "
                                   "is owed; the weekly reads new prints' documents.",
    "Slovakia positions backfill": "run by hand on the Mac Mini "
                                   "(jobs/sk-positions-backfill.sh, P7): every "
                                   "member's position on the term's votes, rerun "
                                   "until no vote is owed. Since 20 October the "
                                   "vote pages are closed to programs; with "
                                   "SK_POSITIONS_MIRROR=true it fills them from a "
                                   "public mirror instead (tools/sk_positions_mirror.py).",
    "Latam courts backfill": "run by hand on the Mac Mini, once, after the "
                             "parity merge (jobs/latam-courts-backfill.sh): the X8 "
                             "courts, BO4 questions and UY5 Diarios seeded before "
                             "their weeklies take over; no cadence is expected.",
    "Canada stance backfill": "Mac Mini only, nightly 23:05 London "
                              "(jobs/ca-stance-backfill.sh; by hand from 7 "
                              "November 2026, scheduled 9 November): the free "
                              "session judge reads members' own speeches and "
                              "questions, sitting members first, one reading "
                              "per area, signed off automatically; a night "
                              "with claude signed out publishes nothing, so no "
                              "cadence is expected; mini_run.sh DMs its "
                              "failures.",
    "Canada questions backfill": "run by hand on the Mac Mini, repeatedly until "
                                 "done (jobs/ca-questions-backfill.sh, 22 October "
                                 "2026): earlier Parliaments' written questions and "
                                 "answers since 2010 from openparliament.ca's API; "
                                 "no cadence is expected.",
    "Questions term backfill": "run by hand on the Mac Mini, repeatedly until "
                               "done (jobs/questions-term-backfill.sh, 23 October "
                               "2026): the Netherlands' and Poland's written "
                               "questions and answers back to the start of the term; "
                               "the weeklies do the same five minutes at a time; "
                               "no cadence is expected.",
    "History backfill": "run by hand on the Mac Mini, a country and a kind at a "
                        "time, repeatedly until done (jobs/history-backfill.sh, 23 "
                        "October 2026: Chris, 'backfill everyone back to 2010'): the "
                        "existing collectors period by period, paced; no cadence is "
                        "expected.",
    "Guatemala Diario backfill": "run by hand on the Mac Mini "
                                 "(jobs/gt-diario-backfill.sh, 19 November 2026): the "
                                 "Congreso's Diario de Sesiones PDFs sent under LAIP "
                                 "request 727-2026, read from ~/runner/gt-diarios; a "
                                 "static batch, never a feed.",
    "Hungary karzat backfill": "run by hand on the Mac Mini, once "
                               "(jobs/hu-karzat-backfill.sh): the 43rd term's "
                               "papers and votes to 28 August 2026 from karzat's "
                               "open data (HU7); a static source, never a feed.",
    "GOV.UK backfill": "run by hand on the Mac Mini (jobs/govuk-backfill.sh, "
                       "18 October 2026): tools/govuk_docs.py over a longer "
                       "window after every department and the text read "
                       "(PR #233); the Sunday pull is the feed.",
    "Store compact": "run by hand on the Mac Mini, once (jobs/store-compact.sh, "
                     "12 October 2026): the vote tables rebuilt WITHOUT ROWID "
                     "and the store vacuumed (docs/store-split-plan.md Stage 1); "
                     "no cadence is expected.",
    "UK debates TWFY backfill": "run by hand on the Mac Mini (jobs/uk-debates-twfy-backfill.sh, "
                                "Westminster speeches from the full Hansard scrape; 15 Dec 2026)",
    "UK oral evidence backfill": "run by hand on the Mac Mini (jobs/uk-oral-evidence-backfill.sh, "
                                 "select committee transcripts from the Committees API; 16 Dec 2026)",
    "NI committee evidence backfill": "run by hand on the Mac Mini (jobs/ni-committee-evidence-backfill.sh, "
                                      "NI committee Minutes of Evidence from the AIMS portal; 16 Dec 2026)",
    "Senedd committee PDFs backfill": "run by hand on the Mac Mini (jobs/sd-committee-pdfs-backfill.sh, "
                                      "Senedd committee transcripts 2010 to Nov 2017 from Wayback PDFs; 18 Dec 2026)",
    "Commons evidence archive backfill": "run by hand on the Mac Mini (jobs/uk-oral-evidence-wayback-backfill.sh, "
                                         "Commons select committee evidence 2010-13 from Internet Archive copies; 18 Dec 2026)",
    "Senedd written questions archive backfill": "run by hand on the Mac Mini (jobs/sd-waq-archive-backfill.sh, "
                                                 "Senedd written questions mid-2014 to Nov 2017 from senedd.wales/archive; 18 Dec 2026)",
    "Senedd voting records backfill": "run by hand on the Mac Mini (jobs/sd-voting-records-backfill.sh, "
                                      "Senedd named votes 2014-16 from archived Voting Record PDFs; 18 Dec 2026)",
    "Senedd committees backfill": "run by hand on the Mac Mini (jobs/sd-committees-backfill.sh, "
                                  "Senedd committee transcripts 2016 on; 16 Dec 2026)",
    "UK Supreme Court backfill": "run by hand on the Mac Mini (jobs/uksc-backfill.sh, "
                                 "the Court's case pages 2009 on; 15 Dec 2026)",
    "IE courts re-sift": "Mac Mini only, by hand (jobs/ie-courts-regate.sh, 24 December 2026): Irish court rulings "
                         "and employment decisions re-sifted offline (src/courts.IE_WEAK, tools/ie_wrc.py DROP)",
    "IE employment decisions backfill": "run by hand on the Mac Mini (jobs/ie-wrc-backfill.sh, 23 December "
                                        "2026): the WRC's and Labour Court's decisions since 1996 (tools/ie_wrc.py)",
    "IE members backfill": "run by hand on the Mac Mini (jobs/ie-members-backfill.sh, 24 December "
                           "2026): one House's members, filling stored votes' parties from their spells",
    "Country courts backfill": "run by hand on the Mac Mini (jobs/country-courts-backfill.sh, "
                               "15 December 2026): constitutional court rulings back to 2010 "
                               "(Belgium, Slovakia, Austria, the Netherlands, Croatia); no cadence is expected.",
    "Swiss BGE backfill": "run by hand on the Mac Mini (jobs/ch-bge-backfill.sh, "
                          "15 December 2026): the Federal Court's leading decisions 2010 "
                          "to May 2025; no cadence is expected.",
    "US courts backfill": "run by hand on the Mac Mini (jobs/us-courts-backfill.sh, "
                          "16 December 2026): Supreme Court opinions OT2017-OT2023; "
                          "no cadence is expected.",
    "EU HUDOC backfill": "run by hand on the Mac Mini (jobs/eu-hudoc-backfill.sh, "
                         "16 December 2026): Strasbourg judgments 2010 on from HUDOC's RSS "
                         "feed; no cadence is expected.",
    "EU Parltrack speeches backfill": "run by hand on the Mac Mini "
                                      "(jobs/eu-parltrack-speeches-backfill.sh, 17 December 2026): "
                                      "who spoke in EU debates 2010 to June 2021; no cadence is expected.",
    "EU Council votes backfill": "run by hand on the Mac Mini (jobs/eu-council-votes-backfill.sh, "
                                 "17 December 2026): Council of the EU votes 2009 to May 2023 from the "
                                 "archived open dataset; no cadence is expected.",
    "EU verbatim Wayback backfill": "run by hand on the Mac Mini (jobs/eu-cre-wayback-backfill.sh, "
                                    "18 December 2026): EU speeches' words 2019-21 from archived "
                                    "verbatim reports; no cadence is expected.",
    "UN Security Council speeches backfill": "run by hand on the Mac Mini (jobs/un-council-speeches-backfill.sh, "
                                             "18 December 2026): states' speeches 2010 on from the Security "
                                             "Council's verbatim records; no cadence is expected.",
    "UN UPR backfill": "run by hand on the Mac Mini (jobs/un-upr-backfill.sh, 18 December 2026): "
                       "Universal Periodic Review recommendations 2010 on; no cadence is expected.",
    "UN Third Committee backfill": "run by hand on the Mac Mini (jobs/un-third-committee-backfill.sh, "
                                   "18 December 2026): states' speeches 2010 on from the Third "
                                   "Committee's summary records; no cadence is expected.",
    "UN GA speeches backfill": "run by hand on the Mac Mini (jobs/un-ga-speeches-backfill.sh, "
                               "18 December 2026): states' speeches 2010 on from the General "
                               "Assembly's verbatim records; no cadence is expected.",
    "EU Parltrack backfill": "run by hand on the Mac Mini (jobs/eu-parltrack-backfill.sh, "
                             "17 December 2026): EU roll calls 2010 to June 2019 from "
                             "Parltrack's dumps; no cadence is expected.",
    "UN HRC votes backfill": "run by hand on the Mac Mini (jobs/un-hrc-votes-backfill.sh, "
                             "17 December 2026): Human Rights Council votes from session "
                             "reports 2011 on; no cadence is expected.",
    "UN votes backfill": "run by hand on the Mac Mini (jobs/un-dl-votes-backfill.sh, "
                         "17 December 2026): General Assembly and Security Council votes "
                         "2010 on from the UN Digital Library; no cadence is expected.",
    "EU CJEU backfill": "run by hand on the Mac Mini (jobs/eu-cjeu-backfill.sh, "
                        "16 December 2026): Court of Justice judgments 2010 on from "
                        "the Publications Office's open data; no cadence is expected.",
    "Brazil STF backfill": "run by hand on the Mac Mini (jobs/br-stf-backfill.sh, "
                           "20 December 2026): the Supreme Court's acórdãos 2010 on from "
                           "its open jurisprudence search; no cadence is expected.",
    "Argentina CSJN acuerdos backfill": "run by hand on the Mac Mini (jobs/ar-csjn-acuerdos-backfill.sh, "
                                        "20 December 2026): every sitting day's rulings 2015 on, "
                                        "those on our ground stored; no cadence is expected.",
    "Argentina courts backfill": "run by hand on the Mac Mini (jobs/ar-courts-backfill.sh, "
                                 "20 December 2026): the Supreme Court's rulings 2010 on, "
                                 "the paged walk in a backfill lane; no cadence is expected.",
    "Chile TC rulings backfill": "run by hand on the Mac Mini (jobs/cl-tc-rulings-backfill.sh, "
                                 "22 December 2026): the Constitutional Tribunal's judgment "
                                 "index, 2023 on; no cadence is expected.",
    "Guatemala court gazette backfill": "run by hand on the Mac Mini (jobs/gt-cc-gacetas-backfill.sh, "
                                        "22 December 2026): the Constitutional Court's quarterly "
                                        "Gaceta, 2016 on; no cadence is expected.",
    "Peru TC rulings backfill": "run by hand on the Mac Mini (jobs/pe-tc-rulings-backfill.sh, "
                                "22 December 2026): the Constitutional Tribunal's judgments "
                                "from its search, 1996 on; no cadence is expected.",
    "Ecuador court search backfill": "run by hand on the Mac Mini (jobs/ec-buscador-backfill.sh, "
                                     "22 December 2026): the Constitutional Court's register "
                                     "from its search service, 2008 on; no cadence is expected.",
    "Mexico SCJN backfill": "run by hand on the Mac Mini (jobs/mx-scjn-backfill.sh, "
                            "20 December 2026): the Supreme Court's press releases back "
                            "to 2013; no cadence is expected.",
    "Swiss BGer backfill": "run by hand on the Mac Mini (jobs/ch-bger-backfill.sh, "
                           "16 December 2026): the Federal Court's judgments May 2025 to "
                           "June 2026 from entscheidsuche.ch; no cadence is expected.",
    "Portugal courts backfill": "run by hand on the Mac Mini (jobs/pt-courts-backfill.sh, "
                                "past years of the Tribunal Constitucional, 16 December 2026)",
    "Find Case Law backfill": "run by hand on the Mac Mini once the licence is granted (jobs/fcl-backfill.sh, "
                              "22 December 2026): judgments back to 2010; no cadence is expected.",
    "UK judiciary judgments backfill": "run by hand on the Mac Mini (jobs/uk-judiciary-backfill.sh, 22 December 2026): "
                                       "judgments published on judiciary.uk back to 2019; no cadence is expected.",
    "UK coroners backfill": "run by hand on the Mac Mini (jobs/uk-pfd-backfill.sh, 22 December 2026): "
                            "coroners' prevention of future deaths reports back to 2013; no cadence is expected.",
    "UK teacher misconduct backfill": "run by hand on the Mac Mini (jobs/uk-tra-backfill.sh, "
                                      "22 December 2026): Teaching Regulation Agency panel outcomes "
                                      "back to 2012; no cadence is expected.",
    "NI tribunals backfill": "run by hand on the Mac Mini (jobs/ni-tribunals-backfill.sh, "
                             "22 December 2026): Northern Ireland Industrial and Fair Employment "
                             "Tribunal decisions back to 2007; no cadence is expected.",
    "UK tribunals backfill": "run by hand on the Mac Mini (jobs/uk-tribunals-backfill.sh, "
                             "22 December 2026): Employment Tribunal and EAT decisions back to 2017 "
                             "from GOV.UK, and the courts' stricter gate over held rulings; "
                             "no cadence is expected.",
    "UK courts backfill": "run by hand on the Mac Mini (jobs/uk-courts-backfill.sh, "
                          "14 December 2026): Scottish and NI court rulings back to 2010; "
                          "no cadence is expected.",
    "NI speeches archive backfill": "run by hand on the Mac Mini (jobs/ni-archive-backfill.sh, "
                                    "14 December 2026): Assembly speeches 2010 to Sep 2012 from "
                                    "the archived Official Reports; no cadence is expected.",
    "Senedd Wayback backfill": "run by hand on the Mac Mini (jobs/sd-wayback-backfill.sh, "
                               "14 December 2026): Fourth Assembly speeches from Wayback "
                               "copies of the Record; no cadence is expected.",
    "UK councils backfill": "run by hand on the Mac Mini (jobs/uk-councils-backfill.sh, "
                            "22 December 2026): UK council minutes before the daily's three weeks",
    "London Assembly backfill": "run by hand on the Mac Mini (jobs/la-backfill.sh, "
                                "13 December 2026): London Assembly votes, questions and "
                                "members back to autumn 2010; no cadence is expected.",
    "UK fill backfill": "run by hand on the Mac Mini (jobs/uk-fill-backfill.sh, "
                        "12 November 2026): the UK tables the Sunday pull has "
                        "not filled yet, --if-empty; no cadence is expected.",
    "Votes intern": "run by hand on the Mac Mini, once (jobs/votes-intern.sh, "
                    "12 November 2026): the vote tables stored as numbers "
                    "(src/vote_intern.py) and the store vacuumed; no cadence "
                    "is expected.",
    "Retag backfill": "run by hand on the Mac Mini (jobs/retag-backfill.sh): "
                      "UK, devolved and EU rows re-derived after a taxonomy "
                      "change, with the trust check against the old taxonomy.",
    "Whips backfill": "run by hand on the Mac Mini (jobs/whips-backfill.sh, "
                      "30 November 2026): Lords whip flags from the archived "
                      "division payloads, fetching only ledgered divisions "
                      "with none; no cadence is expected.",
    "Puberty blocker backfill": "run by hand on the Mac Mini, one backfill at "
                                "a time (jobs/pb-backfill.sh, 13 October 2026): "
                                "the earlier votes the puberty blocker vote audit "
                                "found missing (US 118th House, AU Senate 46th and "
                                "47th, NL since 2021, FR Senat 2023-24, AT XXVII, "
                                "CL Camara since July 2024); no cadence is expected.",
    "US states texts backfill": "Mac Mini only, by hand (jobs/us-states-texts-backfill.sh, 20 "
                                "December 2026): the held state roll calls' amendments and bill "
                                "digests, links from Open States' bulk files and texts from the "
                                "states' sites; no cadence is expected.",
    "Italy article texts": "Mac Mini only, by hand (jobs/it-article-texts-backfill.sh, 25 "
                           "December 2026): the articles of the bills Italian votes name, from "
                           "the Senate's prints on GitHub; no cadence is expected.",
    "NSW mover speeches": "Mac Mini only, by hand (jobs/nsw-mover-speech-backfill.sh, 25 "
                          "December 2026): the mover's second-reading speech from the NSW "
                          "Hansard API as context for votes with no text; no cadence is expected.",
    "US states WI votes": "Mac Mini only, by hand (jobs/us-states-wi-votes-backfill.sh, 24 "
                          "December 2026): Wisconsin's totals-only roll calls named from the "
                          "journals through the GitHub relay; no cadence is expected.",
    "US states voter links": "Mac Mini only, by hand (jobs/us-states-voter-link-backfill.sh, 25 "
                             "November 2026): state positions named without an id linked to "
                             "past legislators from Open States' people repository; no cadence "
                             "is expected.",
    "US Senate Voteview": "Mac Mini only, by hand (jobs/us-senate-voteview-backfill.sh, 26 "
                          "November 2026): Senate roll calls the Congressional Record left "
                          "missing, from Voteview; no cadence is expected.",
    "US states history": "Mac Mini only, by hand (jobs/us-states-history-backfill.sh, 25 "
                         "November 2026): the state legislatures' past sessions from Open "
                         "States' bulk files, back to 2010; no cadence is expected.",
    "US Arkansas votes backfill": "Mac Mini only, by hand (jobs/us-states-ar-backfill.sh, "
                                  "19 November 2026): every roll call of the Arkansas bills "
                                  "on our ground stored for 2025-2026; no cadence is expected.",
    "US hearings backfill": "Mac Mini only, by hand (jobs/us-hearings-backfill.sh, 24 November "
                            "2026): House committee meetings and their witnesses back to the "
                            "118th Congress, resuming; no cadence is expected.",
    "Dominican Senate row removal": "Mac Mini only, by hand (jobs/do-senate-drop-rows.sh, 18 "
                                    "December 2026): deletes the 8 wrong Sí rows of acta 0123 vote "
                                    "001 once, by Chris's decision; no cadence is expected.",
    "US Senate repair": "Mac Mini only, by hand (jobs/us-senate-repair.sh, 19 November "
                        "2026): adds the positions the Record copies of 2021-2022 left "
                        "out when GPO cut a list's last name short; no cadence is expected.",
    "Germany backfill": "workflow_dispatch only: the one-off read of Bundestag "
                        "protocols and votes back to 2020, then its judging in "
                        "bounded chunks; re-dispatched until the queue is empty.",
}

# Written once per item and never re-stamped, so an old date means "no new
# items", not "the feed died". Reported, never failed.
# MEASURED, not assumed: each of these was checked for whether its
# writer re-stamps last_seen on every sighting (ON CONFLICT ... SET
# last_seen=excluded.last_seen) or only writes new rows. A table that
# only gains rows goes quiet in recess through no fault of anyone, and
# alarming on it would train people to ignore the alert.
ONCE_EVER = {
    # Guatemala's Corte de Constitucionalidad (22 December 2026,
    # tools/gt_cc_gacetas.py): read from its quarterly gazette by hand on the
    # Mini (jobs/gt-cc-gacetas-backfill.sh); a row is written once per decision.
    "gt_rulings": "Constitutional Court decisions from its quarterly Gaceta, read by hand on the Mini; "
                  "nothing arrives between issues",
    # Hungary's earlier terms' papers (15 December 2026, tools/hu_past_papers.py
    # via the history backfill): closed terms, read once a month at a time.
    "hu_past_papers": "closed terms' papers, read once by the history backfill; nothing new arrives",
    # UY5 (10 October 2026): one row per vote total, written once when its
    # Diario is read (tools/uy_diario.py); the Diario index lags by months, so
    # weeks pass with nothing new.
    "uy_diario_votes": "one row per Diario vote total, written once; the index lags by months",
    # Nicaragua (10 October 2026): a gazette notice is stored only when the
    # taxonomy matches it, so most months add none; nic_gazette_issues (no
    # sighting column) records every issue read.
    "ve_rulings": "new captures of the Sala Constitucional by the Wayback Machine (tools/ve_rulings.py, Latam monthly); "
                  "a ruling is read once, and some months the archive captures none",
    "nic_gazette_items": "written only for La Gaceta notices on our ground; most months add none",
    # Hungary: first loaded by hand from karzat's open data (HU7, 10 October
    # 2026); since 20 October 2026 the W-API (tools/hu_rollcalls.py) re-reads
    # the last fortnight's sitting days every run, so a vote moves only while
    # the House sits: a recess week cannot move it. Members and papers are
    # watched in FEEDS.
    "hu_divisions": "W-API votes move only while the Országgyűlés sits (the last 14 days are "
                    "re-read); quiet in recess",
    # 8 October 2026, MEASURED: the Sunday pull writes sections only for the
    # sitting days of the week just ended (run_weekly.sweep_hansard_sections),
    # so both Houses in conference recess means no rows, and it failed the
    # coverage watch daily from 5 Oct while the Sunday pull ran green.
    "hansard_sections": "one row per section of a sitting day; quiet in recess",
    # Canada: senators are written only when a Senate vote ON OUR GROUND is
    # fetched, and sittings once each -- both only gain rows, and both go
    # quiet in recess.
    "ca_senators": "written only when a Senate vote on our ground is fetched",
    "ca_sittings": "one row per Hansard sitting read, stored once",
    # El Salvador (9 October 2026): sessions and piezas are written only for
    # the sitting days the session archive returns, so a recess week writes
    # none; sv_dictamenes is watched for the same pipeline.
    "sv_sessions": "one row per Asamblea plenary session read; quiet in recess",
    "sv_piezas": "one row per piece of correspondence a session read; quiet in recess",
    # read_at is when the ISSUE was read, one row per issue: a write-once
    # table, not a sighting column the cadence check may use (RecessTests).
    "ca_gazette_issues": "one row per Gazette issue read, stored once",
    # 3 October 2026: Senate debates and committee evidence. One row per
    # sitting or meeting read, stored once; testimony one row per witness
    # intervention on our ground. All quiet in recess.
    "ca_senate_sittings": "one row per Senate sitting read, stored once",
    "ca_committee_meetings": "one row per committee meeting read, stored once",
    "ca_testimony": "one row per witness intervention on our ground, stored once",
    # 12 October 2026: Senate committee transcripts share the two tables
    # above (chamber='senate'). Committee reports are one row per report
    # read, House and Senate; last_seen is re-stamped only while the
    # session's report lists are read, so a new Parliament with no report
    # yet goes quiet through no fault of the collector: reported, not failed.
    "ca_committee_reports": "one row per committee report read; quiet until a session's "
                            "first report",
    "ca_leave": "one row per leave-to-appeal decision, written once",
    # 29 October 2026: the Swiss committees' press releases
    # (tools/ch_committee_releases.py), one row per release read once (again
    # only when the sitemap's lastmod moves); quiet between sessions' meetings.
    "ch_committee_releases": "one row per committee press release read, stored once; re-read only when "
                             "the sitemap's lastmod moves",
    "ca_election_results": "official results, one table per general election or by-election day, read once "
                           "when Elections Canada publishes it (tools/ca_elections.py)",
    # The Constituencies page (28 October 2026, tools/pull_ca_seat_results.py):
    # Elections Canada's official results, read whole once and again only when
    # its index lists a new by-election; quiet between elections.
    "ca_seat_results": "official riding results, read again only when a by-election is added; quiet between elections",
    # Ireland's (29 October 2026, tools/pull_ie_seat_history.py): rewritten only
    # when a constituency's Wikipedia article changes; quiet between elections.
    "ie_seat_results": "constituency results from Wikipedia, rewritten only when an article's revision changes",
    # The US Constituencies pages (29 October 2026, tools/pull_us_seat_results.py):
    # each FEC cycle's House results are read once; quiet until the FEC
    # publishes the next cycle's spreadsheet.
    "us_seat_results": "FEC House results, one cycle read once when the FEC publishes it; quiet between",
    # One row per Supreme Court order PDF read; an order list is final, so
    # it is read once and never re-stamped.
    "us_court_orders": "one row per Supreme Court order PDF read, stored once",
    # Canada's provinces (3 October 2026), MEASURED: store_division re-stamps
    # last_seen only when its sitting record is read again (a clean one never
    # is) or when a bill page naming a voice decision is re-read, so the table
    # gains rows in sitting weeks and goes quiet in recess.
    "prov_divisions": "re-stamped only when its record, or a bill page naming a "
                      "voice decision, is read again: quiet in recess",
    "prov_sittings": "one row per provincial sitting record read; a clean record "
                     "is never read again",
    # Provincial Hansard speeches (2 October 2026): one row per Hansard day
    # read, stored once (read_at is when it was read, not a sighting), and
    # speeches on our ground written once per day read. Quiet in recess.
    "prov_speech_sittings": "one row per provincial Hansard day read for speeches, stored once",
    "prov_speeches": "speeches on our ground, written once per Hansard day read",
    "items": "new rows only: PQs, SIs, consultations and what's on are "
             "inserted when they appear and not re-stamped",
    "sp_affiliations": "new rows only: an MSP's committee places",
    "ni_agenda": "new rows only: the forward Order Paper",
    "ni_votes": "new rows only: a member-vote is stored once",
    "ni_affiliations": "new rows only: an MLA's committee places",
    "ni_sittings": "one row per sitting date, archived once",
    "ni_sponsors": "fetched once per motion",
    "eu_speeches": "one row per speech, stored once",
    "eu_divisions": "one row per roll call, stored once",
    # Croatia (9 October 2026): tools/hr_rollcalls.py fetches the vote only
    # for items whose vote_state is unset, so a vote is written once, and the
    # Sabor breaks from mid-July to mid-September.
    "hr_divisions": "new rows only: one row per agenda vote, fetched once; "
                    "quiet through the summer recess",
    # MEASURED 23 September 2026, after eleven days of "LOST WORK" that was
    # no such thing. tools/eu_courts.py builds `known` from the stored item
    # ids and SKIPS anything already held, so a judgment is written once and
    # its last_seen never moves again -- the table can only ever look stale.
    #
    # The alarm was NOT simply silenced: HUDOC was probed first, because
    # "the court is quiet" and "the query broke" produce an identical empty
    # result. It answers, and it still returns 1 judgment since January, 21
    # since 2024 and 50 since 2015 -- so the search works and the Strasbourg
    # court has genuinely issued nothing on our terms since 16 July.
    "eu_judgments": "new rows only: eu_courts.py skips item ids it already "
                    "holds, so last_seen never moves; a court is quiet for "
                    "months at a time and that is not a failure",
    "eu_dossiers": "hand-curated watchlist",
    # 21 October 2026: the watched dossiers' dated activities, written in the
    # same tools/eu_dossiers.py step from the same reply as eu_dossiers.
    "eu_dossier_events": "the hand-curated watchlist's dated activities, read with eu_dossiers",
    # GERMANY (promoted out of EXEMPT on 22 September 2026, when
    # de-weekly.yml started pushing the store). Each placement was checked
    # against its writer rather than guessed:
    "de_documents": "new rows only: INSERT OR IGNORE, so a Drucksache is "
                    "stored once and never re-stamped",
    "de_divisions": "new rows only in practice: tools/de_rollcalls.py skips "
                    "polls it already holds, and the Bundestag votes in "
                    "bursts -- 68 in sixteen months",
    "de_members": "re-stamped only when a recorded vote is collected, which "
                  "is itself a burst",
    "de_affiliations": "new rows only: a member's committee seats, written "
                       "when they are first profiled and re-stamped only "
                       "when a seat changes",
    "de_speeches": "new rows only: a Stenografischer Bericht is final and is "
                   "read once, and the Bundestag sits in blocks with months "
                   "of recess between them",
    "de_mdb": "the Bundestag's own register of every member since 1949, "
               "loaded on demand from MdB-Stammdaten.zip. It is not in any "
               "workflow: the file is republished a few times a year (the "
               "copy read on 26 September 2026 was stamped 29 April), and a "
               "register that reaches back to 1949 does not go stale in a "
               "week. Re-run tools/de_stammdaten.py after a general election",
    "de_authorship": "who put their name to a Bundestag paper on our ground, "
                     "for the German 5CA (tools/de_authorship.py). Run on "
                     "demand, per area, before a sheet is regenerated: DIP's "
                     "authors are fixed once a Drucksache is printed, so "
                     "rows are re-stamped only when a run happens",
    "un_votes": "UN pipeline is paused",
    "eu_council_acts": "a backfill run by hand (jobs/eu-council-votes-backfill.sh, 17 "
                       "December 2026) of a discontinued dataset: last_seen moves only when re-run",
    "eu_debate_turns": "a backfill run by hand (jobs/eu-parltrack-speeches-backfill.sh, 17 "
                       "December 2026), not a feed: last_seen moves only when it is re-run",
    "un_speeches": "a backfill run by hand (jobs/un-ga-speeches-backfill.sh, 18 December "
                   "2026), not a feed: last_seen moves only when it is re-run",
    "un_upr_recs": "a backfill run by hand (jobs/un-upr-backfill.sh, 18 December 2026), not a "
                   "feed: last_seen moves only when it is re-run",
    "un_resolutions": "a backfill run by hand (jobs/un-dl-votes-backfill.sh, 17 December "
                      "2026), not a feed: last_seen moves only when it is re-run",
    "un_documents": "UN pipeline is paused",
    "un_calendar": "UN pipeline is paused",
}

# The chamber collectors' rows are written only for speeches and questions
# on our ground, re-stamped only while their report is re-read: a quiet week
# or a recess adds none (tools/<cc>_chamber.py).
ONCE_EVER.update({t: "speeches or questions on our ground only, from tools/{0}_chamber.py; a "
                     "quiet week or a recess adds none".format(t.split("_")[0])
                  for cc in _chamber.COUNTRIES for t in _chamber.tables(cc)
                  if not t.endswith("_record_reads")})


def age_of(conn, table, col, today):
    try:
        row = conn.execute("SELECT MAX({0}) FROM {1}".format(col, table)
                           ).fetchone()
    except sqlite3.Error:
        return None, None
    val = (row[0] or "")[:10] if row else ""
    try:
        return val, (today - datetime.date.fromisoformat(val)).days
    except ValueError:
        return val or None, None


def table_exists(conn, table):
    """A table this store has never carried is a schema gap, not a data loss:
    init_db creates every one in production, so this only separates a real
    emptying from a fixture or a store that predates the table."""
    try:
        row = conn.execute("SELECT name FROM sqlite_master WHERE type='table' "
                           "AND name = ?", (table,)).fetchone()
    except sqlite3.Error:
        return False
    return bool(row)


# A table filled by a STEP several pipelines share, so no one pipeline's
# first heartbeat can excuse it: excused while empty until a date, then
# OVERDUE like any other. table -> (until, why). Additive, 10 October 2026.
AWAITING_STEP_UNTIL = {
    # 24 November 2026: both join the US weekly (Mondays) on merge.
    "us_witnesses": ("2026-12-08", "the witnesses read (tools/us_schedule.py) joins the US weekly "
                     "on merge; it fills on its next run while the House sits"),
    "lobbying": ("2026-12-08", "the lobbying step (tools/pull_ie_lobbying.py) joins the Ireland weekly "
                 "on merge; it fills on its next run"),
    "ad_spend": ("2026-12-08", "the ad spend step (tools/pull_ad_spend.py) joins the US weekly "
                 "on merge; it fills on its next run"),
    # Irish committee witnesses join the debates step on merge, 28 October
    # 2026; "IE debates" stamped long ago, so only a date can excuse them.
    "ie_testimony": ("2026-11-15", "committee witnesses (tools/ie_debates.py) join the "
                     "Ireland weekly's debates step on merge; they fill as it reads committee weeks"),
    # Forward agendas join the Holyrood (Fridays) and Senedd (Thursdays)
    # weeklies on merge, 15 October 2026: empty until their first Mini run.
    "sp_agenda": ("2026-10-31", "the forward-agenda step (tools/sp_agenda.py) joins the "
                  "Holyrood weekly on merge; it fills on its next Friday run"),
    "sd_agenda": ("2026-10-31", "the forward-agenda step (tools/sd_agenda.py) joins the "
                  "Senedd weekly on merge; it fills on its next Thursday run"),
    "ch_canton_acts": ("2026-10-31", "the cantons step (tools/ch_cantons.py) joins the "
                       "Switzerland weekly on merge; it fills on its next run"),
    "ch_canton_divisions": ("2026-10-31", "the cantons step (tools/ch_cantons.py) joins the "
                        "Switzerland weekly on merge; it fills on its next run"),
    # Poland's voivodeship assemblies join the Poland weekly (Sundays 04:00)
    # on merge, 13 October 2026: empty until its first Sunday run.
    "plr_reads": ("2026-10-25", "the sejmiki step (tools/pl_regions.py) joins the Poland weekly "
                  "on merge; it fills on its first Sunday run"),
    "plr_acts": ("2026-10-25", "the sejmiki step (tools/pl_regions.py) joins the Poland weekly "
                 "on merge; it fills on its first Sunday run"),
    "atl_items": ("2026-10-24", "the Landtage step (tools/at_landtage.py) joins the Austria "
                  "weekly on merge; it fills on its next run"),
    "atl_votes": ("2026-11-14", "Land votes (phase 2, tools/at_landtage.py) join the Austria "
                  "weekly on merge; they fill as decision pages are read"),
    "regional_agenda": ("2026-10-31", "the forward regional-agenda step "
                        "(tools/regional_agenda_step.sh) joins fourteen weeklies on merge; it "
                        "fills on the first of them"),
    "country_agenda": ("2026-10-24", "the week-ahead step (tools/country_agenda.py) joins "
                       "twelve country weeklies on merge; it fills on the first of them"),
    "country_petitions": ("2026-10-25", "the petitions step (tools/country_petitions.py) joins "
                          "eleven country weeklies on merge; it fills on the first of them"),
    "gov_docs": ("2026-10-26", "the gov docs step (tools/gov_docs_step.sh) joins 23 "
                     "country weeklies on merge; it fills on the first of them"),
    # Hungary's W-API (20 October 2026): the sitting days fill on the Hungary
    # weekly's first run after merge (Wednesdays 03:00 London).
    "hu_sittings": ("2026-10-29", "the W-API step (tools/hu_rollcalls.py) joins the Hungary "
                    "weekly on merge; it fills on its next Wednesday run"),
    "hu_committees": ("2026-10-29", "the W-API committees step (tools/hu_rollcalls.py step 4b) "
                      "joins the Hungary weekly on merge; it fills on its next Wednesday run"),
    "uy_decrees": ("2026-11-01", "the Uruguay weekly's secondary legislation step (IMPO's decrees, "
                   "20 October 2026) joins it on merge; it fills on the first Saturday run"),
    "sec_leg": ("2026-11-02", "the secondary legislation step (tools/secondary_leg_step.sh) "
                "joins 22 country weeklies on merge; it fills on the first with an instrument "
                "on our ground"),
    # Speeches added to two chamber steps that already stamp their heartbeat
    # with questions (11 October 2026, branch gaps-speeches): excused while
    # empty until the chamber has sat and spoken on our ground. The Sejm sits
    # again 20 to 23 October; the Câmara barely sat in the October election
    # month (the second round is 25 October).
    "pl_speeches": ("2026-11-08", "speeches added to the Polish chamber step (tools/"
                    "pl_chamber.py) 11 October 2026; they fill as the Sejm sits"),
    "mx_speeches": ("2026-11-30", "speeches added to the Mexican chamber layer (tools/"
                    "mx_chamber.py, 29 October 2026) on GitHub's fortnightly runner; they fill "
                    "once the Crónica's layout is confirmed by the sample fetch"),
    "br_speeches": ("2026-11-30", "speeches added to the Brazilian chamber step (tools/"
                    "br_chamber.py) 11 October 2026; they fill as the Câmara sits after the "
                    "election"),
    # Spain's regional layer joins the Spain weekly (Saturdays 08:30) on
    # merge, 12 October 2026: empty until its first Saturday run.
    "esr_reads": ("2026-10-18", "the Spanish regional step (tools/es_regions.py) joins the Spain "
                  "weekly on merge; it fills on its first Saturday run"),
    "esr_bills": ("2026-10-18", "the Spanish regional step (tools/es_regions.py) joins the Spain "
                  "weekly on merge; it fills on its first Saturday run"),
    "esr_laws": ("2026-10-18", "the Spanish regional step (tools/es_regions.py) joins the Spain "
                 "weekly on merge; it fills on its first Saturday run"),
    # Brazil's state-assemblies step joins the Brazil weekly (Saturdays
    # 09:30) on merge, 13 October 2026: empty until its first Saturday run.
    "brs_reads": ("2026-10-18", "the Brazilian state-assemblies step (tools/br_states.py) joins "
                  "the Brazil weekly on merge; it fills on its first Saturday run"),
    "brs_bills": ("2026-10-18", "the Brazilian state-assemblies step (tools/br_states.py) joins "
                  "the Brazil weekly on merge; it fills on its first Saturday run"),
    # Australia's states and territories join the Australia weekly (Fridays
    # 02:00) on merge, 13 October 2026: empty until its first Friday run.
    "aus_reads": ("2026-10-18", "the states and territories step (tools/au_states.py) joins the "
                  "Australia weekly on merge; it fills on its first Friday run"),
    "aus_bills": ("2026-10-18", "the states and territories step (tools/au_states.py) joins the "
                  "Australia weekly on merge; it fills on its first Friday run"),
    "aus_acts": ("2026-10-18", "the states and territories step (tools/au_states.py) joins the "
                 "Australia weekly on merge; it fills on its first Friday run"),
    "aus_members": ("2026-10-18", "the states and territories step (tools/au_states.py) joins the "
                    "Australia weekly on merge; it fills on its first Friday run"),
    # Belgium's communities and regions join the Belgium weekly (Saturdays
    # 02:30) on merge, 13 October 2026: empty until its first Saturday run.
    "ber_docs": ("2026-10-18", "the communities and regions step (tools/be_regions.py) joins "
                 "the Belgium weekly on merge; it fills on its first Saturday run"),
    # Argentina's provincial layer joins the Argentina weekly (Saturdays
    # 18:30) on merge, 13 October 2026: empty until its first Saturday run.
    "arp_reads": ("2026-10-18", "the Argentine provincial step (tools/ar_regions.py) joins the "
                  "Argentina weekly on merge; it fills on its first Saturday run"),
    "arp_laws": ("2026-10-18", "the Argentine provincial step (tools/ar_regions.py) joins the "
                 "Argentina weekly on merge; it fills on its first Saturday run"),
    "arp_bills": ("2026-10-18", "the Argentine provincial step (tools/ar_regions.py) joins the "
                  "Argentina weekly on merge; it fills on its first Saturday run"),
}


def awaiting_first_run(table, seen, today=None):
    """The reason an EMPTY table is excused, or None: only while the pipeline
    that fills it has never stamped a heartbeat (AWAITING_FIRST_RUN), or, for
    a shared step, until its date (AWAITING_STEP_UNTIL)."""
    step = AWAITING_STEP_UNTIL.get(table)
    if step:
        today = (today or datetime.date.today())
        if str(today) <= step[0]:
            return "{0} (until {1})".format(step[1], step[0])
    for pipeline, (tables, why) in AWAITING_FIRST_RUN.items():
        if table in tables and pipeline not in seen:
            return "{0}: {1}".format(pipeline, why)
    return None


def check(conn, today=None, log=print, quiet=False, found=None):
    """The overdue lines, for a human. `found`, if given, also receives one
    (key, age) per problem: a stable key, so --state can tell a problem it
    has reported from a new one, and its age in days (None when it has none)."""
    today = today or datetime.date.today()
    overdue = []
    found = found if found is not None else []

    def flag(key, age, text):
        overdue.append(text)
        found.append((key, age))

    log("PIPELINES  (did the workflow run at all?)")
    seen = {}
    try:
        for r in conn.execute("SELECT source, last_run FROM source_runs"):
            seen[r[0]] = r[1]
    except sqlite3.Error:
        log("  no heartbeat table yet: every workflow stamps one on its "
            "next successful push (tools/db_state.py).")
    for name, (days, grace, why) in sorted(PIPELINES.items()):
        last = seen.get(name)
        if not last:
            log("  {0:<20} NO HEARTBEAT YET   {1}".format(name, why))
            continue
        try:
            age = (today - datetime.date.fromisoformat(last)).days
        except ValueError:
            continue
        late = age > days + grace
        if late:
            flag("pipeline:" + name, age,
                 "{0} last published {1} days ago (expected every "
                 "{2})".format(name, age, days))
        if late or not quiet:
            log("  {0:<20} {1:>3} days ago{2}   {3}".format(
                name, age, "  <-- OVERDUE" if late else "", why))
    for name, why in sorted(PAUSED.items()):
        if not quiet:
            log("  {0:<20} PAUSED   {1}".format(name, why[:60]))

    if not quiet:
        log("")
    log("FEEDS  (is the source still answering?)")
    for table, col, days, grace, why in FEEDS:
        val, age = age_of(conn, table, col, today)
        if age is None:
            # AN EMPTY WATCHED FEED IS A FAULT, NOT SILENCE (17 Sept 2026).
            # This printed "NO DATA" and moved on, so it read the same whether
            # a feed had never been populated or had just lost every row. Five
            # EU tables were emptied by the 9 Sept store rebuild -- 21 plenary
            # divisions, the adopted texts, the consultations -- and the watch
            # that exists to catch exactly that said nothing for eight days
            # while the EU weekly was also being cancelled. A feed is listed
            # here because we expect rows in it; if it has none, say so loudly
            # and put it in ALLOWED_EMPTY with a reason once a human agrees.
            if not table_exists(conn, table):
                log("  {0:<22} NO TABLE   {1}".format(table, why))
                continue
            reason = ALLOWED_EMPTY.get(table)
            if reason:
                if not quiet:
                    log("  {0:<22} EMPTY BY DESIGN   {1}".format(table, reason))
                continue
            waiting = awaiting_first_run(table, seen)
            if waiting:
                if not quiet:
                    log("  {0:<22} AWAITING FIRST RUN   {1}".format(table, waiting))
                continue
            flag("empty:" + table, None,
                 "{0} holds NO ROWS AT ALL; it is watched because we "
                 "expect data in it ({1})".format(table, why))
            log("  {0:<22} NO ROWS AT ALL  <-- OVERDUE   {1}".format(table, why))
            continue
        late = age > days + grace
        if late:
            flag("feed:" + table, age,
                 "{0} last saw data {1} days ago (expected every "
                 "{2})".format(table, age, days))
        if late or not quiet:
            log("  {0:<22} {1:>3} days ago{2}   {3}".format(
                table, age, "  <-- OVERDUE" if late else "", why))
    # THE CLOBBER CHECK. A pipeline whose own heartbeat is fresh but
    # whose data is old either stored nothing or had its store
    # overwritten. Both are silent, and both are invisible to a
    # cadence test on either signal alone.
    if not quiet:
        log("")
    log("RAN BUT DID NOT LAND  (fresh pipeline, stale data)")
    flagged = False
    for name, tables in sorted(PIPELINE_FEEDS.items()):
        last = seen.get(name)
        if not last:
            continue
        try:
            pipe_age = (today - datetime.date.fromisoformat(last)).days
        except ValueError:
            continue
        cadence = PIPELINES.get(name, (7, 3, ""))[0]
        if pipe_age > cadence:
            continue          # it is simply overdue; reported above
        for table in tables:
            col = next((c for c, _d, _g, _n in
                        [(f[1], f[2], f[3], f[4]) for f in FEEDS
                         if f[0] == table]), "last_seen")
            _val, age = age_of(conn, table, col, today)
            # A week of slack: a feed legitimately quiet for a few days
            # inside a pipeline that ran is normal; a month is not.
            if age is not None and age > pipe_age + 7:
                flagged = True
                flag("lost:{0}:{1}".format(name, table), age,
                     "{0} ran {1} days ago but {2} has not refreshed in {3} "
                     "-- it stored nothing, or its store was overwritten"
                     .format(name, pipe_age, table, age))
                log("  {0:<20} ran {1}d ago, {2} is {3}d old   <-- LOST WORK"
                    .format(name, pipe_age, table, age))
    if not flagged:
        log("  nothing: every pipeline that ran has data as fresh as its run.")

    if not quiet:
        log("")
        log("WRITTEN ONCE PER ITEM  (an old date here means no new items)")
    # Reported even in quiet mode, because the ONE thing a write-once feed can
    # tell you is fatal: it holds nothing. A quiet month is why these are not
    # cadence-checked; an EMPTY table is not a quiet month, it is a wipe. The
    # 9 Sept store rebuild emptied eu_divisions of 21 plenary roll calls, and
    # this section printed "? days ago" beside it for eight days.
    for table, why in sorted(ONCE_EVER.items()):
        if table in PAUSED_TABLES:
            continue
        if not table_exists(conn, table):
            continue
        cols = [c[1] for c in conn.execute(
            "PRAGMA table_info({0})".format(table))]
        col = next((c for c in ("last_seen", "captured_at") if c in cols), None)
        val, age = age_of(conn, table, col, today) if col else (None, None)
        empty = conn.execute("SELECT COUNT(*) FROM {0}".format(table)).fetchone()[0] == 0
        waiting = awaiting_first_run(table, seen) if empty else None
        if waiting:
            if not quiet:
                log("  {0:<22} AWAITING FIRST RUN   {1}".format(table, waiting))
        elif empty and table not in ALLOWED_EMPTY:
            flag("empty:" + table, None,
                 "{0} is written once per item and holds NO ROWS AT "
                 "ALL: every row it had is gone ({1})".format(table, why))
            log("  {0:<22} NO ROWS AT ALL  <-- OVERDUE   {1}".format(table, why))
        elif not quiet:
            log("  {0:<22} {1:>3} days ago   {2}".format(
                table, age if age is not None else "?", why))
    return overdue


# --state: SAY A PROBLEM ONCE (docs/mac-mini-runner.md, step 5). Until
# 9 October 2026 this exited 1 every day an overdue source stayed overdue,
# so the same DM arrived daily and was learned to be ignored -- the failure
# mode the Monday retry-slot fix (tests/test_db_state.py) was written against.
# With --state it fails only for a problem it has not reported, or one that
# has grown a week (ESCALATE days) since it last said so: NI 12 days overdue
# is said at 12 and again at 19, not at 13, 14, 15. The daily health summary
# (tools/health_summary.py) still lists every overdue source, every day.
ESCALATE = 7


def triage(found, state, today):
    """(new, worse, known, resolved, next_state) for this run's problems.

    found: [(key, age)] from check(). state: {key: {"first", "reported_age",
    "reported"}} from the last run. A problem with no age (an emptied table)
    never grows, so it is said once until it clears.
    """
    today_s = today.isoformat()
    new, worse, known, nxt = [], [], [], {}
    for key, age in found:
        was = state.get(key)
        if was is None:
            new.append(key)
            nxt[key] = {"first": today_s, "reported_age": age, "reported": today_s}
        elif age is not None and was.get("reported_age") is not None \
                and age >= was["reported_age"] + ESCALATE:
            worse.append(key)
            nxt[key] = dict(was, reported_age=age, reported=today_s)
        else:
            known.append(key)
            nxt[key] = was
    resolved = sorted(k for k in state if k not in nxt)
    return new, worse, known, resolved, nxt


def load_state(path):
    try:
        with open(path, encoding="utf-8") as handle:
            return json.load(handle)
    except (OSError, ValueError):
        return {}


def save_state(path, state):
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(state, handle, indent=2, sort_keys=True)
        handle.write("\n")


def _arg(name):
    if name in sys.argv:
        i = sys.argv.index(name)
        if i + 1 < len(sys.argv):
            return sys.argv[i + 1]
    return None


def main():
    quiet = "--quiet" in sys.argv
    state_path = _arg("--state")
    conn = sqlite3.connect(os.path.join(ROOT, "data", "parl-monitor.db"))
    found = []
    overdue = check(conn, quiet=quiet, found=found)
    stamped = set()
    if conn.execute("SELECT name FROM sqlite_master WHERE type='table' AND "
                    "name='source_runs'").fetchone():
        stamped = {r[0] for r in conn.execute("SELECT source FROM source_runs")}
    conn.close()
    print("")
    if overdue:
        # LOUD, and non-zero: this workflow is watched by the failure
        # alert, so an overdue source becomes a DM rather than a line in a
        # log nobody opens.
        print("{0} SOURCE(S) OVERDUE:".format(len(overdue)))
        for line in overdue:
            print("  * {0}".format(line))
        if state_path:
            return report_against_state(found, overdue, state_path)
        return 1
    if state_path:
        _new, _worse, _known, resolved, nxt = triage([], load_state(state_path),
                                                     datetime.date.today())
        if resolved:
            print("Cleared since last run: {0}".format(", ".join(resolved)))
        save_state(state_path, nxt)
    missing = sorted(n for n in PIPELINES if n not in stamped)
    if missing:
        print("Feeds are within cadence. {0} pipeline(s) have not stamped a "
              "heartbeat yet, so whether they RAN is still unknown: {1}"
              .format(len(missing), ", ".join(missing)))
        return 0
    print("Every pipeline and feed is within its expected cadence.")
    return 0


def report_against_state(found, overdue, state_path):
    """Exit 1 only for what is new or a week worse; save what was said."""
    new, worse, known, resolved, nxt = triage(
        found, load_state(state_path), datetime.date.today())
    text = dict((k, line) for (k, _a), line in zip(found, overdue))
    print("")
    for label, keys in (("NEW", new), ("WORSE", worse)):
        for key in keys:
            print("  {0}: {1}".format(label, text[key]))
    if known:
        print("  {0} already reported and no worse (listed in the daily "
              "health summary).".format(len(known)))
    if resolved:
        print("  Cleared since last run: {0}".format(", ".join(resolved)))
    save_state(state_path, nxt)
    return 1 if (new or worse) else 0


if __name__ == "__main__":
    sys.exit(main())
