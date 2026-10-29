"""Australia's federal parties: the short name and a colour for a party tag
(29 October 2026, the Australia Ministers, Elections and Constituencies
pages). The names are au_members.party's (OpenAustralia's) and the AEC's;
the short names are tools/au_monitor.PARTY's. A party not listed is drawn
grey with its own name.

    info(name) -> (colour, short, full)
"""

from __future__ import annotations

GREY = "#5B6770"
PARTIES = {
    "Australian Labor Party": ("#C8102E", "ALP"),
    "Liberal Party": ("#1C4F9C", "LIB"),
    "Liberal National Party": ("#2A6EBB", "LNP"),
    "National Party": ("#006644", "NAT"),
    "Country Liberal Party": ("#B8561B", "CLP"),
    "Australian Greens": ("#2E8540", "GRN"),
    "Pauline Hanson's One Nation Party": ("#E0701B", "ONP"),
    "Jacqui Lambie Network": ("#333F48", "JLN"),
    "United Australia Party": ("#8A6D00", "UAP"),
    "Centre Alliance": ("#D9531E", "CA"),
    "Katter's Australian Party": ("#8B1A1A", "KAP"),
    "Australia's Voice": ("#6B4C9A", "AV"),
    "Independent": (GREY, "IND"),
}
# The AEC's spellings of the same parties (its results files).
ALIASES = {
    "Labor": "Australian Labor Party", "A.L.P.": "Australian Labor Party", "ALP": "Australian Labor Party",
    "Australian Labor Party (State of Queensland)": "Australian Labor Party",
    "Australian Labor Party (ALP)": "Australian Labor Party",
    "Liberal": "Liberal Party", "LP": "Liberal Party", "Liberal Party of Australia": "Liberal Party",
    "Liberal National Party of Queensland": "Liberal National Party", "LNP": "Liberal National Party",
    "The Nationals": "National Party", "National Party of Australia": "National Party", "NP": "National Party",
    "The Greens": "Australian Greens", "GRN": "Australian Greens", "Queensland Greens": "Australian Greens",
    "The Greens (WA)": "Australian Greens",
    "Pauline Hanson's One Nation": "Pauline Hanson's One Nation Party", "ON": "Pauline Hanson's One Nation Party",
    "One Nation": "Pauline Hanson's One Nation Party", "PHON": "Pauline Hanson's One Nation Party",
    "Country Liberals (NT)": "Country Liberal Party", "CLP - The Territory Party": "Country Liberal Party", "Country Liberals": "Country Liberal Party", "CLP": "Country Liberal Party",
    "Katter's Australian Party (KAP)": "Katter's Australian Party", "KAP": "Katter's Australian Party",
    # The Nick Xenophon Team renamed itself Centre Alliance in April 2018.
    "Centre Alliance": "Centre Alliance", "XEN": "Centre Alliance", "Nick Xenophon Team": "Centre Alliance",
    "IND": "Independent", "Independents": "Independent",
}


def canonical(name):
    name = (name or "").strip()
    return ALIASES.get(name, name)


def info(name):
    """(colour, short, full) for a party name, grey when unknown."""
    full = canonical(name)
    colour, short = PARTIES.get(full, (GREY, full))
    return colour, short, full
