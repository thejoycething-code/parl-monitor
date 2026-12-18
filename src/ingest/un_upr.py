"""The Human Rights Council's Universal Periodic Review: which state told
which to do what (18 December 2026, thread "Close EU and UN data gaps").

Every UN member is reviewed by the others every four and a half years. The
Working Group's report on each review (A/HRC/<session>/<n>, "Report of the
Working Group on the Universal Periodic Review: <State>") ends with every
recommendation made, numbered, each with the states that made it:

    140.2 Ratify the Optional Protocol to the Convention against Torture ...
    (Côte d'Ivoire) (Dominican Republic) (Ecuador);

Before 2017 the reviewed state's answer is printed there too, in blocks
("enjoy the support of", "will be examined by", "did not enjoy the support
of"); since then every recommendation is "to be examined" and the answers
come in an addendum (/Add.1), not read here. This is where states press each
other on abortion, sexual orientation and gender identity, marriage and the
family, and so a record of each state's line abroad as well as at home.
"""

import re

TITLE = re.compile(r"Report of the Working Group on the Universal\s+Periodic\s+Review\s*\*{0,3}\s*"
                   r"([A-Z][^\n*]{2,80}?)\s*\*{0,3}\s*(?:\n|$)")
ITEM = re.compile(r"(?m)^\s*(\d{2,3})\.(\d{1,3})\.?\s+")
BLOCK = re.compile(r"(?m)^\s*(\d{2,3})\.\s+(?:The )?(?:following )?recommendations?\b(.{0,400}?):", re.S)
STATES_AT_END = re.compile(r"((?:\s*\([^()]{2,80}\))+)\s*[;.]?\s*$")


def reviewed_state(text):
    m = TITLE.search(text[:3000])
    return " ".join(m.group(1).split()) if m else None


def _status(header):
    h = " ".join(header.split()).lower()
    if "did not enjoy" in h or "not supported" in h or "noted" in h:
        return "noted"
    if "enjoy its support" in h or "enjoy the support" in h or "enjoys the support" in h or "supported" in h or "accepted" in h:
        return "supported"
    if "will be examined" in h or "examined by" in h or "to be examined" in h:
        return "examined"
    return None


def recommendations(text):
    """[(number '140.2', text, [states], status)] for one Working Group report."""
    if not text:
        return []
    blocks = {m.group(1): _status(m.group(2)) for m in BLOCK.finditer(text)}
    starts = list(ITEM.finditer(text))
    out = []
    for i, m in enumerate(starts):
        para = m.group(1)
        if para not in blocks:
            continue                       # a numbered list elsewhere in the report
        end = starts[i + 1].start() if i + 1 < len(starts) else len(text)
        chunk = text[m.end():end]
        # The block ends at the next paragraph or the annex.
        chunk = re.split(r"(?m)^\s*\d{2,3}\.\s+[A-Z]|\n\s*Annex\b|\n\s*\*\*", chunk)[0]
        body = " ".join(chunk.split())
        sm = STATES_AT_END.search(body)
        if not sm:
            continue
        states = [" ".join(s.split()) for s in re.findall(r"\(([^()]{2,80})\)", sm.group(1))]
        words = body[:sm.start()].strip(" ;,")
        out.append(("{0}.{1}".format(para, m.group(2)), words, states, blocks[para]))
    return out


_MONTHS = {m: i + 1 for i, m in enumerate(("January", "February", "March", "April", "May", "June", "July",
                                           "August", "September", "October", "November", "December"))}
DISTR = re.compile(r"Distr\.:\s*General\s+(\d{1,2})\s+(" + "|".join(_MONTHS) + r")\s+(\d{4})")


def report_date(text):
    m = DISTR.search(text or "")
    return "{0}-{1:02d}-{2:02d}".format(m.group(3), _MONTHS[m.group(2)], int(m.group(1))) if m else None


# The reviewed state's answers since 2017 come in the report's addendum
# (/Add.1), usually as a table "Recommendations | Position of <State>":
#     140.1 Supported
#     140.6 Noted
# Only that table form is read; an addendum written as prose leaves the
# recommendations "examined".
ANSWER = re.compile(r"(?m)^\s*(\d{2,3}\.\d{1,3})\.?\s+(Supported|Noted|Accepted|Partially supported|"
                    r"Supported in part|Not supported|Already implemented)\b", re.I)
ANSWER_STATUS = {"supported": "supported", "accepted": "supported", "already implemented": "supported",
                 "partially supported": "partly supported", "supported in part": "partly supported",
                 "noted": "noted", "not supported": "noted"}


def answers(text):
    """{'140.1': 'supported', ...} from an addendum's position table."""
    return {m.group(1): ANSWER_STATUS[m.group(2).lower()] for m in ANSWER.finditer(text or "")}
