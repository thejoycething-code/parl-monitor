"""Colombia: draft regulations on SUCOP (19 October 2026).

Mirrored from gov_docs (src/secondary_leg.from_gov_docs): nothing is fetched
here, and the gov docs step runs first in the weekly job. A draft and its
made regulation are one instrument only when their titles match exactly
(src/secondary_leg.norm_title).

DRAFTS. Draft regulations published for comment on SUCOP (gov_docs
'sucop', mirrored from the petitions step) are 'proposed', the comment
window's end a 'comment_closes' DEADLINE. Made decrees are not read: the
Diario Oficial does not resolve and the Presidency's decree pages answer
empty (src/gov_doc_sources/co.py). No parliamentary procedure applies.
"""

from __future__ import annotations

from src import secondary_leg as SL

CC = "co"
PROCEDURE = None

SOURCES = (
    SL.gov_docs_source(CC, "Draft regulations on SUCOP (mirrored from gov docs)",
                       procedure=PROCEDURE),
)
