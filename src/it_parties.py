"""Italy's lists and coalitions at the 2022 general election: a short name,
a colour and the coalition for a tag (29 October 2026, the Italy
Constituencies page, src/it_constituencies.py). The names are the
Ministero dell'Interno's (DESCRLISTA and CONTRASSEGNO in its open-data
files), in capitals as it prints them. The colours are the site's own, chosen
to tell the lists apart, not the parties' brands. A list not named here is
drawn grey with its own name.

THE COALITION. Under the Rosatellum (Law 165/2017) a single-member
candidate is backed by one list or by a coalition of lists, and a vote for
any of those lists is also a vote for the candidate. A candidate's coalition
is the one their lists belong to (COALITIONS); a list alone is its own.

    info(list_name) -> (colour, short, coalition)
    coalition(lists) -> coalition name for a candidate backed by those lists
"""

from __future__ import annotations

GREY = "#5B6770"
CDX = "Centre-right"
CSX = "Centre-left"
COALITION_COLOURS = {
    CDX: "#1F4E9A",
    CSX: "#D7263D",
    "Movimento 5 Stelle": "#E8B500",
    "Azione – Italia Viva": "#C2185B",
    "SVP – PATT": "#3A3A3A",
    "Valdostan autonomists": "#7B1FA2",
}
# name as printed -> (colour, short name, coalition)
LISTS = {
    "FRATELLI D'ITALIA CON GIORGIA MELONI": ("#14306B", "FdI", CDX),
    "LEGA PER SALVINI PREMIER": ("#2E8B3E", "Lega", CDX),
    "FORZA ITALIA": ("#2E86DE", "FI", CDX),
    "NOI MODERATI/LUPI - TOTI - BRUGNARO - UDC": ("#7FB3E8", "Noi Moderati", CDX),
    "PARTITO DEMOCRATICO - ITALIA DEMOCRATICA E PROGRESSISTA": ("#D7263D", "PD", CSX),
    "ALLEANZA VERDI E SINISTRA": ("#5FA04E", "AVS", CSX),
    "+EUROPA": ("#8E5CC9", "+Europa", CSX),
    "IMPEGNO CIVICO LUIGI DI MAIO - CENTRO DEMOCRATICO": ("#F08A5D", "Impegno Civico", CSX),
    "MOVIMENTO 5 STELLE": ("#E8B500", "M5S", "Movimento 5 Stelle"),
    "AZIONE - ITALIA VIVA - CALENDA": ("#C2185B", "Azione–IV", "Azione – Italia Viva"),
    "SUDTIROLER VOLKSPARTEI (SVP) - PATT": ("#3A3A3A", "SVP–PATT", "SVP – PATT"),
    "ITALEXIT PER L'ITALIA": ("#455A64", "Italexit", "Italexit"),
    "UNIONE POPOLARE CON DE MAGISTRIS": ("#9C1C1C", "Unione Popolare", "Unione Popolare"),
    "ITALIA SOVRANA E POPOLARE": ("#8D6E63", "ISP", "Italia Sovrana e Popolare"),
    "SUD CHIAMA NORD": ("#00897B", "Sud chiama Nord", "Sud chiama Nord"),
    "VITA": ("#9E9D24", "Vita", "Vita"),
    # the joint marks of Valle d'Aosta and Trentino-Alto Adige (one candidate, one mark)
    "LEGA PER SALVINI PREM.-FORZA IT.-NOI MODERATI-FRAT. D'ITALIA": ("#1F4E9A", "Centre-right", CDX),
    "PARTITO DEMOCRATICO - +EUROPA - ALLEANZA VERDI E SINISTRA": ("#D7263D", "PD–+Europa–AVS", CSX),
    "CAMPOBASE +EUROPA-ALL.VERDI E SIN.– PD-AZIONE-ITALIA VIVA": ("#E0525F", "Campobase", CSX),
    "VALLÉE D'AOSTE – AUTONOMIE PROGRÈS FÉDÉRALISME": ("#7B1FA2", "VdA Autonomie", "Valdostan autonomists"),
    "POUR L'AUTONOMIE – PER L'AUTONOMIA": ("#9C4DCC", "Pour l'Autonomie", "Valdostan autonomists"),
    "LA RENAISSANCE VALDOTAINE": ("#BA68C8", "Renaissance Valdôtaine", "La Renaissance Valdôtaine"),
    "VALLE D'AOSTA APERTA": ("#F48FB1", "VdA Aperta", "Valle d'Aosta Aperta"),
    "TEAM K": ("#6A1B9A", "Team K", "Team K"),
    "DIE FREIHEITLICHEN": ("#0D47A1", "Die Freiheitlichen", "Die Freiheitlichen"),
}
# The files print some accented or punctuated marks with '?' (a lost character).
FIXES = {
    "CAMPOBASE +EUROPA-ALL.VERDI E SIN.? PD-AZIONE-ITALIA VIVA": "CAMPOBASE +EUROPA-ALL.VERDI E SIN.– PD-AZIONE-ITALIA VIVA",
    "VALLEE D?AOSTE ? AUTONOMIE PROGRES FEDERALISME": "VALLÉE D'AOSTE – AUTONOMIE PROGRÈS FÉDÉRALISME",
    "POUR L?AUTONOMIE ? PER L?AUTONOMIA": "POUR L'AUTONOMIE – PER L'AUTONOMIA",
}


def clean(name):
    name = " ".join((name or "").split())
    return FIXES.get(name, name)


def info(name):
    """(colour, short, coalition) for a list as printed; an unknown list is grey and its own coalition."""
    name = clean(name)
    if name in LISTS:
        return LISTS[name]
    short = name.title() if name.isupper() else name
    return GREY, short, short


def coalition(lists):
    """The coalition of a candidate backed by `lists` (names as printed): the
    first list's that the table knows, else the first list's own name."""
    for name in lists:
        if clean(name) in LISTS:
            return LISTS[clean(name)][2]
    return info(lists[0])[2] if lists else ""


def colour_of_coalition(name):
    if name in COALITION_COLOURS:
        return COALITION_COLOURS[name]
    for colour, _short, coal in LISTS.values():
        if coal == name:
            return colour
    return GREY
