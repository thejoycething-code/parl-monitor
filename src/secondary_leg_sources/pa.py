"""Panama: the Gaceta Oficial's decrees, resoluciones and acuerdos (20 October 2026,
branch gaps-latam).

Mirrored from gov_docs (src/secondary_leg.from_gov_docs): nothing is fetched
here, and the gov docs step runs first in the weekly job
(src/gov_doc_sources/pa.py reads each issue's own table of contents). Every
instrument the Gaceta Oficial lists is published as made: 'registered', on the
issue's date. No drafts are published there, so there is no comment period
to count down.

SCRUTINY. The Asamblea does not review decrees or resolutions; no parliamentary
procedure applies.
"""

from __future__ import annotations

from src import secondary_leg as SL

CC = "pa"
PROCEDURE = None

SOURCES = (
    SL.gov_docs_source(CC, "Gaceta Oficial decrees, resoluciones and acuerdos (mirrored from gov docs)",
                       procedure=PROCEDURE),
)
