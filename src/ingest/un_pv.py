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
    r"(?m)^[ \t]{0,3}(?P<head>(?:The (?:Acting )?President|The Secretary-General|The Deputy Secretary-General|"
    r"(?:" + _TITLES + r")\.?\s)[^:.;]{0,200}?)\s*:\s")
STATE = re.compile(r"\((?!\s*spoke\s)([^()]{2,80})\)")
DATE = re.compile(r"(?:Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday),\s+(\d{1,2})\s+"
                  r"(January|February|March|April|May|June|July|August|September|October|"
                  r"November|December)\s+(\d{4})")
MONTHS = {m: i for i, m in enumerate(("January", "February", "March", "April", "May", "June",
                                       "July", "August", "September", "October", "November",
                                       "December"), 1)}
# A summary record's head: 'Held at Headquarters, New York, on Friday, 14
# October 2022, at 3 p.m.'
HELD = re.compile(r"on\s+(?:Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday),?\s+"
                  r"(\d{1,2})\s+(January|February|March|April|May|June|July|August|September|"
                  r"October|November|December)\s+(\d{4})")
AGENDA = re.compile(r"(?m)^Agenda items? ([\d, and()a-z]+?)\s*(?:\(\s*continued\s*\))?\s*$")


# Summary records (A/C.3/<session>/SR.<n>, the Third Committee): numbered
# paragraphs in the third person. A speaker's first paragraph opens
# '6. Mr. Pérez Ayestarán (Bolivarian Republic of Venezuela) said that ...'
# (name and state often broken over lines; 'speaking on behalf of ...' may
# follow the bracket); the paragraphs after it are the same speaker's until
# the next such opening.
SR_HEAD = re.compile(
    r"(?m)^\s*\d{1,3}\.\s+(?P<head>The (?:Acting )?Chair\b|"
    r"(?:" + _TITLES + r")\.?\s[^().:;]{1,80}?\([^()]{2,300}\))")
# Not states: offices named in the bracket of a summary-record speaker.
NOT_STATE = re.compile(r"Chair|Rapporteur|Secretary|Special|Representativeofthe|"
                       r"IndependentExpert|Observerfor|Director|President|Commission|"
                       r"Committee|Council|Office|Fund|Programme|Organization|capacity")


def summary_speeches(text):
    """[(n, speaker, state, agenda, words)] for one summary record (Third
    Committee): the same shape as speeches()."""
    text = text or ""
    heads = []
    for m in SR_HEAD.finditer(text):
        head = " ".join(m.group("head").split())
        officer = head.startswith("The ")
        # The bracket closing the head (a Special Rapporteur's runs past 80
        # characters, so not STATE).
        st = re.search(r"\(([^()]{2,300})\)$", head)
        state = " ".join(st.group(1).split()) if st else None
        # PDF text breaks words ('Repre sentative'): test the bracket despaced.
        if state and (len(state) > 80 or NOT_STATE.search(state.replace(" ", ""))
                      or re.match(r"\s*took\s*the\s*Chair", text[m.end():m.end() + 30])):
            state = None
        if not officer and not st:
            continue
        heads.append((m, head, state))
    out = []
    for i, (m, head, state) in enumerate(heads):
        end = heads[i + 1][0].start() if i + 1 < len(heads) else len(text)
        ag = list(SR_AGENDA.finditer(text[:m.start()]))
        agenda = ag[-1].group(1) if ag else None
        words = " ".join(text[m.start("head"):end].split())
        speaker = head.split("(")[0].strip(" ,")
        out.append((i + 1, speaker, state, agenda, words))
    return out


SR_AGENDA = re.compile(r"(?m)^\s*Agenda item (\d{1,3})\b")


def meeting_date(text):
    m = DATE.search(text or "") or HELD.search(text or "")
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
