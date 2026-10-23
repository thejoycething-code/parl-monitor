"""Northern Ireland: Northern Ireland Statutory Rules on our ground, with their making, laying and
coming into force (23 October 2026: Chris, "source the data where we are
short"). The reader is src/secondary_leg_sources/_lgu.py (legislation.gov.uk,
The National Archives' open data); see its docstring.

THE PROCEDURE, in words: the Northern Ireland Assembly: a negative rule is laid and may be annulled within the statutory period (40 days, recesses excluded: Interpretation Act (Northern Ireland) 1954, s. 41); a confirmatory or draft-affirmative rule needs the Assembly's resolution; the Examiner of Statutory Rules reports on each. No annulment deadline is dated: the period
excludes recesses that no source here prints.
"""

from __future__ import annotations

from src.secondary_leg_sources import _lgu

CC = "ni"
SOURCES = (_lgu.source("nisr", "nisr", "Northern Ireland Statutory Rules", "NI Assembly"),)
