"""El Salvador: the Diario Oficial's decrees, resoluciones and acuerdos (20 October 2026,
branch gaps-latam).

Mirrored from gov_docs (src/secondary_leg.from_gov_docs): nothing is fetched
here, and the gov docs step runs first in the weekly job
(src/gov_doc_sources/sv.py reads each issue's own table of contents). Every
instrument the Diario Oficial lists is published as made: 'registered', on the
issue's date. No drafts are published there, so there is no comment period
to count down.

SCRUTINY. The Asamblea Legislativa does not review executive decrees or
acuerdos; no parliamentary procedure applies. The free archive runs about
three weeks late (src/gov_doc_sources/sv.py), and the coverage line's
dates say so.
"""

from __future__ import annotations

from src import secondary_leg as SL

CC = "sv"
PROCEDURE = None

SOURCES = (
    SL.gov_docs_source(CC, "Diario Oficial decrees, resoluciones and acuerdos (mirrored from gov docs)",
                       procedure=PROCEDURE),
)
