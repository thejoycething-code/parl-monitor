"""Austria: draft Verordnungen in Begutachtung (19 October 2026).

Mirrored from gov_docs (src/secondary_leg.from_gov_docs): nothing is fetched
here, and the gov docs step runs first in the weekly job. A draft and its
made regulation are one instrument only when their titles match exactly
(src/secondary_leg.norm_title).

DECREES. Draft Verordnungen in Begutachtung are 'proposed', the
Begutachtungsfrist a 'comment_closes' DEADLINE: from the Parliament's Filter
list (gov_docs 'me') and, since 23 October 2026, from RIS's
Begutachtungsentwürfe (gov_docs 'begut', every ministry's draft, not only
those sent to Parliament). Made Verordnungen are 'registered' on their
Ausgabedatum from the Bundesgesetzblatt authentisch (gov_docs 'bgbl',
BGBl II mostly); a made Verordnung whose title equals a draft's closes
that draft ('final'). Both RIS readers run under RIS-IT Support's written
conditions (23 October 2026: RIS-IT Support / Cámara Unidad de Informática replies;
src/ris_ogd.py, docs/austria-scope.md): before 23 October the RIS OGD API
was Disallow: / and made Verordnungen were not read.
"""

from __future__ import annotations

from src import secondary_leg as SL

CC = "at"
PROCEDURE = None

SOURCES = (
    SL.gov_docs_source(CC, "Verordnungen: drafts in Begutachtung and the BGBl (mirrored from gov docs)",
                       procedure=PROCEDURE),
)
