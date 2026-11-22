"""Irish parties for the Ireland edition's Ministers, Elections and
Constituencies pages (29 October 2026): colour, short name and the family a
historical party is drawn with.

The short names are tools/ie_monitor.PARTY_SHORT's (the edition's own); the
colours are Wikipedia's {{party color}} for each party, read 29 October
2026, and grey for Independents, who have no party colour. Names are as the
Oireachtas prints them ('Labour Party', 'People Before Profit-Solidarity').

FAMILIES. A seat's history runs back to the 1st Dáil (1918), so the chart
groups the parties that came before today's: Cumann na nGaedheal with Fine
Gael (which it founded in 1933), the Progressive Democrats, Clann na
Poblachta, Clann na Talmhan, Democratic Left and the rest as Others. One
copy of this file serves all three pages; it is the same file on each
branch that added it.
"""

from __future__ import annotations

import re
import unicodedata

# name -> (colour, short)
PARTIES = {
    "Fianna Fáil": ("#66BB66", "FF"),
    "Fine Gael": ("#6699FF", "FG"),
    "Sinn Féin": ("#326760", "SF"),
    "Labour Party": ("#CC0000", "Lab"),
    "Social Democrats": ("#752F8B", "SD"),
    "People Before Profit-Solidarity": ("#8E2420", "PBP-S"),
    "Aontú": ("#44532A", "Aontú"),
    "Independent Ireland": ("#00A651", "II"),
    "Green Party": ("#22AC6F", "GP"),
    "100% RDR": ("#1C2D5A", "RDR"),
    "Independent": ("#9AA0A6", "Ind"),
    "Ceann Comhairle": ("#B9BEC4", "CC"),
    # the history's families
    "Progressive Democrats": ("#3333CC", "PD"),
    "Workers' Party": ("#A12A2A", "WP"),
    "Democratic Left": ("#E37A7A", "DL"),
    "Clann na Poblachta": ("#8FBC8F", "CnaP"),
    "Clann na Talmhan": ("#B5A642", "CnaT"),
    "Others": ("#BFC4CA", "Oth"),
}
DEFAULT = "#5B6770"


def _fold(s):
    s = unicodedata.normalize("NFKD", s or "")
    s = "".join(c for c in s if not unicodedata.combining(c)).lower()
    return " ".join(re.sub(r"[^a-z0-9%]+", " ", s).split())


def family(party):
    """The party a label is drawn as: today's parties by name, their
    predecessors folded in, anything else 'Others' ('Independent' for the
    independents, the Ceann Comhairle returned automatically included)."""
    low = _fold(party)
    if not low:
        return "Others"
    if low.startswith("independent ireland"):
        return "Independent Ireland"
    if low.startswith("independent") or low in ("ind", "non party", "no party"):
        return "Independent"
    if "ceann comhairle" in low:
        return "Ceann Comhairle"
    if low.startswith("fianna fail") or low == "ff":
        return "Fianna Fáil"
    if low.startswith("fine gael") or "cumann na ngaedheal" in low or low == "fg":
        return "Fine Gael"
    if low.startswith("sinn fein") or low == "sf":
        return "Sinn Féin"
    if low.startswith("labour") or low == "lab" or low == "national labour party":
        return "Labour Party"
    if low.startswith("social democrats"):
        return "Social Democrats"
    if "people before profit" in low or "solidarity" in low or "anti austerity" in low or low.startswith("socialist party"):
        return "People Before Profit-Solidarity"
    if low.startswith("aontu"):
        return "Aontú"
    if low.startswith("green"):
        return "Green Party"
    if "rdr" in low:
        return "100% RDR"
    if low.startswith("progressive democrat"):
        return "Progressive Democrats"
    if low.startswith("workers party") or low.startswith("sinn fein the workers"):
        return "Workers' Party"
    if low.startswith("democratic left"):
        return "Democratic Left"
    if low.startswith("clann na poblachta"):
        return "Clann na Poblachta"
    if low.startswith("clann na talmhan"):
        return "Clann na Talmhan"
    return "Others"


def colour(party):
    return PARTIES.get(party, PARTIES.get(family(party), (DEFAULT, "")))[0]


def short(party):
    got = PARTIES.get(party)
    return got[1] if got else (party or "")


def tag(party, esc):
    """The site's short-name party tag (src/parties.tag's look) for an Irish party."""
    if not party:
        return ""
    return '<span class="ptag" style="background:{0};color:#FFFFFF" title="{1}">{2}</span>'.format(
        esc(colour(party)), esc(party), esc(short(party)))
