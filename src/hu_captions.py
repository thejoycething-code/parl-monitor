"""Hungary when parlament.hu can't be read: the sitting's own broadcast captions.

Why (13 December 2026, Chris: "look for routes that don't require a go ahead"): every parlament.hu reader (the
W-API, felicitas, the PDFs) sits behind the Office's CAPTCHA, which lets the Mac Mini through only from the
address on its exception list. When that address changes the whole country goes dark until the Office answers
an email (7 December 2026 onward). The Assembly streams every sitting day whole on its own YouTube channel
(@OrszaggyulesELO, src/hu_video.py), and YouTube's Hungarian captions carry what the chair and the speakers say:

  * each SPEECH, from the chair's handover ("... megadom a szót Rétvári Bencének ... parancsoljon.") to the next
    change of voice (the captions' ">>"), the speaker named in the handover;
  * each VOTE's result as the chair announces it ("Kimondom a határozatot. Az Országgyűlés az interpellációra
    adott választ 117 igen, 50 nem szavazattal, nulla tartózkodás mellett elfogadta."): totals and outcome, and
    what was put in the chair's words before it. Never names: who voted how is only in the official record.

Both are PROVISIONAL. They go to their own table, hu_caption_record, never into hu_divisions/hu_votes or the
speeches table, so the official record, once read, is never merged with or overwritten by them, and nothing has
to be deleted when it arrives. A day is read here only while the store has no official speeches or votes for it.
Captions mishear: totals are kept only when they parse as numbers, names only when they match a member.
"""

from __future__ import annotations

import re

from src.hu_video import fold

SCHEMA = (
    """CREATE TABLE IF NOT EXISTS hu_caption_record (
        video        TEXT NOT NULL,      -- the YouTube id of the sitting's stream
        seq          INTEGER NOT NULL,   -- order within the video
        date         TEXT,               -- the sitting day
        kind         TEXT,               -- 'speech' or 'vote'
        at_s         REAL,               -- seconds into the video
        speaker      TEXT,               -- a speech's speaker as the chair named them (member's name when matched)
        member_id    TEXT,               -- hu_members key when the name matched one member
        text         TEXT,               -- a speech's words; a vote's announcement and what was put before it
        yes          INTEGER,
        no           INTEGER,
        abstain      INTEGER,
        passed       INTEGER,
        areas        TEXT,               -- JSON, the taxonomy's match on the text
        matched_terms TEXT,
        tier         INTEGER,
        excerpt      TEXT,
        first_seen   TEXT,
        PRIMARY KEY (video, seq)
    )""",
    "CREATE INDEX IF NOT EXISTS hu_caption_record_date ON hu_caption_record (date)",
)

HANDOVER = re.compile(r"parancsoljon|[oö]n[eé] a sz[oó]", re.I)
TURN = ">>"
INTRO = 320                     # characters before a handover that name the speaker
SMALL = {"nulla": 0, "egy": 1, "kettő": 2, "két": 2, "három": 3, "négy": 4, "öt": 5, "hat": 6, "hét": 7,
         "nyolc": 8, "kilenc": 9, "tíz": 10}
NUM = r"(\d{1,3}|nulla|egy|kettő|két|három|négy|öt|hat|hét|nyolc|kilenc|tíz)"
ANNOUNCE = re.compile(r"Az Országgyűlés\b[^.]{0,200}?\b" + NUM + r" igen\b", re.I)
NO = re.compile(NUM + r" (?:nem\b(?! tartotta| fogadta)|ellenében)", re.I)
ABSTAIN = re.compile(NUM + r" tartózkodás", re.I)
NONE_ABSTAINED = re.compile(r"tartózkodás nélkül", re.I)
PASSED = re.compile(r"\belfogadta|\belrendel|\bmegválasztotta|\bjóváhagyta", re.I)
FAILED = re.compile(r"\bnem fogadta el|\belutasította|\bnem rendel|\bnem tartotta fenn", re.I)
OPENER = re.compile(r"Kérdezem|Kimondom|Tisztelt Országgyűlés", re.I)


def _n(token):
    if token is None:
        return None
    return int(token) if token.isdigit() else SMALL.get(token.lower())


def text_of(words):
    """[(seconds, word)] -> (text, [character offset of each word])."""
    parts, starts, at = [], [], 0
    for _t, w in words:
        starts.append(at)
        parts.append(w)
        at += len(w) + 1
    return " ".join(parts), starts


def _time_at(words, starts, pos):
    lo, hi = 0, len(starts) - 1
    while lo < hi:
        mid = (lo + hi + 1) // 2
        if starts[mid] <= pos:
            lo = mid
        else:
            hi = mid - 1
    return words[lo][0] if words else None


def member_index(members):
    """[(member_id, name)] -> [(folded name, member_id, name)], longest first; 'Dr.' dropped."""
    out = []
    for mid, name in members:
        clean = re.sub(r"^(dr\.?\s+)+", "", (name or "").strip(), flags=re.I)
        f = fold(clean).strip()
        if len(f.split()) >= 2:
            out.append((f, mid, clean))
    return sorted(out, key=lambda x: -len(x[0]))


def _stems(folded_name):
    """A name as the chair says it: Hungarian adds a case ending to the last word ("Rétvári Bencének")."""
    words = folded_name.split()
    head, last = " ".join(words[:-1]), words[-1]
    return re.compile(r"\b" + re.escape(head) + r" " + re.escape(last[:max(3, len(last) - 1)]) + r"\w*")


def speaker_in(intro, index):
    """The member the chair's handover names: the LAST member name in the intro, or (None, None)."""
    f = fold(intro)
    best = None
    for name_f, mid, name in index:
        for m in _stems(name_f).finditer(f):
            if best is None or m.start() > best[0]:
                best = (m.start(), mid, name)
    return (best[1], best[2]) if best else (None, None)


def speeches(words, index):
    """Speech turns: [{'at_s', 'speaker', 'member_id', 'text', 'intro'}], one per handover with words after it."""
    text, starts = text_of(words)
    out = []
    for m in HANDOVER.finditer(text):
        # The speaker's words begin at the next change of voice and end at the one after.
        begin = text.find(TURN, m.end())
        if begin < 0 or begin - m.end() > 200:
            continue
        begin += len(TURN)
        end = text.find(TURN, begin)
        end = len(text) if end < 0 else end
        body = text[begin:end].strip()
        if len(body) < 80:
            continue
        # The chair's own turn: back to the last change of voice, at most INTRO characters.
        floor = text.rfind(TURN, 0, m.start())
        intro = text[max(0, m.start() - INTRO, floor + len(TURN) if floor >= 0 else 0):m.end()]
        mid, name = speaker_in(intro, index)
        if out and out[-1]["at_s"] == _time_at(words, starts, begin):
            continue
        out.append({"at_s": _time_at(words, starts, begin), "speaker": name, "member_id": mid,
                    "text": body, "intro": intro.strip()})
    return out


def votes(words):
    """The chair's announced results: [{'at_s', 'yes', 'no', 'abstain', 'passed', 'text'}]. A total the captions
    garbled is None, never guessed."""
    text, starts = text_of(words)
    out = []
    for m in ANNOUNCE.finditer(text):
        yes = _n(m.group(1))
        end = text.find(".", m.end())
        end = len(text) if end < 0 else min(end + 1, m.end() + 240)
        rest = text[m.end():end]
        no_m, ab_m = NO.search(rest), ABSTAIN.search(rest)
        no = _n(no_m.group(1)) if no_m else None
        abstain = _n(ab_m.group(1)) if ab_m else (0 if NONE_ABSTAINED.search(rest) else None)
        announced = text[m.start():end]
        passed = 0 if FAILED.search(announced) else (1 if PASSED.search(announced) else None)
        # What was put: back to the chair's question ("Kérdezem ...") before the announcement.
        back = text[max(0, m.start() - 500):m.start()]
        cut = [o.start() for o in OPENER.finditer(back)]
        put = back[cut[0]:] if cut else back[-250:]
        out.append({"at_s": _time_at(words, starts, m.start()), "yes": yes, "no": no, "abstain": abstain,
                    "passed": passed, "text": (put + " " + announced).strip()})
    return out


def ensure_schema(conn):
    for stmt in SCHEMA:
        conn.execute(stmt)
    conn.commit()


def official_days(conn, since):
    """Sitting days the official record already covers (speeches or votes stored): not read from captions."""
    days = set()
    for sql in ("SELECT DISTINCT date FROM hu_divisions WHERE date >= ?",
                "SELECT DISTINCT date FROM hu_speeches WHERE date >= ?"):
        try:
            days.update(r[0] for r in conn.execute(sql, (since,)) if r[0])
        except Exception:                                   # noqa: BLE001  (a table not there yet)
            pass
    return days


def store(conn, video, day, items, classify, today):
    """Write one video's speeches and votes (seq in time order); returns how many are on our ground."""
    import json
    rows = sorted(items, key=lambda r: r["at_s"] or 0)
    ours = 0
    for seq, r in enumerate(rows):
        m = classify(r)
        if m and m.areas:
            ours += 1
        conn.execute(
            "INSERT OR REPLACE INTO hu_caption_record (video, seq, date, kind, at_s, speaker, member_id, text, yes,"
            " no, abstain, passed, areas, matched_terms, tier, excerpt, first_seen) VALUES"
            " (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,"
            " COALESCE((SELECT first_seen FROM hu_caption_record WHERE video=? AND seq=?), ?))",
            (video, seq, day, r["kind"], r["at_s"], r.get("speaker"), r.get("member_id"), r["text"],
             r.get("yes"), r.get("no"), r.get("abstain"), r.get("passed"),
             json.dumps(sorted(m.areas)) if m and m.areas else None,
             json.dumps(list(m.terms)) if m and m.areas else None,
             m.tier if m and m.areas else None, getattr(m, "excerpt", None) if m and m.areas else None,
             video, seq, today))
    conn.commit()
    return ours
