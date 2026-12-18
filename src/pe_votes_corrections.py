"""Peru: stored positions put right from the scanned sheet (15 December 2026).

A vote that adds up is never read again, so a wrong or missing member in one
needs its own way in. 26 votes of 2011-2015 that added up only because the
presiding member was counted as 'no response' were read again, and every row
below was then checked by eye on its sheet. They are a list, not a rule
(pe_votes_corrections.tsv):

  position  the member is stored at `was`; the sheet prints `now`
  add       the member is on the sheet, at `now`, and not in the stored vote
  link      the stored name is this member's, whose key it lacked

Nothing is deleted. A vote's changes are made together, and only if the vote is
still as listed and its members then give the sheet's printed SI, NO,
abstentions and no-responses exactly. Each change leaves a line in
pe_votes_corrections with what stood before; `restore` goes back by it.

SHEETS (pe_votes_sheets.tsv) are votes the reader could not make add up, stored
as totals alone, whose scan a person can read whole: four of October to December
2011 on subjects the Monitor follows (the femicide law twice, paternity suits,
the censure of the Minister for Women). Every member was read by eye; the eight
printed totals and the six parties' subtotals all come out exactly, and on
three of the four each name was compared with the reader's own reading too. One is stored only while its
record has no member's vote.

SHEETS_2025 (pe_votes_sheets_2025.tsv) are 17 votes of 30 April 2025, where the
stamp and signature lie over the last four or five members. Those members'
marks were read by eye, with one more the reader had missed; the other members
are the reader's. All eight printed totals then come out on every sheet. These
sheets count whoever presides under 'no response', so the totals make 130.

SHEETS_MORE (pe_votes_sheets_more.tsv, one line per member) are single sheets of
other sittings, finished the same way: 16 April 2025 (three marks under the
stamp), 10 April 2019 (the first two lines, lost to a slanted heading) and 17
February 2026 (every mark read, the totals box misread). On the last, one member
has no mark at all and is left out. The fourth, read by eye throughout, is the
vote of 7 December 2022 that removed President Castillo, on a page scanned
sideways: eight members without a mark and one row blacked out are left out.
12 October 2023 and 7 March 2024 lacked one and two marks.
15 and 29 April 2025 (five votes) lacked the last two to four, under the seal.
18 December 2013, 8 and 15 March 2018 (four votes) and 15 November 2020 (two)
were read by eye throughout. One member has no mark on each of the 2020 ones and
is left out; the totals of 2013 leave out whoever presides.
14 to 16 May, 5 and 18 September 2020 (eleven votes), 23 April, 14 May, 1 and 10
June 2021, 6 June 2018 and 23 August 2011 lacked one to four marks each, or the
marks ran into the names; members the May sheets leave without a mark are left out.
17 December 2018 22:11 and 22 and 29 December 2020 (three) were finished the same way.
2 August (three, the suspension of Martha Chávez), 10 November (five) and 15 December 2011 (nine), 19 December 2013 (eight, the food security law among them) and 4 February 2021 were read row by row the same way.
22 September (four, the mining tax and the social inclusion ministry), 1 December (four, the Ministry of Justice and Human Rights), 14 December 2011, 4 January 2012 (four) and 8 May 2019 were read row by row the same way.
Twenty-two more, read by eye on 16 December 2026: 16 June, 5, 6, 13 and 20 October and 30 November 2011, 31 January 2012 (the second vice-president's resignation), 1 February, 11 April, 2 May and 14 June 2019.
Eleven more, read by eye on 16 December 2026: 20 April, 7 June, 7 July, 11 August, 14 September and 3 November 2011 (the moratorium on genetically modified organisms), 23 August and 11 October 2012 and 18 October 2018.
Five more, read by eye on 16 December 2026: 4, 11 and 25 August 2011 (confidence in the Lerner cabinet, stored under 23 August), 23 August 2012 and 2 May 2013 (healthy food for children).
One more, read by eye on 16 December 2026: 15 June 2017 (inviting the economy minister, Alfredo Thorne, over the leaked audios).
Four more, read by eye on 18 December 2026: 8 May 2019 (the Patients' Ombudsman law, insistence), 4 April 2024 (admitting the motion to declare President Boluarte's office vacant), 22 August 2024 and 11 June 2025 (the telecommunications law).
Three more, read by eye on 18 December 2026: 12 May 2016 at 11:23 (the private pension funds law), 12:28 (the Legal Deposit law, second vote waived) and 18:04 (the Nursing Work law, accepting the President's observations).
Three more, read by eye on 18 December 2026: 9 May 2013 (clarifying the healthy eating law for children), 20 October 2020 (the Peruvian coffee law) and 21 January 2021 (insisting on the law that repeals Emergency Decree 014-2020).
Three more, read by eye on 18 December 2026: 19 May 2016 (a previous question asking SUNAT for a report on bill 4889), 8 March 2018 (bill 2408, prompt payment of civil damages in corruption cases) and 17 May 2018 (bill 260, the Alzheimer's law).
Two more, read by eye on 18 December 2026: 14 June 2016 (insisting on bills 5263 and 5265, private pension funds) and 13 December 2017 (bills 214, 798 and 1233, the science and technology framework law).
One more, read by eye on 18 December 2026: 13 June 2018 (waiving the second vote on the national geoparks law; Campos Ramírez, Neyra Olaychea and Ramos Rosales had not yet taken their seats).
One more, read by eye on 18 December 2026: 19 March 2021 (admitting motion 13987, inviting three ministers over the transport strike), whose printed totals count the presiding member among the absent.
Two more, read by eye on 18 December 2026: 18 February 2021 (bills 2481 and others on human trafficking and exploitation) and 30 March 2021 (bills 134 and others, releasing severance funds during the pandemic; its totals count the chair among the absent).
Two more, read by eye on 18 December 2026: 10 November 2010 (bill 3645, the Yurimaguas industrial park) and 16 December 2010 (waiving the second vote on bill 3938, the cinema law; its scan clips the last column's codes, but the stroke after each L tells LO from LE, and both give the printed totals).
Three more, read by eye on 18 December 2026: 13 October 2011 (a motion to send bill 145, on the diplomatic service law, back to committee, 38-55) and two of 14 December 2011 (a 60-day extension for the Fiscalización committee's Banmat inquiry, 104-0, and waiving the second vote on bill 608, the sugar companies' shares, 62-21-12).
Two more, read by eye on 18 December 2026, both of 16 June 2011: bills 3652, 3758 and 3864 (the Chimbote port terminal, 66-1-1) and the insistence on bill 1923 (agrarian productive reconversion, 65-1-3).
One more, read by eye on 18 December 2026: 15 March 2018, 18:59, bill 1684 (Ilo as a strategic port zone), 78-0-2, stored under the key whose totals already matched the sheet's printed SI, NO and abstentions.
One more, read by eye on 18 December 2026: 28 October 2021, 11:08, reconsideration of waiving the second vote on the substitute text of bill 296 (the 2022 regional and municipal elections), 79-33-3. The stored yes count was a misreading (73) of the printed 79. Herrera Mamani's row is blacked out on the sheet and outside its totals, so he is left off it.
One more, read by eye on 18 December 2026: 29 December 2022, 01:15 (session of 28 December), reconsideration of waiving the second vote on bills 94, 150, 436, 553 and 796 (aquaculture), 80-19-1. The stored NO count (159) was a misreading of the printed 19. Díaz Monago's row is blacked out on the sheet, so he is left off it.
Two more, read by eye on 18 December 2026, both of 29 April 2025: 16:28, the clarification of the firearms registration and amnesty law (bills 6569 and 9215), 75-7-2, with the chair counted under no response; and 18:35, the amendment to Law 30364 on violence against women (bills 2921 and others), 79-4-8, with the chair counted among the absent. Two codes sit under a stamp (Zegarra Saboya SI on the first, Zeta Chunga aus on the second): both are legible through it and are the only reading the printed totals allow.
Two more, read by eye on 18 December 2026, both of 30 October 2018 on bill 643 (customs revenue for Callao): 16:45, 67-0-0, and 16:47, the exoneration of the second vote, 61-0-3. Nine members on each are printed CO (Comision Ordinaria, away on committee business) and are stored as COM, a position that is never scored (Chris, 18 December 2026). The chair is counted under no response.
29 April 2025 18:35 is left: it counts whoever presides among the absent.
"""

import csv
import json
import os

LIST = os.path.join(os.path.dirname(os.path.abspath(__file__)), "pe_votes_corrections.tsv")
SHEETS = os.path.join(os.path.dirname(LIST), "pe_votes_sheets.tsv")
# What each sheet prints: SI, NO, ABST, SR, AUS, LO, LE, SUS; and its time.
PRINTED = {
    "congreso/sicr-2011-10-13-1230-p3": ((27, 51, 14, 0, 12, 21, 3, 1), "12:30"),
    "congreso/sicr-2011-11-30-1920-p8": ((100, 0, 0, 2, 12, 7, 7, 1), "19:20"),
    "congreso/sicr-2011-12-01-0000-p13": ((81, 4, 7, 12, 13, 7, 5, 0), "16:23"),
    "congreso/sicr-2011-12-01-1540-p9": ((22, 63, 4, 4, 24, 7, 5, 0), "15:40")}
CODES = ("SI", "NO", "ABST", "SR", "AUS", "LO", "LE", "SUS")
SHEETS_2025 = os.path.join(os.path.dirname(LIST), "pe_votes_sheets_2025.tsv")
PRINTED_2025 = {
    "congreso/31357-47817-08701": ((81, 0, 2, 10, 29, 1, 5, 2), "10:31"),
    "congreso/31357-47818-08702": ((92, 0, 1, 2, 26, 1, 6, 2), "10:46"),
    "congreso/31357-47820-08703": ((89, 3, 4, 2, 19, 1, 8, 4), "11:28"),
    "congreso/31357-47823-08706": ((90, 1, 3, 3, 20, 1, 7, 5), "12:00"),
    "congreso/31357-47824-08707": ((88, 1, 3, 5, 20, 1, 7, 5), "12:04"),
    "congreso/31357-47825-08708": ((97, 0, 2, 4, 13, 1, 9, 4), "12:17"),
    "congreso/31357-47826-08709": ((85, 0, 2, 16, 13, 1, 9, 4), "12:20"),
    "congreso/31357-47829-08712": ((91, 0, 0, 8, 17, 1, 9, 4), "13:01"),
    "congreso/31357-47830-08713": ((86, 0, 0, 13, 17, 1, 9, 4), "13:04"),
    "congreso/31357-47833-08715": ((56, 12, 5, 24, 15, 1, 12, 5), "17:10"),
    "congreso/31357-47834-08716": ((53, 10, 8, 27, 14, 1, 12, 5), "17:31"),
    "congreso/31357-47835-08717": ((51, 9, 10, 25, 17, 1, 12, 5), "17:53"),
    "congreso/31357-47836-08718": ((59, 8, 7, 22, 15, 1, 12, 6), "18:15"),
    "congreso/31357-47837-08719": ((55, 9, 11, 26, 11, 1, 12, 5), "18:39"),
    "congreso/31357-47839-08720": ((44, 41, 7, 5, 14, 1, 12, 6), "21:00"),
    "congreso/31357-47840-08721": ((57, 11, 8, 25, 12, 1, 11, 5), "21:48"),
    "congreso/31357-47841-08722": ((59, 11, 5, 26, 12, 1, 11, 5), "22:09")}
SHEETS_MORE = os.path.join(os.path.dirname(LIST), "pe_votes_sheets_more.tsv")
PRINTED_MORE = {        # every total the sheet prints, its time, and the members it marks
    "congreso/31351-47779-08672": ({"SI": 79, "NO": 5, "ABST": 1, "SR": 16, "AUS": 18, "LO": 2, "LE": 5, "LP": 4},
                                   "19:52", 130),
    "congreso/15465-20174-02134": ({"SI": 62, "NO": 0, "ABST": 0, "SR": 7, "AUS": 48, "LO": 7, "LE": 3, "LP": 0,
                                    "SUS": 3}, "09:36", 130),
    "congreso/sicr-2026-02-17-1355-p9": ({"SI": 34, "NO": 71, "ABST": 1, "AUS": 8}, "13:55", 129),
    "congreso/sicr-2022-12-07-1316-p2": ({"SI": 102, "NO": 6, "ABST": 10}, "13:16", 121),
    "congreso/26127-38251-06624": ({"SI": 84, "NO": 0, "ABST": 1, "SR": 4, "AUS": 29, "LO": 6, "LE": 4, "LP": 1,
                                    "SUS": 0}, "15:20", 129),       # one seat was vacant
    "congreso/27182-40765-07025": ({"SI": 30, "NO": 29, "ABST": 1, "SR": 43, "AUS": 23, "LO": 0, "LE": 2, "LP": 1,
                                    "SUS": 1}, "21:54", 130),
    "congreso/31349-47719-08629": ({"SI": 95, "NO": 0, "ABST": 0, "SR": 9, "AUS": 20, "LO": 1, "LE": 4,
                                    "LP": 1, "SUS": 0}, "18:46", 130),
    "congreso/31355-47797-08685": ({"SI": 91, "NO": 0, "ABST": 0, "SR": 1, "AUS": 27, "LO": 1, "LE": 6,
                                    "LP": 4, "SUS": 0}, "16:57", 130),
    "congreso/31355-47803-08691": ({"SI": 82, "NO": 1, "ABST": 0, "SR": 10, "AUS": 23, "LO": 4, "LE": 6,
                                    "LP": 4, "SUS": 0}, "18:03", 130),
    "congreso/31355-47805-08692": ({"SI": 81, "NO": 5, "ABST": 7, "SR": 2, "AUS": 20, "LO": 4, "LE": 7,
                                    "LP": 4, "SUS": 0}, "18:30", 130),
    "congreso/31355-47810-08696": ({"SI": 68, "NO": 0, "ABST": 22, "SR": 3, "AUS": 21, "LO": 4, "LE": 8,
                                    "LP": 4, "SUS": 0}, "19:41", 130),
    "congreso/sicr-2013-12-18-1321-p8": ({"SI": 81, "NO": 0, "ABST": 0, "SR": 3, "AUS": 28, "LO": 5, "LE": 2,
                                         "REP": 8, "COM": 0, "JP": 0, "BAN": 0, "SUS": 2, "F": 0}, "13:21", 130),
    "congreso/sicr-2020-11-15-1659-p3": ({"SI": 19, "NO": 99, "ABST": 1, "AUS": 7, "LE": 2}, "16:59", 129),
    "congreso/sicr-2020-11-15-1738-p4": ({"SI": 99, "NO": 5, "ABST": 13, "AUS": 9, "LE": 2}, "17:38", 129),
    "congreso/07276-11007-01377": ({"SI": 98, "NO": 0, "ABST": 0, "SR": 2, "AUS": 19, "LO": 8, "LE": 3,
                                   "LP": 0, "SUS": 0}, "13:16", 130),
    "congreso/07276-11011-01380": ({"SI": 94, "NO": 0, "ABST": 0, "SR": 5, "AUS": 12, "LO": 10, "LE": 9,
                                   "LP": 0, "SUS": 0}, "18:09", 130),
    "congreso/07273-10982-01360": ({"SI": 70, "NO": 23, "ABST": 11, "SR": 7, "AUS": 10, "LO": 6,
                                   "LE": 3, "LP": 0, "SUS": 0}, "16:36", 130),
    "congreso/07273-10986-01365": ({"SI": 79, "NO": 18, "ABST": 7, "SR": 2, "AUS": 11, "LO": 8, "LE": 5,
                                   "LP": 0, "SUS": 0}, "19:08", 130),
    "congreso/sicr-2020-05-15-0000-p4": ({"SI": 129, "NO": 0, "ABST": 0, "AUS": 0, "LE": 1}, None, 130),
    "congreso/sicr-2020-05-15-0000-p5": ({"SI": 128, "NO": 0, "ABST": 0, "AUS": 0, "LE": 2}, None, 130),
    "congreso/sicr-2020-05-15-0000-p6": ({"SI": 128, "NO": 0, "ABST": 0, "AUS": 0, "LE": 2}, None, 130),
    "congreso/sicr-2020-05-15-0000-p8": ({"SI": 128, "NO": 0, "ABST": 0, "AUS": 0, "LE": 2}, None, 130),
    "congreso/sicr-2020-05-16-0000-p5": ({"SI": 16, "NO": 49, "ABST": 59, "AUS": 0, "LO": 1, "LE": 2}, None, 127),
    "congreso/sicr-2020-05-16-0000-p8": ({"SI": 22, "NO": 83, "ABST": 20, "AUS": 0, "LO": 1, "LE": 2}, None, 128),
    "congreso/sicr-2020-05-16-0000-p9": ({"SI": 0, "NO": 111, "ABST": 15, "AUS": 0, "LO": 1, "LE": 2}, None, 129),
    "congreso/sicr-2020-05-14-0000-p6": ({"SI": 129, "NO": 0, "ABST": 0, "AUS": 0, "LE": 1}, None, 130),
    "congreso/sicr-2020-05-14-0000-p7": ({"SI": 115, "NO": 4, "ABST": 10, "AUS": 0, "LE": 1}, None, 130),
    "congreso/sicr-2020-09-18-2025-p2": ({"SI": 89, "NO": 35, "ABST": 2, "AUS": 1, "LO": 1, "LE": 1}, "20:25", 130),
    "congreso/sicr-2020-09-05-1121-p2": ({"SI": 115, "NO": 2, "ABST": 2, "AUS": 6, "LO": 2, "LE": 2}, "11:21", 130),
    "congreso/sicr-2021-04-23-1609-p21": ({"SI": 84, "NO": 3, "ABST": 11, "SR": 7, "AUS": 17, "LO": 3, "LE": 3,
                                          "LP": 1, "SUS": 1}, "16:09", 130),
    "congreso/sicr-2021-05-14-0000-p48": ({"SI": 40, "NO": 50, "ABST": 21, "SR": 3, "AUS": 12, "LO": 1,
                                          "LE": 2, "LP": 1, "SUS": 0}, "20:46", 130),
    "congreso/sicr-2011-08-23-1949-p7": ({"SI": 111, "NO": 0, "ABST": 0, "SR": 2, "AUS": 5, "LO": 5, "LE": 5,
                                         "REP": 0, "COM": 0, "JP": 0, "BAN": 0, "SUS": 1, "F": 0}, "19:49", 130),
    "congreso/07317-11263-01557": ({"SI": 56, "NO": 0, "ABST": 4, "SR": 52, "AUS": 8, "LO": 9, "LE": 1,
                                   "LP": 0, "SUS": 0}, "22:36", 130),
    "congreso/sicr-2021-06-10-1049-p5": ({"SI": 101, "NO": 0, "ABST": 4, "SR": 5, "AUS": 18, "LO": 1, "LE": 1,
                                         "LP": 0, "SUS": 0}, "10:49", 130),
    "congreso/sicr-2021-06-01-1830-p26": ({"SI": 90, "NO": 15, "ABST": 1, "SR": 5, "AUS": 15, "LO": 2, "LE": 1,
                                          "LP": 1, "SUS": 0}, "18:30", 130),
    "congreso/sicr-2020-12-29-2102-p12": ({"SI": 92, "NO": 4, "ABST": 16, "AUS": 13, "LO": 2, "LE": 1, "LP": 1}, "21:02", 130),
    "congreso/sicr-2020-12-29-2131-p13": ({"SI": 88, "NO": 5, "ABST": 14, "AUS": 18, "LO": 2, "LE": 1, "LP": 1}, "21:31", 130),
    "congreso/sicr-2020-12-22-1140-p2": ({"SI": 116, "NO": 0, "ABST": 0, "AUS": 9, "LO": 2, "LE": 1, "LP": 1}, "11:40", 130),
    "congreso/sicr-2018-12-17-2211-p39": ({"SI": 72, "NO": 0, "ABST": 1, "SR": 3, "AUS": 30, "LO": 11, "LE": 7,
                                          "LP": 4, "SUS": 2}, "22:11", 130),
    "congreso/sicr-2021-02-04-1500-p3": ({"SI": 117, "NO": 0, "ABST": 2, "AUS": 6, "LO": 1, "LE": 3}, "15:00", 130),
    "congreso/sicr-2011-11-10-1813-p20": ({"SI": 48, "NO": 30, "ABST": 0, "SR": 1, "AUS": 26, "LO": 23,
                                          "LE": 0, "SUS": 1}, "18:13", 130),
    "congreso/sicr-2011-11-10-1044-p5": ({"SI": 76, "NO": 0, "ABST": 0, "SR": 6, "AUS": 23, "LO": 23, "LE": 0,
                                         "SUS": 1}, "10:44", 130),
    "congreso/sicr-2011-11-10-0000-p8": ({"SI": 77, "NO": 0, "ABST": 1, "SR": 10, "AUS": 16, "LO": 24,
                                         "LE": 0, "SUS": 1}, "13:26", 130),
    "congreso/sicr-2011-11-10-1644-p12": ({"SI": 76, "NO": 0, "ABST": 0, "SR": 4, "AUS": 23, "LO": 25, "LE": 0,
                                          "SUS": 1}, "16:44", 130),
    "congreso/sicr-2011-11-10-1759-p18": ({"SI": 3, "NO": 72, "ABST": 1, "SR": 3, "AUS": 26, "LO": 23, "LE": 0,
                                          "SUS": 1}, "17:59", 130),
    "congreso/sicr-2011-12-15-1334-p5": ({"SI": 73, "NO": 0, "ABST": 6, "SR": 2, "AUS": 31, "LO": 7, "LE": 7,
                                         "SUS": 3}, "13:34", 130),
    "congreso/sicr-2011-12-15-1714-p12": ({"SI": 106, "NO": 0, "ABST": 0, "SR": 1, "AUS": 7, "LO": 6, "LE": 6,
                                          "SUS": 3}, "17:14", 130),
    "congreso/sicr-2011-12-15-1718-p13": ({"SI": 107, "NO": 0, "ABST": 0, "SR": 0, "AUS": 7, "LO": 6, "LE": 6,
                                          "SUS": 3}, "17:18", 130),
    "congreso/sicr-2011-12-15-0000-p19": ({"SI": 72, "NO": 25, "ABST": 5, "SR": 4, "AUS": 7, "LO": 7, "LE": 6,
                                          "SUS": 3}, "18:34", 130),
    "congreso/sicr-2011-12-15-0000-p21": ({"SI": 69, "NO": 0, "ABST": 17, "SR": 6, "AUS": 16, "LO": 9, "LE": 9,
                                          "SUS": 3}, "20:50", 130),
    "congreso/sicr-2011-12-15-2104-p25": ({"SI": 74, "NO": 1, "ABST": 5, "SR": 5, "AUS": 23, "LO": 10, "LE": 8,
                                          "SUS": 3}, "21:04", 130),
    "congreso/sicr-2011-12-13-2113-p27": ({"SI": 91, "NO": 0, "ABST": 2, "SR": 2, "AUS": 14, "LO": 10, "LE": 7,
                                          "SUS": 3}, "21:13", 130),
    "congreso/sicr-2013-12-19-1217-p7": ({"SI": 48, "NO": 29, "ABST": 5, "SR": 3, "AUS": 27, "LO": 5, "LE": 2,
                                         "REP": 8, "SUS": 1}, "12:17", 129),
    "congreso/sicr-2013-12-19-1422-p10": ({"SI": 58, "NO": 5, "ABST": 20, "SR": 0, "AUS": 27, "LO": 6, "LE": 2,
                                          "REP": 9, "SUS": 1}, "14:22", 129),
    "congreso/sicr-2013-12-19-1428-p11": ({"SI": 56, "NO": 22, "ABST": 3, "SR": 2, "AUS": 27, "LO": 6, "LE": 2,
                                          "REP": 9, "SUS": 1}, "14:28", 129),
    "congreso/sicr-2011-12-15-0000-p35": ({"SI": 75, "NO": 1, "ABST": 3, "SR": 4, "AUS": 22, "LO": 13, "LE": 8,
                                          "SUS": 3}, "21:49", 130),
    "congreso/sicr-2011-12-15-2152-p36": ({"SI": 77, "NO": 0, "ABST": 1, "SR": 5, "AUS": 22, "LO": 13, "LE": 8,
                                          "SUS": 3}, "21:52", 130),
    "congreso/sicr-2013-12-19-1726-p13": ({"SI": 70, "NO": 1, "ABST": 4, "SR": 3, "AUS": 29, "LO": 8, "LE": 3,
                                          "REP": 9, "SUS": 1}, "17:26", 129),
    "congreso/sicr-2013-12-19-1741-p15": ({"SI": 36, "NO": 33, "ABST": 6, "SR": 3, "AUS": 31, "LO": 8, "LE": 3,
                                          "REP": 7, "SUS": 1}, "17:41", 129),
    "congreso/sicr-2013-12-19-2116-p21": ({"SI": 60, "NO": 11, "ABST": 6, "SR": 2, "AUS": 22, "LO": 8, "LE": 6,
                                          "REP": 12, "SUS": 1}, "21:16", 129),
    "congreso/sicr-2013-12-19-2235-p30": ({"SI": 60, "NO": 1, "ABST": 8, "SR": 1, "AUS": 30, "LO": 8, "LE": 6,
                                          "REP": 13, "SUS": 1}, "22:35", 129),
    "congreso/sicr-2013-12-19-2238-p31": ({"SI": 63, "NO": 6, "ABST": 1, "SR": 0, "AUS": 30, "LO": 8, "LE": 6,
                                          "REP": 13, "SUS": 1}, "22:38", 129),
    "congreso/sicr-2011-08-02-0000-p3": ({"SI": 36, "NO": 66, "ABST": 0, "SR": 2, "AUS": 19, "LO": 3, "LE": 3,
                                         "SUS": 0}, "19:52", 130),
    "congreso/sicr-2011-08-02-2135-p5": ({"SI": 36, "NO": 82, "ABST": 0, "SR": 0, "AUS": 7, "LO": 2, "LE": 2,
                                         "SUS": 0}, "21:35", 130),
    "congreso/sicr-2011-08-02-2138-p6": ({"SI": 72, "NO": 35, "ABST": 10, "SR": 1, "AUS": 7, "LO": 2, "LE": 2,
                                         "SUS": 0}, "21:38", 130),
    "congreso/sicr-2011-09-22-1649-p3": ({"SI": 24, "NO": 68, "ABST": 2, "SR": 9, "AUS": 13, "LO": 6, "LE": 6,
                                         "SUS": 1}, "16:49", 130),
    "congreso/sicr-2011-09-22-1747-p7": ({"SI": 79, "NO": 7, "ABST": 13, "SR": 5, "AUS": 11, "LO": 7, "LE": 6,
                                         "SUS": 1}, "17:47", 130),
    "congreso/sicr-2011-09-22-1750-p8": ({"SI": 82, "NO": 2, "ABST": 15, "SR": 5, "AUS": 11, "LO": 7, "LE": 6,
                                         "SUS": 1}, "17:50", 130),
    "congreso/sicr-2011-09-22-1825-p16": ({"SI": 60, "NO": 44, "ABST": 1, "SR": 2, "AUS": 7, "LO": 8, "LE": 6,
                                          "SUS": 1}, "18:25", 130),
    "congreso/sicr-2011-12-01-1241-p4": ({"SI": 80, "NO": 0, "ABST": 5, "SR": 9, "AUS": 22, "LO": 7, "LE": 6,
                                         "SUS": 0}, "12:41", 130),
    "congreso/sicr-2011-12-01-0000-p15": ({"SI": 89, "NO": 0, "ABST": 2, "SR": 13, "AUS": 13, "LO": 7, "LE": 5,
                                          "SUS": 0}, "16:35", 130),
    "congreso/sicr-2011-12-01-0000-p7": ({"SI": 44, "NO": 46, "ABST": 0, "SR": 1, "AUS": 26, "LO": 7, "LE": 5,
                                         "SUS": 0}, "13:26", 130),
    "congreso/sicr-2011-12-01-1637-p16": ({"SI": 77, "NO": 1, "ABST": 3, "SR": 23, "AUS": 13, "LO": 7, "LE": 5,
                                          "SUS": 0}, "16:37", 130),
    "congreso/sicr-2011-12-14-1719-p9": ({"SI": 82, "NO": 0, "ABST": 2, "SR": 2, "AUS": 26, "LO": 9, "LE": 5,
                                         "SUS": 3}, "17:19", 130),
    "congreso/sicr-2012-01-04-0000-p5": ({"SI": 91, "NO": 0, "ABST": 0, "SR": 3, "AUS": 18, "LO": 12, "LE": 2,
                                         "SUS": 3}, "17:43", 130),
    "congreso/sicr-2012-01-04-0000-p10": ({"SI": 65, "NO": 35, "ABST": 0, "SR": 1, "AUS": 11, "LO": 12,
                                          "LE": 2, "SUS": 3}, "18:30", 130),
    "congreso/15479-20293-02204": ({"SI": 36, "NO": 35, "ABST": 2, "SR": 3, "AUS": 28, "LO": 10,
                                   "LE": 9, "LP": 3, "SUS": 3}, "12:46", 129),
    "congreso/sicr-2012-01-04-1923-p13": ({"SI": 101, "NO": 1, "ABST": 0, "SR": 1, "AUS": 9, "LO": 12, "LE": 2,
                                          "SUS": 3}, "19:23", 130),
    "congreso/sicr-2012-01-04-1957-p15": ({"SI": 52, "NO": 48, "ABST": 2, "SR": 2, "AUS": 7, "LO": 13, "LE": 2,
                                          "SUS": 3}, "19:57", 130),
    "congreso/15474-20267-02188": ({"SI": 85, "NO": 8, "ABST": 0, "SR": 4, "AUS": 13, "LO": 8, "LE": 9,
                                   "LP": 0, "SUS": 3}, "16:58", 130),
    "congreso/15467-20221-02159": ({"SI": 77, "NO": 0, "ABST": 0, "SR": 2, "AUS": 24, "LO": 9, "LE": 13,
                                   "LP": 2, "SUS": 3}, "19:16", 130),
    "congreso/12439-17036-02048": ({"SI": 78, "NO": 0, "ABST": 0, "SR": 11, "AUS": 18, "LO": 9, "LE": 9,
                                   "LP": 4, "SUS": 1}, "16:48", 130),
    "congreso/15467-20210-02153": ({"SI": 74, "NO": 2, "ABST": 0, "SR": 8, "AUS": 23, "LO": 8, "LE": 11,
                                   "LP": 1, "SUS": 3}, "12:58", 130),
    "congreso/15498-20428-02297": ({"SI": 69, "NO": 0, "ABST": 0, "SR": 11, "AUS": 24, "LO": 11,
                                   "LE": 6, "LP": 6, "SUS": 3}, "15:25", 130),
    "congreso/sicr-2011-10-05-0000-p14": ({"SI": 97, "NO": 1, "ABST": 1, "SR": 8, "AUS": 6, "LO": 7, "LE": 8,
                                          "SUS": 1}, "21:26", 130),
    "congreso/sicr-2011-10-05-0000-p9": ({"SI": 1, "NO": 103, "ABST": 3, "SR": 1, "AUS": 9, "LO": 5, "LE": 6,
                                         "SUS": 1}, "19:48", 130),
    "congreso/sicr-2011-10-05-1952-p10": ({"SI": 102, "NO": 0, "ABST": 3, "SR": 3, "AUS": 9, "LO": 5, "LE": 6,
                                          "SUS": 1}, "19:52", 130),
    "congreso/sicr-2011-10-13-1649-p11": ({"SI": 54, "NO": 36, "ABST": 1, "SR": 2, "AUS": 10, "LO": 21,
                                          "LE": 4, "SUS": 1}, "16:49", 130),
    "congreso/sicr-2011-10-13-1824-p19": ({"SI": 72, "NO": 0, "ABST": 9, "SR": 8, "AUS": 13, "LO": 21, "LE": 5,
                                          "SUS": 1}, "18:24", 130),
    "congreso/sicr-2011-10-13-1903-p22": ({"SI": 61, "NO": 0, "ABST": 14, "SR": 5, "AUS": 22, "LO": 21,
                                          "LE": 5, "SUS": 1}, "19:03", 130),
    "congreso/sicr-2011-10-20-0923-p3": ({"SI": 66, "NO": 0, "ABST": 0, "SR": 3, "AUS": 49, "LO": 7, "LE": 3,
                                         "SUS": 1}, "09:23", 130),
    "congreso/sicr-2011-10-20-1733-p20": ({"SI": 92, "NO": 0, "ABST": 0, "SR": 1, "AUS": 15, "LO": 16, "LE": 4,
                                          "SUS": 1}, "17:33", 130),
    "congreso/sicr-2011-11-30-1820-p5": ({"SI": 71, "NO": 29, "ABST": 8, "SR": 1, "AUS": 7, "LO": 7, "LE": 5,
                                         "SUS": 1}, "18:20", 130),
    "congreso/sicr-2011-11-30-0000-p6": ({"SI": 61, "NO": 31, "ABST": 8, "SR": 9, "AUS": 7, "LO": 7, "LE": 5,
                                         "SUS": 1}, "18:23", 130),
    "congreso/sicr-2011-10-06-1214-p4": ({"SI": 99, "NO": 0, "ABST": 5, "SR": 2, "AUS": 9, "LO": 5, "LE": 8,
                                         "SUS": 1}, "12:14", 130),
    "congreso/sicr-2011-10-06-0000-p5": ({"SI": 95, "NO": 7, "ABST": 0, "SR": 4, "AUS": 9, "LO": 5, "LE": 8,
                                         "SUS": 1}, "12:18", 130),
    "congreso/15474-20262-02185": ({"SI": 57, "NO": 22, "ABST": 13, "SR": 2, "AUS": 18, "LO": 7,
                                   "LE": 8, "SUS": 3}, "16:13", 130),
    "congreso/sicr-2011-06-16-1318-p19": ({"SI": 82, "NO": 0, "ABST": 0, "SR": 18, "AUS": 10, "LO": 6, "LE": 3,
                                          "SUS": 0}, "13:18", 120),
    "congreso/sicr-2011-06-16-2007-p52": ({"SI": 63, "NO": 0, "ABST": 0, "SR": 11, "AUS": 34, "LO": 7, "LE": 4,
                                          "SUS": 0}, "20:07", 120),
    "congreso/sicr-2011-06-16-1301-p14": ({"SI": 84, "NO": 3, "ABST": 2, "SR": 11, "AUS": 10, "LO": 6, "LE": 3,
                                          "SUS": 0}, "13:01", 120),
    "congreso/sicr-2012-01-31-2051-p5": ({"SI": 103, "NO": 0, "ABST": 0, "SR": 1, "AUS": 7, "LO": 10, "LE": 5,
                                         "SUS": 3}, "20:51", 130),
    "congreso/sicr-2011-11-09-1452-p3": ({"SI": 64, "NO": 8, "ABST": 0, "SR": 2, "AUS": 45, "LO": 8, "LE": 1,
                                         "SUS": 1}, "14:52", 130),
    "congreso/sicr-2011-11-03-1525-p6": ({"SI": 78, "NO": 0, "ABST": 1, "SR": 6, "AUS": 33, "LO": 9, "LE": 1,
                                         "SUS": 1}, "15:25", 130),
    "congreso/sicr-2011-09-14-1939-p5": ({"SI": 103, "NO": 0, "ABST": 0, "SR": 4, "AUS": 10, "LO": 7, "LE": 4,
                                         "SUS": 1}, "19:39", 130),
    "congreso/sicr-2011-08-11-1359-p9": ({"SI": 102, "NO": 0, "ABST": 0, "SR": 0, "AUS": 24, "LO": 1, "LE": 1,
                                         "SUS": 1}, "13:59", 130),
    "congreso/sicr-2018-10-18-1138-p3": ({"SI": 82, "NO": 11, "ABST": 1, "SR": 3, "AUS": 17, "LO": 6, "LE": 5,
                                         "LP": 2, "SUS": 2}, "11:38", 129),
    "congreso/sicr-2012-10-11-1809-p7": ({"SI": 23, "NO": 68, "ABST": 0, "SR": 2, "AUS": 14, "LO": 11,
                                         "LE": 7, "SUS": 4}, "18:09", 130),
    "congreso/sicr-2012-10-11-1950-p16": ({"SI": 58, "NO": 22, "ABST": 2, "SR": 2, "AUS": 18, "LO": 16,
                                          "LE": 7, "SUS": 4}, "19:50", 130),
    "congreso/sicr-2012-08-23-2228-p23": ({"SI": 41, "NO": 39, "ABST": 4, "SR": 3, "AUS": 16, "LO": 15,
                                          "LE": 11, "SUS": 0}, "22:28", 130),
    "congreso/sicr-2011-07-07-1624-p7": ({"SI": 44, "NO": 17, "ABST": 8, "SR": 1, "AUS": 29, "LO": 17,
                                         "LE": 3, "SUS": 0}, "16:24", 120),
    "congreso/sicr-2011-04-20-1145-p4": ({"SI": 84, "NO": 0, "ABST": 0, "SR": 5, "AUS": 15, "LO": 9, "LE": 6,
                                         "SUS": 0}, "11:45", 120),
    "congreso/sicr-2011-06-07-1105-p4": ({"SI": 63, "NO": 0, "ABST": 0, "SR": 0, "AUS": 45, "LO": 8, "LE": 3,
                                         "SUS": 0}, "11:05", 120),
    "congreso/sicr-2011-08-04-0000-p4": ({"SI": 109, "NO": 0, "ABST": 1, "SR": 2, "AUS": 9, "LO": 7, "LE": 0,
                                         "SUS": 1}, "17:52", 130),
    "congreso/sicr-2011-08-11-0000-p5": ({"SI": 116, "NO": 0, "ABST": 0, "SR": 4, "AUS": 6, "LO": 1, "LE": 1,
                                         "SUS": 1}, "13:09", 130),
    "congreso/sicr-2012-08-23-0000-p20": ({"SI": 19, "NO": 66, "ABST": 1, "SR": 2, "AUS": 15, "LO": 15,
                                          "LE": 11, "SUS": 0}, "22:20", 130),
    "congreso/sicr-2013-05-02-1747-p3": ({"SI": 43, "NO": 50, "ABST": 6, "SR": 0, "AUS": 16, "LO": 10,
                                         "LE": 4, "SUS": 0}, "17:47", 130),
    "congreso/sicr-2011-08-23-1628-p3": ({"SI": 87, "NO": 0, "ABST": 32, "SR": 0, "AUS": 5, "LO": 2, "LE": 2,
                                         "SUS": 1}, "16:28", 130),
    "congreso/07152-10182-00853": ({"SI": 77, "NO": 22, "ABST": 2, "SR": 1, "AUS": 8, "LO": 9, "LE": 11,
                                   "SUS": 0}, "11:38", 130),
    "congreso/15479-20298-02208": ({"SI": 55, "NO": 8, "ABST": 14, "SR": 2, "AUS": 28, "LO": 9, "LE": 8,
                                   "LP": 3, "SUS": 3}, "13:27", 130),
    "congreso/27199-41913-07128": ({"SI": 32, "NO": 57, "ABST": 11, "SR": 3, "AUS": 16, "LO": 8,
                                   "LE": 2, "LP": 1, "SUS": 0}, "10:32", 130),
    "congreso/30258-45526-07633": ({"SI": 105, "NO": 0, "ABST": 3, "SR": 1, "AUS": 9, "LO": 3, "LE": 4,
                                   "LP": 5, "SUS": 0}, "12:48", 130),
    "congreso/31377-48087-08940": ({"SI": 78, "NO": 2, "ABST": 18, "SR": 4, "AUS": 13, "LO": 5, "LE": 6,
                                   "LP": 4, "SUS": 0}, "16:52", 130),
    "congreso/00018-00177-00142": ({"SI": 67, "NO": 1, "ABST": 0, "SR": 5, "AUS": 40, "LO": 4, "LE": 3,
                                   "REP": 9, "SUS": 1, "COM": 0, "JP": 0, "BAN": 0, "F": 0}, "11:23", 130),
    "congreso/00018-00183-00145": ({"SI": 72, "NO": 0, "ABST": 0, "SR": 2, "AUS": 39, "LO": 4, "LE": 3,
                                   "REP": 9, "SUS": 1, "COM": 0, "JP": 0, "BAN": 0, "F": 0}, "12:28", 130),
    "congreso/00018-00198-00159": ({"SI": 65, "NO": 0, "ABST": 0, "SR": 7, "AUS": 34, "LO": 4, "LE": 3,
                                   "REP": 16, "SUS": 1, "COM": 0, "JP": 0, "BAN": 0, "F": 0}, "18:04", 130),
    "congreso/sicr-2021-01-21-1314-p2": ({"SI": 104, "NO": 0, "ABST": 10, "SR": 0, "AUS": 12, "LO": 1,
                                         "LE": 2}, "13:14", 130),
    "congreso/sicr-2020-10-20-1530-p2": ({"SI": 115, "NO": 0, "ABST": 0, "SR": 0, "AUS": 9, "LO": 4, "LE": 1}, "15:30", 130),
    "congreso/sicr-2013-05-09-1947-p17": ({"SI": 48, "NO": 31, "ABST": 5, "SR": 2, "AUS": 34, "LO": 7, "LE": 1,
                                          "REP": 0, "COM": 0, "JP": 0, "BAN": 0, "SUS": 0}, "19:47", 129),
    "congreso/00021-00223-00185": ({"SI": 22, "NO": 62, "ABST": 8, "SR": 2, "AUS": 22, "LO": 3, "LE": 1,
                                   "REP": 9, "COM": 0, "JP": 0, "BAN": 0, "SUS": 1}, "17:52", 130),
    "congreso/07273-10981-01359": ({"SI": 79, "NO": 24, "ABST": 6, "SR": 2, "AUS": 10, "LO": 6, "LE": 3,
                                   "COM": 0, "CEI": 0, "JP": 0, "BAN": 0, "SUS": 0}, "16:33", 130),
    "congreso/07308-11198-01504": ({"SI": 79, "NO": 0, "ABST": 0, "SR": 2, "AUS": 23, "LO": 18, "LE": 8,
                                   "COM": 0, "CEI": 0, "JP": 0, "BAN": 0, "SUS": 0}, "18:23", 130),
    "congreso/07247-10860-01287": ({"SI": 82, "NO": 0, "ABST": 0, "SR": 3, "AUS": 19, "LO": 18, "LE": 8,
                                   "COM": 0, "CEI": 0, "JP": 0, "BAN": 0, "SUS": 0}, "18:30", 130),
    "congreso/00028-00307-00254": ({"SI": 77, "NO": 0, "ABST": 0, "SR": 4, "AUS": 32, "LO": 7, "LE": 2,
                                   "REP": 8, "COM": 0, "JP": 0, "BAN": 0, "SUS": 0}, "19:45", 130),
    "congreso/07321-11322-01598": ({"SI": 79, "NO": 0, "ABST": 3, "SR": 3, "AUS": 24, "LO": 12, "LE": 6,
                                   "COM": 0, "CEI": 0, "JP": 0, "BAN": 0, "SUS": 3}, "21:38", 130),
    "congreso/sicr-2021-03-19-1830-p18": ({"SI": 93, "NO": 0, "ABST": 1, "SR": 0, "AUS": 27, "LO": 3, "LE": 5,
                                          "LP": 1, "COM": 0, "CEI": 0, "JP": 0, "BAN": 0, "SUS": 0}, "18:30", 130),
    "congreso/17629-25142-02768": ({"SI": 93, "NO": 0, "ABST": 0, "SR": 7, "AUS": 25, "LO": 2, "LE": 3,
                                   "LP": 0, "COM": 0, "CEI": 0, "JP": 0, "BAN": 0, "SUS": 0}, "17:26", 130),
    "congreso/17659-25421-02975": ({"SI": 71, "NO": 12, "ABST": 12, "SR": 5, "AUS": 22, "LO": 1,
                                   "LE": 6, "LP": 1, "COM": 0, "CEI": 0, "JP": 0, "BAN": 0, "SUS": 0}, "23:17", 130),
    "congreso/sicr-2010-11-10-1938-p6": ({"SI": 65, "NO": 0, "ABST": 0, "SR": 2, "AUS": 28, "LO": 14, "LE": 9,
                                         "REP": 0, "COM": 0, "JP": 0, "BAN": 0, "SUS": 1}, "19:38", 120),
    "congreso/sicr-2010-12-16-1505-p19": ({"SI": 43, "NO": 24, "ABST": 2, "SR": 1, "AUS": 27, "LO": 12,
                                          "LE": 10, "REP": 0, "COM": 0, "JP": 0, "BAN": 0, "SUS": 0}, "15:05", 120),
    "congreso/sicr-2011-10-13-1636-p10": ({"SI": 38, "NO": 55, "ABST": 0, "SR": 0, "AUS": 10, "LO": 21,
                                          "LE": 4, "REP": 0, "COM": 0, "JP": 0, "BAN": 0, "SUS": 1}, "16:36", 130),
    "congreso/sicr-2011-12-14-1929-p13": ({"SI": 62, "NO": 21, "ABST": 12, "SR": 7, "AUS": 9, "LO": 9, "LE": 6,
                                          "REP": 0, "COM": 0, "JP": 0, "BAN": 0, "SUS": 3}, "19:29", 130),
    "congreso/sicr-2011-12-14-1210-p2": ({"SI": 104, "NO": 0, "ABST": 0, "SR": 1, "AUS": 10, "LO": 6, "LE": 5,
                                         "REP": 0, "COM": 0, "JP": 0, "BAN": 0, "SUS": 3}, "12:10", 130),
    "congreso/sicr-2011-06-16-1854-p38": ({"SI": 66, "NO": 1, "ABST": 1, "SR": 6, "AUS": 34, "LO": 7, "LE": 4,
                                          "REP": 0, "COM": 0, "JP": 0, "BAN": 0, "SUS": 0}, "18:54", 120),
    "congreso/sicr-2011-06-16-2053-p64": ({"SI": 65, "NO": 1, "ABST": 3, "SR": 4, "AUS": 34, "LO": 8, "LE": 4,
                                          "REP": 0, "COM": 0, "JP": 0, "BAN": 0, "SUS": 0}, "20:58", 120),
    "congreso/sicr-2018-03-15-0000-p26": ({"SI": 78, "NO": 0, "ABST": 2, "SR": 6, "AUS": 25, "LO": 10, "LE": 9,
                                          "COM": 0, "CEI": 0, "JP": 0, "BAN": 0, "SUS": 0}, "18:59", 130),
    "congreso/sicr-2021-10-28-0000-p40": ({"SI": 79, "NO": 33, "ABST": 3, "AUS": 9, "LO": 3, "LE": 2}, "11:08", 129),
    "congreso/sicr-2022-12-23-0115-p80": ({"SI": 80, "NO": 19, "ABST": 1, "AUS": 24, "LP": 2, "LE": 2}, "01:15", 129),
    "congreso/31355-47795-08683": ({"SI": 75, "NO": 7, "ABST": 2, "SR": 13, "AUS": 26, "LO": 0, "LE": 6,
                                   "LP": 1, "COM": 0, "CEI": 0, "JP": 0, "BAN": 0, "SUS": 0}, "16:28", 130),
    "congreso/31355-47806-08693": ({"SI": 79, "NO": 4, "ABST": 8, "SR": 4, "AUS": 20, "LO": 4, "LE": 7,
                                   "LP": 4, "COM": 0, "CEI": 0, "JP": 0, "BAN": 0, "SUS": 0}, "18:35", 130),
    "congreso/09387-13695-01844": ({"SI": 67, "NO": 0, "ABST": 0, "SR": 6, "AUS": 30, "LO": 7, "LE": 7,
                                   "LP": 1, "COM": 9, "CEI": 0, "JP": 0, "BAN": 0, "SUS": 2, "F": 0}, "16:45", 129),
    "congreso/09387-13696-01845": ({"SI": 61, "NO": 0, "ABST": 3, "SR": 9, "AUS": 30, "LO": 7, "LE": 7,
                                   "LP": 1, "COM": 9, "CEI": 0, "JP": 0, "BAN": 0, "SUS": 2, "F": 0}, "16:47", 129)}
CODES_2025 = ("SI", "NO", "ABST", "SR", "AUS", "LO", "LE", "LP")
HELD = ("yes", "no", "abstain", "no_answer", "absent", "on_leave", "time", "counts_match")
SHEET_SCHEMA = """CREATE TABLE IF NOT EXISTS pe_votes_sheets (
    division_key TEXT PRIMARY KEY,
    was          TEXT,               -- JSON: the record's totals, time and counts_match before
    members      INTEGER,            -- rows added
    corrected_on TEXT
) WITHOUT ROWID"""
SCHEMA = """CREATE TABLE IF NOT EXISTS pe_votes_corrections (
    division_key TEXT NOT NULL,
    name_raw     TEXT NOT NULL,
    change       TEXT NOT NULL,      -- position / add / link
    was          TEXT,               -- the position before; NULL: the member was not there
    was_key      TEXT,
    was_inferred INTEGER,
    now          TEXT,
    now_key      TEXT,
    corrected_on TEXT,
    PRIMARY KEY (division_key, name_raw, change)
) WITHOUT ROWID"""


def wanted():
    """{division_key: [row, ...]} of the list."""
    out = {}
    with open(LIST, encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f, delimiter="\t"):
            out.setdefault(r["division_key"], []).append(r)
    return out


def _fits(conn, key):
    """The members' positions give the printed totals that were read."""
    printed = conn.execute("SELECT yes, no, abstain, no_answer FROM pe_divisions WHERE division_key=?",
                           (key,)).fetchone()
    tally = dict(tuple(r) for r in conn.execute(
        "SELECT position, COUNT(*) FROM pe_votes WHERE division_key=? GROUP BY position", (key,)))
    return bool(printed) and all(n is None or n == tally.get(p, 0)
                                 for n, p in zip(tuple(printed), ("SI", "NO", "ABST", "SR")))


def _one(conn, r, today):
    """Make one change; False when the stored vote is not as listed."""
    k, mk = r["division_key"], r["member_key"]
    held = [tuple(x) for x in conn.execute(
        "SELECT name_raw, position, member_key, inferred FROM pe_votes WHERE division_key=? AND "
        "(member_key=? OR name_raw=?)", (k, mk, r["name_raw"]))]
    if r["change"] == "add":
        if held:
            return False
        name, old = r["name_raw"], (None, None, None)
        conn.execute("INSERT INTO pe_votes (division_key, name_raw, member_key, bancada, position, inferred) "
                     "VALUES (?,?,?,?,?,0)", (k, name, mk, r["bancada"], r["now"]))
    else:
        if len(held) != 1:
            return False
        name, old = held[0][0], held[0][1:]
        if r["change"] == "position":
            if old[0] != r["was"]:
                return False
            conn.execute("UPDATE pe_votes SET position=?, inferred=0 WHERE division_key=? AND name_raw=?",
                         (r["now"], k, name))
        else:
            if old[0] != r["now"] or old[1] is not None:
                return False
            conn.execute("UPDATE pe_votes SET member_key=? WHERE division_key=? AND name_raw=?", (mk, k, name))
    conn.execute("INSERT OR REPLACE INTO pe_votes_corrections VALUES (?,?,?,?,?,?,?,?,?)",
                 (k, name, r["change"]) + tuple(old) + (r["now"], mk, today))
    return True


def _read(path, keys):
    with open(path, encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f, delimiter="\t"))
    return {k: [(r["name_raw"], r["member_key"], r["bancada"], r[k]) for r in rows] for k in keys}


def sheets():
    """{division_key: [(name_raw, member_key, bancada, position), ...]}."""
    out = dict(_read(SHEETS, PRINTED), **_read(SHEETS_2025, PRINTED_2025))
    with open(SHEETS_MORE, encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f, delimiter="\t"):
            out.setdefault(r["division_key"], []).append((r["name_raw"], r["member_key"], r["bancada"], r["position"]))
    return out


def _sheet(key, rows):
    """(HELD's values for the record, the time), or None when the members do
    not give every total the sheet prints."""
    n = {}
    for r in rows:
        n[r[3]] = n.get(r[3], 0) + 1
    if key in PRINTED:              # whoever presides is left out of these totals
        totals, time = PRINTED[key]
        printed, members = dict(zip(CODES, totals)), sum(totals) + 1
    else:
        chair = n.pop("PRES", 0)
        more = PRINTED_MORE.get(key)
        if not (more and chair == 1 and {"SR", "AUS"} <= set(more[0]) and sum(more[0].values()) == more[2] - 1):
            # else the sheet's totals count whoever presides: under no response,
            # or (some 2021 sheets) among the absent, whichever its totals print
            to = "AUS" if (more and chair and more[0].get("SR", 0) == n.get("SR", 0)
                           and more[0].get("AUS") == n.get("AUS", 0) + chair) else "SR"
            n[to] = n.get(to, 0) + chair
        if key in PRINTED_2025:
            totals, time = PRINTED_2025[key]
            printed, members = dict(zip(CODES_2025, totals)), sum(totals)
        else:
            printed, time, members = PRINTED_MORE[key]
    if len(rows) != members or len({r[1] for r in rows}) != members or any(
            n.get(c, 0) != v for c, v in printed.items()):
        return None
    n.setdefault("AUS", 0 if "AUS" in printed else None)        # a sheet that does not count the absent
    return tuple(n.get(c, 0) for c in ("SI", "NO", "ABST", "SR", "AUS")) + (
        sum(n.get(c, 0) for c in ("LO", "LE", "LP", "L25A")), time, 1)


def store_sheets(conn, today, dry_run=False):
    """(votes stored whole, [votes left and why])."""
    conn.execute(SHEET_SCHEMA)
    conn.commit()
    stored, left = 0, []
    for key, rows in sheets().items():
        held = _sheet(key, rows)
        was = conn.execute("SELECT {0} FROM pe_divisions WHERE division_key=?".format(", ".join(HELD)), (key,)).fetchone()
        if was is None or was[-1] or conn.execute("SELECT 1 FROM pe_votes WHERE division_key=? LIMIT 1", (key,)).fetchone():
            left.append((key, "not as listed"))
            continue
        if held is None:
            left.append((key, "would not give the printed totals"))
            continue
        stored += 1
        if dry_run:
            continue
        conn.execute("INSERT INTO pe_votes_sheets VALUES (?,?,?,?)",
                     (key, json.dumps(dict(zip(HELD, tuple(was)))), len(rows), today))
        conn.executemany("INSERT INTO pe_votes (division_key, name_raw, member_key, bancada, position, inferred) "
                         "VALUES (?,?,?,?,?,0)", [(key,) + r for r in rows])
        conn.execute("UPDATE pe_divisions SET {0} WHERE division_key=?".format(", ".join(h + "=?" for h in HELD)),
                     held + (key,))
    conn.commit()
    return stored, left


def restore_sheets(conn):
    """The records as they stood, totals alone; returns how many. The members'
    votes stand whole in the list and can be stored again."""
    conn.execute(SHEET_SCHEMA)
    rows = [tuple(r) for r in conn.execute("SELECT division_key, was FROM pe_votes_sheets")]
    for key, was in rows:
        conn.execute("DELETE FROM pe_votes WHERE division_key=?", (key,))
        conn.execute("UPDATE pe_divisions SET {0} WHERE division_key=?".format(", ".join(h + "=?" for h in HELD)),
                     tuple(json.loads(was)[h] for h in HELD) + (key,))
    conn.execute("DELETE FROM pe_votes_sheets")
    conn.commit()
    return len(rows)


def apply(conn, today, dry_run=False):
    """(changes made, votes changed, [votes left as they were and why])."""
    conn.execute(SCHEMA)
    conn.commit()
    made = votes = 0
    left = []
    for key, rows in wanted().items():
        if conn.execute("SELECT 1 FROM pe_votes_corrections WHERE division_key=?", (key,)).fetchone():
            left.append((key, "already corrected"))
            continue
        conn.execute("SAVEPOINT one")
        as_listed = all(_one(conn, r, today) for r in rows)
        ok = as_listed and _fits(conn, key)
        if not ok or dry_run:
            conn.execute("ROLLBACK TO one")
        conn.execute("RELEASE one")
        if ok:
            made, votes = made + len(rows), votes + 1
        else:
            left.append((key, "would not give the printed totals" if as_listed else "not as listed"))
    conn.commit()
    return made, votes, left


def restore(conn):
    """Put every corrected row back as it was, by the ledger; returns how many.
    A row that was added goes: it stands whole in the list and can be added again."""
    conn.execute(SCHEMA)
    rows = [tuple(r) for r in conn.execute("SELECT * FROM pe_votes_corrections")]
    for k, name, change, was, was_key, was_inferred, _now, _key, _on in rows:
        if change == "add":
            conn.execute("DELETE FROM pe_votes WHERE division_key=? AND name_raw=?", (k, name))
        else:
            conn.execute("UPDATE pe_votes SET position=?, member_key=?, inferred=? WHERE division_key=? AND name_raw=?",
                         (was, was_key, was_inferred, k, name))
    conn.execute("DELETE FROM pe_votes_corrections")
    conn.commit()
    return len(rows)
