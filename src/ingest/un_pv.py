"""Speeches in UN General Assembly verbatim records (A/<session>/PV.<n>),
split by speaker (18 December 2026, tools/un_ga_speeches.py).

A record prints each speaker as a heading that opens a line and ends at the
first colon: 'Mrs. Rodrigues-Birkett (Guyana):', 'Mr. Kuzmin (Russian
Federation) (spoke in Russian):' (often broken over two lines), 'Ms. Ruhama
(Malaysia), Rapporteur of the Sixth Committee:', 'The President:'. A heading
must name a state in brackets or be one of the officers, so a sentence that
opens 'Mr. President, ...' is not taken for one.
"""

from __future__ import annotations

import re

_TITLES = (r"Mr|Ms|Mrs|Miss|Dr|Sir|Dame|Archbishop|Monsignor|Prince|Princess|Sheikh|"
           r"Sheikha|Cardinal|King|Queen|Lord|Baroness|Bishop|Father")
HEAD = re.compile(
    r"(?m)^(?P<head>(?:The (?:Acting )?President|The Secretary-General|The Deputy Secretary-General|"
    r"(?:" + _TITLES + r")\.?\s)[^:.;]{0,200}?)\s*:\s")
STATE = re.compile(r"\((?!\s*spoke\s)([^()]{2,80})\)")
DATE = re.compile(r"(?:Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday),\s+(\d{1,2})\s+"
                  r"(January|February|March|April|May|June|July|August|September|October|"
                  r"November|December)\s+(\d{4})")
MONTHS = {m: i for i, m in enumerate(("January", "February", "March", "April", "May", "June",
                                       "July", "August", "September", "October", "November",
                                       "December"), 1)}
AGENDA = re.compile(r"(?m)^Agenda items? ([\d, and()a-z]+?)\s*(?:\(\s*continued\s*\))?\s*$")


def meeting_date(text):
    m = DATE.search(text or "")
    if not m:
        return None
    return "{0}-{1:02d}-{2:02d}".format(m.group(3), MONTHS[m.group(2)], int(m.group(1)))


def speeches(text):
    """[(n, speaker, state, agenda, words)] in order, for one record."""
    text = text or ""
    heads = []
    for m in HEAD.finditer(text):
        head = " ".join(m.group("head").split())
        officer = head.startswith("The ")
        st = STATE.search(head)
        if not officer and not st:
            continue
        heads.append((m, head, " ".join(st.group(1).split()) if st else None))
    out = []
    for i, (m, head, state) in enumerate(heads):
        end = heads[i + 1][0].start() if i + 1 < len(heads) else len(text)
        before = text[:m.start()]
        ag = list(AGENDA.finditer(before))
        agenda = " ".join(ag[-1].group(1).split()) if ag else None
        words = " ".join(text[m.end():end].split())
        # A speaker heading's name part: 'Mr. Kuzmin' from 'Mr. Kuzmin (Russian ...'
        speaker = head.split("(")[0].strip(" ,")
        out.append((i + 1, speaker, state, agenda, words))
    return out
