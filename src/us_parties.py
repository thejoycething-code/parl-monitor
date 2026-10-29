"""The US parties' names and colours for the US edition's pages (29 October
2026: the Ministers, Elections and Constituencies pages).

    colour('R') -> '#E81B23'; name('D') -> 'Democrat'; key('Republican') -> 'R'

The store keeps a party as Congress's one-letter code ('R', 'D', 'I';
us_members.party) and congress-legislators as a word ('Republican',
'Democrat', 'Independent'); FEC results use their own labels ('R', 'DEM',
'REP', 'LIB', 'GRE', 'IND' ...). Every page reads them through here, so one
party has one colour wherever it is drawn. Colours are the conventional
red and blue; anything else is grey, Independents a darker grey.
"""

from __future__ import annotations

NAMES = {"R": "Republican", "D": "Democrat", "I": "Independent", "L": "Libertarian", "G": "Green"}
COLOURS = {"R": "#E81B23", "D": "#1A5FB4", "I": "#6E7378", "L": "#D9A400", "G": "#2E8B57"}
OTHER = "#BFC4CA"
# FEC and congress-legislators labels -> the store's letter.
ALIASES = {"republican": "R", "rep": "R", "r": "R", "gop": "R",
           "democrat": "D", "democratic": "D", "dem": "D", "d": "D", "dfl": "D",
           "independent": "I", "ind": "I", "i": "I", "id": "I",
           "libertarian": "L", "lib": "L", "green": "G", "gre": "G", "grn": "G"}


def key(label):
    """The store's letter for a party label, or None when it is not one of the five."""
    return ALIASES.get((label or "").strip().lower().rstrip("."))


def name(label):
    k = key(label)
    return NAMES[k] if k else (label or "").strip() or None


def colour(label):
    k = key(label)
    return COLOURS[k] if k else OTHER
