"""Chile: Diario Oficial decrees and resolutions, and drafts put to public
consultation (19 October 2026).

Mirrored from gov_docs (src/secondary_leg.from_gov_docs): nothing is fetched
here, and the gov docs step runs first in the weekly job. A draft and its
made regulation are one instrument only when their titles match exactly
(src/secondary_leg.norm_title).

DECREES. Decrees and resolutions of the Diario Oficial's Normas Generales
(gov_docs 'do') are 'registered'; a resolution that "somete a consulta
pública" a draft is 'proposed' (its period is printed in working days, so
no closing date is computed). The Contraloría's toma de razón (legality
review) is not parliamentary and not read. No parliamentary procedure
applies.
"""

from __future__ import annotations

from src import secondary_leg as SL

CC = "cl"
PROCEDURE = None

SOURCES = (
    SL.gov_docs_source(CC, "Diario Oficial decrees and resolutions, and drafts put to "
                           "public consultation (mirrored from gov docs)",
                       procedure=PROCEDURE),
)
