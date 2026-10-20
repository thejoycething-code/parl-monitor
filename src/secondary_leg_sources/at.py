"""Austria: draft Verordnungen in Begutachtung (19 October 2026).

Mirrored from gov_docs (src/secondary_leg.from_gov_docs): nothing is fetched
here, and the gov docs step runs first in the weekly job. A draft and its
made regulation are one instrument only when their titles match exactly
(src/secondary_leg.norm_title).

DECREES. Draft Verordnungen in Begutachtung (gov_docs 'me', mirrored from
the Parliament's Filter API) are 'proposed', the Begutachtungsfrist a
'comment_closes' DEADLINE. Made Verordnungen are not read: the RIS OGD API
is Disallow: / and the RIS website answers a WAF challenge
(docs/austria-scope.md).
"""

from __future__ import annotations

from src import secondary_leg as SL

CC = "at"
PROCEDURE = None

SOURCES = (
    SL.gov_docs_source(CC, "Draft Verordnungen in Begutachtung (mirrored from gov docs)",
                       procedure=PROCEDURE),
)
