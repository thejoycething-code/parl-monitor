"""Switzerland: Bundesrat and departmental ordinances (AS) and draft ordinances
in Vernehmlassung (19 October 2026).

Mirrored from gov_docs (src/secondary_leg.from_gov_docs): nothing is fetched
here, and the gov docs step runs first in the weekly job. A draft and its
made regulation are one instrument only when their titles match exactly
(src/secondary_leg.norm_title).

DECREES. Ordinances of the Federal Council, departments and offices
published in the Official Compilation (gov_docs 'as', fedlex SPARQL) are
'registered'; draft ordinances in Vernehmlassung (gov_docs 'vl') are
'proposed', the consultation deadline a 'comment_closes' DEADLINE.
Federal ordinances go before no parliamentary procedure.
"""

from __future__ import annotations

from src import secondary_leg as SL

CC = "ch"
PROCEDURE = None

SOURCES = (
    SL.gov_docs_source(CC, "Bundesrat and departmental ordinances (AS) and draft ordinances in "
                           "Vernehmlassung (mirrored from gov docs)", procedure=PROCEDURE),
)
