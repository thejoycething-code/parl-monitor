"""Scotland: Scottish Statutory Instruments on our ground, with their making, laying and
coming into force (23 October 2026: Chris, "source the data where we are
short"). The reader is src/secondary_leg_sources/_lgu.py (legislation.gov.uk,
The National Archives' open data); see its docstring.

THE PROCEDURE, in words: the Scottish Parliament: a negative SSI is laid and may be annulled within 40 days (recesses of more than four days excluded); an affirmative one is laid in draft and approved by resolution; the Delegated Powers and Law Reform Committee reports on each. No annulment deadline is dated: the period
excludes recesses that no source here prints.
"""

from __future__ import annotations

from src.secondary_leg_sources import _lgu

CC = "sp"
SOURCES = (_lgu.source("ssi", "ssi", "Scottish Statutory Instruments", "Scottish Parliament"),)
