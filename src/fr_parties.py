"""France's parties for the Constituencies pages (29 October 2026): a colour
and full name for each of the Ministère de l'Intérieur's candidate nuances
(the code it gives every candidate in its results: 'RN', 'ENS', 'UG' ...)
and for the Assemblée's political groups (fr_groups.abbr: 'RN', 'EPR',
'LFI-NFP' ...). The colours are the site's own, chosen to tell the larger
forces apart, not the parties' brands. A nuance not listed is grey.

A NUANCE IS NOT A PARTY. The Ministry gives each candidate a nuance from its
own grid for the election, which changes from one election to the next
(FN in 2017, RN since; REM in 2017, ENS since; NUP, the NUPES alliance, in
2022; UG, the union of the left, and UXD, the far-right union around Éric
Ciotti, in 2024). Results keep the nuance of their day: a result is never
re-labelled. bloc() puts each nuance in one of six blocs for the seat
page's chart; that grouping is ours, not the Ministry's.

    info(nuance) -> (colour, full name)
    bloc(nuance) -> 'Far left' / 'Left' / 'Centre' / 'Right' / 'Far right' / 'Other'
    group(abbr)  -> (colour, full name) for an Assemblée group
"""

from __future__ import annotations

GREY = "#9AA0A6"
NUANCES = {
    # far left
    "EXG": ("#8B0000", "Extrême gauche"),
    "DXG": ("#8B0000", "Divers extrême gauche"),
    # left
    "COM": ("#C8102E", "Parti communiste"),
    "FI": ("#CC2443", "La France insoumise"),
    "NUP": ("#D6336C", "Nouvelle union populaire écologique et sociale (NUPES)"),
    "UG": ("#E4405F", "Union de la gauche (Nouveau Front populaire)"),
    "SOC": ("#F28CA0", "Parti socialiste"),
    "RDG": ("#F5A9B8", "Parti radical de gauche"),
    "DVG": ("#F6C1CB", "Divers gauche"),
    "ECO": ("#2E9E44", "Écologistes"),
    "VEC": ("#2E9E44", "Les Écologistes"),
    # centre
    "REM": ("#F2B705", "La République en marche"),
    "ENS": ("#F2B705", "Ensemble (majorité présidentielle)"),
    "MDM": ("#F28C28", "MoDem"),
    "HOR": ("#3AA6D9", "Horizons"),
    "UDI": ("#5BC0EB", "Union des démocrates et indépendants"),
    "DVC": ("#F7D77A", "Divers centre"),
    # right
    "LR": ("#1F5FAD", "Les Républicains"),
    "DVD": ("#8FB3E8", "Divers droite"),
    "DLF": ("#6A3D9A", "Debout la France"),
    "DSV": ("#6A3D9A", "Droite souverainiste"),
    # far right
    "FN": ("#26254F", "Front national"),
    "RN": ("#26254F", "Rassemblement national"),
    "UXD": ("#4B4A8C", "Union de l'extrême droite (Ciotti)"),
    "REC": ("#5A4636", "Reconquête"),
    "EXD": ("#3B3B3B", "Extrême droite"),
    # other
    "REG": ("#C9A66B", "Régionalistes"),
    "DIV": ("#BFC4CA", "Divers"),
}
BLOCS = ("Far left", "Left", "Centre", "Right", "Far right", "Other")
BLOC_COLOURS = {"Far left": "#8B0000", "Left": "#E4405F", "Centre": "#F2B705", "Right": "#1F5FAD",
                "Far right": "#26254F", "Other": "#BFC4CA"}
_BLOC = {"EXG": "Far left", "DXG": "Far left",
         "COM": "Left", "FI": "Left", "NUP": "Left", "UG": "Left", "SOC": "Left", "RDG": "Left", "DVG": "Left",
         "ECO": "Left", "VEC": "Left",
         "REM": "Centre", "ENS": "Centre", "MDM": "Centre", "HOR": "Centre", "UDI": "Centre", "DVC": "Centre",
         "LR": "Right", "DVD": "Right", "DLF": "Right", "DSV": "Right",
         "FN": "Far right", "RN": "Far right", "UXD": "Far right", "REC": "Far right", "EXD": "Far right"}
# The Assemblée's groups of the 17th legislature (fr_groups.abbr), and the 16th's where they differ.
GROUPS = {
    "RN": ("#26254F", "Rassemblement National"),
    "EPR": ("#F2B705", "Ensemble pour la République"),
    "RE": ("#F2B705", "Renaissance"),
    "LFI-NFP": ("#CC2443", "La France insoumise - Nouveau Front Populaire"),
    "LFI-NUPES": ("#CC2443", "La France insoumise - NUPES"),
    "SOC": ("#F28CA0", "Socialistes et apparentés"),
    "DR": ("#1F5FAD", "Droite Républicaine"),
    "LR": ("#1F5FAD", "Les Républicains"),
    "ECOS": ("#2E9E44", "Écologiste et Social"),
    "ECOLO": ("#2E9E44", "Écologiste - NUPES"),
    "DEM": ("#F28C28", "Les Démocrates"),
    "HOR": ("#3AA6D9", "Horizons & Indépendants"),
    "LIOT": ("#C9A66B", "Libertés, Indépendants, Outre-mer et Territoires"),
    "UDDPLR": ("#4B4A8C", "Union des droites pour la République"),
    "UDR": ("#4B4A8C", "Union des droites pour la République"),
    "GDR": ("#C8102E", "Gauche Démocrate et Républicaine"),
    "NI": ("#BFC4CA", "Non inscrit"),
}


def info(nuance):
    return NUANCES.get((nuance or "").strip().upper(), (GREY, nuance or ""))


def colour(nuance):
    return info(nuance)[0]


def bloc(nuance):
    return _BLOC.get((nuance or "").strip().upper(), "Other")


def group(abbr):
    return GROUPS.get((abbr or "").strip().upper(), (GREY, abbr or ""))
