"""Brazil: federal decrees from the Senado's legislation open data (19 October
2026).

Mirrored from gov_docs (src/secondary_leg.from_gov_docs): nothing is fetched
here, and the gov docs step runs first in the weekly job. A draft and its
made regulation are one instrument only when their titles match exactly
(src/secondary_leg.norm_title).

DECREES. Federal decrees listed in the Senado's Dados Abertos legislation
service (gov_docs 'legis'; the Diário Oficial da União itself is Disallow: /
for every agent) are 'registered' on their date.

SCRUTINY. Congress may halt a decree that exceeds the regulatory power by a
legislative decree (art. 49 V of the Constitution); such PDLs are bills,
followed by the Brazilian edition, not filed against the decree here.
Medidas provisórias have the force of law and are not secondary
legislation.
"""

from __future__ import annotations

from src import secondary_leg as SL

CC = "br"
PROCEDURE = None

SOURCES = (
    SL.gov_docs_source(CC, "Federal decrees from the Senado's legislation open data (mirrored from gov docs)",
                       procedure=PROCEDURE),
)
