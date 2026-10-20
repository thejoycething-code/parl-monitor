"""Dominican Republic: the Gaceta Oficial's decrees and the Consultoría
Jurídica's draft regulations out for public consultation (20 October 2026,
branch gaps-latam).

Mirrored from gov_docs (src/secondary_leg.from_gov_docs): nothing is fetched
here, and the gov docs step runs first in the weekly job
(src/gov_doc_sources/do.py). A decree printed in the Gaceta is 'registered'
on the gazette's date; a draft regulation put to public consultation is
'proposed', its closing date a 'comment_closes' DEADLINE. A draft and the
decree that adopts it are one instrument only when their titles match
exactly (src/secondary_leg.norm_title), which is rare: the consultation's
title names the draft, the decree's the act.

SCRUTINY. Congress does not review decrees (a reglamento is the executive's
own power, art. 128 of the Constitution); no parliamentary procedure applies.
"""

from __future__ import annotations

from src import secondary_leg as SL

CC = "do"
PROCEDURE = None

SOURCES = (
    SL.gov_docs_source(CC, "Gaceta Oficial decrees and draft regulations out for public "
                           "consultation (mirrored from gov docs)", procedure=PROCEDURE),
)
