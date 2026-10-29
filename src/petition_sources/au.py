"""Australia: petitions as the Hansard prints them (29 October 2026).

The House's e-petitions site and the Senate's petitions pages are on
www.aph.gov.au, which refuses our collectors (an Azure WAF block page), so
there is no listing for src/petitions.collect to read: SOURCES is empty and
`tools/country_petitions.py au` does nothing. The petitions are read from
the official Hansard XML by tools/au_petitions.py (src/au_petitions.py),
into the same country_petitions rows, under the two codes NAMES gives; the
shared petitions page (src/country_pages.py) takes their labels from NAMES
prints PAGE_NOTE, what is not collected, and shows the petitions
presented in the last PAGE_WINDOW_DAYS.
"""

from src import au_petitions

CC = "au"
SOURCES = ()
COLLECTOR = "tools/au_petitions.py"
NAMES = {"hr": "House of Representatives: petitions presented (Hansard)",
         "sen": "Senate: petitions lodged and tabled (Hansard)"}
PAGE_NOTE = au_petitions.NOT_COLLECTED
PAGE_WINDOW_DAYS = au_petitions.WINDOW_DAYS
