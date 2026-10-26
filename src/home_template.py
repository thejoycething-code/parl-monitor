"""The dashboard template every edition's home is drawn from: the UK's.

(23 October 2026: Chris, the UK dashboard as the template) "make this
dashboard page specifically the UK version. We then need to ensure other
country variants copy its template." The root page (/, /uk/ redirects to
it) is the United Kingdom edition's dashboard; every country home
(/<code>/index.html, src/country_site.home) is the same page drawn by the
same renderer (src/home_page.render) from the country's own data
(src/country_home.enrich, the per-country adapter).

ONE SKELETON. The sections below, in this order, with these headings, are on
every edition's home. A section an edition has no data for is still drawn,
as the same card with an honest one-line empty state (EMPTY, or the
adapter's own line in extra["gaps"]), never dropped and never reshaped.
Every card carries data-sec="<id>", which tests/test_home_template.py reads
to prove each country home has the UK home's skeleton in the UK's order.

  id                heading                                        where
  header            (edition, headline, sitting line)              hero
  this-week         This week                                      left column, first
  ministers         What ministers were asked, and what they said  left column
  parliamentarians  Parliamentarians on our issues                 left column
  calendar          Calendar                                       right column, first
  what-changed      What changed since last Monday                 right column
  statements        Statements and publications                    right column
  edms              Early day motions                              right column
  courts            Courts                                         right column
  bills             Bills we track, all legislatures               bottom, full width

The UK home may also carry a card for an edition section this template does
not know (home_page.render never drops content from the UK edition); such a
card is tagged data-sec="x-<name>" and is not part of the skeleton.

EDITIONS names each edition and its legislature in its own official
wording, for the header line ("United Kingdom · UK Parliament and the
devolved legislatures · Week of ...") and for the empty-state lines.
"""

from __future__ import annotations

import re

SKELETON = (
    ("header", None),
    ("this-week", "This week"),            # one two-column section since 25 October 2026: the left column,
    ("ministers", "What ministers were asked, and what they said"),
    ("parliamentarians", "Parliamentarians on our issues"),
    ("calendar", "Calendar"),              # then the right
    ("what-changed", "What changed since last Monday"),
    ("statements", "Statements and publications"),
    ("edms", "Early day motions"),
    ("courts", "Courts"),
    ("bills", "Bills we track, all legislatures"),
)
IDS = tuple(sid for sid, _h in SKELETON)
HEADING = dict(SKELETON)

# code -> (name, legislature in its own official wording). "gb" is the UK,
# the root of the site.
EDITIONS = {
    "gb": ("United Kingdom", "UK Parliament, Scottish Parliament, Senedd and Northern Ireland Assembly"),
    "eu": ("European Union", "European Parliament and Council of the EU"),
    "ie": ("Ireland", "Houses of the Oireachtas"),
    "us": ("United States", "United States Congress"),
    "au": ("Australia", "Parliament of Australia"),
    "ca": ("Canada", "Parliament of Canada"),
    "de": ("Germany", "Bundestag and Bundesrat"),
    "fr": ("France", "Assemblée nationale and Sénat"),
    "es": ("Spain", "Cortes Generales"),
    "it": ("Italy", "Camera dei deputati and Senato della Repubblica"),
    "pl": ("Poland", "Sejm and Senat"),
    "pt": ("Portugal", "Assembleia da República"),
    "nl": ("Netherlands", "Tweede Kamer and Eerste Kamer"),
    "be": ("Belgium", "Chambre des représentants / Kamer van volksvertegenwoordigers and Sénat / Senaat"),
    "at": ("Austria", "Nationalrat and Bundesrat"),
    "ch": ("Switzerland", "Federal Assembly: Nationalrat and Ständerat"),
    "hr": ("Croatia", "Hrvatski sabor"),
    "hu": ("Hungary", "Országgyűlés"),
    "sk": ("Slovakia", "Národná rada Slovenskej republiky"),
    "mx": ("Mexico", "Congreso de la Unión"),
    "br": ("Brazil", "Congresso Nacional"),
    "ar": ("Argentina", "Congreso de la Nación"),
    "latam": ("Rest of Latin America", "national congresses of Latin America"),
}
UK = "gb"

# One honest line per section with nothing to show. {name} and {legislature}
# are the edition's (EDITIONS); an adapter may give its own line instead.
EMPTY = {
    "header": "No sitting calendar for the {legislature} in this monitor yet",
    "this-week": "Nothing on our issues in the published agendas this week.",
    "calendar": "No dated business on our issues to put on the calendar yet.",
    "what-changed": "Nothing on the tracker moved since the last snapshot.",
    "ministers": "No question to the government on our issues in the window.",
    "parliamentarians": "Nobody is placed on the 5CA for {name} yet: no reading of a vote or speech has been confirmed.",
    "statements": "No government statement or publication on our issues in the window.",
    "edms": "Early day motions are a House of Commons procedure, with no equivalent collected for {name}.",
    "courts": "No court ruling on our issues in the window.",
    "bills": "No bill on our issues in passage.",
}
# Where an empty card's heading link points (the UK's own; a country home's
# paths are rewritten by country_site._paths, as for the full cards).
LINKS = {
    "calendar": ("/tracker/#calendar", "Full calendar →"),
    "ministers": ("/questions.html", "All questions →"),
    "parliamentarians": ("/5ca.html", "5CA →"),
    "statements": ("/statements.html", "All →"),
    "courts": ("/courts.html", "All →"),
    "bills": ("/bills.html", "All bills →"),
}


def edition_words(code=None):
    """{code, name, legislature} for an edition; the UK's when code is None."""
    code = code or UK
    name, legislature = EDITIONS.get(code, (code.upper(), "parliament"))
    return {"code": code, "name": name, "legislature": legislature}


def headline(edition=None):
    """The header's line when the week has no big dates: the UK's own words
    at the root, the legislature's name on a country home."""
    words = edition or edition_words()
    if words["code"] == UK:
        return "This week in Parliament"
    return "This week in the {0}".format(words["legislature"])


def gap_line(sid, edition=None, gaps=None):
    """The empty-state line for a section: the adapter's, else the template's."""
    words = edition or edition_words()
    line = (gaps or {}).get(sid) or EMPTY[sid]
    return line.format(**words)


_CARD = re.compile(r'<div class="(card|decide)')


def tag(html_, sid):
    """Mark a card with its skeleton id (its first <div class="card...">)."""
    if not html_:
        return html_
    return _CARD.sub(lambda m: '<div data-sec="{0}" class="{1}'.format(sid, m.group(1)), html_, count=1)


_SEC = re.compile(r'data-sec="([a-z0-9-]+)"')


def skeleton_of(page):
    """The skeleton ids a built page carries, in page order ("x-" cards left out)."""
    return [s for s in _SEC.findall(page) if not s.startswith("x-")]
