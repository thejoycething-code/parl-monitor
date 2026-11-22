"""Poland: Dziennik Ustaw rozporządzenia and the government's draft regulations
(19 October 2026).

Mirrored from gov_docs (src/secondary_leg.from_gov_docs): nothing is fetched
here, and the gov docs step runs first in the weekly job. A draft and its
made regulation are one instrument only when their titles match exactly
(src/secondary_leg.norm_title).

DECREES. Rozporządzenia from the Dziennik Ustaw (gov_docs 'du', the Sejm's
ELI API) are 'registered'; draft regulations on the government's list of
legislative work (gov_docs 'wplip') are 'proposed', with no closing date
(the consultation portal legislacja.gov.pl is Disallow: /). Rozporządzenia
go before no parliamentary procedure.
"""

from __future__ import annotations

from src import secondary_leg as SL

CC = "pl"
PROCEDURE = None

SOURCES = (
    SL.gov_docs_source(CC, "Dziennik Ustaw rozporządzenia and the government's draft regulations "
                           "(mirrored from gov docs)", procedure=PROCEDURE),
)
