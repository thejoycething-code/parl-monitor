"""Clip requests in words, not timestamps (Chris, 3 December 2026: "Can you make
it so you don't need exact time stamps but can be descriptive ... I also want it
to offer a variety of cuts, 16x9, 4:5, square, 9x16 with subs and logo in our
usual style. If a size isn't requested default to 4:5").

    @James Bot Danny Kruger's speech on assisted dying yesterday
    @James Bot Mary Lou McDonald at Leaders' Questions on Tuesday, 9:16
    @James Bot <Parliament TV link> Jas Athwal, the bit about libraries, square and 16:9
    @James Bot the whole of Carol Monaghan's speech on 2 December, all shapes

Everything here is pure: what the message asks for (who, when, which part,
which shapes), and which stretch of a speech to cut once its words are heard.
Finding the speech (Hansard or the Oireachtas record) and cutting it is
tools/live_clip.py's `describe` and `cut_request`.
"""

import datetime
import re
import unicodedata

# The shapes render() makes (src/livewatch.py FORMATS), by the names people use. A ratio is not
# part of a time: "1:12:40" holds no 1:1 (3 December 2026).
SHAPE_WORDS = (
    (r"(?<![\d:.])16\s*[:x×/]\s*9(?![\d:])|landscape|widescreen|wide\b|youtube|linkedin", "landscape"),
    (r"(?<![\d:.])9\s*[:x×/]\s*16(?![\d:])|vertical|reels?\b|tik\s*tok|shorts\b|stor(?:y|ies)\b|upright", "vertical"),
    (r"(?<![\d:.])1\s*[:x×/]\s*1(?![\d:])|square", "square"),
    (r"(?<![\d:.])4\s*[:x×/]\s*5(?![\d:])|portrait|instagram feed|feed post", "portrait"),
)
ALL_SHAPES = ("portrait", "landscape", "square", "vertical")
SHAPE_NAMES = {"portrait": "4:5", "landscape": "16:9", "square": "square", "vertical": "9:16"}
DEFAULT_SHAPE = "portrait"                 # 4:5, unless another size is asked for
_ALL = re.compile(r"\b(all|every|each)\s+(the\s+)?(shapes?|sizes?|formats?|cuts?|versions?|ratios?)\b|"
                  r"\b(variety|range|selection)\s+of\s+(shapes?|sizes?|cuts?|formats?)\b", re.I)
_WHOLE = re.compile(r"\b(whole|full|entire|complete)\s+(of\s+)?(the\s+|his\s+|her\s+|their\s+)?"
                    r"(speech|contribution|question|answer|intervention|thing)\b|\ball of it\b", re.I)

# A message is a clip request in words when it asks for a clip and names a sitting thing.
_ASK = re.compile(r"\b(clip|clips|cut|video|footage|reel|super\s*-?\s*cut|montage|highlights?|compilation|"
                  r"round\s*-?\s*up)\b", re.I)
_SITTING = re.compile(r"\b(speech|speaking|spoke|said|says|saying|question|questions|answer|debate|pmqs|"
                      r"intervention|remarks|statement|commons|lords|westminster hall|d[aá]il|seanad|"
                      r"minister|deputy|senator|mp\b|peer|taoiseach|t[aá]naiste|leaders'? questions|"
                      r"committee|session|hearing|evidence|exchange)", re.I)
SPOKEN = re.compile(r"(\b(committee|session|hearing|evidence|exchange|debate|pmqs)\b|['\u2019]s (speech|question|answer|statement)\b)", re.I)

FILLER = set("""a an the of on in at to for from and or but with by about into his her their its my our your
please pls can could would you me us we i it this that these those make made get give cut clip clips video
videos footage reel reels speech speeches speaking spoke said says saying say bit part piece passage where
when what which who whom how talk talks talked talking talks mention mentions mentioned yesterday today
tonight morning afternoon evening last week this day days monday tuesday wednesday thursday friday saturday
sunday shape shapes size sizes format formats version versions all every each whole full entire complete
some sort just only also there here was were is are be been being has have had do does did done one two
mp mps deputy senator lord baroness minister member members hon honourable right sir dame dr mr mrs ms miss
question questions answer debate commons lords westminster hall dáil dail seanad house chamber
leaders leader's leaders' pmqs statement intervention remarks james bot thanks thank cheers""".split())

MONTHS = {m: i for i, m in enumerate(("january february march april may june july august september "
                                      "october november december").split(), 1)}
MONTHS.update({k[:3]: v for k, v in list(MONTHS.items())})
MONTHS["sept"] = 9
DAYS = ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday")

WINDOW_MARGIN_S = 40.0                     # heard either side of where the record puts a speech
LOOK_BACK_DAYS = 14                        # "the latest" looks this far back
FULL_MAX_S = 150.0                         # a speech up to this long is cut whole
PART_S = 75.0                              # otherwise this much of it is cut ...
PART_MIN_S, PART_MAX_S = 55.0, 95.0        # ... ending on a sentence where one falls in this range


def fold(text):
    """Lower case, accents off, curly quotes straight: for matching names and words."""
    text = unicodedata.normalize("NFKD", text or "").encode("ascii", "ignore").decode("ascii")
    return text.replace("\u2019", "'").lower()


def is_request(text):
    """True when a message with no TV link still reads as a clip request."""
    return bool(_ASK.search(text or "") and _SITTING.search(text or ""))


def shapes(text):
    """The shapes asked for, in the order render() names them; 4:5 when none is."""
    text = text or ""
    if _ALL.search(text):
        return list(ALL_SHAPES)
    found = [key for pattern, key in SHAPE_WORDS if re.search(pattern, text, re.I)]
    return [k for k in ALL_SHAPES if k in found] or [DEFAULT_SHAPE]


_CLEAN = re.compile(r"\b(clean|unbranded|raw)\b(?!\s+(?:speech|question))|\bno\s+(logos?|branding|graphics|"
                    r"subs|subtitles|captions|name\s*plates?|text)\b|\bwithout\s+(the\s+|our\s+|any\s+)?(logos?|"
                    r"branding|graphics|subs|subtitles|captions|name\s*plates?)\b", re.I)
_BRANDED = re.compile(r"\b(house style|branded|with (the |our )?(logo|captions|subtitles|subs))\b", re.I)


def clean(text):
    """True when a clean clip is asked for: no logo, name plate or captions
    (Chris, 3 December 2026: "by request not default")."""
    return bool(_CLEAN.search(text or ""))


def branded(text):
    """True when the house style is asked for again ("with our logo")."""
    return bool(_BRANDED.search(text or ""))


def whole(text):
    """True when the whole speech is asked for, not the best minute of it."""
    return bool(_WHOLE.search(text or ""))


def when(text, today):
    """(first day, last day) the message points at; the last LOOK_BACK_DAYS when it names none."""
    t = fold(text)
    if re.search(r"\btoday\b|\bthis (morning|afternoon|evening)\b|\btonight\b", t):
        return today, today
    if re.search(r"\byesterday\b", t):
        d = today - datetime.timedelta(days=1)
        return d, d
    m = re.search(r"\b(20\d\d)-(\d\d)-(\d\d)\b", t)
    if m:
        d = datetime.date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
        return d, d
    for m in (*re.finditer(r"\b(\d{1,2})(?:st|nd|rd|th)?\s+(?:of\s+)?([a-z]{3,9})\b", t),      # past "K-16 Education"
              *re.finditer(r"\b([a-z]{3,9})\s+(\d{1,2})(?:st|nd|rd|th)?\b", t)):
        a, b = m.group(1), m.group(2)
        day, month = (a, b) if a.isdigit() else (b, a)
        if month in MONTHS and day.isdigit() and 1 <= int(day) <= 31:
            y = re.match(r",?\s+(20\d\d)\b", t[m.end():])          # "7 October 2025", "October 7, 2025"
            year = int(y.group(1)) if y else today.year
            try:
                d = datetime.date(year, MONTHS[month], int(day))
                if d > today and not y:
                    d = datetime.date(year - 1, MONTHS[month], int(day))
                return d, d
            except ValueError:
                pass
    m = re.search(r"\b(\d{1,2})/(\d{1,2})(?:/(\d{2,4}))?\b", t)
    if m:
        year = int(m.group(3)) if m.group(3) else today.year
        year = year + 2000 if year < 100 else year
        try:
            d = datetime.date(year, int(m.group(2)), int(m.group(1)))
            if d <= today:
                return d, d
        except ValueError:
            pass
    for n, name in enumerate(DAYS):
        if re.search(r"\b(last\s+)?%s\b" % name, t):
            back = (today.weekday() - n) % 7
            if re.search(r"\blast\s+%s\b" % name, t) and back == 0:
                back = 7
            d = today - datetime.timedelta(days=back)
            return d, d
    if re.search(r"\bthis week\b", t):
        return today - datetime.timedelta(days=today.weekday()), today
    if re.search(r"\blast week\b", t):
        monday = today - datetime.timedelta(days=today.weekday() + 7)
        return monday, monday + datetime.timedelta(days=6)
    return today - datetime.timedelta(days=LOOK_BACK_DAYS), today


_HONORIFIC = re.compile(r"^(the\s+)?(rt\.?\s+)?(hon\.?\s+)?(sir|dame|dr|mr|mrs|ms|miss|lord|lady|baroness|baron|"
                        r"viscount|earl|countess|bishop of|the lord)\s+", re.I)


def _name_forms(member):
    name = fold(member.get("name") or "")
    name = _HONORIFIC.sub("", name).strip()
    name = re.sub(r"\s+(mp|td)$", "", name)
    forms = {name} if name else set()
    parts = name.split()
    if len(parts) >= 2:
        forms.add(parts[-1])
    if len(parts) >= 3:
        forms.add("%s %s" % (parts[0], parts[-1]))        # "Karina Bosak" for Karina Anna Bosak
    last = fold(member.get("last_name") or "")
    if last:
        forms.add(last)
    return {f.replace("-", " ") for f in forms}              # the message's hyphens are read as spaces too


def find_member(text, people):
    """The person the message names: a full name first; a surname only when no one else has it."""
    t = " " + re.sub(r"[^a-z0-9' ]+", " ", fold(text)).replace("'s ", " ") + " "
    t = re.sub(r"\s+", " ", t)
    full, surname = [], {}
    for p in people or []:
        for form in _name_forms(p):
            if not form:
                continue
            if " " in form:
                if " %s " % form in t:
                    full.append((len(form), p))
            else:
                surname.setdefault(form, []).append(p)
    if full:
        return max(full, key=lambda x: x[0])[1]
    hits = [(form, ps) for form, ps in surname.items()
            if len(ps) == 1 and len(form) > 3 and form not in FILLER and " %s " % form in t]
    if len(hits) == 1:
        return hits[0][1][0]
    return None


def topic_words(text, member=None):
    """What the message says the clip is about: the words left once the mention,
    the link, the person, the day and the shapes are taken out."""
    t = fold(re.sub(r"<[^>]*>", " ", text or ""))
    t = re.sub(r"https?://\S+", " ", t)
    for pattern, _key in SHAPE_WORDS:
        t = re.sub(pattern, " ", t, flags=re.I)
    t = re.sub(r"\b\d[\d:/.\-]*\b", " ", t)
    drop = set(FILLER) | set(MONTHS)
    if member:
        for form in _name_forms(member):
            drop.update(form.split())
    out = []
    for w in re.findall(r"[a-z][a-z'\-]+", t):
        w = w.strip("'-")
        if w.endswith("'s"):
            w = w[:-2]
        if len(w) >= 4 and w not in drop and not set(w.split("-")) <= drop and w not in out:
            out.append(w)
    return out


def _stem(word):
    word = fold(word)
    if word.endswith("ies") and len(word) > 5:
        return word[:-3] + "y"
    for suffix in ("ing", "ed", "es", "s"):
        if word.endswith(suffix) and len(word) - len(suffix) >= 4:
            return word[:-len(suffix)]
    return word


def score_text(text, topics):
    """How many of the topic words a stretch of text holds (stems, so 'libraries' finds 'library')."""
    if not topics:
        return 0
    have = {_stem(w) for w in re.findall(r"[a-z]+", fold(text))}
    return sum(1 for w in topics if _stem(w) in have)


def choose_span(words, start, end, topics=(), quote="", whole_speech=False):
    """The stretch of a speech to cut, from its heard words [(word, t0, t1)] (absolute seconds).

    The whole speech when asked, or when it is short; otherwise about PART_S
    seconds: centred on the first heard topic word, else on the best quote,
    else the opening; started and ended on sentence breaks where they fall."""
    if whole_speech or end - start <= FULL_MAX_S:
        return start, end
    inside = [w for w in words if w[1] >= start - 0.05 and w[2] <= end + 0.3]
    if not inside:
        return start, min(end, start + PART_S)
    centre = None
    topic_stems = {_stem(w) for w in topics or ()}
    for w in inside:
        if topic_stems and _stem(re.sub(r"[^a-z]", "", fold(w[0]))) in topic_stems:
            centre = w[1]
            break
    if centre is None and quote:
        qw = [re.sub(r"[^a-z]", "", fold(x)) for x in quote.split()][:4]
        heard = [re.sub(r"[^a-z]", "", fold(w[0])) for w in inside]
        for i in range(len(heard) - len(qw) + 1):
            if qw and heard[i:i + len(qw)] == qw:
                centre = inside[i][1] + PART_S / 2 - 5
                break
    if centre is None:
        a = start
    else:
        a = max(start, centre - PART_S / 3)
    a = min(a, end - PART_S)
    # start on the first word of a sentence at or just before `a`
    breaks = [inside[0][1]] + [w[1] for prev, w in zip(inside, inside[1:])
                                if re.search(r"[.?!]$", prev[0].strip()) or w[1] - prev[2] > 0.8]
    before = [b for b in breaks if a - 12 <= b <= a + 0.3]
    after = [b for b in breaks if a + 0.3 < b <= a + 3]
    if before:
        a = max(before)
    elif after:
        a = min(after)
    # end on a sentence's last word between PART_MIN_S and PART_MAX_S in
    ends = [w[2] for w in inside if re.search(r"[.?!]$", w[0].strip()) and PART_MIN_S <= w[2] - a <= PART_MAX_S]
    if ends:
        b = min(ends, key=lambda x: abs(x - a - PART_S))
    else:
        b = min(end, a + PART_S)
    return max(start, a - 0.2), min(end, b + 0.4)


def clock(seconds):
    """Seconds -> 'H:MM:SS'."""
    seconds = int(max(0, round(seconds)))
    return "%d:%02d:%02d" % (seconds // 3600, seconds // 60 % 60, seconds % 60)


def length(seconds):
    seconds = int(round(seconds or 0))
    return "%d:%02d" % (seconds // 60, seconds % 60)
