"""France: Journal officiel décrets and arrêtés; draft décrets and arrêtés out
to the environment ministry's public consultation (19 October 2026).

Mirrored from gov_docs (src/secondary_leg.from_gov_docs): nothing is fetched
here, and the gov docs step runs first in the weekly job. A draft and its
made regulation are one instrument only when their titles match exactly
(src/secondary_leg.norm_title).

DECREES. Made décrets, arrêtés and ordonnances from the Journal officiel
(gov_docs 'jorf', DILA open data) are 'registered' on their JO date; draft
décrets and arrêtés out to public consultation (gov_docs 'dd', Code de
l'environnement L. 123-19-1) are 'proposed', their closing date a
'comment_closes' DEADLINE.

SCRUTINY. Décrets and arrêtés go before no parliamentary procedure (the
Conseil d'État's review is judicial and advisory). An ordonnance (art. 38 of
the Constitution) lapses unless a ratification bill is tabled by the date
its enabling law sets; that bill is primary legislation, followed by the
French edition's bill tracking, not here. So PROCEDURE is None.
"""

from __future__ import annotations

from src import secondary_leg as SL

CC = "fr"
PROCEDURE = None

SOURCES = (
    SL.gov_docs_source(CC, "Journal officiel décrets and arrêtés; draft décrets and arrêtés out to "
                           "the environment ministry's public consultation (mirrored from gov docs)",
                       procedure=PROCEDURE),
)
