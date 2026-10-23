"""Wales: Welsh Statutory Instruments on our ground, with their making, laying and
coming into force (23 October 2026: Chris, "source the data where we are
short"). The reader is src/secondary_leg_sources/_lgu.py (legislation.gov.uk,
The National Archives' open data); see its docstring.

THE PROCEDURE, in words: the Senedd: a negative WSI is laid and may be annulled within 40 days (recesses of more than four days excluded); an affirmative one is laid in draft and approved by resolution; the Legislation, Justice and Constitution Committee reports on each. A WSI made by UK ministers may be laid at Westminster instead or as well. No annulment deadline is dated: the period
excludes recesses that no source here prints.
"""

from __future__ import annotations

from src.secondary_leg_sources import _lgu

CC = "sd"
SOURCES = (_lgu.source("wsi", "wsi", "Welsh Statutory Instruments", "Senedd"),)
