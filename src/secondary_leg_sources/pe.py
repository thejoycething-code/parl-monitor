"""Peru: El Peruano's decretos supremos and resoluciones, and drafts published
for comment (19 October 2026).

Mirrored from gov_docs (src/secondary_leg.from_gov_docs): nothing is fetched
here, and the gov docs step runs first in the weekly job. A draft and its
made regulation are one instrument only when their titles match exactly
(src/secondary_leg.norm_title).

DECREES. Decretos supremos and ministerial resolutions of El Peruano's
Normas Legales (gov_docs 'nl') are 'registered'; a draft published for
comment is 'proposed', its comment period a 'comment_closes' DEADLINE
where printed. SCRUTINY. Congress reviews decretos legislativos and
decretos de urgencia (art. 104 and 135 of the Constitution; the gov docs
reader files them as law-force acts, not here); its reviews are not filed
against the decree by any collector: NOT tracked.
"""

from __future__ import annotations

from src import secondary_leg as SL

CC = "pe"
PROCEDURE = None

SOURCES = (
    SL.gov_docs_source(CC, "El Peruano's decretos supremos and resoluciones, and drafts "
                           "published for comment (mirrored from gov docs)",
                       procedure=PROCEDURE),
)
