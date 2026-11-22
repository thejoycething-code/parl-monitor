"""Slovakia: government regulations and ministerial decrees through Slov-Lex
(19 October 2026).

Mirrored from gov_docs (src/secondary_leg.from_gov_docs): nothing is fetched
here, and the gov docs step runs first in the weekly job. A draft and its
made regulation are one instrument only when their titles match exactly
(src/secondary_leg.norm_title).

DECREES. Nariadenia vlády and vyhlášky through Slov-Lex eLegislatíva
(gov_docs 'lp'): a draft in the interministerial comment procedure is
'proposed', its comment deadline a 'comment_closes' DEADLINE; once
published in the Zbierka zákonov it is 'registered'. No parliamentary
procedure applies.
"""

from __future__ import annotations

from src import secondary_leg as SL

CC = "sk"
PROCEDURE = None

SOURCES = (
    SL.gov_docs_source(CC, "Government regulations and ministerial decrees through Slov-Lex "
                           "(mirrored from gov docs)", procedure=PROCEDURE),
)
