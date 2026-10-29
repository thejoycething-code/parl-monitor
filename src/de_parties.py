"""Germany's parties for the Constituencies pages (29 October 2026): a colour
and a full name for each group the Bundeswahlleiterin's result files name,
1949-2025. The files print a party as it was labelled that year ('PDS',
'Die Linke.', 'F.D.P.', and 'C D U' with spaced letters in 1976-1987);
canonical() folds the spellings of one party together for its colour and
the chart, and the pages show the label of the day. The colours are the
site's own, chosen to tell the larger parties apart (the CSU a darker blue
than the AfD), not the parties' brands. A group not listed is grey.

    canonical(label) -> the party's key ('GRUENE' -> 'GRÜNE', 'PDS' -> 'Die Linke')
    info(label) -> (colour, key, full name)
"""

from __future__ import annotations

import re

GREY = "#9AA0A6"
OTHER = "#BFC4CA"
PARTIES = {
    "CDU": ("#2B2B2B", "Christlich Demokratische Union Deutschlands"),
    "CSU": ("#0B4F9C", "Christlich-Soziale Union in Bayern"),
    "SPD": ("#E3000F", "Sozialdemokratische Partei Deutschlands"),
    "GRÜNE": ("#3A9A3C", "Bündnis 90/Die Grünen"),
    "FDP": ("#F2C500", "Freie Demokratische Partei"),
    "Die Linke": ("#BE3075", "Die Linke (PDS until 2005, Die Linke. 2005-2007)"),
    "AfD": ("#00A2DE", "Alternative für Deutschland"),
    "BSW": ("#7D254F", "Bündnis Sahra Wagenknecht"),
    "SSW": ("#1B3A6B", "Südschleswigscher Wählerverband"),
    "FREIE WÄHLER": ("#E07B00", "Freie Wähler"),
    "BP": ("#6CB4E4", "Bayernpartei"),
    "DP": ("#B38B00", "Deutsche Partei"),
    "Zentrum": ("#33478C", "Deutsche Zentrumspartei"),
    "KPD": ("#8B1A1A", "Kommunistische Partei Deutschlands"),
    "GB/BHE": ("#8D6E63", "Gesamtdeutscher Block/BHE"),
    "WAV": ("#A1887F", "Wirtschaftliche Aufbau-Vereinigung"),
    "NPD": ("#7A4A2A", "Nationaldemokratische Partei Deutschlands (Die Heimat since 2023)"),
    "Parteilose": (GREY, "independents (1949)"),
}
ALIASES = {
    "GRUENE": "GRÜNE", "Grüne": "GRÜNE", "B90/Gr": "GRÜNE", "BÜNDNIS 90/DIE GRÜNEN": "GRÜNE", "GRÜNE/B 90": "GRÜNE",
    "F.D.P.": "FDP", "PDS": "Die Linke", "Die Linke.": "Die Linke", "DIE LINKE": "Die Linke", "Linke/PDS": "Die Linke",
    "FW": "FREIE WÄHLER", "FREIE WAEHLER": "FREIE WÄHLER", "HEIMAT (2021: NPD)": "NPD", "Die Heimat": "NPD",
    "UEBRIGE": "Übrige",
}
# Labels of their day, for a note on the page (results keep their own label).
FORMER = {"PDS": "Partei des Demokratischen Sozialismus, renamed Die Linke. in 2005 and merged into Die Linke in 2007",
          "Die Linke.": "the PDS's name for the 2005 election, Die Linke from 2007",
          "B90/Gr": "Bündnis 90/Grüne in the former East (1990), merged with the Greens in 1993",
          "F.D.P.": "the FDP's abbreviation until 2001"}


def _unspace(label):
    """'C D U' -> 'CDU' (the 1976-1987 files space single letters)."""
    label = " ".join((label or "").split())
    if re.fullmatch(r"(?:\S ){1,5}\S", label) and all(len(w) <= 2 for w in label.split()):
        return label.replace(" ", "")
    return label


def canonical(label):
    label = _unspace(label)
    return ALIASES.get(label, label)


def info(label):
    key = canonical(label)
    if key.startswith("EB:") or key.startswith("EB "):
        return GREY, key, "an independent candidate (Einzelbewerber)"
    got = PARTIES.get(key)
    return (got[0], key, got[1]) if got else (OTHER, key, key)


def colour(label):
    return info(label)[0] if label else OTHER
