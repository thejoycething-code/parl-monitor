"""Italy: the Gazzetta Ufficiale's decrees and ministerial acts (19 October
2026).

Mirrored from gov_docs (src/secondary_leg.from_gov_docs): nothing is fetched
here, and the gov docs step runs first in the weekly job. A draft and its
made regulation are one instrument only when their titles match exactly
(src/secondary_leg.norm_title).

DECREES. Government and ministerial decrees, DPCM and deliberations from
the Gazzetta Ufficiale's Serie Generale (gov_docs 'gu') are 'registered' on
their Gazzetta date. A decreto legislativo or decreto-legge is filed as a
'law' by gov_docs (it has the force of law) and is not here.

SCRUTINY. Draft decreti legislativi and government regolamenti go to the
competent committees of both Houses for an opinion (atti del governo
sottoposti a parere parlamentare), with a deadline for the opinion. The
Camera's and Senato's SPARQL endpoints carry those atti, but no collector
stores them yet: NOT tracked, a gap, named.
"""

from __future__ import annotations

from src import secondary_leg as SL

CC = "it"
PROCEDURE = 'Committee opinions on draft decreti legislativi and regolamenti (atti del governo; not tracked yet)'

SOURCES = (
    SL.gov_docs_source(CC, "The Gazzetta Ufficiale's decrees and ministerial acts (mirrored from "
                           "gov docs)", procedure=PROCEDURE),
)
