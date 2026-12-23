"""The history backfill's plans, country by country and kind by kind (23
October 2026: Chris, "backfill everyone back to 2010" ... "I mean votes and
everything we record"). The framework is src/history_backfill.py.

Each plan runs an EXISTING collector with the argument that selects a past
period (a term, a legislature, a session, a year), so the source, the parser
and the storage rule (only items on our ground where the weekly applies it;
every division and the roster where the weekly keeps them) stay the weekly's.
A plan the collector cannot yet serve says why (status needs-code, with the
constant to change), and a source that refuses us is never asked (blocked).

ESTIMATES are orders of magnitude from the scope docs' counts (sittings,
votes, questions a term) and the collectors' request patterns (a list page
per N items, one detail per item read): what a term costs at the plan's
pace. They size the job; the run's own 'requests this run' line measures it.

History checked live on 23 October 2026 (10 requests for votes, 9 for
questions; each plan's note says what was asked):
  * abgeordnetenwatch /parliament-periods?parliament=5: Bundestag ids 83
    (2009-10-27 to 2013-10-22), 97, 111, 132, 161.
  * data.assemblee-nationale.fr: the scrutins zip at the collector's path
    exists for the 16th and 17th legislatures only; the 15th and 14th are
    named Scrutins_XV / Scrutins_XIV (the 14th's is 0.7 MB); the 13th
    (2007-2012) has none.
"""

from __future__ import annotations

import datetime

from src.history_backfill import Period, Plan

TODAY = datetime.date.today().isoformat()
CL_REPORTS_AGAIN = ("2026",) + tuple(str(y) for y in range(2010, 2019))
B = "{budget}"
# The sitting terms' backfills stop here: the weeklies' speeches and questions
# begin in September 2026 (the parity layers of 10 October looked back to it).
WEEKLIES_FROM = "2026-10-01"


def terms(tool, flag, rows, extra=(), budget=True, per=0):
    """Periods for a collector taking one term per run, newest first. `rows`
    is [(term, start, end, est_requests?)], end '' for the open one."""
    out = []
    for row in rows:
        term, start, end = row[:3]
        est = row[3] if len(row) > 3 else per
        argv = ["tools/" + tool, flag, str(term)] + list(extra)
        if budget:
            argv += ["--budget-seconds", B]
        out.append(Period("{0}-{1}".format(flag.strip("-"), term), start, end, tuple(argv), est))
    return tuple(out)


def years(tool, argv_for, first=2010, last=None, per=0, prefix="", hosts=()):
    """One period a calendar year, newest first; argv_for(year, start, end).
    hosts: the host each year reads (history_backfill.Period.hosts)."""
    last = last or int(TODAY[:4])
    out = []
    for y in range(last, first - 1, -1):
        start, end = "{0}-01-01".format(y), "{0}-12-31".format(y)
        out.append(Period(prefix + str(y), start, "" if y == int(TODAY[:4]) else end,
                          tuple(["tools/" + tool] + list(argv_for(y, start, end))), per,
                          hosts=tuple(hosts)))
    return tuple(out)


def once(label, start, argv, est=0):
    """A single period: a collector that reads from a date to today and
    resumes by itself (it skips what it already stored)."""
    return (Period(label, start, "", tuple(argv), est),)


# --- VOTES (divisions with every member's position) and their rosters -----------------

# Slovakia (27 October 2026: Chris, "build the Zenodo readers"): each term's
# open-data votes, then that term's positions from the Zenodo voting dataset
# (tools/sk_zenodo_votes.py needs the open data's rows to check against), and
# the 9th term's still-owed positions up to the dataset's end (December 2024).
SK_TERMS = ((8, "2020-03-20", "2023-10-24", 300), (7, "2016-03-23", "2020-03-19", 300),
            (6, "2012-04-04", "2016-03-22", 300), (5, "2010-07-08", "2012-04-03", 200),
            (4, "2006-07-04", "2010-07-07", 300))


def sk_zenodo_votes(term, start, end, since="2010-01-01"):
    return Period("zenodo-{0}".format(term), start, end,
                  ("tools/sk_zenodo_votes.py", "--term", str(term), "--since", since,
                   "--until", end, "--budget-seconds", B), 6)


SK_VOTE_PERIODS = (sk_zenodo_votes(9, "2023-10-25", "2024-12-31", since="2023-10-25"),) + tuple(
    p for term, start, end, est in SK_TERMS
    for p in terms("sk_rollcalls.py", "--term", [(term, start, end, est)],
                   extra=("--positions", "none", "--no-documents"))
    + (sk_zenodo_votes(term, start, end),))

VOTES = [
    # United Kingdom. Before the Commons Votes API (9 March 2016) the
    # divisions come from Hansard (title-matched to the ledger, the rest to
    # the review queue; Commons only); since, from the Votes APIs. Both by
    # year, as backfill.yml runs them.
    Plan("uk", "votes", "ready",
         "Hansard divisions to March 2016, then the Commons and Lords Votes APIs",
         "2010-01-01",
         "As the weekly: divisions found by the sweep terms and on our ground; "
         "pull_division_rolls keeps every Commons position since July 2024. Lords before "
         "March 2016: the Lords Votes API itself (it reaches back before 2016; the Hansard "
         "path is Commons only), run Lords-only so the Commons years are not swept twice.",
         periods=years("backfill_divisions.py", lambda y, s, e: [max(s, "2016-03-09"), e],
                       first=2016, per=600, prefix="votes-api-")
         + years("backfill_hansard_divisions.py", lambda y, s, e: [s, min(e, "2016-03-08")],
                 first=2010, last=2016, per=900, prefix="hansard-")
         + years("backfill_divisions.py",
                 lambda y, s, e: [s, min(e, "2016-03-08"), "--house", "Lords"],
                 first=2010, last=2016, per=300, prefix="lords-")
         # London Assembly (13 December 2026): Plenary votes and questions to
         # the Mayor from Modern.gov, a year a run (tools/la_pull.py).
         + years("la_pull.py", lambda y, s, e: ["--year", str(y)], first=2010, per=150,
                 prefix="la-", hosts=("www.london.gov.uk",)),
         hosts=("commonsvotes-api.parliament.uk", "lordsvotes-api.parliament.uk",
                "hansard-api.parliament.uk", "www.london.gov.uk")),
    # Scotland: one year of votesmotion a request; the motions dump first
    # (a division is classified only when its motion is in sp_items).
    Plan("sp", "votes", "ready", "Holyrood open data: votesmotion by year (and the motions dump)",
         "1999", "Every division and every MSP's vote, as the weekly.",
         periods=once("motions", "2010-01-01", ["tools/sp_pull.py", "--motions-since",
                                                "2010-01-01"], 3)
         + years("sp_divisions.py", lambda y, s, e: ["--year", str(y)], per=2),
         hosts=("data.parliament.scot",)),
    # Wales: the Record's XML export starts with the Fifth Senedd (May 2016).
    Plan("sd", "votes", "ready", "record.senedd.wales XMLExport, by Senedd",
         "2016-05-11",
         "The Fourth Assembly (2011-2016) is not exported: 2010 to May 2016 cannot be filled.",
         periods=(Period("parl-700", "2021-05-06", "2026-05-06",
                         ("tools/sd_divisions.py", "--parl", "700", "--floor", "2021-05-06"), 900),
                  Period("parl-401", "2016-05-11", "2021-05-05",
                         ("tools/sd_divisions.py", "--parl", "401", "--floor", "2016-05-11"), 900)),
         hosts=("record.senedd.wales",)),
    # Northern Ireland: one request a year; every division stored, member
    # votes for the classified ones.
    Plan("ni", "votes", "ready", "data.niassembly.gov.uk divisions, a year a request",
         "2011", "Member votes for classified divisions (--classified); run ni_classify "
         "--apply between passes, as backfill.yml does.",
         periods=once("since-2010", "2010-01-01", ["tools/ni_divisions.py", "--since",
                                                   "2010-01-01", "--classified"], 400),
         hosts=("data.niassembly.gov.uk",)),
    Plan("ie", "votes", "ready", "Oireachtas API divisions, members and bills by Dáil/Seanad",
         "1922",
         "Every division, every vote, every member (full, as the weekly).",
         periods=tuple(
             Period("dail-{0}".format(d), start, end,
                    ("tools/ie_rollcalls.py", "--dail", str(d), "--seanad", str(s), "--since",
                     max(start, "2010-01-01"), "--budget-seconds", B), 2500)
             for d, s, start, end in ((33, 26, "2020-02-08", "2024-11-28"),
                                      (32, 25, "2016-02-26", "2020-02-07"),
                                      (31, 24, "2011-02-25", "2016-02-25"),
                                      (30, 23, "2007-05-24", "2011-02-24"))),
         hosts=("api.oireachtas.ie", "data.oireachtas.ie")),
    Plan("de", "votes", "ready",
         "abgeordnetenwatch API (written permission) by Bundestag legislature",
         "2009-10-27",
         "Named votes with every MdB's position. Permission: at most 1 request a second, "
         "large pulls 22:00-06:00, so the plan runs only then.",
         periods=terms("de_rollcalls.py", "--legislature",
                       [(132, "2021-10-26", "2025-03-24", 900),
                        (111, "2017-10-24", "2021-10-25", 900),
                        (97, "2013-10-22", "2017-10-24", 700),
                        (83, "2009-10-27", "2013-10-22", 700)],
                       extra=("--parliament", "5")),
         hosts=("www.abgeordnetenwatch.de",), quiet_hours=(22, 6)),
    Plan("fr", "votes", "ready",
         "Assemblée open data: Scrutins and Dossiers zips per legislature, AMO30 for the voters",
         "2012-06-20",
         "The 15th and 14th are read from their archived zips (Scrutins_XV, Dossiers_Legislatifs_"
         "XIV ...; tools/fr_rollcalls.ARCHIVED): offline on 23 October 2026 they gave 4,417 and "
         "1,354 scrutins (the 14th's file stops at 24 November 2016). The 13th (2007-2012) has "
         "no scrutins in open data, so 2010 to June 2012 cannot be filled.",
         periods=terms("fr_rollcalls.py", "--legislature", [(16, "2022-06-22", "2024-06-09", 6),
                                                            (15, "2017-06-21", "2022-06-21", 4),
                                                            (14, "2012-06-20", "2017-06-20", 4)],
                       budget=False)
         # The Senate's database dump holds 5,015 scrutins from October 2006; the weekly
         # keeps the 2024-25 session on, and the store had none before October 2023 (11
         # December 2026). One 16 MB download, so no time budget.
         + (Period("senat-2006", "2006-10-04", "2023-10-01",
                   ("tools/fr_senat.py", "--force", "--first-session", "2006"), 5,
                   hosts=("data.senat.fr",)),),
         hosts=("data.assemblee-nationale.fr",)),
    Plan("nl", "votes", "ready", "Tweede Kamer OData: Besluit/Stemming from a date",
         "2008-09-09",
         "Every decision and position, as the weekly. One window from 2010 (the collector has "
         "no end date) that resumes by itself; members: the current roster only, so earlier "
         "voters are added as the weekly adds absent ones.",
         periods=once("since-2010", "2010-01-01", ["tools/nl_rollcalls.py", "--since",
                                                   "2010-01-01", "--budget-seconds", B], 9000)
         # The Eerste Kamer's vote pages reach back to 2015; only the Senate of June 2023
         # on had been read (11 December 2026). Some 150 pages, newest first.
         + (Period("eerste-kamer", "2010-01-01", "2023-06-13",
                   ("tools/nl_eerstekamer.py", "--since", "2010-01-01", "--budget-seconds", B),
                   160, hosts=("www.eerstekamer.nl",)),),
         hosts=("gegevensmagazijn.tweedekamer.nl",)),
    Plan("pl", "votes", "ready", "Sejm API: sittings and votings by term",
         "2007-11-05",
         "Every voting and position, the term's MPs. Whether the API holds the 6th term's "
         "votings is not documented: the first run says.",
         periods=terms("pl_rollcalls.py", "--term",
                       [(9, "2019-11-12", "2023-11-12", 7000), (8, "2015-11-12", "2019-11-11", 7000),
                        (7, "2011-11-08", "2015-11-11", 7000), (6, "2007-11-05", "2011-11-07", 6000)],
                       extra=("--recent", "0")),
         hosts=("api.sejm.gov.pl",)),
    Plan("pt", "votes", "ready",
         "Assembleia da República Dados Abertos: the Iniciativas file per legislature",
         "1976",
         "Group-level votes on initiatives, as the weekly (66-100 MB a file, few requests).",
         periods=terms("pt_rollcalls.py", "--legislature",
                       [("XVI", "2024-03-26", "2025-06-02", 10), ("XV", "2022-03-29", "2024-03-25", 10),
                        ("XIV", "2019-10-25", "2022-03-28", 10), ("XIII", "2015-10-23", "2019-10-24", 10),
                        ("XII", "2011-06-20", "2015-10-22", 10), ("XI", "2009-10-15", "2011-06-19", 10)])
         # 11 December 2026: the XIII's and XIV's files leave out their first session;
         # the bills on our ground from their own pages (some 40 s each).
         + tuple(Period("pages-" + leg, s0, e0, ("tools/pt_bill_pages.py", "--legislature", leg,
                                                 "--budget-seconds", B), 60)
                 for leg, s0, e0 in (("XIV", "2019-10-25", "2020-09-14"),
                                     ("XIII", "2015-10-23", "2016-09-14"))),
         hosts=("www.parlamento.pt", "app.parlamento.pt")),
    Plan("at", "votes", "ready",
         "Parliament Filter API items by Gesetzgebungsperiode; history pages for votes",
         "1918",
         "Party-level votes from the history pages of items on our ground, as the weekly; "
         "members: the current roster only (WFW_002/005).",
         periods=terms("at_rollcalls.py", "--gp",
                       [("XXVII", "2019-10-23", "2024-10-23", 1500), ("XXVI", "2017-11-09", "2019-10-22", 800),
                        ("XXV", "2013-10-29", "2017-11-08", 1500), ("XXIV", "2008-10-28", "2013-10-28", 1500)]),
         hosts=("www.parlament.gv.at",)),
    Plan("ch", "votes", "ready", "ws.parlament.ch OData: National Council votes by period",
         "2003-12-01",
         "Businesses of an earlier period are read whole by their submission period. Council "
         "of States: name-list votes from spring 2014 to winter 2021 from the Bulletin's PDF "
         "protocols (about 1,800, one request each; src/ch_sr_bulletin.py), the xlsx sheets "
         "from spring 2022; none before 2014.",
         periods=terms("ch_rollcalls.py", "--period",
                       [(51, "2019-12-02", "2023-12-03", 3000), (50, "2015-11-30", "2019-12-01", 3000),
                        (49, "2011-12-05", "2015-11-29", 3000), (48, "2007-12-03", "2011-12-04", 3000)],
                       ),
         hosts=("ws.parlament.ch", "www.parlament.ch")),
    Plan("it", "votes", "ready",
         "Senate: its open data files on GitHub (16th to 18th); "
         "Camera: Openpolis (18th), the sitting records' PDFs (16th, 17th)",
         "2008-04-29",
         "Each legislature twice: the Senate, then the Camera. dati.senato.it refuses us (19 November "
         "2026), so every legislature's Senate votes are read from the files the Senate publishes "
         "on GitHub (tools/it_senato_dump.py, CC BY 3.0; "
         "they hold no vote of January to September 2017). Openpolis lists the 18th's Camera votes and "
         "none of the 17th's or 16th's, and dati.camera.it answers 503 (11 December 2026), so "
         "those two are read from the sitting records' vote annexes "
         "(tools/it_stenografici.py).",
         periods=tuple(
             p for leg, s, e in ((18, "2018-03-23", "2022-10-12"), (17, "2013-03-15", "2018-03-22"),
                                 (16, "2008-04-29", "2013-03-14"))
             for p in (
                 # 14 December 2026: dati.senato.it refused the 18th from 19 November
                 # (3,423 requests never sent); the GitHub files hold the 18th whole.
                 Period("senato-{0}{1}".format(leg, "-dump" if leg == 18 else ""), s, e,
                        ("tools/it_senato_dump.py", "--legislature", str(leg),
                         "--budget-seconds", B), 600),
                 Period("camera-{0}".format(leg), s, e,
                        ("tools/it_rollcalls.py", "--legislature", str(leg), "--no-senate",
                         "--positions-chamber", "camera", "--budget-seconds", B), 8000)
                 if leg == 18 else
                 Period("camera-{0}".format(leg), s, e,
                        ("tools/it_stenografici.py", "--legislature", str(leg),
                         "--budget-seconds", B), 5000))),
         hosts=("dati.senato.it", "raw.githubusercontent.com", "service.opdm.openpolis.io",
                "documenti.camera.it"),
         refusals_to_close=1),
    Plan("sk", "votes", "ready",
         "NR SR open data (/opendata/ only): votes, prints and members by term; members' "
         "positions from Müller's voting dataset (Zenodo 18818472, CC BY 4.0)",
         "1994",
         "The open data gives each vote and its totals (--positions none and --no-documents: "
         "positions are on /web/ pages the owner does not let programs read, OWNER_SCOPES). "
         "Each term's zenodo-<t> period then fills the positions from 2010 from Vladimír "
         "Müller's NR SR Parliamentary Voting Dataset (doi:10.5281/zenodo.18818472, CC BY 4.0; "
         "tools/sk_zenodo_votes.py): members matched by name in the term's open-data roster, "
         "each vote stored only when its four totals agree with the open data, never over "
         "positions already stored (the 9th term's from nrsr.sk or the Žltá Stopa mirror). "
         "Measured on a scratch store, 27 October 2026: every member name matched in terms 4 "
         "to 9; 20,119 of the 20,203 open votes of 2010 to 2023 filled.",
         periods=SK_VOTE_PERIODS,
         hosts=("www.nrsr.sk", "zenodo.org"), slow_hosts={"zenodo.org": 10.0},
         refusals_to_close=1),
    Plan("us", "votes", "ready",
         "House Clerk roll calls by Congress, with GovInfo BILLSTATUS and the legislators files",
         "1990",
         "House roll calls with every position, by Congress (senate.gov refuses the Mini "
         "and GitHub, so --no-senate); then the Senate's, a year at a time, from the "
         "Congressional Record (tools/us_senate_record.py --history: names matched to the "
         "senators in office that day; 18 November 2026). The store's Senate votes begin "
         "in January 2025. BILLSTATUS before the 113th Congress: the first run says.",
         periods=terms("us_rollcalls.py", "--congress",
                       [(118, "2023-01-03", "2025-01-03", 1500), (117, "2021-01-03", "2023-01-03", 1500),
                        (116, "2019-01-03", "2021-01-03", 1500), (115, "2017-01-03", "2019-01-03", 1500),
                        (114, "2015-01-06", "2017-01-03", 1400), (113, "2013-01-03", "2015-01-03", 1400),
                        (112, "2011-01-05", "2013-01-03", 1700), (111, "2009-01-06", "2011-01-03", 1700)],
                       extra=("--no-senate",))
         + years("us_senate_record.py", lambda y, s0, e0: ["--history", "--since", s0,
                                                           "--until", e0, "--budget-seconds", B],
                 first=2009, last=2024, per=900, prefix="senate-", hosts=("www.govinfo.gov",)),
         hosts=("clerk.house.gov", "www.govinfo.gov", "unitedstates.github.io")),
    Plan("ca", "votes", "ready",
         "openparliament.ca API (documented; the House's own hosts refuse us): divisions by session",
         "2010-03-03",
         "Every division; ballots on our ground only, as the weekly. Senate votes are "
         "published from 42-1 (December 2015) on sencanada.ca: not in this plan.",
         periods=tuple(
             Period(s, start, end, ("tools/ca_openparliament.py", "--session", s, "--only",
                                    "divisions", "--budget-seconds", B), est)
             for s, start, end, est in (("44-1", "2021-11-22", "2025-03-23", 300),
                                        ("43-2", "2020-09-23", "2021-08-15", 120),
                                        ("43-1", "2019-12-05", "2020-08-18", 60),
                                        ("42-1", "2015-12-03", "2019-09-11", 450),
                                        ("41-2", "2013-10-16", "2015-08-02", 250),
                                        ("41-1", "2011-06-02", "2013-09-13", 400),
                                        ("40-3", "2010-03-03", "2011-03-26", 150))),
         hosts=("api.openparliament.ca",)),
    Plan("br", "votes", "ready",
         "Câmara and Senado Dados Abertos: votes from a year",
         "2003",
         "Every vote and position, as the weekly. One window from 2010 (--from-year) that "
         "resumes by itself; the roster is the current legislature's.",
         periods=once("since-2010", "2010-01-01", ["tools/br_rollcalls.py", "--from-year", "2010",
                                                   "--budget-seconds", B], 40000)
         # 11 December 2026: 2015-17 again, some 310 votes missing, and 1998-99 for the
         # true dates of the 32 the API had filed under those years.
         + (Period("senado-2015-17", "2015-01-01", "2017-12-31",
                   ("tools/br_rollcalls.py", "--senado-years", "1998,1999,2015,2016,2017"), 5,
                   hosts=("legis.senado.leg.br",)),),
         hosts=("dadosabertos.camara.leg.br", "legis.senado.leg.br")),
    Plan("cl", "votes", "ready",
         "Cámara opendata (votes by year); Senate votes per bill on our ground",
         "2002",
         "The Cámara's roster is the current period's only (retornarDiputadosPeriodoActual). "
         "15 November 2026: the backfill reads the Cámara only (--no-senate). www.senado.cl "
         "answers the Mini 403 on every run, and that refusal, the run's last line, made the "
         "drain leave the whole plan out although the Cámara half was never refused. The "
         "Senate's per-bill votes on our ground stay with the weekly. --no-members too: the "
         "roster step asks www.senado.cl for the senators (403 again) and the weekly reads "
         "both rosters anyway.",
         periods=once("since-2010-camara", "2010-01-01",
                      ["tools/cl_rollcalls.py", "--since", "2010-01-01", "--no-senate",
                       "--no-members", "--budget-seconds", B], 8000)
         # The Senate's hosts answer us with a bot check, so the Internet Archive's
         # copies of its vote pages, 2009 to 2024 (11 December 2026; some 2,600).
         + (Period("senado-archive", "2009-01-01", "",
                   ("tools/cl_senate_wayback.py", "--budget-seconds", B), 2700,
                   hosts=("web.archive.org", "datos.bcn.cl")),
            # 11 December 2026: the votes of 2022-26 kept under a printed name.
            Period("senado-names", "2022-12-13", "2026-12-11",
                   ("tools/cl_senate_wayback.py", "--relink"), 3, hosts=("datos.bcn.cl",)),),
         hosts=("opendata.camara.cl", "tramitacion.senado.cl")),
    Plan("ec", "votes", "ready", "Asamblea Nacional ecurul open data by legislative period",
         "2009-07-31",
         "Every vote and position; the member register holds every member since 2009. "
         "Periods 6 and 7 (2021 to 2025) were missed until 11 December 2026: the store held no "
         "vote between them and the weekly's period 8.",
         periods=terms("ec_rollcalls.py", "--period",
                       [(7, "2023-11-17", "2025-05-13", 1000), (6, "2021-05-14", "2023-05-17", 1500),
                        (5, "2017-05-14", "2021-05-13", 3000), (4, "2013-05-14", "2017-05-13", 3000),
                        (2, "2009-07-31", "2013-05-13", 3000)], extra=("--full",)),
         hosts=("datos.asambleanacional.gob.ec",)),
    Plan("gt", "votes", "ready", "Congreso de Guatemala: sessions and roll calls from a date",
         "2009-03-12",
         "Positions from 2011 (electronic voting); members: the current roster only. Behind "
         "an Incapsula challenge to the Mini: paced at 5 s, closed at the first refusal. "
         "The route that works is GitHub's runner: jobs/gt-history-backfill.sh -> "
         "gt-history.yml (15 November 2026), each run resuming from the store.",
         periods=once("since-2010", "2010-01-01", ["tools/gt_rollcalls.py", "--since", "2010-01-01",
                                                   "--budget-seconds", B], 6000),
         hosts=("www.congreso.gob.gt",), refusals_to_close=1),
    # Needs code, blocked, excluded, none.
    Plan("au", "votes", "ready", "OpenAustralia day files (documented), by Parliament and chamber",
         "2006-02",
         "au_rollcalls.PARLIAMENTS now holds the 42nd to 45th. Every division with every vote. "
         "Every office spell comes from OpenAustralia's member files (the handbook API names "
         "current members only). The first pass ran with --no-members and stored every "
         "division short of its departed members' votes (29 October 2026: 4,821); the r2 "
         "periods pull the members and --refill re-reads those days. "
         "Never aph.gov.au or parlinfo (WAF 403). The 46th and 47th were first read for the "
         "Senate only (the puberty blocker audit, 13 October 2026), so their House days "
         "were never read (13 November 2026 audit: no House division from 5 April 2019 to "
         "22 July 2025); the house periods read them, members first.",
         periods=tuple(
             Period("{0}-house".format(parl), s0, e0,
                    ("tools/au_rollcalls.py", "--parliament", str(parl), "--chamber", "house",
                     "--no-acts", "--budget-seconds", B), 600)
             for parl, s0, e0 in ((47, "2022-07-26", "2025-03-28"), (46, "2019-07-02", "2022-04-11"))
         ) + tuple(
             Period("{0}-{1}-r2".format(parl, ch), s0, e0,
                    ("tools/au_rollcalls.py", "--parliament", str(parl), "--chamber", ch,
                     "--refill", "--no-acts", "--budget-seconds", B), 600)
             for parl, s0, e0 in ((45, "2016-08-30", "2019-04-11"), (44, "2013-11-12", "2016-05-09"),
                                  (43, "2010-09-28", "2013-08-05"), (42, "2008-02-12", "2010-07-19"))
             for ch in ("house", "senate")
         ) + tuple(
             # New South Wales, both Houses, a Hansard year at a time (13 November
             # 2026 audit: the states held nothing before 2025, so the 2019 abortion
             # vote was missing). The weekly reads this year and last; these
             # periods read back to 2010 through the same reader (tools/au_nsw_history.py). Whether the API's
             # older years carry the same table of contents is untested: a year it
             # cannot read is a gap, and the first run says.
             Period("nsw-{0}".format(y), "{0}-01-01".format(y), "{0}-12-31".format(y),
                    ("tools/au_nsw_history.py", "--year", str(y), "--budget-seconds", B), 400)
             for y in range(int(TODAY[:4]) - 2, 2009, -1)
         ) + tuple(
             # 13 November 2026: 2010-2015 were read and marked done with no
             # division, because their tables of contents write <division pos=..>
             # and name the voters ('Mr Anderson', id 0). The r2 periods read
             # those years again with the fixed parser.
             Period("nsw-{0}-r2".format(y), "{0}-01-01".format(y), "{0}-12-31".format(y),
                    ("tools/au_nsw_history.py", "--year", str(y), "--reread-before", "2026-11-14",
                     "--budget-seconds", B), 400)
             for y in range(2015, 2009, -1)
         ) + tuple(
             # 15 November 2026: the r2 reads left 3,380 votes under names
             # ('Reverend Nile', 'Mr R. C. Williams') because the resolver knew
             # only members seen that day and first_seen never moved back. The
             # r3 periods read 2015-2010 again so member spans rebuild and the
             # wider resolver (initials, honorifics, chamber) names them.
             Period("nsw-{0}-r3".format(y), "{0}-01-01".format(y), "{0}-12-31".format(y),
                    ("tools/au_nsw_history.py", "--year", str(y), "--reread-before", "2026-11-16",
                     "--budget-seconds", B), 400)
             for y in range(2015, 2009, -1)
         ) + tuple(
             # 22 December 2026: four divisions (12 May 2010 Council, 28 February
             # 2013 Assembly) still hold an old read that gave Mr and Ms Robertson
             # (and one other pair) the same member, losing a vote. Today's
             # resolver tells them apart; r4 reads those two years again.
             Period("nsw-{0}-r4".format(y), "{0}-01-01".format(y), "{0}-12-31".format(y),
                    ("tools/au_nsw_history.py", "--year", str(y), "--reread-before", "2026-12-23",
                     "--budget-seconds", B), 400)
             for y in (2013, 2010)
         ) + (
             # 15 November 2026 (Chris: "Build and run it now"): the Northern
             # Territory's divisions from the Minutes of Proceedings on the NT
             # Library's Territory Stories, since the 15th Assembly. The weekly
             # looks at 400 new records a run; this drains the first backlog
             # (about 4,000 records of Minutes size) and exits 3 until done.
             Period("nt-15th-assembly", "2024-08-27", "",
                    ("tools/au_states.py", "--sources", "nt-votes", "--nt-records", "2500",
                     "--nt-days", "150", "--budget-seconds", B), 4000),
             # 17 November 2026: the first pass ran names together where the
             # grid's columns sit close ('Mr Charls Mr Edgington'), took a
             # numbered paper for the item of business, and kept to 3-40 page
             # records (53 of 69 meetings). r2 reads every day again and looks
             # at the 2-page and 41-60-page records too.
             Period("nt-15th-assembly-r2", "2024-08-27", "",
                    ("tools/au_states.py", "--sources", "nt-votes", "--nt-records", "4000",
                     "--nt-days", "150", "--nt-reread-before", "2026-11-17", "--budget-seconds", B),
                    4000),) + tuple(
             # 23 November 2026 (gap audit): the other states' weekly reads a
             # 400-day window (Queensland 120, Tasmania 180), so before mid-2025
             # they held nothing, and the assisted dying, abortion and
             # conversion practices votes of sitting members were missing. Each
             # period is the weekly's own reader with --since: back to 2010, no
             # per-run caps, the budget stopping it (exit 3) and the next run
             # skipping the days already read. Whether each source's older
             # records keep today's format is untested: an unreadable one is a
             # gap, and the first run says.
             Period("{0}-since-2010".format(st), "2010-01-01", "",
                    ("tools/au_states.py", "--sources", "{0}-votes".format(st), "--since", "2010-01-01",
                     "--budget-seconds", B), est, hosts=(host,))
             for st, host, est in (("vic", "www.parliament.vic.gov.au", 1300),
                                   ("sa", "dynamic-content-api.parliament.sa.gov.au", 2600),
                                   ("tas", "search.parliament.tas.gov.au", 2400),
                                   ("act", "www.hansard.act.gov.au", 900),
                                   ("qld", "documents.parliament.qld.gov.au", 2500))) + (
             # 16 December 2026: the Northern Territory before the 15th Assembly.
             # The Minutes of 2010 to 2024 are on Territory Stories far below
             # the weekly's handle floor; the history read finds them by the
             # library's search, a year at a time (about 50 sitting days a
             # year, 12 days a run by default: --nt-days lifts it).
             Period("nt-since-2010", "2010-01-01", "",
                    ("tools/au_states.py", "--sources", "nt-votes", "--since", "2010-01-01",
                     "--nt-records", "1500", "--nt-days", "200", "--budget-seconds", B), 3000,
                    hosts=("territorystories.nt.gov.au",)),),
         hosts=("data.openaustralia.org.au", "api.parliament.nsw.gov.au", "territorystories.nt.gov.au",
                "ntdl-territorystories.s3.amazonaws.com", "www.parliament.vic.gov.au",
                "dynamic-content-api.parliament.sa.gov.au", "search.parliament.tas.gov.au",
                "www.hansard.act.gov.au", "documents.parliament.qld.gov.au")),
    Plan("eu", "votes", "ready", "EP open data API (documented): a year's sittings and their roll calls",
         "2019",
         "eu_rollcalls --year: every sitting of the year, the roll calls of the votes on our "
         "ground, the roster of the year's term. Asked 23 October 2026: the API lists no "
         "meetings for 2012 or 2018 (answered 500 for 2019 that day): before the 9th term the "
         "roll calls are only in the EP's minutes, not the API. And the API's vote-results "
         "carry no tallies or positions before 2024 (8 December 2026): the rcv- periods read "
         "the 9th term's roll calls from the minutes' RCV annex XML (tools/eu_rcv.py, 10 "
         "December 2026).",
         # 15 December 2026: the adopted texts FIRST. eu_texts read only the sitting
         # year, so no roll call of 2019-25 could take its text's areas (a vote
         # titled "Gender Equality Strategy 2025" names nothing; its text names
         # SRHR and the global gag rule). Re-run the vote years after these.
         # texts-2026 (17 December 2026): eu_texts held nothing of January to
         # April 2026 (the weekly looks back weeks only), so the annex roll
         # calls of those months had no text to inherit from.
         # texts-2014..2018 (20 December 2026): the 8th term's roll calls (from
         # Parltrack) had no text to inherit from, so 2014-18 held 21 to 133 a
         # year on our ground. The API lists the 8th term's texts (none of the
         # 7th's: 2010 answers 204, 2013 lists one); 2014-16 have no .docx, so
         # the body is read from the .html beside it.
         periods=years("eu_texts.py", lambda y, s0, e0: ["--year", str(y), "--bodies", "900"],
                       first=2014, last=2026, per=300, prefix="texts-")
         + years("eu_rcv.py", lambda y, s0, e0: ["--year", str(y), "--budget-seconds", B],
                       first=2019, last=2026, per=250, prefix="rcv-")
         # The sitting year too (14 December 2026): the weekly looks back 60
         # days only, so with no period for it 2026's January to April were
         # never read (a dry run found 36 roll calls on our ground there).
         + years("eu_rollcalls.py", lambda y, s0, e0: ["--year", str(y), "--budget-seconds", B],
                 first=2019, per=600),
         hosts=("data.europarl.europa.eu",)),
    Plan("es", "votes", "ready", "Congreso open data: votaciones day pages and vote files by legislature",
         "2012-01-11",
         "es_rollcalls.ROMAN now runs from the IX. Asked 23 October 2026: 194 voting days for "
         "the X (from 11 January 2012), 96 for the XII; the IX (2008-2011) is tried last and its "
         "first run says. Members: the active and departed lists the Congreso publishes now; "
         "positions are stored under the printed name (no published deputy id).",
         periods=terms("es_rollcalls.py", "--legislature",
                       [(14, "2019-12-03", "2023-05-29", 4500), (13, "2019-05-21", "2019-09-24", 300),
                        (12, "2016-07-19", "2019-03-05", 3000), (11, "2016-01-13", "2016-05-03", 200),
                        (10, "2011-12-13", "2015-10-27", 6000), (9, "2008-04-01", "2011-09-27", 5000)])
         # The Senado (11 December 2026): www.senado.es refuses its vote files to
         # us, so tools/es_senado.py reads the Wayback Machine's copies of them,
         # every legislature from the X, until none is left.
         + (Period("senado-wayback", "2011-12-13", "",
                   ("tools/es_senado.py", "--budget-seconds", B), 300, hosts=("web.archive.org",)),),
         hosts=("www.congreso.es", "web.archive.org")),
    Plan("be", "votes", "ready", "La Chambre plenary records (CRI) by legislature",
         "2007",
         "be_rollcalls lists an earlier legislature's sittings with legislat=N (asked 23 October "
         "2026: 199 sittings of the 53rd). The record's layout before the 56th is untested: "
         "a sitting it cannot parse is a gap, and the first run says. Crawl-delay 5 s. "
         "30 October 2026: every sitting of the 52nd to 55th is stored; what is left is the "
         "dossier pages, 100 a legislature a run, so the run drains (drain_cap) and the names "
         "go first.",
         # 29 October 2026: each legislature's member list again, for be_member_terms,
         # then the stored votes no member matched tied offline (25,155 of them).
         # FIRST (30 October 2026): two requests each, and they waited behind
         # dossier pages that take a month.
         # 31 October 2026: each legislature's archived sitting records parsed
         # again, offline: the agenda headings of records saved from Word
         # (<p class=Titre2FR>) link ~3,300 divisions of the 52nd-55th to their
         # dossier. No requests; before the dossier pages, which read voted
         # dossiers first.
         # 13 November 2026: every archived record parsed again with the body's
         # vote marks read in both orders and the contents line no longer taken
         # for the annex: ~260 votes of the 52nd-56th had no outcome or dossier,
         # 7 were not stored and 51 of the 52nd no date. One run for every
         # legislature; the records on the release only are copied first.
         periods=(Period("body-votes-2026-11", "2007-06-28", "",
                         ("tools/be_rollcalls.py", "--reparse-archived", "--from-release"), 0),
                  # 13 November 2026 (later): three more aliases tied (Dedry, Van
                  # Biesen), and the offline repair of the annex notes the parser
                  # stored as voters (be_rollcalls --repair-annex --from-release;
                  # 10 divisions, 202 rows out, 160 in, listed in PR #674). It
                  # rewrites stored votes: Chris chose "Yes, replace them" at 22:20
                  # London on 13 November 2026.
                  Period("annex-repair-2026-11", "2007-06-28", "",
                         ("tools/be_rollcalls.py", "--repair-annex", "--from-release"), 0),
                  ) + tuple(Period("legislature-{0}-names-r3".format(leg), s0, e0,
                                   ("tools/be_rollcalls.py", "--legislature", str(leg), "--reresolve",
                                    "--no-members"), 0)
                            for leg, s0, e0 in ((54, "2014-06-19", "2019-05-26"),
                                                (53, "2010-07-06", "2014-05-25"))) + (
                  # 13 November 2026: five more checked aliases (config/be_name_aliases.yaml);
                  # offline, the member lists are already stored.
                  ) + tuple(Period("legislature-{0}-names-r2".format(leg), s0, e0,
                                   ("tools/be_rollcalls.py", "--legislature", str(leg), "--reresolve",
                                    "--no-members"), 0)
                            for leg, s0, e0 in ((55, "2019-06-20", "2024-06-09"),
                                                (54, "2014-06-19", "2019-05-26"),
                                                (53, "2010-07-06", "2014-05-25")))
         + tuple(Period("legislature-{0}-headings".format(leg), s0, e0,
                              ("tools/be_rollcalls.py", "--legislature", str(leg),
                               "--reparse-archived"), 0)
                       for leg, s0, e0 in ((55, "2019-06-20", "2024-06-09"),
                                           (54, "2014-06-19", "2019-05-26"),
                                           (53, "2010-07-06", "2014-05-25"),
                                           (52, "2007-06-28", "2010-05-06")))
         + tuple(Period("legislature-{0}-names".format(leg), s0, e0,
                              ("tools/be_rollcalls.py", "--legislature", str(leg), "--reresolve"), 2)
                       for leg, s0, e0 in ((55, "2019-06-20", "2024-06-09"),
                                           (54, "2014-06-19", "2019-05-26"),
                                           (53, "2010-07-06", "2014-05-25"),
                                           (52, "2007-06-28", "2010-05-06")))
         # Requests: the dossier pages left on 30 October 2026, and the sittings.
         + terms("be_rollcalls.py", "--legislature",
                 [(55, "2019-06-20", "2024-06-09", 3750), (54, "2014-06-19", "2019-05-26", 3650),
                  (53, "2010-07-06", "2014-05-25", 2350), (52, "2007-06-28", "2010-05-06", 2530)]),
         hosts=("www.lachambre.be",),
         # About 103 requests a legislature a run (2 member lists, the sitting
         # list, 100 dossier pages): four legislatures and the names fit, and
         # stay below the ~520 in 46 minutes at which the Chamber reset us on
         # 9 October. The nightly slot: ops/launchd/...be-history-drain.plist.
         drain_cap=450),
    Plan("hr", "votes", "ready", "Sabor agenda pages by saziv (robots.txt asked)", "2000",
         "hr_rollcalls --saziv N --all-sessions: the saziv's agenda items and their votes. The "
         "6th-9th sazivi's node ids were read from the site's own saziv selector on 23 October "
         "2026 (164, 166, 168, 170); whether their items carry vote records as the 10th's and "
         "11th's do, the first run says. The Sabor's pages take 4-10 s each.",
         periods=tuple(Period("saziv-{0}".format(n), s0, e0,
                              ("tools/hr_rollcalls.py", "--saziv", str(n), "--all-sessions",
                               "--budget-seconds", B), 3000)
                       for n, s0, e0 in ((10, "2020-07-22", "2024-05-15"), (9, "2016-10-14", "2020-07-21"),
                                         (8, "2015-12-28", "2016-10-13"), (7, "2011-12-22", "2015-12-27"),
                                         (6, "2008-01-11", "2011-12-21"))),
         hosts=("www.sabor.hr",), slow_hosts={"www.sabor.hr": 5.0}),
    Plan("hu", "votes", "ready", "Országgyűlés public votes pages (felicitas), a term at a time",
         "2006",
         "hu_felicitas --term N lists the term's votes from the site's own votes page and reads "
         "every member's position, one request a vote, resuming from the last fully read day. "
         "Until 15 November 2026 this plan read the W-API (hu_rollcalls --term N), which has "
         "refused our access code with 401 since 4 November; its 'term-N' rows are left as "
         "they were, and the W-API takes a row back when it answers again.",
         periods=tuple(
             Period("public-term-{0}".format(t), start, end,
                    ("tools/hu_felicitas.py", "--term", str(t), "--budget-seconds", B), 6000)
             for t, start, end in ((42, "2022-05-02", "2026-05-08"),
                                   (41, "2018-05-08", "2022-05-01"),
                                   (40, "2014-05-06", "2018-05-07"),
                                   (39, "2010-05-14", "2014-05-05"),
                                   (38, "2006-05-16", "2010-05-13"))) + tuple(
             # 11 December 2026: the votes' own titles again (positions held are
             # not asked again), where the current term's papers had been joined.
             Period("titles-term-{0}".format(t), start, end,
                    ("tools/hu_felicitas.py", "--term", str(t), "--since", start,
                     "--budget-seconds", B), 600)
             for t, start, end in ((42, "2022-05-02", "2026-05-08"),
                                   (41, "2018-05-08", "2022-05-01"),
                                   (40, "2014-05-06", "2018-05-07"),
                                   (39, "2010-05-14", "2014-05-05"),
                                   (38, "2006-05-16", "2010-05-13"))),
         hosts=("www.parlament.hu",)),
    Plan("mx", "votes", "na", "SITL / Gaceta (the hosts do not answer the UK)", "2009",
         "The Chamber's hosts answer GitHub's runners only, so its weekly runs on GitHub; a "
         "backfill there would be a GitHub dispatch, which CLAUDE.md rules out (backfills run "
         "on the Mini). mx_rollcalls.ROMAN (64-67) would also need LXI-LXIII.",
         est_requests=15000),
    Plan("do", "votes", "ready", "SIL API by period", "2020",
         "The SIL holds the 2020-2024 period and the current one only; nothing older exists. "
         "Positions as the weekly reads them (on our ground, watched, contested). Until 13 "
         "November 2026 --period read that period's iniciativas only, never its votes, so the "
         "label changed then: a 'done' row under the old label held no votes.",
         periods=(Period("period-2020-2024-votes", "2020-08-16", "2024-08-15",
                         # Votes only (13 November 2026): the weekly's full re-read of
                         # the current iniciativas (about 11 minutes) took the budget the
                         # votes needed, so the drain reads the current period's unread
                         # sittings, then 2020-2024's; a vote's bill is still fetched
                         # when it is not stored (do_rollcalls.linked_bills).
                         ("tools/do_rollcalls.py", "--period", "2020-2024", "--no-bills",
                          "--no-members", "--budget-seconds", B),
                         2000),),
         hosts=("www.diputadosrd.gob.do",)),
    Plan("co", "votes", "na", "datos.gov.co Senate file", "2017-02-14",
         "Already held: co_rollcalls reads the Senate's whole file (14 February 2017 to 25 "
         "September 2024) every run; Congreso Visible's 2006-2022 votes carry no member "
         "positions.", est_requests=50),
    Plan("sv", "votes", "ready", "Asamblea Legislativa vote list and vote PDFs by legislature",
         "2012-05-18",
         "--full-list per legislature; a PDF it cannot read is a gap (the first run says); "
         "2012-2015's comma-separated layout is read by parse_vote_csv. About 300 MB of PDFs archived.",
         periods=tuple(Period("leg-" + leg, s0, e0,
                              ("tools/sv_rollcalls.py", "--legislature", leg, "--full-list",
                               "--budget-seconds", B), 2000)
                       for leg, s0, e0 in (("2024-2027", "2024-05-01", WEEKLIES_FROM),
                                           ("2021-2024", "2021-05-01", "2024-04-30"),
                                           ("2018-2021", "2018-05-01", "2021-04-30"),
                                           ("2015-2018", "2015-05-01", "2018-04-30"),
                                           # 22 December 2026: its comma-separated PDFs read
                                           # (parse_vote_csv); the list holds them with documents.
                                           ("2012-2015", "2012-05-01", "2015-04-30"))),
         # 14 December 2026: the sitting legislature's own past had no period, and the
         # weekly reads only new pages: the store holds no vote of Feb to Jun 2025.
         hosts=("www.asamblea.gob.sv",)),
    Plan("uy", "votes", "ready", "Diario de Sesiones: the votes called by name", "2008",
         "uy_diario --named: Uruguay votes by show of hands, so these are few (abortion 2008, euthanasia 2022). Reads "
         "again the sittings since 2020 with a vote on our ground, and the ten Diarios of 2008 the Internet "
         "Archive kept. The totals of every vote are the weekly's (uy_diario.py).",
         periods=tuple(Period(n, a, b, ("tools/uy_diario.py", "--named", "--since", a, "--until", b,
                                        "--budget-seconds", B), r)
                       for n, a, b, r in (("named-XLIX-L", "2020-02-15", "2026-12-12", 55),
                                          ("named-2008", "2008-10-01", "2008-12-31", 10))),
         hosts=("www.diputados.gub.uy", "web.archive.org")),
    Plan("pe", "votes", "na", "", "2026",
         "Vote PDFs are published for the 2026 chambers only; the old Diario's host is "
         "Disallow: /."),
    Plan("bo", "votes", "na", "", note="Only the rolls called aloud are published, in El Redactor: read with "
         "the speeches (tools/bo_chamber.py)."),
    Plan("hn", "votes", "ready", "The voting board's reports, as the Internet Archive kept them", "2012",
         "hn_votes: the 1,221 PDFs of config/hn_vote_files.txt, 2012 to January 2014, about four seconds each. "
         "Nothing later was published.",
         periods=(Period("board-2012-2014", "2012-01-01", "2014-01-24",
                         ("tools/hn_votes.py", "--only", "votes", "--since", "2012-01-01",
                          "--until", "2014-01-24", "--budget-seconds", B), 1221),),
         hosts=("web.archive.org",)),
    Plan("pa", "votes", "na", "", note="Panama publishes no per-member votes."),
    Plan("ar", "votes", "excluded", "senado.gob.ar actas by year", "2004",
         "ar_rollcalls always knocks votaciones.hcdn.gob.ar (knock_votaciones); AR4 keeps the "
         "hcdn hosts to the scheduled monitor, so a by-hand run is out until the knock can be "
         "turned off (Senate-only --years would then be ready).", est_requests=3000),
]

# Rosters: where a votes plan reads the term's members, the members kind is
# that plan; else what is missing.
MEMBERS = [
    Plan(cc, "members", "with-votes", "the term's roster, read by the votes plan")
    for cc in ("ie", "de", "fr", "pl", "pt", "sk", "us", "ec", "sp", "ni", "it", "br")
] + [
    Plan("hn", "members", "ready", "The conference reports (who logged in, who spoke), as the Internet Archive "
         "kept them", "2012",
         "hn_attendance: the 425 PDFs of config/hn_attendance_files.txt, 2012 to 2018 (thin in 2016, none of "
         "2017); the Congreso of today publishes no attendance by name. About four seconds a file.",
         periods=(Period("conference-2012-2018", "2012-01-01", "2018-12-31",
                         ("tools/hn_attendance.py", "--only", "attendance", "--since", "2012-01-01",
                          "--until", "2018-12-31", "--budget-seconds", B), 425),),
         hosts=("web.archive.org",)),
    Plan("uk", "members", "with-votes", "Members API, one member at a time",
         note="The votes, questions and speeches backfills resolve each member they meet "
              "through src/members.resolve (the Members API, cached in the store), so a 2011 "
              "division names its MPs without a roster pass."),
    Plan("nl", "members", "ready", "Tweede Kamer OData FractieZetelPersoon: seats ended since 2010",
         "2008",
         "nl_rollcalls --members-since 2010-01-01 --members-only adds every member whose seat "
         "ended since then, where the store does not know them (a sitting member keeps the "
         "sitting record). Run before the votes plan.",
         periods=once("since-2010", "2010-01-01", ["tools/nl_rollcalls.py", "--members-since",
                                                   "2010-01-01", "--members-only"], 40),
         hosts=("gegevensmagazijn.tweedekamer.nl",)),
    Plan("at", "members", "na", "", note="Austria's votes are recorded by club (at_votes: klub, "
         "position), so no past roster is needed to attribute them; listeId=10008 holds every "
         "member since 1918 if one is wanted."),
    Plan("ca", "members", "na", "", note="Already held: ca_members has 993 people from earlier "
         "Parliaments (read from the House's pages before the block), and openparliament's "
         "ballots carry the politician."),
    Plan("cl", "members", "ready", "Cámara opendata, every deputy since 1990", "2010",
         "cl_rollcalls --past-members: the names and dated parties of past deputies, then the party "
         "held on the day on the stored Cámara votes that have none. One request a period.",
         periods=tuple(Period("parties-" + a[:4], a, b, ("tools/cl_rollcalls.py", "--past-members",
                                                       "--since", a, "--until", b), 1)
                       for a, b in (("2022-03-11", "2026-12-12"), ("2018-03-11", "2022-03-10"),
                                    ("2014-03-11", "2018-03-10"), ("2010-01-01", "2014-03-10"))),
         hosts=("opendata.camara.cl",)),
    Plan("gt", "members", "na", "", note="Guatemala's positions are stored by the name the vote "
         "page prints (gt_votes.name_key), so no past roster is needed."),
    Plan("sd", "members", "with-votes", "Senedd members from the Record's export"),
]


# --- WRITTEN QUESTIONS AND THE GOVERNMENT'S ANSWERS -----------------------------------
# The collectors store only the questions on our ground, as the weeklies do;
# the answers are read for those by the country's answer reader
# (tools/pq_answers.py, `after` the periods, newest first, in the time left).

def answers(cc):
    return ("tools/pq_answers.py", "--cc", cc, "--budget-seconds", B)


def chamber_years(cc, first=2010, est=0):
    """tools/<cc>_chamber.py --only questions, a year at a time (--since/--until)."""
    return years("{0}_chamber.py".format(cc),
                 lambda y, s, e: ["--only", "questions", "--since", s, "--until", e,
                                  "--budget-seconds", B], first=first, per=est)


QUESTIONS = [
    Plan("uk", "questions", "ready",
         "Written Questions API, every sweep term a year at a time (the MP ledger backfill)",
         "2014-05",
         "The API's history starts in May 2014 (asked live on 23 October 2026: one question "
         "tabled before 2014, 25,195 to the end of 2014); earlier written answers are in "
         "Hansard only, read from mySociety's parlparse scrape (backfill_wrans_twfy.py, "
         "13 December 2026; periods twfy-2010 to twfy-2014, to 11 May 2014; twfy2-2014 on "
         "read the API era from Hansard too, skipping questions the ledger holds). Stores ledger "
         "rows (mp_events) for questions on our ground; "
         "backfill_pq_text.py then reads their text and answers.",
         periods=years("backfill_mp_ledger.py", lambda y, s, e: [s, e], first=2014, per=1500)
         + years("backfill_wrans_twfy.py", lambda y, s, e: [s, min(e, "2014-05-11")],
                 first=2010, last=2014, per=1000, prefix="twfy-")
         # The API era from Hansard too (14 December 2026): the ledger's term
         # search found 104 questions on our ground in January to March 2016,
         # Hansard 340. A question the ledger holds (pq_link) is skipped.
         + years("backfill_wrans_twfy.py",
                 lambda y, s, e: [max(s, "2014-05-12"), e, "--after-api"],
                 first=2014, per=1000, prefix="twfy2-"),
         hosts=("questions-statements-api.parliament.uk",
                "oralquestionsandmotions-api.parliament.uk", "www.theyworkforyou.com",
                "raw.githubusercontent.com"),
         after=("tools/backfill_pq_text.py", "--limit", "2000")),
    Plan("sp", "questions", "ready", "Holyrood open data: written questions by year",
         "1999", "Every question kept and classified; answers for those on our ground.",
         periods=years("sp_pull.py", lambda y, s, e: ["--year", str(y), "--questions-only"],
                       per=2),
         hosts=("data.parliament.scot",)),
    Plan("ni", "questions", "ready", "AIMS questions search, back to 2008",
         "2008", "Term-searched (on our ground); the search has no date filter, so one window "
         "from 2010 (the window is applied after the fetch).",
         periods=once("since-2010", "2010-01-01", ["tools/ni_pull.py", "--since", "2010-01-01"],
                      600),
         hosts=("data.niassembly.gov.uk", "aims.niassembly.gov.uk")),
    Plan("sd", "questions", "ready", "record.senedd.wales written questions, walking ids back",
         "2016-05-11",
         "sd_pull --backfill walks back from the lowest stored id (WQ ids are dense; the store "
         "reaches December 2020) to the floor; the Fifth Senedd (May 2016) is the floor here "
         "because the Fourth Assembly's record is not exported.",
         periods=once("to-2016-05", "2016-05-11", ["tools/sd_pull.py", "--backfill", "--floor",
                                                   "2016-05-11"], 25000),
         hosts=("record.senedd.wales",)),
    Plan("ie", "questions", "ready", "Oireachtas API questions, by week, newest first",
         "1997",
         "On our ground, with the answers (ie_questions stores pq_answers itself); resumes "
         "by the weeks read (ie_windows).",
         periods=once("since-2010", "2010-01-01", ["tools/ie_questions.py", "--since",
                                                   "2010-01-01", "--budget-seconds", B], 30000),
         hosts=("api.oireachtas.ie",)),
    Plan("ca", "questions", "ready",
         "openparliament.ca API: written questions in the sittings' statements, 40-3 to 44-1",
         "2010-03-03",
         "Built and run in October 2026 (#376: 1,660 sittings, 543 on our ground); a rerun "
         "only finishes what is left.",
         periods=once("since-2010", "2010-01-01", ["tools/ca_openparliament.py",
                                                   "--backfill-questions", "--since", "2010-01-01",
                                                   "--minutes", "{minutes}"], 2000)
         # 15 December 2026: from the 45th Parliament the Hansard prints no question
         # (openparliament has one sitting's, 15 September 2025), and the weekly reads
         # only the last three weeks of the House's Written Questions site: Q-225 to
         # Q-1415 were never read. The ledger skips a question page already read.
         + (Period("house-45-1", "2025-05-26", "",
                   ("tools/ca_chamber.py", "--since", "2025-05-26", "--budget-seconds", B), 1900),),
         hosts=("api.openparliament.ca", "www.ourcommons.ca")),
    Plan("de", "questions", "ready",
         "DIP: Vorgänge and Drucksachen (Kleine Anfragen and their Antworten) by title term",
         "2009-10-27",
         "On our ground by the German terms; the answers' text by pq_answers (a Drucksache). "
         "The Bundestag blocked our address on 24 September: 5 s, closed at the first refusal.",
         periods=once("since-2010", "2010-01-01", ["tools/de_documents.py", "--mode", "terms",
                                                   "--since", "2010-01-01", "--pages", "60",
                                                   "--budget-seconds", B], 4000),
         hosts=("search.dip.bundestag.de",), refusals_to_close=1, after=answers("de")),
    Plan("nl", "questions", "ready", "Tweede Kamer OData: Kamervragen (Zaak) by year",
         "2008",
         "A year a period (--until bounds the OData filter); answers by the Kamer's OData. "
         "Asked live on 23 October 2026: 6,860 Schriftelijke vragen started by the end of "
         "2010, the earliest in 2007.",
         periods=chamber_years("nl", est=60), hosts=("gegevensmagazijn.tweedekamer.nl",),
         after=answers("nl")),
    Plan("br", "questions", "ready", "Câmara API: requerimentos de informação (RIC) by year",
         "2001",
         "Listed in windows within the year (--until); authors asked for those on our ground. "
         "Asked live on 23 October 2026: 751 RICs presented in 2010.",
         periods=chamber_years("br", est=120), hosts=("dadosabertos.camara.leg.br",),
         after=answers("br")),
    Plan("at", "questions", "ready", "Parliament Filter API: J/AB items (with the votes plan)",
         "1918",
         "The questions (J) and answers (AB) are items at_rollcalls reads per GP: run the "
         "votes plan first; this reads the answers' text for the items on our ground.",
         periods=once("answers", "2008-10-28", list(answers("at")), 3000),
         hosts=("www.parlament.gv.at",)),
    Plan("bo", "questions", "ready", "Senate peticiones de informe escrito (every page, once)",
         "2015", "Already in latam-courts-backfill (BO4); a rerun is cheap.",
         periods=once("all", "2015-01-01", ["tools/bo_questions.py", "--backfill"], 100),
         hosts=("apisi.senado.gob.bo", "diputados.gob.bo")),
    Plan("ar", "questions", "ready", "Senate asuntos entrados (senado.gob.ar only, never hcdn)",
         "2010",
         "Pedidos de informes in the Senate's asuntos entrados, a sitting at a time, resumed by "
         "the sittings read; the Diputados' are hcdn (AR4) and stay out.",
         # 'since-2010-ae2': the first pass ('since-2010') read every sitting before the
         # recent layout as 0 pedidos and was marked done; the new label is a fresh,
         # pending period, and ar_chamber re-reads each sitting read by an older reader
         # (READER) (23 October 2026: Chris, 'Do whatever else is possible for parity').
         periods=once("since-2010-ae2", "2010-01-01", ["tools/ar_chamber.py", "--only", "questions",
                                                   "--since", "2010-01-01", "--budget-seconds",
                                                   B], 1500),
         hosts=("www.senado.gob.ar",), blocked=(".hcdn.gob.ar",)),
    # Not yet.
    Plan("fr", "questions", "ready",
         "Assemblée open data: each legislature's QE and QG dumps; keys 'QE <leg>/<n>'",
         "2012-06-20",
         "fr_chamber --only questions --term L reads that legislature's dumps "
         "(Questions_ecrites_XV.json.zip ..., asked live 23 October 2026: 110 MB for the 15th's "
         "QE, 134 MB for the 14th's); pq_answers_fr reads them by the legislature in the key. "
         "Offline on the 15th's QG dump: 4,851 questions, dated 2017-07-06 to 2022-02-23 once "
         "the archived DD/MM/YYYY dates are read. The 14th's single export file is read by "
         "shape (dump_records), untested on the real file (its download broke): the first run "
         "says. The 13th has no open data; the Sénat's earlier questions are not read.",
         periods=tuple(
             Period("leg-{0}".format(leg), s0, e0,
                    ("tools/fr_chamber.py", "--only", "questions", "--term", str(leg),
                     "--since", s0, "--until", e0, "--budget-seconds", B), 4)
             for leg, s0, e0 in ((16, "2022-06-22", "2024-06-09"), (15, "2017-06-21", "2022-06-21"),
                                 (14, "2012-06-20", "2017-06-20")))
         # The 14th again (9 December 2026): its 134 MB QE dump failed on 2 and
         # 3 December (the host drops a whole GET 3 to 12 MB in), so leg-14 settled
         # with the QG only; the dumps are now read in Range parts.
         + (Period("leg-14-r2", "2012-06-20", "2017-06-20",
                   ("tools/fr_chamber.py", "--only", "questions", "--term", "14",
                    "--since", "2012-06-20", "--until", "2017-06-20", "--budget-seconds", B), 70),),
         hosts=("data.assemblee-nationale.fr",), after=answers("fr")),
    Plan("pl", "questions", "ready", "Sejm API interpelacje and zapytania, a term at a time",
         "2011-11-08",
         "pl_chamber --term N lists the whole term (newest first, TERM_PAGES); the answers by "
         "pq_answers_pl, which reads terms 7-10. Asked live on 23 October 2026: term 6's "
         "interpellations list is empty, term 7's is not.",
         periods=tuple(
             Period("term-{0}".format(t), s0, e0,
                    ("tools/pl_chamber.py", "--only", "questions", "--term", str(t), "--since",
                     (datetime.date.fromisoformat(s0) - datetime.timedelta(days=1)).isoformat(),
                     "--budget-seconds", B), est)
             for t, s0, e0, est in ((9, "2019-11-12", "2023-11-12", 300),
                                    (8, "2015-11-12", "2019-11-11", 250),
                                    (7, "2011-11-08", "2015-11-11", 200))),
         hosts=("api.sejm.gov.pl",), after=answers("pl")),
    Plan("it", "questions", "ready",
         "documenti.camera.it: the Allegato B of each sitting, the Camera's sindacato ispettivo",
         "2008",
         "tools/it_allegato_b.py, a page a sitting, a legislature a period; keys '<L>/<n>' as the "
         "weekly's. dati.camera.it's SPARQL, asked until 13 December 2026, answers 503. The answers "
         "by pq_answers_it (16th-19th). The Senate's questions are not read.",
         periods=tuple(
             Period("allegato-{0}".format(leg), s0, e0,
                    ("tools/it_allegato_b.py", "--legislature", str(leg), "--to", str(last),
                     "--budget-seconds", B), last)
             for leg, s0, e0, last in ((19, "2022-10-13", "2026-12-11", 760),
                                       (18, "2018-03-23", "2022-10-12", 758),
                                       (17, "2013-03-15", "2018-03-22", 905),
                                       (16, "2008-04-29", "2013-03-14", 739))),
         hosts=("documenti.camera.it",), after=answers("it")),
    Plan("pt", "questions", "ready", "Dados Abertos PerguntasRequerimentos, a legislature at a time",
         "2009",
         "pt_chamber --only questions --term XV ...: that legislature's file (one request "
         "after its folder); the answers by pq_answers_pt from the same file.",
         periods=tuple(Period("leg-" + leg, s0, e0,
                              ("tools/pt_chamber.py", "--only", "questions", "--term", leg,
                               "--since", s0, "--until", e0, "--budget-seconds", B), 4)
                       # 14 December 2026: "XVII", the sitting legislature before the weekly's
                       # window (no question stored from June 2025 to February 2026).
                       for leg, s0, e0 in (("XVII", "2025-06-03", WEEKLIES_FROM),
                                 ("XVI", "2024-03-26", "2025-06-02"), ("XV", "2022-03-29", "2024-03-25"),
                                 ("XIV", "2019-10-25", "2022-03-28"), ("XIII", "2015-10-23", "2019-10-24"),
                                 ("XII", "2011-06-20", "2015-10-22"), ("XI", "2009-10-15", "2011-06-19"))),
         hosts=("www.parlamento.pt", "app.parlamento.pt"), after=answers("pt")),
    Plan("be", "questions", "ready", "La Chambre's open data (data.lachambre.be/v0/qrva), a legislature at a time", "1995",
         "be_chamber --only questions --term N: an earlier legislature's whole list from the "
         "open data, ten a page, each page marked read so a stopped run resumes; for each "
         "question on our ground its one record (texts and answers, to pq_answers at once). "
         "No request to www.lachambre.be. 5 s between requests.",
         # 13 November 2026: legislature 55 failed three times on the main
         # site (an earlier legislature's search answers only without the
         # "accepted" status, and the Chamber's firewall refused us); "-od":
         # every earlier legislature now from the open data (tools/be_chamber.py
         # questions_od), a fresh start for each.
         # 14 November 2026: "leg-55-od" failed three times on a JSON reply (the
         # client's Accept put JSON first; the reader parses XML); "-od2" starts
         # it afresh with the XML asked for.
         periods=tuple(Period("leg-{0}-od{1}".format(leg, "2" if leg == 55 else ""), s0, e0,
                              ("tools/be_chamber.py", "--only", "questions", "--term", str(leg),
                               "--since", s0, "--until", e0, "--budget-seconds", B), 2600)
                       for leg, s0, e0 in ((55, "2019-06-20", "2024-06-09"), (54, "2014-06-19", "2019-05-26"),
                                 (53, "2010-07-06", "2014-05-25"), (52, "2007-06-28", "2010-05-06")))
         # 11 December 2026: the sitting legislature before the weekly's window, from the
         # main site's search (the open data lists none of its questions: total 0).
         + (Period("leg-56", "2024-07-04", WEEKLIES_FROM,
                   ("tools/be_chamber.py", "--only", "questions", "--term", "56", "--since",
                    "2024-07-04", "--until", WEEKLIES_FROM, "--budget-seconds", B), 900),),
         # The answers step reads the current legislature's questions from the
         # main site (their pages); the earlier ones' re-checks go to the open
         # data by the id the collector kept (src/pq_answers_be).
         hosts=("data.lachambre.be", "www.lachambre.be"), after=answers("be")),
    Plan("hr", "questions", "ready", "e-Doc question cards, walked down by id", "2011",
         "hr_chamber --only questions --since 2010-01-01 --until <the weekly's window>: a walk "
         "that resumes below the lowest id reached (the 'pitanja-floor' read), 3,000 cards a "
         "run, until 25 cards in a row were tabled before 2010; the answers by pq_answers_hr. "
         "edoc.sabor.hr has no robots.txt; 2 s a card.",
         periods=once("since-2010", "2010-01-01", ["tools/hr_chamber.py", "--only", "questions",
                                                   "--since", "2010-01-01", "--until", "2024-05-15",
                                                   "--budget-seconds", B], 20000)
         # 14 December 2026: the 11th Sabor's questions (May 2024 to the
         # weeklies) were walked past as tabled after since-2010's --until and
         # never stored; this walk from the top has a floor of its own. And
         # since-2010 had stopped at 2001 cards among the 2020 ids (re-run it
         # with HB_REDO=1: tools/hr_chamber.Q_OLD_STREAK_HISTORY).
         + (Period("sabor-11", "2024-05-15", WEEKLIES_FROM,
                   ("tools/hr_chamber.py", "--only", "questions", "--since", "2024-05-15",
                    "--until", WEEKLIES_FROM, "--budget-seconds", B), 5000,
                   env={"HR_Q_FLOOR": "pitanja-floor-sabor-11"}),
            # 23 December 2026: cards with no subject line (2,582 with a PDF and
            # 1,546 oral ones with a transcript in the Mini's archive, most of
            # 2010-11 and 2014-15) were walked past unclassified; this window
            # walks every id again from the top, reads only those, classified
            # on the question's own text (tools/hr_chamber.untitled_text).
            Period("untitled", "2010-01-01", WEEKLIES_FROM,
                   ("tools/hr_chamber.py", "--only", "questions", "--since", "2010-01-01",
                    "--until", WEEKLIES_FROM, "--budget-seconds", B), 20000,
                   env={"HR_Q_FLOOR": "pitanja-floor-untitled"})),
         hosts=("edoc.sabor.hr",), after=answers("hr")),
    Plan("hu", "questions", "ready", "felicitas papers by term (K, I and every other paper)", "2006",
         "tools/hu_past_papers.py --term N: the public site's papers query takes the term "
         "(pMultiCiklus), so an earlier term's written questions, interpellations and bills are "
         "listed a month at a time into hu_past_papers (15 December 2026; the W-API's iromanyok "
         "lists the sitting term only). One request a month at 2 s.",
         periods=tuple(Period("papers-term-{0}".format(t), s0, e0,
                              ("tools/hu_past_papers.py", "--term", str(t), "--budget-seconds", B), 60)
                       for t, s0, e0 in ((42, "2022-05-02", "2026-05-08"), (41, "2018-05-08", "2022-05-01"),
                                         (40, "2014-05-06", "2018-05-07"), (39, "2010-05-14", "2014-05-05"),
                                         (38, "2006-05-16", "2010-05-13"))),
         hosts=("www.parlament.hu",)),
    Plan("sk", "questions", "ready", "NR SR open data interpellations (/opendata/ only)", "1994",
         "sk_rollcalls --term reads each term's interpellations with the votes plan; this reads "
         "their answers from the open data of their own term (pq_answers_sk). The pages under "
         "/web/ are never asked (OWNER_SCOPES).",
         periods=once("answers", "2006-07-04", list(answers("sk")), 1500),
         hosts=("www.nrsr.sk",), refusals_to_close=1),
    Plan("eu", "questions", "ready", "EP open data API: parliamentary questions, a year at a time",
         "2014",
         "eu_pqs --year Y lists the year and reads each question's record (the title lives "
         "there), as the weekly does, keeping every row with its areas; --cap 3000 a run, so a "
         "year takes some four runs. Before the 9th term the API's holdings are unknown: the "
         "plan starts in 2019, as the votes' does. The current year is a period too (16 "
         "December 2026): the weekly drains newest first at 300 a run, and January to March "
         "2026 had not been reached. 17 December 2026: the API lists the 8th term's "
         "questions too (E-8-2016-000002 on), and none before 2014, so the plan starts in "
         "2014 (some 12,000 a year: four runs a year).",
         periods=years("eu_pqs.py", lambda y, s0, e0: ["--year", str(y), "--cap", "3000",
                                                       "--budget-seconds", B],
                       first=2014, last=int(TODAY[:4]), per=12000),
         hosts=("data.europarl.europa.eu",)),
    Plan("es", "questions", "ready",
         "Congreso website initiative search (tipo 184, written questions), a legislature at a time",
         "2008",
         "tools/es_history.py --questions --legislature N: the search's own JSON (robots.txt "
         "allows it; not open data), 25 a page at 3 s, classified on the title (taxonomy-es), "
         "kept on our ground in es_hist_questions; resumes by the pages read. Asked live 23 "
         "October 2026: 82,299 in the X legislature, so a legislature is about 3,300 requests.",
         periods=tuple(Period("leg-{0}".format(n), s0, e0,
                              ("tools/es_history.py", "--questions", "--legislature", str(n),
                               "--budget-seconds", B), est)
                       # The XV (10 December 2026): closed by the dissolution of
                       # 6 October 2026; the weekly's --recent step read only its
                       # newest pages, so the whole legislature is backfilled here.
                       for n, s0, e0, est in ((15, "2023-08-17", "2026-10-06", 1800),
                                              (14, "2019-12-03", "2023-05-29", 3500),
                                              (13, "2019-05-21", "2019-09-24", 300),
                                              (12, "2016-07-19", "2019-03-05", 3000),
                                              (11, "2016-01-13", "2016-05-03", 300),
                                              (10, "2011-12-13", "2015-10-27", 3300),
                                              (9, "2008-04-01", "2011-09-27", 3300))),
         hosts=("www.congreso.es",), slow_hosts={"www.congreso.es": 3.0}),
    Plan("ch", "questions", "ready", "ws.parlament.ch Business: interpellations and questions",
         "1995",
         "The questions are businesses, read per period by the votes plan; this reads the "
         "Federal Council's answers for those on our ground (pq_answers_ch).",
         periods=once("answers", "2007-12-03", list(answers("ch")), 2000),
         hosts=("ws.parlament.ch",)),
    Plan("uy", "speeches", "ready", "Diario de Sesiones PDFs", "2015",
         "uy_chamber: the Cámara's transcripts, 95 of the L legislature and 283 of the XLIX when "
         "listed on 13 December 2026; older files are 404s, read from the Internet Archive where it "
         "has them (67 of 2015 to 2019, and 14 more under the name 'Diario-4180_S034DEFINITIVO'). tools/uy_rollcalls.py reads the index "
         "first.",
         periods=tuple(Period("leg-" + n, a, b,
                              ("tools/uy_chamber.py", "--only", "speeches", "--since", a,
                               "--until", b, "--budget-seconds", B), r)
                       for n, a, b, r in (("L", "2025-02-15", "2026-12-12", 95),
                                          ("XLIX", "2020-02-15", "2025-02-14", 283),
                                          ("XLVIII", "2015-02-15", "2020-02-14", 290),
                                          ("XLVI", "2008-10-01", "2008-12-31", 10))),
         hosts=("www.diputados.gub.uy", "web.archive.org")),
    Plan("co", "speeches", "ready", "Gaceta del Congreso plenary actas", "2024-09",
         "co_chamber: both chambers' actas, about 300 issues in co_gacetas on 13 December 2026; "
         "the Senate's text is read from our own archive where the machine holds it. 2013 to "
         "2023 first list their issues (one or two small requests each); 2012 and before are "
         "404s.",
         periods=tuple(Period("gacetas-" + name, y + "-01-01", y + "-12-31",
                              ("tools/co_chamber.py", "--only", "speeches", "--term", y,
                               "--budget-seconds", B), r)
                       for name, y, r in (("2026", "2026", 125), ("2025", "2025", 140),
                                          ("2024", "2024", 35), ("2024-jan-aug", "2024", 3000)) +
                       tuple((str(y), str(y), 3000) for y in range(2023, 2012, -1)))
         # The committees' actas, a year at a time, newest first (18 December 2026): page 1
         # of each issue filed 'other' asked again (two small requests), a committee acta
         # read whole; about a quarter of them in a 2024-2025 sample.
         + tuple(Period("committees-" + y, y + "-01-01", y + "-12-31",
                        ("tools/co_chamber.py", "--only", "committees", "--term", y,
                         "--budget-seconds", B), 5000)
                 for y in (str(n) for n in range(2026, 2012, -1))),
         hosts=("www.redjurista.com",)),
    Plan("pa", "speeches", "ready", "Legispan actas, full text", "2004",
         "pa_chamber: plenary and committee actas, 20 a page of 1 to 4 MB, some 450 pages with text in "
         "all; older actas are scans with none. A period's first page is found by halving.",
         periods=tuple(Period("term-" + a[:4], a, b,
                              ("tools/pa_chamber.py", "--only", "speeches", "--since", a,
                               "--until", b, "--budget-seconds", B), 120)
                       for a, b in (("2024-07-01", "2026-12-12"), ("2019-07-01", "2024-06-30"),
                                    ("2014-07-01", "2019-06-30"), ("2009-07-01", "2014-06-30"),
                                    ("2004-07-01", "2009-06-30"), ("1999-07-01", "2004-06-30"))),
         hosts=("legispan.asamblea.gob.pa",)),
    Plan("cl", "speeches", "ready", "Diarios de Sesión, datos.bcn.cl", "1990",
         "cl_chamber: the Cámara's and the Senate's session diaries, some 230 a year, half a megabyte "
         "each, 10 s apart as robots.txt asks: about 50 minutes a year.",
         periods=tuple(Period("year-" + a[:4], a, b,
                              ("tools/cl_chamber.py", "--only", "speeches", "--since", a,
                               "--until", b, "--budget-seconds", B), 235)
                       for a, b in [("2026-01-01", "2026-12-12")] + [
                           ("{0}-01-01".format(y), "{0}-12-31".format(y)) for y in range(2025, 1989, -1)])
         # The committees' reports on bills, a year at a time, newest first (19 December
         # 2026): some 500 a year, one file each, 10 s apart: about 85 minutes a year.
         # -r2 (21 December 2026): these years were marked done on 18 December by a listing
         # that never named the files (PR 1794), so nothing in them was read.
         + tuple(Period("informes-" + a[:4] + ("-r2" if a[:4] in CL_REPORTS_AGAIN else ""), a, b,
                        ("tools/cl_chamber.py", "--only", "committees", "--since", a,
                         "--until", b, "--budget-seconds", B), 550)
                 for a, b in [("2026-01-01", "2026-12-12")] + [
                     ("{0}-01-01".format(y), "{0}-12-31".format(y)) for y in range(2025, 1989, -1)]),
         hosts=("datos.bcn.cl",)),
    Plan("ec", "speeches", "ready", "The Asamblea's archive, plenary minutes", "2009",
         "ec_chamber: some 1,470 sittings from July 2009 to 2025, one scan of 5 to 25 MB each with its "
         "text layer, at about 115 KB a second: one to three minutes a sitting.",
         periods=tuple(Period("year-" + a[:4], a, b,
                              ("tools/ec_chamber.py", "--only", "speeches", "--since", a,
                               "--until", b, "--budget-seconds", B), 235)
                       for a, b in [("2025-01-01", "2026-12-12")] + [
                           ("{0}-01-01".format(y), "{0}-12-31".format(y)) for y in range(2024, 2008, -1)])
         # The Internet Archive's copies of the same files (15 December 2026), under
         # the same ids: what it holds needs no answer from the Asamblea's archive.
         + (Period("copies", "2009-07-31", "2023-05-17",
                   ("tools/ec_wayback.py", "--only", "speeches", "--since", "2009-07-31",
                    "--until", "2023-05-17", "--budget-seconds", B), 220, hosts=("web.archive.org",)),),
         hosts=("archivo.asambleanacional.gob.ec",)),
    Plan("bo", "speeches", "ready", "The Diputados' El Redactor, one PDF a month", "2023",
         "bo_chamber: 29 volumes, November 2023 to December 2024 and September 2025 to September 2026, "
         "with the rolls called aloud; 4 to 10 MB each, one to five minutes a volume.",
         periods=tuple(Period("year-" + a[:4], a, b,
                              ("tools/bo_chamber.py", "--only", "speeches", "--since", a,
                               "--until", b, "--budget-seconds", B), 235)
                       for a, b in [("2026-01-01", "2026-12-12"), ("2025-01-01", "2025-12-31"),
                                    ("2023-11-01", "2024-12-31")]),
         hosts=("diputados.gob.bo",)),
    Plan("hn", "speeches", "ready", "The Congreso's actas, as C-Libre published them", "2011",
         "hn_chamber: 402 actas, 2011 to 2021; those of 2011 to 2018 give each contribution in full, the later "
         "ones are extracts. Under 2 MB each, a few seconds an acta.",
         periods=tuple(Period("year-" + a[:4], a, b,
                              ("tools/hn_chamber.py", "--only", "speeches", "--since", a,
                               "--until", b, "--budget-seconds", B), 235)
                       for a, b in [("2017-01-01", "2021-12-31"), ("2014-01-01", "2016-12-31"),
                                    ("2011-01-01", "2013-12-31")]),
         hosts=("clibrehonduras.com",)),
    Plan("uy", "questions", "na", "DApedidosInformes.json", "2020",
         "The file holds the current legislature only."),
    Plan("pe", "questions", "ready", "Congreso pedidos API, 2021-2026 single chamber", "2021",
         "tools/pe_questions.py --period 2021: the register's `/pedidos` listing (60 pages of 200, "
         "11,876 requests; '/2025' is the legislative year 2025-26, so it runs to mid-2026), keyed "
         "'congreso/PI <n>/<year>', the detail read for those on our ground; pq_answers_pe reads "
         "their answers (2025's are readable, the migrated ones' host no longer resolves).",
         periods=(Period("congreso-2021", "2021-07-26", "2026-07-26",
                         ("tools/pe_questions.py", "--period", "2021"), 200),),
         hosts=("api.congreso.gob.pe",)),
    Plan("au", "questions", "blocked", "aph.gov.au Questions on Notice", "",
         "Only on www.aph.gov.au / parlinfo, which refuse us (WAF 403); OpenAustralia has no "
         "written questions."),
    Plan("us", "questions", "na", "", "",
         "Congress has no written parliamentary questions."),
]


# --- SPEECHES AND DEBATES --------------------------------------------------------------
# Every collector here classifies a speech on its own words and stores only
# those on our ground, as the weeklies do.

def chamber_since(cc, est, start="2010-01-01"):
    return once("since-2010", start, ["tools/{0}_chamber.py".format(cc), "--only", "speeches",
                                      "--since", start, "--budget-seconds", B], est)


SPEECHES = [
    Plan("uk", "speeches", "ready", "Hansard API, every sweep term a year at a time",
         "1909", "The ledger already reaches 2010 (backfill_hansard, August 2026); a rerun "
         "fills what a failed window left.",
         periods=years("backfill_hansard.py", lambda y, s0, e0: [s0, e0], per=2000),
         hosts=("hansard-api.parliament.uk",)),
    Plan("de", "speeches", "ready", "DIP Plenarprotokolle, a year at a time",
         "1949", "The store already reaches January 2010; a rerun fills gaps. The Bundestag "
         "blocked our address on 24 September: 5 s, closed at the first refusal.",
         periods=years("de_speeches.py", lambda y, s0, e0: ["--since", s0, "--until", e0,
                                                            "--limit", "120"], per=200),
         hosts=("search.dip.bundestag.de",), refusals_to_close=1),
    Plan("us", "speeches", "ready", "GovInfo Congressional Record (CREC), a year at a time",
         "1994", "On our ground, as the weekly; GovInfo's documented API.",
         periods=years("us_record.py", lambda y, s0, e0: ["--since", s0, "--until", e0,
                                                          "--budget-seconds", B],
                       last=int(TODAY[:4]) - 1, per=1500, hosts=("www.govinfo.gov",)),
         hosts=("api.govinfo.gov", "www.govinfo.gov")),
    Plan("ie", "speeches", "ready", "Oireachtas API debates by week (plenary and committee)",
         "1919", "Resumes by the weeks read (ie_windows).",
         periods=once("since-2010", "2010-01-01", ["tools/ie_debates.py", "--since", "2010-01-01",
                                                   "--budget-seconds", B], 20000),
         hosts=("api.oireachtas.ie",)),
    Plan("ca", "speeches", "ready", "openparliament.ca API: House statements by session",
         "1994", "The store already reaches March 2010 (ca-backfill); a rerun fills gaps.",
         periods=tuple(
             Period(sess, s0, e0, ("tools/ca_openparliament.py", "--session", sess, "--only",
                                   "speeches", "--limit", "400", "--budget-seconds", B), 3000)
             for sess, s0, e0 in (("44-1", "2021-11-22", "2025-03-23"), ("43-2", "2020-09-23", "2021-08-15"),
                                  ("43-1", "2019-12-05", "2020-08-18"), ("42-1", "2015-12-03", "2019-09-11"),
                                  ("41-2", "2013-10-16", "2015-08-02"), ("41-1", "2011-06-02", "2013-09-13"),
                                  # Prorogued 30 December 2009 to 3 March 2010: nothing sat.
                                  ("40-3", "2010-01-01", "2011-03-26"))),
         hosts=("api.openparliament.ca",)),
    Plan("au", "speeches", "ready", "OpenAustralia debates by Parliament (documented)", "2006-02",
         "au_debates --parliament N; the 42nd-45th need au_rollcalls.PARLIAMENTS (#399).",
         periods=terms("au_debates.py", "--parliament",
                       [(47, "2022-07-26", "2025-03-28", 700), (46, "2019-07-02", "2022-04-11", 700),
                        (45, "2016-08-30", "2019-04-11", 700), (44, "2013-11-12", "2016-05-09", 700),
                        (43, "2010-09-28", "2013-08-05", 700), (42, "2008-02-12", "2010-07-19", 700)]),
         hosts=("data.openaustralia.org.au", "www.openaustralia.org.au")),
    Plan("eu", "speeches", "ready", "EP open data API speeches by search term", "2019",
         "eu_speeches --days covering back to the 9th term's first sitting (2 July 2019).",
         periods=once("since-2019", "2019-07-02", [
             "tools/eu_speeches.py", "--days",
             str((datetime.date.today() - datetime.date(2019, 7, 2)).days)], 3000)
         # 15 December 2026: each search kept only its newest 50 (no paging),
         # so 2021-23 held 20-90 a year; a trial of the paged search found
         # 1,857 speeches not yet read. The API holds none before July 2021.
         + (Period("since-2021-r2", "2021-07-01", "",
                   ("tools/eu_speeches.py", "--days",
                    str((datetime.date.today() - datetime.date(2021, 7, 1)).days),
                    "--budget-seconds", B), 4000),),
         hosts=("data.europarl.europa.eu",)),
    Plan("nl", "speeches", "ready", "Tweede Kamer OData Verslagen (VLOS), plenary", "2013",
         "One window from 2010 that resumes by the reports read; VLOS reports begin around "
         "2013: the first run says.",
         periods=chamber_since("nl", 4000), hosts=("gegevensmagazijn.tweedekamer.nl",)),
    Plan("ch", "speeches", "ready", "ws.parlament.ch OData Transcript", "1999",
         "One window from 2010 that resumes by the days read; it listed 50,000 speeches, which "
         "end in 2015, and was recorded done, so 2015 onward is a year at a time (11 December 2026).",
         periods=years("ch_chamber.py", lambda y, s0, e0: ["--only", "speeches", "--since", s0,
                                                           "--until", e0, "--budget-seconds", B],
                       first=2015, per=600) + chamber_since("ch", 6000),
         hosts=("ws.parlament.ch",)),
    Plan("br", "speeches", "ready", "Câmara SitCamaraWS discursos and the Senate's open-data "
         "speech list, a year at a time (a month a request)", "2001",
         "--until bounds the list; on our ground only. The Senate since 13 November 2026.",
         periods=years("br_chamber.py", lambda y, s0, e0: ["--only", "speeches", "--since", s0,
                                                           "--until", e0, "--budget-seconds", B],
                       per=400),
         hosts=("www.camara.leg.br", "dadosabertos.camara.leg.br", "legis.senado.leg.br")),
    Plan("ar", "speeches", "ready", "Senate versiones taquigráficas (senado.gob.ar only)", "2010",
         "A sitting at a time, resumed by the sittings read; never hcdn (AR4).",
         # 'since-2010-vt2': the first pass ('since-2010') read the first six sittings of
         # 2010 (the weekly's cap), parsed none of them (the older layout) and was
         # recorded done; the new label is a fresh, pending period, and ar_chamber
         # re-reads each sitting read by an older reader (VT_READER) (25 October 2026:
         # Chris, "fix the 13 readers that stored nothing").
         periods=once("since-2010-vt2", "2010-01-01",
                      ["tools/ar_chamber.py", "--only", "speeches", "--since", "2010-01-01",
                       "--budget-seconds", B], 2000), hosts=("www.senado.gob.ar",), blocked=(".hcdn.gob.ar",)),
    Plan("sd", "speeches", "with-votes", "the Record's XML export, read by sd_divisions"),
]
def chamber_terms(cc, rows, host, est):
    """tools/<cc>_chamber.py --only speeches --term T for each (term, start, end)."""
    return tuple(Period("term-{0}".format(t), s0, e0,
                        ("tools/{0}_chamber.py".format(cc), "--only", "speeches", "--term", str(t),
                         "--since", s0, "--until", e0, "--budget-seconds", B), est)
                 for t, s0, e0 in rows)


SPEECHES += [
    Plan("pl", "speeches", "ready", "Sejm API transcripts, a term at a time", "2007",
         "pl_chamber --term N: the term's sitting days and each statement; on our ground. How "
         "far back the per-statement transcripts go is not documented: the first run says.",
         periods=chamber_terms("pl", [(10, "2023-11-13", WEEKLIES_FROM), (9, "2019-11-12", "2023-11-12"), (8, "2015-11-12", "2019-11-11"),
                                      (7, "2011-11-08", "2015-11-11"), (6, "2007-11-05", "2011-11-07")],
                               "api.sejm.gov.pl", 20000)
         # The committees' records, a term at a time (18 December 2026): some 6,000 to
         # 8,000 open sittings a term, one page each; the 6th term's lists answer 500.
         + tuple(Period("committees-{0}".format(t), s0, e0,
                        ("tools/pl_chamber.py", "--only", "committees", "--term", str(t),
                         "--since", s0, "--until", e0, "--budget-seconds", B), 8000)
                 for t, s0, e0 in ((10, "2023-11-13", WEEKLIES_FROM), (9, "2019-11-12", "2023-11-12"),
                                   (8, "2015-11-12", "2019-11-11"), (7, "2011-11-08", "2015-11-11")))
         # Stored committee contributions joined to their deputy again (20 December 2026).
         + (Period("committees-rematch", "2011-11-08", WEEKLIES_FROM,
                   ("tools/pl_chamber.py", "--only", "committee-rematch", "--budget-seconds", B), 30),),
         hosts=("api.sejm.gov.pl",)),
    Plan("do", "speeches", "ready", "SIL session documents: Debates, then Actas", "2020",
         "do_chamber: each sitting's transcript (the Acta replaces the Debates once published), "
         "for the sittings do_sessions holds, so the 2020-2024 votes backfill comes first.",
         # -r2 (17 November 2026): READER do-2 re-reads every Acta for the
         # speaker introductions do-1 missed.
         periods=(Period("period-2024-2028-r2", "2024-08-16", "2026-08-31",
                         ("tools/do_chamber.py", "--only", "speeches", "--since", "2024-08-16",
                          "--until", "2026-08-31", "--budget-seconds", B), 400),
                  Period("period-2020-2024-r2", "2020-08-16", "2024-08-15",
                         ("tools/do_chamber.py", "--only", "speeches", "--since", "2020-08-16",
                          "--until", "2024-08-15", "--budget-seconds", B), 600),
                  # The old site's Actas, the Internet Archive's copies (16 December 2026).
                  Period("copies", "2012-02-27", "2016-12-31",
                         ("tools/do_wayback.py", "--only", "speeches", "--since", "2012-02-27",
                          "--until", "2016-12-31", "--budget-seconds", B), 40, hosts=("web.archive.org",))),
         hosts=("www.diputadosrd.gob.do", "s-sil.camaradediputados.gob.do")),
    Plan("pe", "speeches", "ready", "Diario de los Debates, a sitting's HTML transcript or PDF", "1992",
         "pe_chamber: 3,268 sittings from December 1992 to July 2026, then the Senate's and the "
         "Diputados' own (kept current by the Peru weekly). The rosters "
         "(tools/pe_congress_roster.py, 2006 on) name the speakers, so they come first.",
         # -r2 (14 December 2026): the first reader saw only the list's first
         # 1,000 rows (August 2006 to July 2017), opened no PDF
         # and missed speakers printed with their name: all are read again.
         periods=tuple(Period("congreso-" + a[:4] + "-r2", a, b,
                              ("tools/pe_chamber.py", "--only", "speeches", "--since", a,
                               "--until", b, "--budget-seconds", B), n)
                       for a, b, n in (("2026-07-26", "2026-12-14", 34),
                                       ("2021-07-26", "2026-07-25", 460),
                                       ("2016-07-27", "2021-07-25", 370),
                                       ("2011-07-27", "2016-07-26", 370),
                                       ("2006-07-27", "2011-07-26", 470),
                                       ("2001-07-27", "2006-07-26", 780),
                                       ("1995-07-27", "2001-07-26", 1300),
                                       ("1992-12-01", "1995-07-26", 360)))
         # The Senate committees' actas, from October 2026 (19 December 2026).
         + (Period("senado-comisiones", "2026-07-26", WEEKLIES_FROM,
                   ("tools/pe_chamber.py", "--only", "committees", "--budget-seconds", B), 300),
            # The Cámara's committee minutes, from the session viewer (20 December 2026).
            Period("diputados-comisiones", "2026-07-26", WEEKLIES_FROM,
                   ("tools/pe_chamber.py", "--only", "camara-committees", "--budget-seconds", B), 700)),
         hosts=("www2.congreso.gob.pe", "senado.congreso.gob.pe", "diputados.congreso.gob.pe",
                "api.congreso.gob.pe")),
    Plan("hu", "speeches", "ready", "W-API felszólalások, a term at a time", "1990",
         "hu_chamber --term N (W-API token from ~/runner/env, never printed).",
         # 15 December 2026: the sitting term's first months (May to September 2026,
         # before the weeklies' window) were never read: 25 sitting days, no speech.
         periods=chamber_terms("hu", [(43, "2026-05-09", WEEKLIES_FROM),
                                      (42, "2022-05-02", "2026-05-08"), (41, "2018-05-08", "2022-05-01"),
                                      (40, "2014-05-06", "2018-05-07"), (39, "2010-05-14", "2014-05-05"),
                                      (38, "2006-05-16", "2010-05-13")], "www.parlament.hu", 15000),
         hosts=("www.parlament.hu",)),
    Plan("at", "speeches", "ready", "Parliament protocols by GP (Filter API, then history pages)",
         "1996",
         "at_chamber --term XXIV..XXVII; the older protocols' page layout is untested: a "
         "page it cannot read is a gap, and the first run says.",
         periods=chamber_terms("at", [("XXVIII", "2024-10-24", WEEKLIES_FROM),
                                      ("XXVII", "2019-10-23", "2024-10-23"),
                                      ("XXVI", "2017-11-09", "2019-10-22"),
                                      ("XXV", "2013-10-29", "2017-11-08"),
                                      ("XXIV", "2008-10-28", "2013-10-28")], "www.parlament.gv.at", 3000)
         # 14 December 2026: before the per-speech pages, the first speech of each sitting
         # read its whole protocol and the rest were skipped (tools/at_chamber.py
         # protocol_parts); "-r2" reads each speech from its own stretch of the protocol.
         + tuple(Period("term-{0}-r2".format(t), s0, e0,
                        ("tools/at_chamber.py", "--only", "speeches", "--term", t, "--since", s0,
                         "--until", e0, "--budget-seconds", B), 3000)
                 for t, s0, e0 in (("XXVIII", "2024-10-24", WEEKLIES_FROM),
                                   ("XXVII", "2019-10-23", "2024-10-23"), ("XXVI", "2017-11-09", "2019-10-22"),
                                   ("XXV", "2013-10-29", "2017-11-08"), ("XXIV", "2008-10-28", "2013-10-28"))),
         # 16 December 2026: the sitting GP had no "-r2" period, so its first year
         # kept the old one-speech-per-sitting reading: 1 to 6 speeches a month on
         # our ground from September 2024 to November 2025, against 20 to 35 before.
         hosts=("www.parlament.gv.at",)),
    Plan("it", "speeches", "ready", "Camera stenografici, a legislature at a time", "2008",
         "it_chamber --term N walks the legislature's sittings (MAX_WALK a run) from its first "
         "with a vote on dati.camera.it.",
         periods=chamber_terms("it", [(18, "2018-03-23", "2022-10-12"), (17, "2013-03-15", "2018-03-22"),
                                      (16, "2008-04-29", "2013-03-14")], "www.camera.it", 1500)
         # 14 December 2026: each period above read 60 sittings and was marked done; "-r2"
         # reads the rest (the cap is the budget now), and "term-19" is the sitting
         # legislature before the weekly's window, which no period covered.
         + tuple(Period("term-{0}-r2".format(t), s0, e0,
                        ("tools/it_chamber.py", "--only", "speeches", "--term", str(t),
                         "--since", s0, "--until", e0, "--budget-seconds", B), 1500)
                 for t, s0, e0 in ((18, "2018-03-23", "2022-10-12"), (17, "2013-03-15", "2018-03-22"),
                                   (16, "2008-04-29", "2013-03-14")))
         + (Period("term-19", "2022-10-13", WEEKLIES_FROM,
                   ("tools/it_chamber.py", "--only", "speeches", "--term", "19", "--since",
                    "2022-10-13", "--until", WEEKLIES_FROM, "--budget-seconds", B), 1500),),
         hosts=("www.camera.it", "dati.camera.it")),
]
SPEECHES.append(
    Plan("pt", "speeches", "ready", "Diário da Assembleia da República, I Série, by legislature",
         "1976",
         "pt_chamber --only speeches --term XV ...: every session's issues, up to 400 a run. "
         "debates.parlamento.pt asks 20 s between requests (robots.txt), and the plan keeps it: "
         "a legislature of some 400 issues is about three runs.",
         # 11 December 2026: the Diário's text answers a browser check; the open data's
         # Intervencoes file gives each speech's speaker and the Assembleia's line on it.
         # 14 December 2026: the summaries come FIRST. Listed after the Diário's
         # periods, the nightly drain spent every night on a refused leg-* period
         # and never reached them (no summary was stored in three nights).
         periods=tuple(Period("summaries-" + leg, s0, e0,
                              ("tools/pt_chamber.py", "--only", "interventions", "--term", leg,
                               "--since", s0, "--until", e0, "--budget-seconds", B), 3,
                              hosts=("www.parlamento.pt",))
                       # 15 December 2026: the sitting XVII's past (Jun 2025 to Sep 2026) had no
                       # period: the weekly reads its summaries only with the Diário's lookback,
                       # so the store held no Portuguese speech from May 2025 to June 2026.
                       for leg, s0, e0 in (("XVII", "2025-06-03", "2026-11-30"),
                                     ("XVI", "2024-03-26", "2025-06-02"), ("XV", "2022-03-29", "2024-03-25"),
                                     ("XIV", "2019-10-25", "2022-03-28"), ("XIII", "2015-10-23", "2019-10-24"),
                                     ("XII", "2011-06-20", "2015-10-22"), ("XI", "2009-10-15", "2011-06-19")))
         # 15 December 2026: the summaries of the XII and the XI are empty, but the
         # Internet Archive copied the Diário itself before the browser check.
         + tuple(Period("copies-" + leg, s0, e0,
                        ("tools/pt_wayback.py", "--only", "speeches", "--term", leg,
                         "--since", s0, "--until", e0, "--budget-seconds", B), n, hosts=("web.archive.org",))
                 for leg, s0, e0, n in (("XII", "2011-06-20", "2015-10-22", 340),
                                        ("XI", "2009-10-15", "2011-06-19", 150)))
         + tuple(Period("leg-" + leg, s0, e0,
                        ("tools/pt_chamber.py", "--only", "speeches", "--term", leg,
                         "--since", s0, "--until", e0, "--budget-seconds", B), 450)
                 for leg, s0, e0 in (("XVI", "2024-03-26", "2025-06-02"), ("XV", "2022-03-29", "2024-03-25"),
                                     ("XIV", "2019-10-25", "2022-03-28"), ("XIII", "2015-10-23", "2019-10-24"),
                                     ("XII", "2011-06-20", "2015-10-22"), ("XI", "2009-10-15", "2011-06-19"))),
         hosts=("debates.parlamento.pt",)))
SPEECHES.append(
    Plan("be", "speeches", "ready", "La Chambre plenary records (CRIV), a legislature at a time",
         "1995",
         "be_chamber --only speeches --term N: the legislature's plenary list (legislat=N), "
         "200 sittings a run. The records' layout before the 56th is untested: a record it "
         "cannot read is a gap, and the first run says. Crawl-delay 5 s.",
         # 13 November 2026: legislature 55's records were read as "no record"
         # (the date was looked for only in the first 200,000 characters) and it
         # failed three times; "-r2" gives it a fresh start.
         periods=tuple(Period("leg-{0}{1}".format(leg, "-r2" if leg == 55 else ""), s0, e0,
                              ("tools/be_chamber.py", "--only", "speeches", "--term", str(leg),
                               "--since", s0, "--until", e0, "--budget-seconds", B), 220)
                       for leg, s0, e0 in ((55, "2019-06-20", "2024-06-09"), (54, "2014-06-19", "2019-05-26"),
                                 (53, "2010-07-06", "2014-05-25"), (52, "2007-06-28", "2010-05-06")))
         # 11 December 2026: the sitting legislature before the weekly's first
         # window, which no period covered (2024 and 2025 held nothing).
         + (Period("leg-56", "2024-07-04", WEEKLIES_FROM,
                   ("tools/be_chamber.py", "--only", "speeches", "--term", "56", "--since",
                    "2024-07-04", "--until", WEEKLIES_FROM, "--budget-seconds", B), 130),),
         hosts=("www.lachambre.be",)))
SPEECHES.append(Plan(
    "sp", "speeches", "with-votes", "read by another of sp's plans",
    note="the votes plan's sp_divisions --year Y reads the year's plenary Official Report (one "
         "fetch) and keeps every MSP's contribution on our ground in sp_events, "
         "passage-matched, with the divisions."))
SPEECHES.append(
    Plan("ni", "speeches", "ready", "NI Assembly Official Report open data (hansard.asmx), archived reports before it",
         "2010-01-01",
         "tools/ni_speeches.py: every sitting the report list names (666 from 10 September 2012, "
         "asked 23 October 2026; nothing earlier is in the open data), members' speeches "
         "passage-matched and kept on our ground in ni_speeches; resumes by ni_speech_reads. "
         "Archived sittings are read from data/raw, not fetched again.",
         periods=once("since-2012", "2012-09-10", ["tools/ni_speeches.py", "--since", "2012-09-01",
                                                   "--budget-seconds", B], 670)
         # 14 December 2026 (UK gaps thread): January 2010 to 9 September 2012 from the
         # Assembly's own archived Official Reports (HTML to 2011, PDFs for 2012).
         # 15 December 2026: the old plain "Speaker" format (141 sittings of Sep 2012 to
         # Jul 2014 read as empty) and ministers' answers, read again from the raw archive.
         + (Period("since-2012-r2", "2012-09-10", "2026-12-15",
                   ("tools/ni_speeches.py", "--since", "2012-09-01", "--until", "2026-12-15",
                    "--redo-before", "2026-12-15", "--budget-seconds", B), 670),)
         + (Period("archive-2010", "2010-01-01", "2012-09-09",
                   ("tools/ni_speeches_archive.py", "--since", "2010-01-01", "--budget-seconds", B),
                   330),),
         hosts=("data.niassembly.gov.uk", "archive.niassembly.gov.uk", "www.niassembly.gov.uk")))
SPEECHES.append(
    Plan("fr", "speeches", "ready", "Assemblée comptes rendus (/dyn/opendata/CRSANR5L<leg>...; the 14th's /14/cri/ pages)",
         "2012-06-26",
         "fr_chamber --only speeches --term L walks each session's sittings (60 a run, said when "
         "capped). Asked 23 October 2026: the 15th's comptes rendus are at the same address "
         "(CRSANR5L15S2018O1N100), the 14th's are not (404): the 14th is read from its sitting pages "
         "(www.assemblee-nationale.fr/14/cri/<session>/<page>.asp, src/fr_cri14.py, 10 December 2026); "
         "www.assemblee-nationale.fr's robots.txt disallows /opendata/, not /dyn/opendata/.",
         periods=tuple(Period("leg-{0}".format(leg), s0, e0,
                              ("tools/fr_chamber.py", "--only", "speeches", "--term", str(leg),
                               "--since", s0, "--until", e0, "--budget-seconds", B), 1000)
                       for leg, s0, e0 in ((17, "2024-07-17", WEEKLIES_FROM),
                                           (16, "2022-06-28", "2024-06-09"),
                                           (15, "2017-06-27", "2022-06-21"),
                                           # 10 December 2026: the 14th from its sitting
                                           # pages, /14/cri/<session>/<page>.asp
                                           # (src/fr_cri14.py), 2 s apart
                                           (14, "2012-06-26", "2017-06-20"))),
         hosts=("www.assemblee-nationale.fr",)))
SPEECHES.append(
    Plan("hr", "speeches", "ready", "Sabor transcripts (e-Doc fonogrami), walked down by id", "2003",
         "hr_chamber --only speeches --since 2010-01-01 --until 2024-05-21: transcript ids below "
         "the 11th Sabor's first, walked down from the lowest reached ('fonogrami-floor'), 1,500 "
         "a run, kept when their days fall in the window, until 40 in a row predate 2010. "
         "edoc.sabor.hr has no robots.txt; 2 s an id. How dense the old ids are, the first run "
         "says.",
         periods=once("since-2010", "2010-01-01", ["tools/hr_chamber.py", "--only", "speeches",
                                                   "--since", "2010-01-01", "--until", "2024-05-21",
                                                   "--budget-seconds", B], 15000)
         # 14 December 2026: the 11th Sabor's own transcripts before the weekly's window
         # (901 never read for speeches; tools/hr_chamber.py sitting_speeches).
         + (Period("sabor-11", "2024-05-22", "2026-09-30",
                   ("tools/hr_chamber.py", "--only", "speeches", "--since", "2024-05-22",
                    "--until", "2026-09-30", "--budget-seconds", B), 60),
            # 15 December 2026: the 6th and 7th Sabor's transcripts are low ids
            # (about 3,000 to 15,660), which the walk above never reaches.
            Period("sazivi-6-7", "2010-01-01", "2015-12-27",
                   ("tools/hr_chamber.py", "--only", "speeches", "--since", "2010-01-01",
                    "--until", "2015-12-27", "--budget-seconds", B), 600,
                   env={"HR_TD_TOP": "15800"})),
         hosts=("edoc.sabor.hr",)))
SPEECHES.append(
    Plan("es", "speeches", "ready",
         "Congreso website Intervenciones search, a year at a time (debate interventions)", "2008",
         "tools/es_history.py --interventions --since/--until: every weekday's interventions "
         "(162 on 17 February 2015, asked live), 25 a page at 3 s. TITLE-LEVEL: a row names the "
         "speaker, the sitting, the initiative debated and the Diario de Sesiones page, not the "
         "words, so an intervention is kept when the initiative's object is on our ground, with "
         "the Diario link, in es_hist_interventions. Reading the Diario's words is a later step.",
         periods=years("es_history.py", lambda y, s0, e0: ["--interventions", "--since", s0,
                                                           "--until", min(e0, TODAY),
                                                           "--budget-seconds", B],
                       last=2026, per=1000)
         # The Senado (11 December 2026): its open-data servlet's sitting timelines
         # (tools/es_senado_speakers.py), every plenary speaker kept when the item
         # debated is on our ground, the XV and XIV, until none is left.
         + (Period("senado-speakers", "2019-12-03", "",
                   ("tools/es_senado_speakers.py", "--max-sittings", "1500",
                                                      "--budget-seconds", B), 130, hosts=("www.senado.es",)),),
         hosts=("www.congreso.es", "www.senado.es"), slow_hosts={"www.congreso.es": 3.0}))
# Slovakia (23 October 2026: Chris, 'Try everything here now'). The NR SR's
# debate record and its transcript library are both on www.nrsr.sk (/web/,
# /dl/), which the owner does not let programs read (OWNER_SCOPES); the
# Czech side of the joint library (www.psp.cz/eknih/) links every term
# after 2010 back to nrsr.sk. SloPal, a CC BY 4.0 corpus of the NR SR's
# plenary transcripts 2001-2024 published on Hugging Face, is read instead,
# from Hugging Face's dataset-viewer API: never from nrsr.sk.
# SVKCorp (27 October 2026: Chris, "build the Zenodo readers"): Michal
# Mochtak's corpus of the NR SR's debates on Zenodo (CC BY 4.0), one file a
# term with each speaker's PoslanecID, read first, a term a period; SloPal
# then adds what SVKCorp lacks (2024, and the few speeches only it has),
# each reader skipping a speech the other already stored (src/sk_store.
# stored_copy).
SPEECHES.append(
    Plan("sk", "speeches", "ready",
         "SVKCorp (Mochtak, Zenodo 7020474, CC BY 4.0) by term, then the SloPal corpus "
         "(NaiveNeuron, CC BY 4.0) via Hugging Face's dataset-viewer API",
         "1994",
         "tools/sk_svkcorp.py: SVKCorp v2.0.1 (doi:10.5281/zenodo.18543598), one TSV a term "
         "(67-256 MB, downloaded once, md5-checked, archived), speakers by their PoslanecID; "
         "the speeches dated 2010-2023 on our ground kept in sk_speeches (speech_id "
         "svkcorp/<term>/<row>), resumable by row. Then tools/sk_slopal.py: 330,183 speeches of "
         "2001-2024 in 3,302 pages of 100, read in the corpus's own order (not by date), "
         "resumable by page, and once read to its end no page is asked again until the "
         "dataset's revision changes (--full or SK_SLOPAL_FULL=1 rereads all); 95% of SloPal's 2010-2023 speeches are SVKCorp's too (measured on "
         "225, 27 October 2026) and are not stored twice. The current (9th) term is in neither "
         "after 2024 and has no other route.",
         periods=tuple(Period("svkcorp-{0}".format(term), start, end,
                              ("tools/sk_svkcorp.py", "--term", str(term), "--since",
                               "2010-01-01", "--until", end, "--budget-seconds", B), 6)
                       for term, start, end, _est in SK_TERMS)
         + once("2010-2024", "2010-01-01",
                ["tools/sk_slopal.py", "--since", "2010-01-01", "--until", "2024-12-31",
                 "--budget-seconds", B], 3302),
         hosts=("zenodo.org", "www.nrsr.sk", "datasets-server.huggingface.co", "huggingface.co"),
         slow_hosts={"zenodo.org": 10.0, "datasets-server.huggingface.co": 3.0}))
# --- BILLS, COMMITTEES, SECONDARY LEGISLATION, PETITIONS, REGISTERS --------------------
# Part (d). Most bills come with the votes: the collector reads the term's
# bills (or items, dossiers, processes) beside its divisions. A register of
# interests is a point-in-time document: no source publishes the past ones
# as history, so registers are na everywhere.

SECLEG_WINDOW = (datetime.date.today() - datetime.date(2010, 1, 1)).days + 1


def with_plan(cc, kind, note):
    return Plan(cc, kind, "with-votes", "read by another of {0}'s plans".format(cc), note=note)


def needs(cc, kind, source, frm, note, est=0):
    return Plan(cc, kind, "needs-code", source, frm, note, est_requests=est)


OPENPARL = (("44-1", "2021-11-22", "2025-03-23"), ("43-2", "2020-09-23", "2021-08-15"),
            ("43-1", "2019-12-05", "2020-08-18"), ("42-1", "2015-12-03", "2019-09-11"),
            ("41-2", "2013-10-16", "2015-08-02"), ("41-1", "2011-06-02", "2013-09-13"),
            ("40-3", "2010-01-01", "2011-03-26"))


def openparl(part, est):
    return tuple(Period(s0, a, b, ("tools/ca_openparliament.py", "--session", s0, "--only", part,
                                   "--budget-seconds", B), est) for s0, a, b in OPENPARL)


OTHER = [with_plan(cc, "bills", "the votes plan reads the term's bills ({0})".format(what))
         for cc, what in (("ie", "ie_rollcalls"), ("us", "us_rollcalls: BILLSTATUS"),
                          ("br", "br_rollcalls: proposições"), ("it", "it_rollcalls: ddl"),
                          ("pl", "pl_rollcalls: processes and prints"), ("at", "at_rollcalls: items"),
                          ("fr", "fr_rollcalls: dossiers"), ("pt", "pt_rollcalls: Iniciativas"),
                          ("sk", "sk_rollcalls: prints"), ("ec", "ec_rollcalls"),
                          ("cl", "cl_rollcalls"), ("gt", "gt_rollcalls: initiatives"),
                          ("au", "au_rollcalls: bills and Acts"), ("es", "es_rollcalls"),
                          ("sp", "sp_divisions' motions dump"))] + [
    with_plan("de", "bills", "the questions plan's de_documents reads Vorgänge and Drucksachen "
                             "(bills, Anfragen and answers) together"),
    Plan("pe", "bills", "ready", "SPLey JSON API, the 2021-2026 single chamber's register; "
         "the 2006-2021 Congresses' own Lotus registers", "2006",
         "tools/pe_rollcalls.py --period 2021 --no-members --no-votes: every proyecto of the "
         "2021-2026 Congress (code C, 100 rows a request), then the SICR votes of that Congress "
         "re-resolve the bills their subjects name (18 December 2026: the store held 2026's "
         "only). SPLey holds nothing before 2021, so 2016, 2011 and 2006 read each Congress's "
         "Lotus register (CLProLey<year>.nsf, its 'Local Por Numero' view, 1,000 proposals a "
         "page: number, dates, status and title; keyed '00643/2016-2021').",
         periods=(Period("congreso-2021", "2021-07-26", "2026-07-26",
                         ("tools/pe_rollcalls.py", "--period", "2021", "--no-members", "--no-votes",
                          "--budget-seconds", B), 140, hosts=("api.congreso.gob.pe",)),
                  Period("congreso-2016", "2016-07-27", "2021-07-26",
                         ("tools/pe_rollcalls.py", "--period", "2016", "--no-members", "--no-votes",
                          "--budget-seconds", B), 25, hosts=("www2.congreso.gob.pe",)),
                  Period("congreso-2011", "2011-07-27", "2016-07-27",
                         ("tools/pe_rollcalls.py", "--period", "2011", "--no-members", "--no-votes",
                          "--budget-seconds", B), 20, hosts=("www2.congreso.gob.pe",)),
                  Period("congreso-2006", "2006-07-27", "2011-07-27",
                         ("tools/pe_rollcalls.py", "--period", "2006", "--no-members", "--no-votes",
                          "--budget-seconds", B), 20, hosts=("www2.congreso.gob.pe",))) + tuple(
             # Each 2006-2021 bill's own page: proponent and authors (18 December
             # 2026), ~25 s a page; the bills on our ground first ('authors-ours-'),
             # then the rest (8,104 + 5,420 + 4,714 pages: days, resumable).
             Period("authors-{0}{1}".format(kind, year), start, end,
                    ("tools/pe_congress_roster.py", "--period", str(year), "--bill-authors")
                    + (("--ours-only",) if kind else ()) + ("--budget-seconds", B), n,
                    hosts=("www2.congreso.gob.pe",))
             for kind in ("ours-", "")
             for year, start, end, n in ((2016, "2016-07-27", "2021-07-26", 8104),
                                         (2011, "2011-07-27", "2016-07-27", 5420),
                                         (2006, "2006-07-27", "2011-07-27", 4714))),
         hosts=("api.congreso.gob.pe", "www2.congreso.gob.pe"),
         # the bill pages take days at the register's pace: first every night
         auto_first=True),
    Plan("ca", "bills", "ready", "openparliament.ca API: bills by session", "1994",
         "Detail for the bills on our ground, as the weekly.",
         periods=openparl("bills", 300), hosts=("api.openparliament.ca",)),
    Plan("uk", "bills", "ready", "Bills API, a session at a time (uk_bills_history)", "2004",
         "tools/uk_bills_history.py --session N lists every bill of the session (Session=N; "
         "asked live 23 October 2026: 24 is 2010-12, 313 bills) and keeps those on our ground by "
         "title in uk_bills_history, apart from the live board (bills_board feeds the edition "
         "and the tracker). Session ids are the API's own: 23 (2009-10) to 38; the dates below "
         "are approximate (the API publishes no session list: /Sessions is a 404).",
         periods=tuple(Period("session-{0}".format(n), "2009-11-18", "",
                              ("tools/uk_bills_history.py", "--session", str(n)), 8)
                       for n in range(38, 22, -1)),
         hosts=("bills-api.parliament.uk",)),
    needs("ch", "bills", "ws.parlament.ch Business", "1995", "pull_businesses ignores --period on "
          "a non-empty store (reads by Modified).", 3000),
    Plan("nl", "bills", "ready", "Tweede Kamer OData: Zaak Soort Wetgeving, a year at a time", "2008",
         "nl_rollcalls --bills-year Y: every bill started in the year with its dossier, stored "
         "in nl_zaken as the weekly stores the zaken its votes meet (classified on their own "
         "words and dossier titles).",
         periods=years("nl_rollcalls.py", lambda y, s0, e0: ["--bills-year", str(y)], per=3),
         hosts=("gegevensmagazijn.tweedekamer.nl",)),
    with_plan("be", "bills", "the votes plan's be_rollcalls --legislature N reads that "
                             "legislature's dossier index (LISTDOC legislat=N) and its dossiers, "
                             "DOSSIER_CAP a run"),
    needs("eu", "bills", "Legislative Observatory", "1994", "eu_dossiers reads the watchlist only.",
          0),
]
OTHER += [
    Plan("de", "committees", "ready", "Bundestag committee documents (dserver)", "2009",
         "de_committees from 2010, on our ground; the Bundestag is paced at 5 s and closed at "
         "its first refusal.",
         periods=once("since-2010", "2010-01-01", ["tools/de_committees.py", "--since",
                                                   "2010-01-01", "--pages", "60"], 1200),
         hosts=("dserver.bundestag.de",), refusals_to_close=1),
    Plan("sp", "committees", "ready", "Holyrood open data committees by year", "1999",
         "sp_committees --year Y.",
         periods=years("sp_committees.py", lambda y, s0, e0: ["--year", str(y)], per=50),
         hosts=("data.parliament.scot",)),
    needs("ca", "committees", "openparliament.ca API: committee meetings", "2006",
          "pull_committees reads meetings from a fortnight back (COMMITTEE_BACK_DAYS), not by "
          "session; the store already reaches March 2010 from the House's own pages (before the "
          "block).", 600),
] + [needs(cc, "committees", "", "", "The committee collectors read the current membership and "
           "upcoming meetings only (member_intel, the weeklies).") for cc in
     ("fr", "nl", "pl", "it", "es", "pt", "be", "at", "ch", "hu", "us", "au")] + [
    Plan("uk", "committees", "ready", "Committees API publications (reports, Government responses), "
         "by year", "2010",
         "tools/uk_committees_history.py --year Y: types 1, 2 and 12 (asked live 23 October "
         "2026: 235 in 2010, 706 in 2016), classified by the weekly's gate and kept on our ground "
         "in uk_committee_pubs_history, apart from the weekly's items.",
         periods=years("uk_committees_history.py", lambda y, s0, e0: ["--year", str(y)],
                       last=int(TODAY[:4]) - 1, per=15)
         # Hearings and witnesses of earlier Parliaments (13 December 2026):
         # pull_committees --since/--until lists a year's business (matched on
         # titles) and reads kept business in full (sessions, witnesses,
         # transcripts, publications). The store held them from October 2024.
         + years("pull_committees.py",
                 lambda y, s0, e0: ["--since", s0, "--until", min(e0, "2024-07-03")],
                 first=2010, last=2024, per=60, prefix="hearings-"),
         hosts=("committees-api.parliament.uk",)),
    Plan("eu", "committees", "ready", "EP open data committee documents of the watched committees, "
         "by year", "2013",
         "eu_committees --docs-year Y: the year's committee-documents list and each watched "
         "committee's document record (LIBE, FEMM, JURI, EMPL, CULT, DROI), 3,000 a run, as the "
         "weekly stores them (eu_cmte_docs, which already reaches 2013). Meetings and agendas "
         "look ahead and are not backfilled.",
         periods=years("eu_committees.py", lambda y, s0, e0: ["--docs-year", str(y),
                                                              "--budget-seconds", B],
                       first=2013, last=int(TODAY[:4]) - 1, per=1500),
         hosts=("data.europarl.europa.eu",)),
] + [
    Plan("ie", "committees", "with-votes", "read by another of ie's plans",
         note="The Oireachtas committees' debates come with the speeches plan (ie_debates reads "
              "plenary and committee debates by week) and their divisions with the votes plan "
              "(ie_rollcalls reads committee divisions per Dáil)."),
]
OTHER += [
    Plan("us", "secondary", "ready", "Federal Register API (documented): rules and notices, by year",
         "1994", "On our ground; the API answers at most 10,000 documents a query (API_CAP), so "
         "a year a period.",
         periods=years("us_federal_register.py", lambda y, s0, e0: ["--since", s0, "--until", e0],
                       last=int(TODAY[:4]) - 1, per=600),
         hosts=("www.federalregister.gov",)),
    Plan("ca", "secondary", "ready", "Canada Gazette Parts I and II, yearly archive pages", "1998",
         "Backfilled to 2010 on 28 September 2026; a rerun fills gaps.",
         periods=once("since-2010", "2010-01-01", ["tools/ca_gazette.py", "--since", "2010-01-01",
                                                   "--budget-seconds", B], 3000),
         hosts=("gazette.gc.ca",)),
    needs("uk", "secondary", "Statutory Instruments API, legislation.gov.uk", "1987",
          "The weekly searches SIs by sweep term (take=25); a by-year mode is needed.", 5000),
] + [
    # A period mode for tools/country_secondary_leg.py (23 October 2026): its
    # adapters MIRROR tables other collectors fill, so the backfill re-runs
    # an adapter once with a window back to 2010 (--window-days), offline,
    # after the plan that fills its table; the weekly's run table is left
    # alone (PM_BACKFILL, #407). Only the adapters whose table a history plan
    # fills reach back: each was checked (src/secondary_leg_sources/<cc>.py).
    Plan(cc, "secondary", "ready", "src/secondary_leg_sources/{0}.py mirroring {1}".format(cc, table),
         frm, "Offline: mirrors {0}, filled back to {1} by the {2} plan; run it after that "
              "plan.{3}".format(table, frm, after_plan, extra),
         periods=once("mirror-2010", "2010-01-01", ["tools/country_secondary_leg.py", cc,
                                                    "--window-days", str(SECLEG_WINDOW)], 1),
         # Germany's adapter also asks DIP once: the Bundestag closes at its first refusal.
         hosts=("search.dip.bundestag.de",) if cc == "de" else (),
         refusals_to_close=1 if cc == "de" else 2)
    for cc, table, frm, after_plan, extra in (
        ("de", "de_vorgaenge (DIP Verordnungen)", "2010", "DE questions (de_documents)", ""),
        ("es", "es_divisions (the Reales Decretos-ley's convalidation votes)", "2012", "ES votes", ""),
        ("ie", "ie_divisions and ie_schedule (motions on statutory instruments)", "2007",
         "IE votes", " Its isb source fetches the current listing only."),
        ("pt", "pt_initiatives (apreciações parlamentares)", "2009", "PT votes",
         " Its gov docs part reaches back no further than gov docs."))
] + [Plan(cc, "secondary", "na", "src/secondary_leg_sources/{0}.py".format(cc),
          note="Checked 23 October 2026: the adapter mirrors gov_docs only{0}, and "
               "tools/country_gov_docs.py reads 92 days back from its run: nothing before "
               "October 2026 to mirror.".format(extra))
     for cc, extra in (("fr", ""), ("pl", ""), ("ch", ""), ("hr", ""), ("sk", ""),
                       ("br", ""), ("mx", ""), ("co", ""), ("pe", ""), ("ec", ""), ("cl", ""),
                       ("do", ""), ("pa", ""), ("sv", ""),
                       ("nl", " (and the Kamer's voorhang listing, current)"),
                       ("it", " (and the atti del Governo listing, current)"))] + [
    # Austria (23 October 2026: RIS-IT Support / Cámara Unidad de Informática replies): the
    # Bundesgesetzblatt authentisch (RIS OGD, BgblAuth, from 2004) a year a
    # period through the weekly's own reader (gov docs source 'bgbl', a date
    # search under PM_BACKFILL), then the secondary-legislation mirror back to
    # 2010. RIS-IT Support's hours are London 19:00 to 04:00 (Vienna 20:00 to
    # 05:00); src/ris_ogd.RisClient also refuses weekday office hours, any
    # runner but the Mini, and more than 60 requests a process, and keeps 2 s
    # between requests, whatever the backfill's own pace.
    Plan("at", "secondary", "ready",
         "RIS OGD API (BgblAuth), by year, under RIS-IT Support's conditions", "2004",
         "BGBl I, II and III by Kundmachung date, a year a period (about 750 a year: 8 pages of "
         "100), classified as the weekly does; the mirror then reads gov_docs back to 2010. "
         "Only inside RIS's hours (src/ris_ogd.py); a period refused for the hour is retried.",
         periods=tuple(Period(str(y), "{0}-01-01".format(y),
                              "" if y == int(TODAY[:4]) else "{0}-12-31".format(y),
                              ("tools/country_gov_docs.py", "at", "--sources", "bgbl", "--date",
                               TODAY if y == int(TODAY[:4]) else "{0}-12-31".format(y),
                               "--window-days", "366"), 8)
                       for y in range(int(TODAY[:4]), 2009, -1))
         # The years with over 1,000 entries stopped at RIS_PAGES' ten pages
         # (24 October 2026); each half fits (10 December 2026).
         + tuple(Period("{0}-{1}".format(y, h), "{0}-{1}".format(y, a), "{0}-{1}".format(y, b),
                        ("tools/country_gov_docs.py", "at", "--sources", "bgbl", "--date",
                         "{0}-{1}".format(y, b), "--window-days", "184"), 8)
                 for y in (2022, 2021, 2020, 2013)
                 for h, a, b in (("h1", "01-01", "06-30"), ("h2", "07-01", "12-31"))),
         hosts=("data.bka.gv.at",), slow_hosts={"data.bka.gv.at": 2.0}, quiet_hours=(19, 4),
         after=("tools/country_secondary_leg.py", "at", "--window-days", str(SECLEG_WINDOW))),
    needs("hu", "secondary", "Magyar Közlöny (hu_gazette_entries)", "2010",
          "The adapter mirrors hu_gazette_entries; tools/hu_gazette.py takes --since but its "
          "history on magyarkozlony.hu is unchecked: wire a gazette period plan first."),
    Plan("au", "secondary", "na", "Federal Register of Legislation (FRL)", "",
         note="Checked: au_instruments is filled from the FRL API's current listing; nothing "
              "older to mirror."),
]
OTHER += [
    Plan("uk", "petitions", "ready", "petition.parliament.uk archive JSON (earlier Parliaments)",
         "2010",
         "uk_petitions --archive: every archived petition (2,082 pages of 25 on 23 October 2026), "
         "kept under the weekly's precision gate, with its archive URL. How far back the "
         "archive's JSON reaches (the 2010-2015 e-petitions), the first run says.",
         periods=once("archive", "2010-01-01", ["tools/uk_petitions.py", "--archive",
                                                "--max-seconds", B], 2100),
         hosts=("petition.parliament.uk",)),
    Plan("de", "petitions", "na", "epetitionen.bundestag.de", "2005",
         note="Not asked (23 October 2026, coordinator): the Bundestag blocked our address on 24 "
              "September 2026, so a backfill never touches its hosts; de_petitions reads the "
              "current petitions only."),
] + [Plan(cc, "petitions", "na", "", note="The country's petitions source lists open (and "
          "recently closed) petitions only (tools/country_petitions.py).")
     for cc in ("fr", "nl", "pl", "it", "pt", "be", "at", "ch", "sk", "co", "ar")]
OTHER += [Plan(cc, "registers", "na", "", note="A register of interests is published as it "
               "stands; past declarations are not offered as history (the store keeps what it "
               "read each week from then on).")
          for cc in ("uk", "ca", "us", "ie", "de", "fr", "nl", "ch", "pt", "cl")]

# US STATE LEGISLATURES (25 November 2026: Chris was told on 19 November the
# states' history would follow the Congress runs; the coordinator, 25
# November: build it now, its hosts are not Congress's). Every past session's
# Open States bulk file, by the year the session began, read whole through
# the weekly's own reader (tools/us_states_history.py). Run by its own job,
# jobs/us-states-history.sh (heartbeat "US states history"), not the nightly
# drain (auto=False): one runner, so two lanes never read the same files.
OTHER += [
    Plan("us", "states", "ready", "Open States per-session bulk files (CSV zips), by the year "
         "a session began", "2009",
         "The fifty legislatures' sessions other than those the weekly reads: bills on our "
         "ground with their actions, sponsors, votes and every position, as the weekly. Open "
         "States has a file for most sessions from 2017 and few before (31 of the 386 begun "
         "2010-2016 in uss_sessions on 25 November 2026). Stops at the first login page.",
         periods=years("us_states_history.py", lambda y, s0, e0: ["--from-year", str(y),
                                                                 "--to-year", str(y),
                                                                 "--budget-seconds", B],
                       last=int(TODAY[:4]) - 1, per=40, hosts=("data.openstates.org",)),
         hosts=("data.openstates.org", "v3.openstates.org"), auto=False),
]


def all_plans():
    """Every plan, keyed (cc, kind)."""
    out = {}
    for p in VOTES + MEMBERS + QUESTIONS + SPEECHES + OTHER:
        out[(p.cc, p.kind)] = p
    return out
