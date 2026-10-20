"""Argentina: Boletín Oficial decretos, decisiones administrativas and
resoluciones (19 October 2026).

Mirrored from gov_docs (src/secondary_leg.from_gov_docs): nothing is fetched
here, and the gov docs step runs first in the weekly job. A draft and its
made regulation are one instrument only when their titles match exactly
(src/secondary_leg.norm_title).

DECREES. Decretos, decisiones administrativas, resoluciones and
disposiciones of the Boletín Oficial's first section (gov_docs 'bo') are
'registered' on their issue date; a resolution that opens an Elaboración
Participativa de Normas is 'proposed' (gov_docs files it as a draft; its
period runs in working days, so no closing date is printed and none is
computed).

SCRUTINY. A decreto de necesidad y urgencia, delegated or promulgating in
part, goes to the Comisión Bicameral Permanente and then both Houses (Ley
26.122); neither the committee's opinions nor the Houses' votes on a DNU
are filed against the decree by any collector here. NOT tracked: a gap,
named.
"""

from __future__ import annotations

from src import secondary_leg as SL

CC = "ar"
PROCEDURE = None

SOURCES = (
    SL.gov_docs_source(CC, "Boletín Oficial decretos, decisiones administrativas and "
                           "resoluciones (mirrored from gov docs)",
                       procedure=PROCEDURE),
)
