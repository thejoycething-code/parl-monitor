"""Dominican Republic: the modificaciones a Cámara de Diputados vote decided,
from the sitting's acta (20 October 2026, branch gaps-latam).

src/amendtext.py is the design; this is the Chamber's source and identifiers.

THE GAP. 182 recorded votes (173 in the store of 20 October 2026, sha
cd398c87f1c2, whose do_divisions stop at 8 July 2025) are on "las
modificaciones, leídas por Secretaría, propuestas por los diputados ..." or
"la propuesta de modificación presentada por el diputado ...": the SIL's vote
record (tools/do_rollcalls.py) carries the motion and the tally, never the
words that were read out, so their areas came only from the bills they named.

THE SOURCE. The sitting's acta, published by the Chamber's SIL Ciudadano two
to nine months after the sitting:

  * www.diputadosrd.gob.do/sil/api/sesion/documentos?page=1&id=<sesionId>&periodoId=2761
    lists the session's documents (JSON): "Acta N del ...", "Votaciones
    verificadas sesión N ...", the orden del día; `tagKey` is the sesionId;
  * s-sil.camaradediputados.gob.do:8095/ReportesGenerales/VerDocumento?documentoId=<id>
    serves the acta, a text PDF of 88 to 186 pages (2 to 3 MB), read with
    pypdf.

Neither host has a robots.txt (404: no rules); both are asked through the
guard on every run. The JSON is the backend the SIL's own pages load.

THE LINK, by the SIL's own identifiers only: the vote's sesionId lists the
acta (a session with no acta yet is unreadable and retried next run), and the
acta's body heads every vote "Votación NNN" with the number the SIL stores
(do_divisions.number). Before each such vote the acta prints what the
Secretaría read: "ENMIENDA (S) PRESENTADA (S) ... Proponente de la enmienda:
<name>", one block per modification, between the previous vote and this
one; a single modification's motion quotes its words ("que dice: “...”").
Measured on actas 12 (26 September 2024) and 16 (22 April 2025): 36 of 36
stored votes found by number, 31 with identical tallies (the other five are
tallies the acta prints as "VOTACIÓN NO VÁLIDA" or in a form not parsed).
The tallies are checked when both sides print them: a mismatch is a gap,
never a text filed against the wrong vote.

15 November 2026: 24 of 52 unread votes said "no modification text before
it". The Secretaría often reads a whole list of enmiendas first, each closed
by "Proponente(s) de la enmienda: <names>", and the president then votes
them one by one, sometimes "al revés"; the motion names only the proposers
("presentada por los diputados X y Y, leída por Secretaría"). A vote now
takes the reading by exactly the proposers its motion names that no earlier
vote took (votes(), _pick()). Two more ways a modification's words are
printed: straight after the proposer's name ("presentada por el diputado X:
“...”"), and inside the president's own statement when he read it himself
("leída por el diputado presidente"; chair_reading()). pypdf's split
digits ("1 24 DIPUTADOS") and words ("PRE SENTES", "q ue dice") are
tolerated.

PURPOSE: each modification's own words (what it adds, removes or replaces).
Applied to do_divisions areas AND own_areas (the motion's own match, which
places members), union only, as amendtext does everywhere.

COST. One JSON and one PDF per session, cached per run (a session's several
modification votes share one acta).
"""

from __future__ import annotations

import io
import re

from src import amendtext

FEED = "do-amendment-text"
DOCS = "https://www.diputadosrd.gob.do/sil/api/sesion/documentos?page=1&id={0}&periodoId={1}"
# The SIL's periodoId for the session's period (tools/do_rollcalls.PERIODS).
# Until 13 November 2026 every request asked for 2761 (2024-2028); the
# 2020-2024 votes (PR #641) need their own period's id.
PERIOD_IDS = {"2024-2028": 2761, "2020-2024": 2760}
DEFAULT_PERIOD_ID = 2761
DOC_URL = "https://s-sil.camaradediputados.gob.do:8095/ReportesGenerales/VerDocumento?documentoId={0}"
# A vote on modifications read out or proposed (not "con sus modificaciones",
# a group voted with modifications already decided; not the Senate's
# modifications to a bill, printed in the bill's own file).
CANDIDATE = re.compile(r"(?i)modificaci[oó]n(?:es)?\b[^.]{0,120}?\b(propuestas?|presentadas?|le[ií]das?)")
SENATE = re.compile(r"(?i)introducidas\s+por\s+el\s+senado")
AGENDA = re.compile(r"(?i)modificaci[oó]n\s+al\s+orden\s+del\s+d[ií]a")     # the agenda, not a text

PAGE_MARK = re.compile(r"\f?\[\[page \d+\]\]")
HEADER = re.compile(r"^\s*(C[ÁA]MARA DE DIPUTADOS|ACTA NO\..*P[ÁA]GINA NO\..*|-\s*\d+\s*-|\|)\s*$")
# "Votación 034" or, in the 2020-24 actas, "Votación 034 de manos
# levantadas"; a table-of-contents line ends in dots and a page number, so
# it never matches.
HEAD = re.compile(r"^Votaci[óo]n (\d{3})(?:\s+de\s+manos\s+levantadas)?\s*$", re.M | re.I)
RESULT = re.compile(
    r"(?:result(?:[óo]|aron)\s*)?:\s*(A\s*P\s*R\s*O\s*B\s*A\s*D\s*[OA]\s*S?|R\s*E\s*C\s*H\s*A\s*Z\s*A\s*D\s*[OA]\s*S?"
    r"|V\s*O\s*T\s*A\s*C\s*I\s*[ÓO]\s*N\s+N\s*O\s+V\s*[ÁA]\s*L\s*I\s*D\s*A)[^.]*\.?\s*(.*?)"
    r"(?:P\s*R\s*E\s*S\s*E\s*N\s*T\s*E\s*S\s+PARA\s+ESTA\s+VOTACI\s*[ÓO]\s*N|VOTOS\s+EMITIDOS)\.?", re.S | re.I)
# pypdf splits digits too ("1 24 DIPUTADOS A FAVOR DE 124", acta 234209
# votación 014, 18 July 2025): a count is up to three digits with single
# spaces between them.
_N = r"(\d(?:[ \n]?\d){0,2})"
COUNTS = re.compile(_N + r"\s+DIPUTADOS?\s+A\s+FAVOR(?:,\s*" + _N + r"\s+(?:DIPUTADOS?\s+)?EN\s+CONTRA)?\s+DE\s+"
                    + _N, re.I)
# "ENMIENDA(S) PRESENTADA(S)", "ENMIENDA (S) PRESENTADA (S)" or "ENMIENDAS
# PRESENTADAS:", closed by "Proponente(s) de la enmienda: <names>" in any
# case; the names may run onto a second line and end at a quote, ".(sic)",
# a full stop at the end of a line or a blank line (actas of June and July
# 2025: the plural and capital forms were missed, so one block swallowed the
# next and took its proposer).
ENMIENDA = re.compile(r"ENMIENDAS?\s*(?:\(\s*S\s*\))?\s*PRESENTADAS?\s*(?:\(\s*S\s*\))?\s*[:.]?(?P<text>.*?)"
                      r"Proponentes?\s+de\s+la\s+enmienda\s*:\s*(?P<names>[^”\"]+?)\s*(?=[”\"]|\.\s*\(sic\)|\.[ \t]*\n|\n[ \t]*\n|$)",
                      re.S | re.I)
# A reading without the ENMIENDA(S) form (acta 254217, 3 June 2026): "Por
# Secretaría se dio lectura a la propuesta de modificación presentada por la
# diputada X.  A saber: • ... (sic)". Both patterns name their groups text
# and names.
LECTURA = re.compile(r"(?=se\s+(?:dio|procedi[óo]\s+a\s+la)\s+lectura\s+a?\s*(?:de\s+)?las?\s+propuestas?\s+de\s+"
                     r"m\s*o\s*d\s*i\s*f\s*i\s*c\s*a\s*c\s*i\s*[óo]\s*n(?:es)?\s+presentadas?\s+por\s+(?:el|la|los|las)\s+"
                     r"diputad[oa]s?\s+(?P<names>[^.:“]+?)\.\s*A\s+saber\s*:)"
                     r"se.*?A\s+saber\s*:\s*(?P<text>.+?)(?:\(sic\)|\n[ \t]*\n|$)", re.S | re.I)
BILL = re.compile(r"\b(\d{5}-\d{4}-\d{4}-(?:CD|SEN))\b")
# A single modification's words, quoted in the motion ("que dice: “...”" or
# "que dice: ‘...’"), up to the result.
# ... "que dice: “...”" ("q ue dice" as pypdf splits it), or the proposer's
# name followed straight by the quoted words ("presentada por el diputado X:
# “Artículo 251 ...”", acta 235211 votación 009, 30 July 2025).
QUOTED = re.compile(r"(?:q\s*u\s*e\s*d\s*i\s*c\s*e\s*:|:(?=\s*[“\"‘]))\s*(.+?)\s*[,:]?\s*"
                    r"(?:r\s*e\s*s\s*u\s*l\s*t\s*(?:[óo]|aron)|V\s*O\s*T\s*A\s*C\s*I\s*[ÓO]\s*N\s+N\s*O\s+V|A\s*P\s*R\s*O\s*B\s*A\s*D|R\s*E\s*C\s*H\s*A\s*Z\s*A\s*D)",
                    re.S | re.I)
# A modification the president read out himself ("leída por el diputado
# presidente"): its words are quoted inside his own statement just before
# the vote, followed by its proposer's name ("... ’. Firma el colega Sadoky
# Duarte", acta 235211 votación 010).
BY_CHAIR = re.compile(r"(?i)l\s*e\s*[ií]\s*d\s*a\s+p\s*o\s*r\s+el\s+d\s*i\s*p\s*u\s*t\s*a\s*d\s*o\s+p\s*r\s*e\s*s\s*i\s*d\s*e\s*n\s*t\s*e")
# A show-of-hands vote (2020-24 actas, when the board failed) prints no
# tally: "..., resultó: APROBADO." Its modification is often described in
# the motion itself: "la propuesta de modificación ... presentada por el
# diputado X, para agregar ... después de ‘2 a 5 años’, ‘y el matrimonio
# será nulo’, resultó" (acta 123453 votación 034, 18 November 2020).
BARE_RESULT = re.compile(r"(?i)result(?:[óo]|aron)\s*:\s*(A\s*P\s*R\s*O\s*B\s*A\s*D\s*[OA]\s*S?"
                         r"|R\s*E\s*C\s*H\s*A\s*Z\s*A\s*D\s*[OA]\s*S?)\b")
INLINE = re.compile(r"(?is)propuestas?\s+de\s+modificaci[óo]n.{0,200}?presentadas?\s+por\s+.{3,200}?,\s*"
                    r"(para\s+(?:agregar|a[ñn]adir|modificar|sustituir|suprimir|eliminar|incluir|cambiar|"
                    r"corregir|incorporar)\b.+?)\s*,?\s*result(?:[óo]|aron)\s*:")
AGAIN = re.compile(r"(?i)por\s+(segunda|tercera|cuarta|quinta)\s+vez")


def one(s):
    return " ".join((s or "").split())


def clean(text):
    """The acta's text with page markers and running headers out, lines kept."""
    out = []
    for line in PAGE_MARK.sub("\n", text or "").split("\n"):
        if not HEADER.match(line):
            out.append(line.rstrip())
    return "\n".join(out)


_MODS = re.compile(r"(?i)m\s*o\s*d\s*i\s*f\s*i\s*c\s*a\s*c\s*i")      # pypdf splits words


def fold(text):
    import unicodedata
    t = unicodedata.normalize("NFKD", text or "")
    return " ".join("".join(c for c in t if not unicodedata.combining(c)).lower().split())


def squash(text):
    """Folded with every space out: pypdf splits words at random ('Gregor ina')."""
    return re.sub(r"\s+", "", re.sub(r"^diputad[oa]s?\s+", "", fold(text)))


def blocks(text):
    """The read-out modifications in a stretch of the acta: [{text, proposer,
    names, bill_refs, group, start, end}] (start/end: offsets in the stretch)."""
    out = []
    text = text or ""
    for e in list(ENMIENDA.finditer(text)) + [r for r in LECTURA.finditer(text)
                                               if not re.search(r"(?i)enmiendas?\s*(?:\(\s*s\s*\))?\s*presentad", r.group("text"))]:
        words = one(e.group("text"))
        proposer = one(e.group("names")).rstrip(".”\" ")
        out.append({"text": words, "proposer": proposer, "names": names_of(proposer),
                    "bill_refs": sorted(set(BILL.findall(words))),
                    "group": group_of(text[max(0, e.start() - 3000):e.end()]),
                    "start": e.start(), "end": e.end()})
    return sorted(out, key=lambda b: b["start"])


_GROUP = re.compile(r"(?i)\b([a-zé]+[ée]simo(?:\s+[a-zé]+)?)\s+grupo")


def group_of(text):
    """The last 'trigésimo noveno grupo' a stretch names, squashed, or None:
    the group of resolutions a reading or a vote is about."""
    got = _GROUP.findall(re.sub(r"\s+", " ", text or ""))
    return squash(got[-1]) if got else None


_TITLE = re.compile(r"^(?:d\s*i\s*p\s*u\s*t\s*a\s*d\s*[oa]\s*s?\s+)?(?:p\s*r\s*e\s*s\s*i\s*d\s*e\s*n\s*t\s*[ea]\s+)?")


def names_of(text):
    """The squashed names in a list of proposers ('diputados A, B y C')."""
    t = _TITLE.sub("", fold(text).replace("(sic)", "").strip(" .,:"))
    parts = re.split(r",|\s+y\s+", t)
    return tuple(sorted(n for n in (squash(_TITLE.sub("", p.strip())) for p in parts) if len(n) > 5))


def _spaced(word):
    return r"\s*".join(word)


# The proposers a motion names: "presentada por el diputado presidente X",
# "propuestas por los diputados X, Y y Z, respectivamente, a los informes",
# up to what follows the names. Tolerates pypdf's broken words.
_BY = re.compile(r"(?:" + _spaced("presentad") + "|" + _spaced("propuest") + r")\s*[oa]\s*s?\s*,?\s*(?:" + _spaced("leída") + r"[^,]*,\s*)?por\s+(?:el|la|los|las)\s+"
                 + _spaced("diputad") + r"[oa]s?\s+(.+?)\s*(?:[,.:;]|\s" + _spaced("leíd") + r"|\s" + _spaced("que")
                 + r"\s+" + _spaced("dice") + r"|\s" + _spaced("result") + r"|\sa\s+los\s+informes|\sal?\s+(?:proyecto|informe)"
                 + r"|\sdel\s+proyecto|$)", re.S | re.I)


def motion_names(motion):
    """The squashed names of the proposers a vote's motion names, or ()."""
    m = _BY.search(motion or "")
    if not m:
        return ()
    rest = (motion or "")[m.start(1):]
    # A list of three or more names is "A, B y C": take the commas that
    # precede a capital up to the " y ", stopping at the first other comma.
    stop = re.search(r"(?i),\s*(?:" + _spaced("leíd") + r"|" + _spaced("respectivamente") + r"|" + _spaced("que")
                     + r"\s+" + _spaced("dice") + r"|" + _spaced("result") + r"|a\s+los\s+informes)|\s" + _spaced("leíd")
                     + r"|\s" + _spaced("que") + r"\s+" + _spaced("dice") + r"|\s" + _spaced("result")
                     + r"|\sa\s+los\s+informes|\sal?\s+(?:proyecto|informe)|\sdel\s+proyecto|[.:;]", rest)
    seg = rest[:stop.start()] if stop else rest[:300]
    return names_of(seg)


_PUNTO = re.compile(r"(?m)^\s*PUNTO\s+NO\.?\s*\d")
AL_REVES = re.compile(r"(?i)al\s+rev[ée]s|en\s+orden\s+inverso")


def chair_reading(stretch, motion):
    """The words the president read out for a modification, from his own
    statement in the stretch before the vote, or None. The reading is the
    last quoted passage before a mention of the proposer (first two words of
    a name the motion gives); it starts at his statement's opening quote."""
    m = _BY.search(motion or "")
    if not m:
        return None
    parts = [p.split() for p in re.split(r",|\s+y\s+", _TITLE.sub("", fold(m.group(1))))]
    keys = [squash(" ".join(p[:2])) for p in parts if len(p) >= 2]
    if not keys:
        return None
    hits = [i for i in (_squashed_find(stretch, k) for k in keys) if i is not None]
    if not hits:
        return None
    end = stretch.rfind("’", 0, min(hits))
    if end < 0:
        return None
    start = stretch.rfind("“", 0, end)
    words = one(stretch[start + 1 if start >= 0 else max(0, end - 6000):end])
    return words[-6000:].strip(" ‘’“”\"") or None


def _squashed_find(text, key):
    """Where the squashed key last starts in the text, or None."""
    chars = [(i, fold(c)) for i, c in enumerate(text) if not c.isspace()]
    joined = "".join(c for _, c in chars)
    j = joined.rfind(key)
    if j < 0:
        return None
    pos = 0
    for i, c in chars:                  # fold() keeps one character per letter
        if pos >= j:
            return i
        pos += len(c)
    return None


def result_of(word):
    """APROBADA(S), RECHAZADO(S)... or VOTACIÓN NO VÁLIDA, with pypdf's breaks out."""
    w = re.sub(r"\s+", "", word.upper())
    return "VOTACIÓN NO VÁLIDA" if w.startswith("VOTACI") else w


def _pick(cands, body, until):
    """One reading among several by the same proposers: the earliest not yet
    voted, or the latest when the president put them "al revés" (acta
    234209, 18 July 2025: seven modifications read, voted last first)."""
    if len(cands) > 1 and AL_REVES.search(body[cands[0]["start"]:until]):
        return cands[-1]
    return cands[0]


def votes(text):
    """Every vote in the acta's body, in order: {number, motion, result, yes,
    no, present, amendments: [{text, proposer, bill_refs}], quoted}.

    A vote's modifications, in order of preference:
      * a group of resolutions' vote ("... al trigésimo quinto grupo"): every
        reading for that group by the proposers the motion names;
      * a motion that names its proposers: the reading by exactly those
        proposers not yet voted (a list read out together and voted one by
        one, in any order), else, for "X, Y y Z" read one by one, theirs;
      * otherwise the readings between the previous vote and this one."""
    body = clean(text)
    heads = list(HEAD.finditer(body))
    every = blocks(body)
    used = set()
    out, prev_end = [], 0
    for i, h in enumerate(heads):
        nxt = heads[i + 1].start() if i + 1 < len(heads) else len(body)
        seg = body[h.end():nxt]
        r = RESULT.search(seg) or BARE_RESULT.search(seg[:3000])
        motion = seg[:r.end()] if r else seg[:1500]
        before = [b for b in every if b["end"] <= h.start()]
        preamble = [b for b in before if b["start"] >= prev_end]
        named = motion_names(seg[:900]) if _MODS.search(seg[:600]) else ()
        grp = group_of(seg[:900]) if named else None
        amend = []
        if grp:
            amend = [b for b in before if b["group"] == grp and set(b["names"]) <= set(named)]
        elif named:
            punto = [m.start() for m in _PUNTO.finditer(body, 0, h.start())]
            scope = [b for b in before if not punto or b["start"] >= punto[-1]] or before
            exact = [b for b in scope if b["names"] == named and b["start"] not in used]
            if exact:
                amend = [_pick(exact, body, h.start())]
            elif len(named) > 1:
                amend = [b for b in preamble if b["names"] and set(b["names"]) <= set(named)]
                if not amend:
                    seen = {}
                    for b in scope:
                        if len(b["names"]) == 1 and b["names"][0] in named:
                            seen[b["names"][0]] = b         # the latest reading of each
                    amend = [seen[n] for n in named if n in seen]
        else:
            amend = preamble
        used.update(b["start"] for b in amend)
        yes = no = present = None
        if r:
            c = COUNTS.search(r.group(0))
            if c:
                num = lambda g: int(re.sub(r"\s", "", g)) if g else 0      # noqa: E731
                yes, no, present = num(c.group(1)), num(c.group(2)), num(c.group(3))
        q = QUOTED.search(motion)
        quoted = one(q.group(1)).strip("“”\"‘’' ") if q else None
        if not amend and not quoted and out and AGAIN.search(motion):
            # A vote taken again after a void one ("por segunda vez"): the
            # same modifications, read out once before the first attempt.
            out_amend, quoted = out[-1]["amendments"], out[-1]["quoted"]
            amend = [dict(a, start=None) for a in out_amend] if out_amend else []
        if not amend and not quoted and r and r.re is BARE_RESULT:
            m = INLINE.search(motion)
            quoted = one(m.group(1)) if m else None
        if not amend and not quoted and BY_CHAIR.search(motion):
            quoted = chair_reading(body[prev_end:h.start()], motion)
        out.append({"number": h.group(1), "motion": one(motion), "result": result_of(r.group(1)) if r else None,
                    "yes": yes, "no": no, "present": present,
                    "amendments": [{k: a[k] for k in ("text", "proposer", "bill_refs")} for a in amend],
                    "quoted": quoted})
        prev_end = h.end() + (r.end() if r else 0)
    return out


# The acta and the SIL can differ by a vote or two on the same numbered
# vote (17 November 2026: cd/19822 104-0 vs 102-0, cd/19421 96-1 vs 95-2, a
# member's vote recorded by voice after the board closed). The vote number
# links the two; the tally only guards against the wrong vote, which is never
# that close.
TALLY_SLACK = 2


def close_tally(v, row):
    return (abs(v["yes"] - row["yes"]) <= TALLY_SLACK
            and abs((v["no"] or 0) - (row.get("no") or 0)) <= TALLY_SLACK)


def acta_doc(listing):
    """The acta's documento id from a session's document list, or None. An
    older session may list only its "Minuta acta 11" / "Minuta sesión 16"
    (sessions 133354, 132174): the minute is the acta then."""
    docs = (listing or {}).get("results") or []
    for d in docs:
        if str(d.get("documento") or "").lower().startswith("acta"):
            return d.get("id")
    for d in docs:
        if str(d.get("documento") or "").lower().startswith("minuta"):
            return d.get("id")
    return None


def pdf_pages_text(data):
    import logging
    import pypdf
    logging.getLogger("pypdf").setLevel(logging.CRITICAL)
    reader = pypdf.PdfReader(io.BytesIO(data))
    return "\n".join("[[page {0}]]\n{1}".format(i + 1, p.extract_text() or "")
                     for i, p in enumerate(reader.pages))


def texts_for(vote, acta_id):
    url = DOC_URL.format(acta_id)
    out = []
    if vote["quoted"]:
        out.append(amendtext.entry("modificación (votación {0})".format(vote["number"]), "modificacion",
                                   "do-acta:{0}#{1}".format(acta_id, vote["number"]), url,
                                   vote["quoted"], vote["quoted"]))
    for i, a in enumerate(vote["amendments"], 1):
        label = "enmienda de {0}".format(a["proposer"]) + (
            " a " + ", ".join(a["bill_refs"]) if a["bill_refs"] else "")
        out.append(amendtext.entry(label, "enmienda", "do-acta:{0}#{1}/{2}".format(acta_id, vote["number"], i),
                                   url, a["text"], a["text"]))
    return out


class DominicanReader(amendtext.Reader):
    cc, table, key_col = "do", "do_divisions", "division_key"

    def __init__(self, client):
        self.client = client
        self._tax = None
        self._actas = {}

    def taxonomy(self):
        if self._tax is None:
            from src import courts
            from src import filter as filt
            tax = courts.load_taxonomy("do") or filt.Taxonomy(version="none", terms={}, exclusions=set())
            self._tax = (tax, courts.empty_watchlist(), None)
        return self._tax

    def candidates(self, conn):
        out = []
        for r in conn.execute("SELECT d.division_key, d.session_id, d.number, d.date, d.motion, "
                              "d.yes, d.no, d.areas, s.period FROM do_divisions d "
                              "LEFT JOIN do_sessions s ON s.session_id = d.session_id "
                              "WHERE d.motion LIKE '%modificaci%' "
                              "ORDER BY d.date DESC, d.division_key DESC"):
            d = dict(zip(("key", "session_id", "number", "date", "motion", "yes", "no", "areas",
                          "period"), r))
            if not CANDIDATE.search(d["motion"] or "") or SENATE.search(d["motion"] or "") \
                    or AGENDA.search(d["motion"] or ""):
                continue
            d["title"] = one(d["motion"])[:200]
            out.append(d)
        return out

    def refs(self, row):
        if not row.get("session_id") or not row.get("number"):
            return []
        return ["sesion {0}".format(row["session_id"]), "votación {0}".format(row["number"])]

    def _acta(self, session_id, period=None):
        if session_id in self._actas:
            return self._actas[session_id]
        listing = self.client.get_json(DOCS.format(session_id, PERIOD_IDS.get(period, DEFAULT_PERIOD_ID)),
                                       FEED, "sesion-docs-{0}".format(session_id))
        doc = acta_doc(listing)
        got = (None, None)
        if doc:
            data = self.client.get_bytes(DOC_URL.format(doc), FEED, "acta-{0}".format(doc), archive=False)
            if not data or data[:5] != b"%PDF-":
                raise ValueError("acta {0} is not a PDF".format(doc))
            got = (doc, pdf_pages_text(data))
        self._actas[session_id] = got
        return got

    def fetch(self, row, refs):
        try:
            doc, text = self._acta(row["session_id"], row.get("period"))
        except Exception as exc:                        # noqa: BLE001
            return amendtext.unreadable(refs, "{0}: {1}".format(type(exc).__name__, str(exc)[:160]))
        if not doc:
            return amendtext.unreadable(refs, "no acta published yet for session {0}".format(row["session_id"]))
        refs = refs + ["acta {0}".format(doc)]
        found = [v for v in votes(text) if v["number"] == str(row["number"])]
        if len(found) != 1:
            return amendtext.unreadable(refs, "acta {0} heads {1} vote(s) numbered {2}".format(
                doc, len(found), row["number"]))
        v = found[0]
        if v["yes"] is not None and row.get("yes") is not None and not close_tally(v, row):
            return amendtext.unreadable(refs, "acta {0} votación {1} prints {2}-{3}, the SIL {4}-{5}".format(
                doc, row["number"], v["yes"], v["no"], row["yes"], row["no"]))
        texts = texts_for(v, doc)
        if not texts:
            return amendtext.unreadable(refs, "acta {0} votación {1}: no modification text before it".format(
                doc, row["number"]))
        return amendtext.Lookup("ok", refs=refs, texts=texts)

    def apply(self, conn, row, result):
        changed = amendtext.apply_columns(conn, "do_divisions", "division_key", row["key"], result)
        return amendtext.apply_columns(conn, "do_divisions", "division_key", row["key"], result,
                                       areas_col="own_areas", terms_col=None, tier_col=None) or changed


def make_reader(client):
    return DominicanReader(client)
