"""Germany (Bundestag): the Federal Government's answer to a question (19 October 2026).

src/pq_answers.py is the design; this is the Bundestag's source and
identifiers.

THE GAP. de_vorgaenge keeps the Bundestag's questions on our ground as DIP
Vorgänge (tools/de_documents.py): a Kleine or Große Anfrage, a Schriftliche
or Mündliche Frage, by title and stage ("Beantwortet") only. What was asked,
and what the Bundesregierung said back, sit in Drucksachen and Plenarprotokolle.

THE SOURCE. DIP, the Bundestag's documentation system
(search.dip.bundestag.de/api/v1, through src/dip.py exactly as every German
tool here: the key is DIP_API_KEY in the environment, then dip_api_key in
config/secrets.yaml, then the example key the Bundestag prints in its own
published OpenAPI specification; the log says which). Every URL goes through
the guarded client (robots.txt asked; DIP is not in DOCUMENTED_APIS):
  /vorgang?f.id=<id>                    the Vorgang's stage (beratungsstand)
  /vorgangsposition?f.vorgang=<id>      its steps, each with its Fundstelle
                                        (Drucksache or Plenarprotokoll id,
                                        number, date, Frage number, page)
  /drucksache-text?f.id=<id>            a Drucksache's full text
  /plenarprotokoll-text?f.id=<id>       a sitting's full Stenografischer Bericht

THE LINK, only by DIP's own identifiers:
  * Kleine and Große Anfrage: the Vorgang's position of its own type is the
    question (a Drucksache); its position "Antwort" (urheber Bundesregierung,
    with the federführende Ressort) is the answer, a Drucksache of its own.
    Both are read whole, except that the answer is kept from the
    Bundesregierung's own words on (government_text: the cover and the askers'
    Vorbemerkung, which the Antwort reprints, are already the question's).
    No Antwort position: unanswered (or withdrawn when
    DIP's stage says zurückgezogen). The Bundestag publishes no due date in
    DIP (GO-BT Anlage 4 sets the fortnight, but nothing in the record says
    when a given answer falls due), so `due` stays empty.
  * Schriftliche Frage: one position, "Schriftliche Frage/Schriftliche
    Antwort", whose Fundstelle is the week's collected Drucksache
    ("Schriftliche Fragen mit den in der Woche vom ... eingegangenen
    Antworten der Bundesregierung") and the question's NUMBER in it
    (frage_nummer). The block is the one opening "<n>. Abgeordnete(r)" up to
    the next numbered question; the asker DIP names (aktivitaet_anzeige
    "Frage") must be in its head, or the block is not trusted. Where DIP's
    number is not the printed one, the block is the only one of that asker
    answered by the person DIP names (misnumbered, 10 December 2026). The question
    is the text before "Antwort des/der ... vom <date>", the answer after it.
    Two questions answered together ("Die Fragen 89 und 90 werden gemeinsam
    beantwortet") carry the answer under the last; that answer is taken for
    the earlier one only when it names the question's own number. A question
    whose answer cannot be isolated this way is stored with its question
    text, as answered (DIP's own Antwort activity says by whom), with no
    answer text, and refs say why.
  * Mündliche Frage: the question is numbered in the Fragen Drucksache for
    the Fragestunde (same block rule); the answer is a position in the
    Plenarprotokoll. "Mündliche Frage/Schriftliche Antwort" is printed in an
    Anlage as "Frage <n> / Frage der Abgeordneten <name>: ... Antwort des
    Parl. Staatssekretärs ...:", found by that number and checked against
    the asker. An answer given ORALLY in the Fragestunde is a dialogue with
    supplementaries; since 20 October 2026 (branch gaps-europe) it is read
    from the Plenarprotokoll's XML (DIP's position gives fundstelle.xml_url,
    https://dserver.bundestag.de/btp/21/21101.xml; that host has no
    robots.txt, and the same files are the Bundestag's open data), where the
    record marks it twice: the Inhaltsverzeichnis lists one block per
    question CALLED ORALLY ("Mündliche Frage 1": the asker, the subject,
    "Antwort" and the answering member as <redner id>, "Zusatzfragen"), and
    the Fragestunde's body prints each question called as one
    <p klasse="p"> (a class used nowhere else in the body) after the chair's
    call ("... rufe ich die Frage 1 des Abgeordneten ... auf"). The k-th
    block is the k-th such paragraph, taken only when the counts agree, the
    chair's call names the block's number, the block's answerer speaks in
    the segment and the asker is DIP's; the answer is every turn of a
    speaker the record gives a government role (<rolle>) in the segment, the
    reply to the question and then to the Zusatzfragen. Measured: 42 of 42
    over seven Fragestunden, the answerer agreeing with DIP's Antwort
    activity every time. A question whose segment fails a check keeps the
    old behaviour (answered, no text, refs say why).

THE ASKER. A Kleine or Große Anfrage is a Fraktion's: asker is DIP's urheber
("Fraktion der AfD"), and there is no member id (asker_id empty; the members
DIP lists as Aktivitäten are truncated, tools/de_authorship.py). A Frage is
one member's: DIP prints "Name, MdB, Fraktion". DIP's person ids are a
fourth id space that no table here keeps, so the member is joined to
de_members (abgeordnetenwatch's mandate id) BY NAME, with the repo's one
folding rule (src/de_names.key), within the Wahlperiode's legislature, and
only when exactly one mandate has that key; otherwise asker_id stays empty.

THE ANSWERING MINISTRY: the Antwort position's federführende Ressort, or,
for a Frage, DIP's Antwort activity ("Christian Hirte, Parl. Staatssekr.,
Bundesministerium für Verkehr": the signatory and the ministry).

The texts carry DIP's "Vorabfassung - wird durch die lektorierte Version
ersetzt" banner on every page; it is removed (src/amendtext_de.clean, and
its "Version"/"w ird" variants here).
"""

from __future__ import annotations

import re

from src import de_names, dip, pq_answers

FEED = "de-pq-answers"
QUESTION_TYPES = ("Kleine Anfrage", "Große Anfrage", "Schriftliche Frage", "Mündliche Frage")
ANFRAGEN = ("Kleine Anfrage", "Große Anfrage")
# abgeordnetenwatch's Bundestag legislature ids by Wahlperiode
# (tools/de_speeches.LEGISLATURE_WP, inverted).
WP_LEGISLATURE = {16: "67", 17: "83", 18: "97", 19: "111", 20: "132", 21: "161"}
NEXT_BLOCKS = 6            # how far a joint answer is looked for after a question

_VORAB = re.compile(r"V\s*orabfassung\s*[–-]\s*w\s*ird\s+durch\s+die\s+lektorierte\s+"
                    r"(?:Fassung|Version)\s+ersetzt\.?", re.I)
# The heading can run over three lines: "Antwort des Parlamentarischen
# Staatssekretärs / Sebastian Hartmann / vom 7. Oktober 2025".
_ANTWORT = re.compile(r"\n\s*Antwort\s+de[rs]\s+[^\n]{0,160}?(?:\n[^\n]{0,80}?){0,2}"
                      r"vom\s+(\d{1,2})\.\s*([A-Za-zäÄ]+)\s+(\d{4})\s*:?", re.S)
_ANY_BLOCK = re.compile(r"(?:^|\n)[ \t]*(\d{1,4})\.[ \t  ]+Abgeordnete[r]?\b")
_HEADING = re.compile(r"\n\s*Geschäftsbereich\s+de[rs]\s")
MONTHS = {"januar": 1, "jänner": 1, "februar": 2, "märz": 3, "maerz": 3, "april": 4, "mai": 5,
          "juni": 6, "juli": 7, "august": 8, "september": 9, "oktober": 10, "november": 11,
          "dezember": 12}


def clean(text):
    """DIP's text without the Vorabfassung banner; whitespace kept."""
    return _VORAB.sub(" ", text or "")


def flat(text):
    return re.sub(r"\s+", " ", (text or "").replace(" ", " ").replace(" ", " ")).strip()


def german_date(day, month, year):
    m = MONTHS.get((month or "").lower())
    if not m:
        return None
    return "{0}-{1:02d}-{2:02d}".format(int(year), m, int(day))


def person(titel):
    """DIP's 'Name, MdB, Fraktion' or 'Name, Parl. Staatssekr., Ministry'
    -> (name, role, rest)."""
    parts = [p.strip() for p in (titel or "").split(",")]
    name = parts[0] if parts else ""
    role = parts[1] if len(parts) > 1 else ""
    rest = ", ".join(parts[2:]) if len(parts) > 2 else ""
    return name, role, rest


def _surname_in(name, text):
    """The asker's surname (folded, hyphens and line breaks ignored) is in text."""
    k = de_names.key(name)
    if not k:
        return False
    return k[1].replace(" ", "") in de_names.fold(text).replace(" ", "")


def _strip_heading(text):
    """A section heading ('Geschäftsbereich des Bundesministeriums für
    Verkehr') printed after the block's last line is not the block's."""
    m = None
    for m in _HEADING.finditer(text):
        pass
    if m is not None and len(text) - m.start() < 220:
        return text[:m.start()]
    return text


_GLUED_BLOCK = re.compile(r"(\d+)\.[ \t\u2002\xa0]+Abgeordnete[r]?[ \t]*\n")
_GLUED_ANTWORT = re.compile(r"(?<=\S)(?=Antwort[ ]+de[rs][ ]+[^\n]{3,160}(?:\n[^\n]{0,80}?){0,2}"
                            r"vom\s+\d{1,2}\.\s*[A-Za-zäÄ]+\s+\d{4})")
_FOOTER = re.compile(r"Deutscher Bundestag – \d+\. Wahlperiode\s*Drucksache \d+/\d+\s*– \d+ –")
_GLUED_HEADING = re.compile(r"(?<=[^\s\d])(?=Geschäftsbereich[ ]+de[rs][ ])")


def unglue(text):
    """DIP's 18th-Wahlperiode texts (2013-2017) lose the line breaks before
    the headings: 'Frauen und Jugend44. Abgeordneter', 'Kassen?Antwort der
    Parlamentarischen Staatssekretärin Elke Ferner / vom 16. September 2014'.
    The breaks are put back (10 December 2026). A question number glued to
    other digits ('201445. Abgeordnete') is split only where it is the next
    number due."""
    text = _FOOTER.sub("\n", text or "")
    text = _GLUED_ANTWORT.sub("\n", text)
    text = _GLUED_HEADING.sub("\n", text)
    out, at, last = [], 0, 0
    for m in _GLUED_BLOCK.finditer(text):
        digits, pos = m.group(1), m.start(1)
        if not text[text.rfind("\n", 0, pos) + 1:pos].strip():
            last = int(digits)                      # already a line of its own
            continue
        due = str(last + 1)
        if len(digits) > len(due) and digits.endswith(due):
            cut = m.end(1) - len(due)
            last += 1
        elif not text[pos - 1].isspace() and len(digits) <= 4:
            cut, last = pos, int(digits)
        else:
            continue                                # running text
        out.append(text[at:cut])
        at = cut
    out.append(text[at:])
    return "\n".join(out)


def blocks(text):
    """{number: [(start, end)]} of the numbered question blocks of a
    Schriftliche Fragen or Fragen Drucksache."""
    hits = list(_ANY_BLOCK.finditer(text))
    out = {}
    for i, m in enumerate(hits):
        end = hits[i + 1].start() if i + 1 < len(hits) else len(text)
        out.setdefault(int(m.group(1)), []).append((m.start(), end))
    return out


def split_block(block):
    """(question, answer or None, answer date or None, answer heading or None)."""
    m = _ANTWORT.search(block)
    if not m:
        return _strip_heading(block).strip(), None, None, None
    q = block[:m.start()].strip()
    a = _strip_heading(block[m.end():]).strip()
    return q, a or None, german_date(*m.groups()), flat(m.group(0)).rstrip(":")


_GLUED_NAME = re.compile(r"((?:(?!\)).){0,120}\))(?=[A-ZÄÖÜ])(.*)", re.S)


def _question_body(q):
    """The question without its '<n>. Abgeordnete / Name / (Fraktion)' head."""
    m = re.match(r"\s*\d{1,4}\.[ \t  ]+Abgeordnete[r]?\s*\n(.*)", q, re.S)
    body = m.group(1) if m else q
    # the name and the Fraktion in brackets, possibly over several lines
    # (the 18th's texts print the question straight after the bracket)
    m2 = (re.match(r"(.{0,120}?\))\s*\n(.*)", body, re.S) if not _GLUED_NAME.match(body) else None) or \
        _GLUED_NAME.match(body)
    return (m2.group(2) if m2 else body).strip()


def _spaced(words):
    """A heading as DIP prints it, letter-spaced or not ('V o r b e m e r k u n g')."""
    return r"\s*".join(re.escape(ch) for ch in words.replace(" ", ""))


_VB_GOV = re.compile(_spaced("Vorbemerkung der Bundesregierung"), re.I)
_VB_ASKERS = re.compile(_spaced("Vorbemerkung der Fragesteller") + r"(?:\s*innen)?", re.I)
_COVER_END = re.compile(r"[–-]\s*Drucksache\s+\d+/\d+\s*[–-]")
_FIRST_QUESTION = re.compile(r"\n\s*1\.\s")


def government_text(text):
    """The Antwort Drucksache from the Bundesregierung's own words on.

    Left out: the cover (the House's heading, the askers' names, the
    question's number and title) and the askers' own Vorbemerkung, which
    the Antwort reprints and the question Drucksache already holds whole
    (question_text). Kept: the Bundesregierung's Vorbemerkung, and every
    question as reprinted with its answer."""
    m = _VB_GOV.search(text or "")
    if m:
        return text[m.end():].strip()
    start = 0
    for rx in (_VB_ASKERS, _COVER_END):
        m = rx.search(text or "")
        if m:
            start = m.end()
            break
    if start:
        q = _FIRST_QUESTION.search(text, start)
        if q:
            return text[q.start():].strip()
    return (text or "").strip()


def misnumbered(text, found, asker, answerer):
    """The number of the one block that is this asker's and that this
    answerer answered, or None (10 December 2026: DIP's Frage number is
    sometimes not the printed one, 105 for 106). Both people are DIP's own
    for the question; two such blocks are not told apart, so neither is taken."""
    if not asker or not answerer:
        return None
    first = (de_names.key(asker) or ("", ""))[0]
    hits = []
    for n, spans in found.items():
        for s, e in spans:
            head = text[s:s + 200]
            if not _surname_in(asker, head) or first not in de_names.fold(head).split():
                continue
            by = split_block(text[s:e])[3]
            if by and _surname_in(answerer, by):
                hits.append(n)
    return hits[0] if len(hits) == 1 else None


def frage_from_collection(text, number, asker, answerer=None):
    """From a Schriftliche Fragen / Fragen Drucksache: (question, answer,
    date, heading, why). answer None with `why` when it cannot be isolated;
    question None when the block itself cannot be trusted."""
    text = unglue(clean(text))
    found = blocks(text)

    def named(n):
        return [s for s in found.get(n, []) if not asker or _surname_in(asker, text[s[0]:s[0] + 200])]
    spans = named(number)
    if not spans:
        other = misnumbered(text, found, asker, answerer)
        if other is not None:
            number, spans = other, named(other)
    if len(spans) != 1:
        return None, None, None, None, "question {0} {1} in the Drucksache{2}".format(
            number, "not found" if not spans else "found {0} times".format(len(spans)),
            " under {0}".format(asker) if asker else "")
    s, e = spans[0]
    q, a, date, head = split_block(text[s:e])
    if a:
        return _question_body(q), a, date, head, None
    # A joint answer printed under a later question of the same member
    nums = sorted(n for n in found if n > number)[:NEXT_BLOCKS]
    for n in nums:
        if len(found[n]) != 1:
            break
        s2, e2 = found[n][0]
        q2, a2, d2, h2 = split_block(text[s2:e2])
        if a2:
            opening = flat(a2[:400])
            joint = re.search(r"Die\s+Fragen\s+([\d\s,und]+?)\s+werden\s+(?:wegen\s+des\s+"
                              r"Sachzusammenhangs\s+)?gemeinsam\s+beantwortet", opening)
            if joint and str(number) in re.findall(r"\d+", joint.group(1)):
                return _question_body(q), a2, d2, h2, None
            break
    return _question_body(q), None, None, None, "no answer printed under question {0}".format(number)


def frage_from_protocol(text, number, asker):
    """From a Plenarprotokoll's Anlage of written answers to Fragestunde
    questions: (question, answer, heading, why)."""
    text = clean(text)
    pat = re.compile(r"\nFrage\s+{0}\s*\nFrage\s+de[rs]\s+Abgeordneten\s+([^\n]+?):\s*\n".format(number))
    hits = [m for m in pat.finditer(text) if not asker or _surname_in(asker, m.group(1))]
    if len(hits) != 1:
        return None, None, None, "Frage {0} {1} in the protocol's written answers".format(
            number, "not found" if not hits else "found {0} times".format(len(hits)))
    m = hits[0]
    rest = text[m.end():]
    nxt = re.search(r"\nFrage\s+\d+\s*\nFrage\s+de[rs]\s+Abgeordneten|\nAnlage\s+\d+\s*\n", rest)
    body = rest[:nxt.start()] if nxt else rest[:20000]
    am = re.search(r"\n\s*(Antwort\s+de[rs]\s+[^\n:]{0,160}):\s*\n", "\n" + body)
    if not am:
        return body.strip(), None, None, "no 'Antwort' under Frage {0}".format(number)
    b = "\n" + body
    return b[:am.start()].strip(), b[am.end():].strip() or None, flat(am.group(1)), None


_ANLAGE = re.compile(
    r"\nAntwort\s+(?P<head>de[rs]\s+[^()]{3,200}?)\s+auf\s+die\s+Fragen?\s+de[rs]\s+Abgeordneten\s+"
    r"(?P<asker>.{3,140}?)\s*\(\s*Drucksache\s+\d+/\d+,\s*Fragen?\s+(?P<nums>[\d\s,und]+)\)\s*:", re.S)


def _letters(text):
    return len(re.findall(r"[^\W\d_]", text or ""))


def frage_from_anlage(text, number, asker, questions):
    """The older Plenarprotokoll (to about 2019; 10 December 2026): 'Antwort /
    des Parl. Staatssekretärs X auf die Frage der Abgeordneten Y (Drucksache
    17/12763, Frage 57):', the question, then the answer with no mark between
    them. `questions` is {number: the question as its Drucksache prints it};
    the cut is the line-final '?' that leaves a question of that length, give
    or take a fifth, and without one the answer stays a gap. The same tuple
    as frage_from_protocol."""
    text = clean(text)
    hits = []
    for m in _ANLAGE.finditer(text):
        nums = [int(n) for n in re.findall(r"\d+", m.group("nums"))]
        if number in nums and (not asker or _surname_in(asker, m.group("asker"))):
            hits.append((m, nums))
    if len(hits) != 1:
        return None, None, None, "Frage {0} {1} in the protocol's written answers".format(
            number, "not found" if not hits else "found {0} times".format(len(hits)))
    m, nums = hits[0]
    if any(n not in questions for n in nums):
        return None, None, None, "Frage {0} is answered with questions of another record ({1})".format(
            number, ", ".join(map(str, nums)))
    want = sum(_letters(questions[n]) for n in nums)
    rest = text[m.end():]
    end = re.search(r"\nAnlage\s+\d+\s*\n", rest)
    body = rest[:end.start()] if end else rest[:20000]
    cuts = [c.end() for c in re.finditer(r"\?[ \t]*(?=\n)", body)]
    cuts = [c for c in cuts if want and abs(_letters(body[:c]) - want) <= want / 5.0]
    if not cuts:
        return None, None, None, "Frage {0}: where the question ends is not clear".format(number)
    cut = min(cuts, key=lambda c: abs(_letters(body[:c]) - want))
    answer = body[cut:].strip()
    if not answer:
        return body[:cut].strip(), None, None, "nothing printed under Frage {0}".format(number)
    return body[:cut].strip(), answer, flat(m.group("head")), None


class GermanyPQReader(pq_answers.Reader):
    cc = "de"
    version = "3"
    table, key_col = "de_vorgaenge", "vorgang_id"
    member_table, member_key = "de_members", "person_id"
    language = "de"

    def __init__(self, client, key=None):
        self.client = client
        self._key = key
        self._conn = None
        self._texts = {}

    def key(self):
        if self._key is None:
            self._key = dip.api_key(self.client) or ""
        return self._key

    @staticmethod
    def _written(proto, number, asker, asked):
        got = frage_from_protocol(proto, number, asker)
        return got if got[1] else frage_from_anlage(proto, number, asker, asked)

    def candidates(self, conn):
        self._conn = conn
        marks = ",".join("?" * len(QUESTION_TYPES))
        return pq_answers.on_ground_rows(
            conn, "SELECT vorgang_id AS key, datum AS date, titel AS title, areas, vorgangstyp, "
                  "initiative, wahlperiode, stand FROM de_vorgaenge WHERE vorgangstyp IN ({0})".format(marks),
            QUESTION_TYPES)

    # -- DIP ------------------------------------------------------------------------

    def _get(self, path, slug, **params):
        return self.client.get_json(dip.url(path, self.key(), **params), FEED, slug, archive=False) or {}

    def _positions(self, vid):
        out = []
        for page in dip.pages(self.client, "vorgangsposition", self.key(), feed=FEED,
                              slug="vp-{0}".format(vid), limit_pages=5, log=lambda *a: None,
                              **{"f.vorgang": vid}):
            out.extend(p for p in page.get("documents") or [] if str(p.get("vorgang_id")) == str(vid))
        return out

    def _text(self, kind, doc_id):
        k = (kind, str(doc_id))
        if k not in self._texts:
            path = "drucksache-text" if kind == "Drucksache" else "plenarprotokoll-text"
            docs = self._get(path, "{0}-{1}".format(path, doc_id), **{"f.id": doc_id}).get("documents") or []
            self._texts[k] = clean(docs[0].get("text") or "") if len(docs) == 1 else ""
            if len(self._texts) > 40:                  # collected Drucksachen are large
                self._texts.pop(next(iter(self._texts)))
        return self._texts[k]

    def _asker_id(self, name, wp):
        """de_members.person_id when the name folds to exactly one mandate
        of the Wahlperiode's legislature (see the module docstring)."""
        if self._conn is None or not name:
            return None
        leg = WP_LEGISLATURE.get(int(wp)) if str(wp or "").isdigit() else None
        k = de_names.key(name)
        if not leg or not k:
            return None
        try:
            rows = self._conn.execute("SELECT person_id, name FROM de_members WHERE parliament='5' "
                                      "AND legislature=?", (leg,)).fetchall()
        except Exception:                               # noqa: BLE001 - table not in this store
            return None
        hits = [str(r[0]) for r in rows if de_names.key(r[1]) == k]
        return hits[0] if len(hits) == 1 else None

    # -- the read -------------------------------------------------------------------

    def fetch(self, row):
        if not self.key():
            return pq_answers.unreadable("no DIP key (environment, secrets or the published spec)")
        vid = str(row["key"])
        typ = row.get("vorgangstyp") or ""
        try:
            v = (self._get("vorgang", "v-{0}".format(vid), **{"f.id": vid}).get("documents") or [])
            stage = (v[0].get("beratungsstand") if len(v) == 1 else None) or row.get("stand") or ""
            pos = self._positions(vid)
            if not pos:
                return pq_answers.unreadable("DIP lists no positions for Vorgang {0}".format(vid), [vid])
            if typ in ANFRAGEN:
                return self._anfrage(vid, typ, stage, pos)
            return self._frage(vid, typ, stage, pos, row.get("wahlperiode"))
        except Exception as exc:                        # noqa: BLE001 - fail loud
            return pq_answers.unreadable("DIP: {0}: {1}".format(type(exc).__name__, str(exc)[:140]), [vid])

    def _anfrage(self, vid, typ, stage, pos):
        q = [p for p in pos if p.get("vorgangsposition") == typ and p.get("dokumentart") == "Drucksache"]
        ans = [p for p in pos if p.get("vorgangsposition") == "Antwort" and p.get("dokumentart") == "Drucksache"]
        if not q:
            return pq_answers.unreadable("no '{0}' Drucksache among the Vorgang's positions".format(typ), [vid])
        qf = q[0].get("fundstelle") or {}
        qtext = self._text("Drucksache", qf.get("id"))
        if not qtext.strip():
            return pq_answers.unreadable("DIP holds no text for Drucksache {0} yet".format(
                qf.get("dokumentnummer")), [vid, qf.get("dokumentnummer")])
        asker = "; ".join(u.get("titel") for u in q[0].get("urheber") or [] if u.get("titel")) or \
            "; ".join(qf.get("urheber") or []) or None
        refs = [vid, qf.get("dokumentnummer")]
        common = dict(question_text=qtext, asker=asker, asker_id=None, language="de")
        if not ans:
            if "zurückgezogen" in stage.lower():
                return pq_answers.Answer("withdrawn", url=qf.get("pdf_url"), refs=refs, **common)
            return pq_answers.Answer("unanswered", url=qf.get("pdf_url"), refs=refs, **common)
        ans.sort(key=lambda p: (p.get("datum") or "", str(p.get("id"))))
        texts, ministry, last = [], None, None
        for p in ans:
            f = p.get("fundstelle") or {}
            t = self._text("Drucksache", f.get("id"))
            if not t.strip():
                return pq_answers.unreadable("DIP holds no text for the Antwort {0} yet".format(
                    f.get("dokumentnummer")), refs + [f.get("dokumentnummer")])
            texts.append(government_text(t))
            refs.append(f.get("dokumentnummer"))
            lead = [r.get("titel") for r in p.get("ressort") or [] if r.get("federfuehrend")]
            ministry = (lead or [r.get("titel") for r in p.get("ressort") or []] or [ministry])[0]
            last = f
        return pq_answers.Answer("answered", answer_text="\n\n".join(texts),
                                 answered=(last.get("datum") or "")[:10] or None, ministry=ministry,
                                 url=last.get("pdf_url"), refs=refs, **common)

    def _frage(self, vid, typ, stage, pos, wp):
        refs = [vid]
        asker = answerer = None
        for p in pos:
            for act in p.get("aktivitaet_anzeige") or []:
                if act.get("aktivitaetsart") == "Frage" and not asker:
                    asker = act.get("titel")
                elif act.get("aktivitaetsart") == "Antwort":
                    answerer = act.get("titel")
        a_name, _role, a_group = person(asker)
        b_name, b_role, b_rest = person(answerer)
        asker_print = "{0} ({1})".format(a_name, a_group) if a_name and a_group else (a_name or None)
        common = dict(asker=asker_print, asker_id=self._asker_id(a_name, wp), language="de")
        ministry = b_rest or None
        answered_by = ", ".join(x for x in (b_name, b_role) if x) or None
        # The question: the numbered block of the Drucksache it is printed in
        qpos = [p for p in pos if (p.get("fundstelle") or {}).get("dokumentart") == "Drucksache"
                and (p.get("fundstelle") or {}).get("frage_nummer")]
        if not qpos:
            if "zurückgezogen" in stage.lower():
                return pq_answers.Answer("withdrawn", refs=refs, **common)
            return pq_answers.unreadable("no Drucksache with a question number among the positions", refs)
        qf = qpos[0]["fundstelle"]
        # One Vorgang can be two numbered questions of one member ("22, 23").
        numbers = [int(n) for n in re.findall(r"\d+", str(qf.get("frage_nummer")))]
        refs += ["{0} Frage {1}".format(qf.get("dokumentnummer"), ", ".join(map(str, numbers)))]
        text = self._text("Drucksache", qf.get("id"))
        if not text.strip():
            return pq_answers.unreadable("DIP holds no text for Drucksache {0} yet".format(
                qf.get("dokumentnummer")), refs)
        qs, ans, date, head, whys = [], [], None, None, []
        for n in numbers:
            # DIP's number may be off by some only where it names ONE question.
            q1, a1, d1, h1, why1 = frage_from_collection(
                text, n, a_name, b_name if len(numbers) == 1 and typ == "Schriftliche Frage" else None)
            if q1 is None:
                return pq_answers.unreadable(why1, refs)
            qs.append(q1)
            if a1 and a1 not in ans:
                ans.append(a1)
            date, head = d1 or date, h1 or head
            if why1:
                whys.append(why1)
        q, a, why = "\n\n".join(qs), "\n\n".join(ans) or None, "; ".join(whys)
        url = qf.get("pdf_url")
        if typ == "Schriftliche Frage":
            if a:
                return pq_answers.Answer("answered", question_text=q, answer_text=a,
                                         answered=date or (qf.get("datum") or "")[:10] or None,
                                         ministry=ministry, answered_by=answered_by or head,
                                         url=url, refs=refs + (["partly isolated: " + why] if why else []),
                                         **common)
            if answerer or "beantwortet" == stage.strip().lower():
                return pq_answers.Answer("answered", question_text=q, ministry=ministry,
                                         answered_by=answered_by, answered=(qf.get("datum") or "")[:10] or None,
                                         url=url, refs=refs + ["answer not isolated: " + why], **common)
            return pq_answers.Answer("unanswered", question_text=q, url=url, refs=refs, **common)
        # Mündliche Frage: the answer is in the Plenarprotokoll
        ppos = [p for p in pos if (p.get("fundstelle") or {}).get("dokumentart") == "Plenarprotokoll"
                and "antwort" in (p.get("vorgangsposition") or "").lower()]
        if not ppos:
            if "zurückgezogen" in stage.lower():
                return pq_answers.Answer("withdrawn", question_text=q, url=url, refs=refs, **common)
            return pq_answers.Answer("unanswered", question_text=q, url=url, refs=refs, **common)
        p = ppos[-1]
        pf = p["fundstelle"]
        page = "{0}{1}".format(pf.get("anfangsseite") or "", pf.get("anfangsquadrant") or "")
        refs.append("Plenarprotokoll {0}{1}".format(pf.get("dokumentnummer"),
                                                     ", S. {0}".format(page) if page else ""))
        answered = (pf.get("datum") or p.get("datum") or "")[:10] or None
        purl = pf.get("pdf_url") or url
        if "schriftliche antwort" in (p.get("vorgangsposition") or "").lower():
            proto = self._text("Plenarprotokoll", pf.get("id"))
            asked = dict(zip(numbers, qs))
            got = [self._written(proto, n, a_name, asked) for n in numbers] if proto.strip() else \
                [(None, None, None, "DIP holds no text for Plenarprotokoll {0} yet".format(pf.get("dokumentnummer")))]
            # a joint answer, found once for each of its questions, is stored once
            a2 = "\n\n".join(dict.fromkeys(g[1] for g in got if g[1])) or None
            head2 = next((g[2] for g in got if g[2]), None)
            why2 = "; ".join(g[3] for g in got if g[3])
            if a2:
                return pq_answers.Answer("answered", question_text=q, answer_text=a2, answered=answered,
                                         ministry=ministry, answered_by=answered_by or head2, url=purl,
                                         refs=refs + (["partly isolated: " + why2] if why2 else []), **common)
            why = why2
        else:
            got = self._oral(pf, numbers, a_name)
            if got.get("answer_text"):
                return pq_answers.Answer("answered", question_text=got["question_text"] or q,
                                         answer_text=got["answer_text"], answered=got["answered"] or answered,
                                         ministry=ministry, answered_by=answered_by or got["answerer"],
                                         url=pf.get("pdf_url") or purl, refs=refs + got["refs"], **common)
            why = "answered orally in the Fragestunde, not isolated: " + got["why"]
        return pq_answers.Answer("answered", question_text=q, answered=answered, ministry=ministry,
                                 answered_by=answered_by, url=purl,
                                 refs=refs + ["answer not isolated: " + why], **common)


# -- Mündliche Fragen answered orally: the Plenarprotokoll XML --------------------------

_NUMS = re.compile(r"\d+")


def _x(el):
    return " ".join("".join(el.itertext()).split()) if el is not None else ""


def _redner(el):
    n = el.find("name")
    first = _x(n.find("vorname")) if n is not None else ""
    last = _x(n.find("nachname")) if n is not None else ""
    role = _x(n.find("rolle/rolle_lang")) if n is not None else ""
    return {"id": el.get("id"), "name": " ".join(x for x in (first, last) if x), "role": role or None}


def toc_oral_blocks(root):
    """[{numbers, asker, answerer}] of the questions called orally, in TOC order."""
    out = []
    ivz = root.find(".//inhaltsverzeichnis")
    if ivz is None:
        return out
    for top in ivz.iter("ivz-block"):
        if not any(_x(e).strip() == "Fragestunde" for e in top.findall("ivz-eintrag")):
            continue
        for b in top.findall("ivz-block"):
            title = _x(b.find("ivz-block-titel"))
            if not re.match(r"Mündliche\s+Fragen?\b", title):
                continue
            entries = b.findall("ivz-eintrag")
            texts = [_x(e.find("ivz-eintrag-inhalt")) for e in entries]
            answerer = None
            for i, t in enumerate(texts):
                if t == "Antwort" and i + 1 < len(entries):
                    r = entries[i + 1].find(".//redner")
                    if r is not None:
                        answerer = _redner(r)
                    break
            if answerer is not None:                    # a written answer has no Antwort redner
                out.append({"numbers": [int(n) for n in _NUMS.findall(title)],
                            "asker": texts[0] if texts else None, "answerer": answerer})
    return out


def body_segments(root):
    """[{call, question, turns: [{redner, text}]}], one per <p klasse="p"> of the Fragestunde."""
    segs = []
    verlauf = root.find("sitzungsverlauf")
    if verlauf is None:
        return segs
    for top in verlauf.iter("tagesordnungspunkt"):
        kids = list(top)
        if not any(k.tag == "p" and k.get("klasse") == "T_fett" and _x(k) == "Fragestunde" for k in kids):
            continue
        cur, turn, prev = None, None, None
        for k in kids:
            if k.tag == "p" and k.get("klasse") == "p":
                cur = {"call": _x(prev) if prev is not None else "", "question": _x(k), "turns": []}
                segs.append(cur)
                turn = None
            elif cur is None:
                pass
            elif k.tag == "name":                       # the chair speaks
                turn = None
            elif k.tag == "p" and k.get("klasse") == "redner" and k.find("redner") is not None:
                turn = {"redner": _redner(k.find("redner")), "paras": []}
                cur["turns"].append(turn)
            elif k.tag == "p" and turn is not None:
                t = _x(k)
                if t:
                    turn["paras"].append(t)
            if k.tag == "p":
                prev = k
    for sg in segs:
        for t in sg["turns"]:
            t["text"] = "\n".join(t.pop("paras"))
    return segs


def fragestunde(xml_bytes):
    """{date, wp, sitting, questions: {number: block}}; ValueError when the
    contents and the body disagree."""
    import xml.etree.ElementTree as ET
    root = ET.fromstring(xml_bytes)
    toc, segs = toc_oral_blocks(root), body_segments(root)
    if len(toc) != len(segs):
        raise ValueError("{0} oral question(s) in the contents, {1} question paragraph(s) in the body".format(
            len(toc), len(segs)))
    out = {}
    for b, sg in zip(toc, segs):
        called = [int(n) for n in _NUMS.findall(sg["call"])]
        if not set(b["numbers"]) <= set(called):
            raise ValueError("Frage {0}: the chair's call names {1}".format(b["numbers"], called))
        if not any(t["redner"]["id"] == b["answerer"]["id"] for t in sg["turns"]):
            raise ValueError("Frage {0}: the contents' answerer does not speak in its segment".format(b["numbers"]))
        blk = dict(b, question=sg["question"], answer_turns=[t for t in sg["turns"] if t["redner"]["role"]],
                   supplementaries=[t for t in sg["turns"] if not t["redner"]["role"]])
        for n in b["numbers"]:
            out[n] = blk
    m = re.search(r"(\d{1,2})\.(\d{1,2})\.(\d{4})", root.get("sitzung-datum") or "")
    date = "{0}-{1:02d}-{2:02d}".format(int(m.group(3)), int(m.group(2)), int(m.group(1))) if m else None
    return {"date": date, "wp": root.get("wahlperiode"), "sitting": root.get("sitzung-nr"), "questions": out}


def oral_from_protocol(xml_bytes, number, asker=None):
    """{question_text, answer_text, answered, answerer, refs} or {why}."""
    try:
        fs = fragestunde(xml_bytes)
    except Exception as exc:                            # noqa: BLE001 - ValueError, ParseError
        return {"why": str(exc)[:160]}
    b = fs["questions"].get(int(number))
    if b is None:
        return {"why": "Frage {0} is not among the questions called orally".format(number)}
    sur = (asker or "").split(",")[0].split("(")[0].split()
    if sur and sur[-1].lower() not in (b["asker"] or "").lower():
        return {"why": "Frage {0} is {1}'s in the protocol, not {2}'s".format(number, b["asker"], asker)}
    turns = b["answer_turns"]
    if not turns:
        return {"why": "Frage {0}: no government turn in its segment".format(number)}
    return {"question_text": b["question"], "answer_text": "\n\n".join(t["text"] for t in turns if t["text"]),
            "answered": fs["date"], "answerer": turns[0]["redner"]["name"],
            "refs": ["Plenarprotokoll {0}/{1} (XML)".format(fs["wp"], fs["sitting"]),
                     "{0} government turn(s), {1} Zusatzfrage turn(s), answered orally".format(
                         len(turns), len(b["supplementaries"]))]}


def _oral(self, pf, numbers, asker):
    """{question_text, answer_text, answered, answerer, refs} or {why}: a Mündliche
    Frage answered orally, from the Plenarprotokoll XML DIP links."""
    url = pf.get("xml_url")
    if not url:
        return {"why": "DIP gives no XML for Plenarprotokoll {0}".format(pf.get("dokumentnummer"))}
    if not numbers:
        return {"why": "DIP gives no question number"}
    cache = self.__dict__.setdefault("_xml", {})
    try:
        if url not in cache:
            cache[url] = self.client.get_bytes(url, FEED, "pp-xml-" + url.rsplit("/", 1)[-1], archive=False)
    except Exception as exc:                        # noqa: BLE001
        return {"why": "the Plenarprotokoll XML: {0}".format(str(exc)[:120])}
    got = [oral_from_protocol(cache[url], n, asker) for n in numbers]
    if all(g.get("answer_text") for g in got):
        first = got[0]
        return dict(first, answer_text="\n\n".join(dict.fromkeys(g["answer_text"] for g in got)))
    return {"why": "; ".join(g["why"] for g in got if g.get("why"))}


GermanyPQReader._oral = _oral


def make_reader(client):
    return GermanyPQReader(client)
