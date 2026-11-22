"""Croatia: Narodne novine uredbe and pravilnici, and draft regulations on
e-Savjetovanja (19 October 2026).

Mirrored from gov_docs (src/secondary_leg.from_gov_docs): nothing is fetched
here, and the gov docs step runs first in the weekly job. A draft and its
made regulation are one instrument only when their titles match exactly
(src/secondary_leg.norm_title).

DECREES. Uredbe, pravilnici, naredbe and odluke from Narodne novine
(gov_docs 'nn') are 'registered'; draft regulations on e-Savjetovanja
(gov_docs 'esav', the open-data register) are 'proposed', the
consultation's close a 'comment_closes' DEADLINE. No parliamentary
procedure applies to them.
"""

from __future__ import annotations

from src import secondary_leg as SL

CC = "hr"
PROCEDURE = None

SOURCES = (
    SL.gov_docs_source(CC, "Narodne novine uredbe and pravilnici, and draft regulations on "
                           "e-Savjetovanja (mirrored from gov docs)", procedure=PROCEDURE),
)
