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

import collections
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
# (/Add.1), in one of several shapes:
#     a table          140.1 Supported      /  127.2 Uzbekistan Not accepted
#     one per line     40.1: Noted.
#     grouped lists    II. Recommendations accepted: 135 / 125.5, 125.8, ...
#     prose            Recommendations 140.11 and 140.12 were noted.
# 18 December 2026: only the first was read, so 2,259 of 3,647 stayed
# "examined". A number takes the status named on its own line or in its own
# sentence; failing that, the one named by the heading or sentence that
# introduced its list. A sentence naming two statuses decides nothing.
ANSWER = re.compile(r"(?m)^\s*(\d{2,3}\.\d{1,3})\.?\s+(Supported|Noted|Accepted|Partially supported|"
                    r"Supported in part|Not supported|Already implemented)\b(?!\s*/)", re.I)
ANSWER_STATUS = {"supported": "supported", "accepted": "supported", "already implemented": "supported",
                 "partially supported": "partly supported", "supported in part": "partly supported",
                 "noted": "noted", "not supported": "noted"}
REC_NUM = re.compile(r"(?<![\d.])(\d{2,3}) ?\. ?(\d{1,3})(?![\d])")
REC_RANGE = re.compile(r"(?<![\d.])(\d{2,3})\.(\d{1,3})\s*(?:to|-|\u2013|\u2014)\s*(?:\1\.)?(\d{1,3})(?![\d.])")
NEGATIVE = re.compile(r"\bnot\s+(?:be\s+)?(?:accepted|supported|accept|support)\w*|\breject\w*|"
                      r"\b(?:does|do|did|can|could|will)\s*not\s+(?:accept|support)\w*|\bcannot\s+(?:accept|support)\w*|"
                      r"\bunder\s+advisement\b|\bnoted\b|\bnote\s+taken\b|\b(?:takes?|taken|took)\s+note\b|\bnot\s+(?:enjoy|have|receive)\s+(?:the|our|its)\s+support\w*", re.I)
PARTIAL = re.compile(r"\bpartial(?:ly)?\b|\bin\s+part\b|\baccepts?\s+(?:only\s+)?(?:the|a)\s+"
                     r"(?:segment|part|parts|element|elements|portion)\b", re.I)
THIS_SECTION = re.compile(r"\b(?:all|the|these)\s+(?:\w+\s+)?recommendations\s+(?:in|of|under|from)\s+"
                          r"this\s+(?:section|cluster|group|chapter|heading)", re.I)
POSITIVE = re.compile(r"\baccept\w*|\bsupport\w*|\bapproved\b|\balready\s+implemented\b", re.I)
RECOMMENDATION = re.compile(r"\brecommendations?\b", re.I)
UNIT = re.compile(r"(?<=[.:;])\s+(?=[A-Z(\u2022])|\n(?=\s*(?:[IVX]+\.|\d{1,2}\.\s|\u2022|Rec))")


def _answer_status(unit):
    """The one status a sentence or heading names, or None (none, or two)."""
    rest, found = unit, set()
    if NEGATIVE.search(rest):
        found.add("noted")
        rest = NEGATIVE.sub(" ", rest)
    if PARTIAL.search(rest):
        found.add("partly supported")
        rest = PARTIAL.sub(" ", POSITIVE.sub(" ", rest)) if "partly supported" in found else rest
    elif POSITIVE.search(rest):
        found.add("supported")
    return found.pop() if len(found) == 1 else ("ambiguous" if found else None)


# Lists of bare numbers ("I. Accepted recommendations 6. 22, 26, 27, ...",
# Pakistan's "Recommendations 8, 32, 38, ...") when the addendum drops the
# paragraph: a run of five or more, read as <paragraph>.<n>.
BARE_RUN = re.compile(r"(?<![\d.])\d{1,3}(?:\s*,\s*\d{1,3}){4,}(?:\s*,?\s*and\s+\d{1,3})?(?!\d|\.\d)")


NOS_BARE = re.compile(r"\bRecommendations?\s+Nos?\.\s+(\d{1,3}(?:\s*(?:,|and)\s*\d{1,3})*)(?![\d.])")


def _numbers(unit, prefix):
    out = []
    for run in BARE_RUN.finditer(unit):
        out += ["{0}.{1}".format(prefix, int(k)) for k in re.findall(r"\d{1,3}", run.group(0))]
    for m in NOS_BARE.finditer(unit):           # "Recommendations Nos. 168 and 169" (paragraph dropped)
        out += ["{0}.{1}".format(prefix, int(k)) for k in re.findall(r"\d{1,3}", m.group(1))]
    for m in REC_RANGE.finditer(unit):
        if m.group(1) == prefix and int(m.group(2)) < int(m.group(3)) <= int(m.group(2)) + 400:
            out += ["{0}.{1}".format(prefix, k) for k in range(int(m.group(2)), int(m.group(3)) + 1)]
    # The paragraph itself is searched for, so a row number in front
    # ("89. 125.90 Accepted", Guinea) can't swallow it.
    for m in re.finditer(r"(?<![\d.])" + re.escape(prefix) + r" ?\. ?(\d{1,3})(?![\d])", unit):
        out.append("{0}.{1}".format(prefix, int(m.group(1))))
    return out


# Some addenda drop the paragraph from the number: "1. Accepted", "6. Accepted
# in part <remark>", "14. Not accepted" (Viet Nam, A/HRC/41/7/Add.1). Read
# only when a document holds ten or more such lines, so paragraphs stay out.
SHORT = re.compile(r"(?m)^\s*(\d{1,3})\.\s+(Accepted in part|Partially accepted|Partly accepted|Supported in part|"
                   r"Partially supported|Not accepted|Not supported|Accepted|Supported|Noted|Rejected)\b", re.I)
SHORT_STATUS = {"not accepted": "noted", "not supported": "noted", "rejected": "noted", "noted": "noted",
                "accepted": "supported", "supported": "supported"}


STATUS_START = re.compile(r"\s*(Approved|Accepted|Supported|Noted|Not accepted|Not supported|Rejected|"
                          r"Partially (?:accepted|supported)|(?:Accepted|Supported) in part)(?:\s*$|\s+(?=[A-Z]))")


def _split_forms(word):
    return "|".join(word[:i] + " " + word[i:] for i in range(1, len(word)))


# PDF text breaks words at odd places ("do not enjoy our sup port", "accep ts").
SPLIT_WORD = re.compile(r"\b(?:(" + _split_forms("support") + r")|(" + _split_forms("accept") + r"))|\b("
                        + _split_forms("noted") + r")\b", re.I)


def _mend(text):
    return SPLIT_WORD.sub(lambda m: m.group(0).replace(" ", ""), text)


def answers(text, prefix=None):
    """{'140.1': 'supported', ...} from an addendum (see above). `prefix`
    is the report's recommendations paragraph ('140'); found when left out."""
    text = _mend(text or "")
    found = {m.group(1): ANSWER_STATUS[m.group(2).lower()] for m in ANSWER.finditer(text)}
    if prefix is None:
        counts = collections.Counter(m.group(1) for m in REC_NUM.finditer(text))
        if not counts:
            return found
        prefix = counts.most_common(1)[0][0]
    short = SHORT.findall(text)
    if len(short) >= 10:
        for n, word in short:
            key = "{0}.{1}".format(prefix, int(n))
            found.setdefault(key, SHORT_STATUS.get(word.lower(), "partly supported"))
    # The position column before the number, one row a line: "Accepted 131.73"
    # (Oman A/HRC/62/11/Add.1, Kuwait A/HRC/60/17/Add.1); ten or more such lines.
    first = re.findall(r"(?m)^[ \t]*(Accepted|Supported|Noted|Note taken|Not accepted|Rejected|"
                       r"Partially (?:accepted|supported))[ \t]+(" + re.escape(prefix) + r"\.\d{1,3})[ \t]*$", text)
    if len(first) >= 10:
        for word, n in first:
            found.setdefault(n, _answer_status(word))
    # "Recommendation 109.57 and 109.58: <text> Response Noted." (The Gambia, A/HRC/28/6/Add.1)
    heads = [(m.end(), _numbers(m.group(1), prefix)) for m in re.finditer(
        r"Recommendations?\s+((?:" + re.escape(prefix) + r"\.\d{1,3}(?:\s*(?:,|and|to|-|\u2013)\s*)?)+)", text)]
    for m in re.finditer(r"\bResponse\s*:?\s+(Rejected|Noted|Accepted|Supported|Partially accepted|"
                         r"Partially supported|Not accepted)\b", text):
        before = [nums for end, nums in heads if end < m.start()]
        if before:
            for n in before[-1]:
                found.setdefault(n, _answer_status(m.group(1)))
    # Table rows: one or more leading numbers ("135.6; 135.7 Noted"), maybe
    # running over lines, with the status after them on the same line or on
    # a line of its own under the recommendation's text (Kyrgyzstan
    # A/HRC/29/4/Add.1, Latvia A/HRC/63/15/Add.1).
    lead = re.compile(r"\s*((?:" + re.escape(prefix) + r"\.\d{1,3}\b[\s;,.]*(?:and\s+)?)+)(.*)$")
    # A bare list closed by a full stop and followed by a status line is a
    # list under a heading ("Accepted / 133.1, ..., 133.237. / Noted / ...",
    # A/HRC/57/12/Add.1): the status after it heads the next list.
    pending, open_list, closed = [], False, False
    for line in text.splitlines():
        m = lead.match(line)
        if m:
            nums = _numbers(m.group(1), prefix)
            pending = pending + nums if open_list else nums
            rest = m.group(2)
            open_list = not rest.strip()
            closed = open_list and line.rstrip().endswith(".")
            if re.match(r"\s*\w+\s*/", rest):    # "135.8 Supported/noted": split answers, left to the text
                pending, open_list = [], False
                continue
            st = STATUS_START.match(rest)
            if st:
                for n in pending:
                    found.setdefault(n, _answer_status(st.group(1)))
                pending, open_list = [], False
            continue
        if not line.strip():
            continue
        st = STATUS_START.match(line)
        if st and pending and not (open_list and closed):
            for n in pending:
                found.setdefault(n, _answer_status(st.group(1)))
        if st:
            pending = []
        open_list = closed = False
    carried, current, last = {}, None, []
    for line in text.splitlines():               # a table row: number, maybe a state, status
        nums = _numbers(line, prefix)
        if len(set(nums)) == 1 and nums[0] not in found:
            st = _answer_status(line.split(nums[0].split(".")[1], 1)[-1])
            if st and st != "ambiguous":
                found[nums[0]] = st
    previous = ""
    for previous, unit in zip([""] + UNIT.split(text), UNIT.split(text)):
        nums = _numbers(unit, prefix)
        st = _answer_status(unit)
        if st and st != "ambiguous" and THIS_SECTION.search(unit) and (
                not nums or re.search(r"\bexcept", unit)):
            for n in last:                        # "All recommendations in this section were accepted
                if n not in nums:                 # (with the exception of No. 140.227)."
                    found.setdefault(n, st)
            continue
        if nums:
            last = nums
        if nums and st and st != "ambiguous":
            for n in nums:
                found.setdefault(n, st)
        elif nums and st is None and current:
            for n in nums:
                carried.setdefault(n, current)
        if st == "ambiguous":
            current = None
            pos = 0                     # "accepted 7 recommendations (35.4, ...) and did not accept 15 (35.1, ...)"
            for g in re.finditer(r"\(([^()]*)\)", unit):
                group = _numbers(g.group(1), prefix)
                if group:
                    part = _answer_status(unit[pos:g.start()])
                    if part and part != "ambiguous":
                        for n in group:
                            found.setdefault(n, part)
                    pos = g.end()
        elif st and not nums and re.fullmatch(r"\s*[IVX]+\.\s*", previous) and re.fullmatch(r"[A-Za-z ]{4,30}", unit.strip()):
            current = st          # "III. Noted" (China, A/HRC/56/6/Add.1), split after the numeral
        elif st and not nums and RECOMMENDATION.search(unit) and (
                re.match(r"\s*[IVX]+\.\s", unit) or re.search(r":\s*\d*\s*$", unit)
                or (len(unit.strip()) <= 160 and not unit.rstrip().endswith("."))):
            current = st          # a heading or a list's lead-in: "II. Recommendations accepted: 135"
    for n, st in carried.items():
        found.setdefault(n, st)
    return found


# "Kazakhstan noted 35 recommendations" (A/HRC/59/10/Add.1): when the
# addendum lists exactly that many as noted and none as supported, every
# other recommendation of the review was supported. Shown as inferred.
NOTED_COUNT = re.compile(r"\b(?:noted|took note of|has taken note of|takes note of)\s+(?:a total of\s+)?"
                         r"(\d{1,3})\s+(?:of the\s+)?recommendations", re.I)
BY_COUNT = "supported (by count)"


def unlisted_status(text, found, prefix):
    """The status of the recommendations an addendum doesn't list, when its
    own count proves it (see above); else None."""
    m = NOTED_COUNT.search(_mend(text or ""))
    if not m or any(v != "noted" for v in found.values()):
        return None
    noted = {k for k, v in found.items() if v == "noted" and k.split(".")[0] == prefix}
    return BY_COUNT if len(noted) == int(m.group(1)) else None
