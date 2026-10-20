"""Mexico: Diario Oficial de la Federación acuerdos, reglamentos and NOMs, and
draft NOMs out for comment (19 October 2026).

Mirrored from gov_docs (src/secondary_leg.from_gov_docs): nothing is fetched
here, and the gov docs step runs first in the weekly job. A draft and its
made regulation are one instrument only when their titles match exactly
(src/secondary_leg.norm_title).

DECREES. Acuerdos, reglamentos, lineamientos and Normas Oficiales
Mexicanas from the DOF (gov_docs 'dof', SIDOF's web service) are
'registered'; a draft NOM or regulation published for public comment is
'proposed', its comment period a 'comment_closes' DEADLINE where the gov
docs reader worked one out. No parliamentary procedure applies.
"""

from __future__ import annotations

from src import secondary_leg as SL

CC = "mx"
PROCEDURE = None

SOURCES = (
    SL.gov_docs_source(CC, "Diario Oficial de la Federación acuerdos, reglamentos and "
                           "NOMs, and draft NOMs out for comment (mirrored from gov docs)",
                       procedure=PROCEDURE),
)
