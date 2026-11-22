"""Switzerland's parties for the Constituencies pages (29 October 2026): the
short name, a colour and the full name, keyed on the Federal Statistical
Office's party ids (partei_id in its election files), which name the same
party across elections: 4 is the SVP in 1991 and in 2023. The short names
are the BFS's German ones, as its files print them; the colours are the
site's own, chosen to tell the larger parties apart, not the parties' brands.
An id not listed is drawn grey with the BFS's own label.

The CVP and the BDP merged into Die Mitte on 1 January 2021: the results of
1991-2019 keep CVP and BDP, 2023 is Mitte; a result is never re-labelled to
today's party. FORMER says so on the pages. 35 is the BFS's "Übrige": every
smaller party and independent together (Thomas Minder in Schaffhausen's
Ständerat race, for one).

    info(party_id) -> (colour, short, full)
"""

from __future__ import annotations

GREY = "#9AA0A6"
PARTIES = {
    4: ("#3A7D2C", "SVP", "Swiss People's Party (SVP/UDC)"),
    3: ("#E3001B", "SP", "Social Democratic Party (SP/PS)"),
    1: ("#1F5FAD", "FDP", "FDP.The Liberals (FDP/PLR)"),
    34: ("#F18B00", "Mitte", "The Centre (Die Mitte/Le Centre)"),
    2: ("#E07B00", "CVP", "Christian Democratic People's Party (CVP/PDC)"),
    13: ("#84B414", "GRÜNE", "Green Party (GRÜNE/Les Vert-e-s)"),
    31: ("#B7D334", "GLP", "Green Liberal Party (GLP/pvl)"),
    32: ("#F2D100", "BDP", "Conservative Democratic Party (BDP/PBD)"),
    7: ("#D9A62E", "EVP", "Evangelical People's Party (EVP/PEV)"),
    16: ("#8B5A3C", "EDU", "Federal Democratic Union (EDU/UDF)"),
    18: ("#25408F", "Lega", "Lega dei Ticinesi"),
    33: ("#C9A400", "MCR", "Geneva Citizens' Movement (MCG/MCR)"),
    5: ("#5C86C4", "LPS", "Liberal Party (LPS/PLS)"),
    8: ("#2E9C9C", "CSP", "Christian Social Party (CSP/PCS)"),
    9: ("#A3171C", "PdA/Sol.", "Party of Labour and solidaritéS (PdA/PST, Sol.)"),
    12: ("#6FA14A", "FGA", "Feminist and green-alternative groups (FGA)"),
    14: ("#7A2E2E", "SD", "Swiss Democrats (SD/DS)"),
    6: ("#D9822B", "LdU", "Ring of Independents (LdU/AdI)"),
    35: (GREY, "Others", "Other parties and independents (the BFS's Übrige)"),
}
# Merged or dissolved since 1991 (for a note on the page; results keep their own name).
FORMER = {2: "merged with the BDP into Die Mitte, 2021", 32: "merged with the CVP into Die Mitte, 2021",
          5: "merged with the FDP into FDP.The Liberals, 2009", 6: "dissolved, 1999"}


def info(party_id, label=""):
    """(colour, short, full) for a BFS party id; an unknown id keeps its label."""
    try:
        pid = int(party_id)
    except (TypeError, ValueError):
        pid = None
    if pid in PARTIES:
        return PARTIES[pid]
    return GREY, label or "Others", label or "Other"


def colour(party_id):
    return info(party_id)[0]


def short(party_id, label=""):
    return info(party_id, label)[1]
