"""Ecuador: the Registro Oficial's decrees, acuerdos, resoluciones and
ordinances (20 October 2026, branch gaps-latam).

Mirrored from gov_docs (src/secondary_leg.from_gov_docs): nothing is fetched
here, and the gov docs step runs first in the weekly job
(src/gov_doc_sources/ec.py reads each issue's sumario from the Registro
Oficial's WordPress feeds). Every norm the Registro lists is published as
made: 'registered', on the issue's date. Ecuador publishes no draft
regulations in the Registro, so there is no comment period to count down.

SCRUTINY. The Asamblea does not review executive decrees (a decree-law of
urgency in economic matters, art. 140 of the Constitution, is a bill; a
state of exception decree goes to the Constitutional Court, art. 166); the
Court's dictámenes on such decrees are filed by the Registro as 'publication'
rows, not here. No parliamentary procedure applies.
"""

from __future__ import annotations

from src import secondary_leg as SL

CC = "ec"
PROCEDURE = None

SOURCES = (
    SL.gov_docs_source(CC, "Registro Oficial decrees, acuerdos, resoluciones and ordinances "
                           "(mirrored from gov docs)", procedure=PROCEDURE),
)
