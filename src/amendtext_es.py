"""Spain (Congreso): the enmiendas a plenary vote names (16 October 2026).

src/amendtext.py is the design; this is the Congreso's source and identifiers.
The XV legislature has been dissolved, so this reads the votes already stored;
the weekly finds nothing new until a new Congreso sits.

THE GAP. A vote on a bill's amendments is recorded as "Enmiendas presentadas
por el Grupo Parlamentario Popular en el Congreso. Enmiendas 25, 26 y 30."
under the bill's title: 445 such votes on 32 initiatives (store sha
12dfcd342515). The bill lends its areas; what the amendments say does not.

THE SOURCE. The Boletín Oficial de las Cortes Generales, Congreso series, as
the Congreso publishes it (www.congreso.es/public_oficiales/L15/CONG/BOCG/,
robots.txt allows these paths): every publication of an initiative is
numbered from its first, BOCG-15-B-84-1, -2, -3 ..., and one or more of them
is "ENMIENDAS E ÍNDICE DE ENMIENDAS AL ARTICULADO", where each amendment is
printed under "ENMIENDA NÚM. 25" with its group, the precept, the text
proposed and its JUSTIFICACIÓN. The PDFs carry a text layer.

THE LINK, by the Congreso's own identifiers: the initiative the vote was
recorded under (es_divisions.initiative_key) -> its first BOCG publication
(es_initiatives.bocg, read by tools/es_rollcalls.py) -> the same series and
number's later publications, read in turn until one is missing (at most
MAX_PUBLICATIONS) -> the amendments publications among them -> the amendment
numbers the vote names. Each number must be printed exactly once, by the group
the vote names; otherwise the vote is a gap.

Known unreadable shapes, said so up front: "Resto de las enmiendas" (the
group's amendments not voted separately: the vote names no numbers), a
"Votación en bloque", the Senate's amendments ("Enmienda al Preámbulo, parte
IV": numbered by precept in the Senate's message, not here), and amendments to
the whole bill (enmiendas a la totalidad, whose text is a whole alternative
bill). They are not candidates.

THE PURPOSE for the ledger gate: the text proposed (its opening) and the
JUSTIFICACIÓN's opening, the group's own statement of what the amendment is
for. The rest of a long replacement text is body.
"""

from __future__ import annotations

import os
import re

from src import amendtext, filter as filt

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FEED = "es-amendment-text"
MAX_PUBLICATIONS = 40
PURPOSE_TEXT = 350
PURPOSE_JUSTIFICATION = 300

_VOTE = re.compile(r"^Enmiendas?\s+(?:(?:presentadas?|al articulado)\s+)?(?:por\s+)?(?:(?:el|del?)\s+)?"
                   r"(?P<group>Grupo Parlamentario.+?)\.?\s+Enmiendas?\s+(?:números?\s+|núms?\.\s*)?"
                   r"(?P<nums>\d+(?:\s*(?:,|y|a)\s*\d+)*)"
                   # "Enmienda 3292 presentada por el Grupo Parlamentario Plural (Sr. Rego Candamil)."
                   r"(?:\s+presentadas?\s+por\s+(?:el\s+)?Grupo\s+Parlamentario[^.]*?(?:\([^)]*\))?)?\s*\.?\s*$", re.I)
MAX_RANGE = 60                  # "Enmiendas 102 a 104": a wider span is a misreading, not a range
# A publication printed in parts names its files "-C1", "-C2": BOCG-14-B-28-1-C1.PDF
# is the first publication of 122/000003 (its record page, 22 December 2026).
_BOCG = re.compile(r"/public_oficiales/L(?P<leg>\d+)/CONG/BOCG/(?P<ser>[A-Z])/BOCG-(?P=leg)-(?P=ser)-(?P<num>\d+)-"
                   r"(?P<pub>\d+)(?P<part>-C\d+)?\.PDF", re.I)
# The X legislature's first years name the files the old way: B_002-01.PDF is
# BOCG-10-B-2-1 (seen on 122/000002's record page, 20 December 2026).
_BOCG_OLD = re.compile(r"/public_oficiales/L(?P<leg>\d+)/CONG/BOCG/(?P<ser>[A-Z])/(?P=ser)_(?P<num>\d+)-(?P<pub>\d+)\.PDF",
                       re.I)


def bocg_base(url):
    """The URL template of an initiative's BOCG publications, '{0}' standing
    for the publication's number (1, 2, 3 ...), from any one of them; None."""
    m = _BOCG.search(url or "")
    if m:
        return "https://www.congreso.es/public_oficiales/L{0}/CONG/BOCG/{1}/BOCG-{0}-{1}-{2}-{{0}}.PDF".format(
            m.group("leg"), m.group("ser").upper(), m.group("num"))
    m = _BOCG_OLD.search(url or "")
    if m:
        return "https://www.congreso.es/public_oficiales/L{0}/CONG/BOCG/{1}/{1}_{2}-{{0:02d}}.PDF".format(
            m.group("leg"), m.group("ser").upper(), m.group("num"))
    return None


def first_pub(url):
    """The URL of an initiative's first publication, from any one of its
    publications: the given one itself when it is the first (as listed, so a
    "-C1" part keeps its name), else the template's number 1; None."""
    base = bocg_base(url)
    if not base:
        return None
    m = _BOCG.search(url) or _BOCG_OLD.search(url)
    if int(m.group("pub")) == 1:
        return "https://www.congreso.es" + url[m.start():m.end()]
    return base.format(1)


def _part(url):
    """The "-C1" of a publication printed in parts, else ''."""
    m = _BOCG.search(url or "")
    return (m.group("part") or "") if m else ""


_ENMIENDA = re.compile(r"ENMIENDA\s+N[ÚU]M\.\s*(?P<n>\d+)\b")
_HEADER = re.compile(r"BOLETÍN OFICIAL DE LAS CORTES GENERALES\s*\n?CONGRESO DE LOS DIPUTADOS\s*\n?Serie [A-Z] "
                     r"Núm\. [\d-]+ [^\n]*\n?cve: BOCG-[\w-]+\s*|=====PAGE\s*", re.I)


def refs_of(row):
    """[initiative key, group, '25', '26', ...] for a vote naming amendment numbers, else []."""
    sub = " ".join((row.get("subgroup") or "").split())
    m = _VOTE.match(sub)
    if not m or not row.get("initiative_key"):
        return []
    nums = []
    for part in re.split(r"\s*(?:,|\by\b)\s*", m.group("nums")):
        span = re.match(r"^(\d+)\s*a\s*(\d+)$", part.strip())
        if span:
            lo, hi = int(span.group(1)), int(span.group(2))
            if not 0 < hi - lo <= MAX_RANGE:
                return []
            nums += [str(n) for n in range(lo, hi + 1)]
        elif part.strip().isdigit():
            nums.append(str(int(part)))
    return [row["initiative_key"], m.group("group").strip()] + nums


def split_amendments(text):
    """{number: block} of an amendments publication, page furniture removed."""
    text = _HEADER.sub("\n", text or "")
    marks = list(_ENMIENDA.finditer(text))
    out = {}
    for i, m in enumerate(marks):
        end = marks[i + 1].start() if i + 1 < len(marks) else len(text)
        out.setdefault(m.group("n"), []).append(text[m.start():end].strip())
    return out


def _fold(s):
    import unicodedata
    t = unicodedata.normalize("NFKD", s or "")
    return " ".join("".join(c for c in t if not unicodedata.combining(c)).lower().split())


def purpose_of(block):
    t = " ".join((block or "").split())
    prop = re.search(r"Texto que se propone\s*:?\s*(.*?)(?:JUSTIFICACI[ÓO]N|$)", t, re.I)
    just = re.search(r"JUSTIFICACI[ÓO]N\s*:?\s*(.*)$", t, re.I)
    return " ".join(x for x in ((prop.group(1)[:PURPOSE_TEXT] if prop else ""),
                                (just.group(1)[:PURPOSE_JUSTIFICATION] if just else "")) if x)


# -- any legislature, and the motions (20 December 2026) -----------------------------------
#
# The store's es_initiatives holds the XV legislature's legislative initiatives
# only; the X, XII and XIV votes the judge held UNCLEAR for want of text name
# initiatives it never read, and the motions (162 proposiciones no de ley, 173
# mociones) are not legislative initiatives at all. Both are reached through the
# initiative's own record page (the iniciativas portlet, mostrarDetalle, as
# src/pq_answers_es.py reads it; probed 20 December 2026 from the laptop): its
# "Boletines" list names every BOCG publication with its number, date, page
# and label ("BOCG. Congreso de los Diputados Núm. D-569 de 17/07/2026 Pág.: 10
# <br />Iniciativa", "Núm. A-105-2 de 04/11/2014 ... Enmiendas e índice de
# enmiendas al articulado"). A legislative initiative's first publication (A-
# or B-N-1) is its BOCG link, and its amendments are read as for the XV.
#
# A motion's Serie D issue prints many items, each opening with its expediente
# ALONE ON ITS LINE ("162/000814"; the sumario prints it with its title on the
# same line, and an amendment may cite another expediente inside a sentence),
# and running to the next such line. The item carries the motion as tabled
# ("«El Congreso de los Diputados insta al Gobierno a: 1. ... 2. ...»"), the
# amendments ("A la Mesa ... presenta la siguiente enmienda ..."), and the
# Pleno's outcome ("El Pleno ... rechazó", or "aprobó ... con el siguiente
# texto"). A point voted separately is the n-th numbered paragraph of the
# operative text: of the text approved when one is printed, else of the
# motion as tabled. A point that cannot be found is a gap, never guessed.

BIG_PDF_MB = 600                # a budget bill's BOCG holds streams past pypdf's 75 MB cap
ISSUE_CACHE = 12                # Serie D issues kept in memory (a vote's issues are read together)
MAX_MOTION_ISSUES = 4
_LEGISLATIVE = ("(d.initiative_key LIKE '%/121/%' OR d.initiative_key LIKE '%/122/%' "
                "OR d.initiative_key LIKE '%/123/%' OR d.initiative_key LIKE '%/124/%' "
                "OR d.initiative_key LIKE '%/125/%')")
_ROMAN = ((10, "X"), (9, "IX"), (5, "V"), (4, "IV"), (1, "I"))
_BULLETIN = re.compile(r"N[úu]m\.\s*(?P<number>[A-Z]-[\d-]*\d)\s+de\s+(?P<date>\d{1,2}/\d{1,2}/\d{4})"
                       r"(?:\s*P[áa]g\.?\s*:?\s*(?P<page>\d+))?\s*(?:<br\s*/?>)?(?P<label>.*?)</div>", re.S | re.I)
_ITEM_HEAD = re.compile(r"(?m)^[ \t]*(\d{3}/\d{6})[ \t]*$")
_AMENDMENTS = re.compile(r"A la Mesa(?:(?!A la Mesa|Palacio del Congreso)[^«]){0,600}?siguientes?\s+enmiendas?", re.I)
_POINTS = re.compile(r"(?:\bpunto|\bpuntos)\s+(\d+(?:\s*(?:,|\by\b)\s*\d+)*)", re.I)


def roman(n):
    n, out = int(n), ""
    for v, r in _ROMAN:
        while n >= v:
            out, n = out + r, n - v
    return out


def split_key(initiative_key):
    """(legislature, expediente) from '10/173/000124', or (None, None)."""
    m = re.match(r"^(\d+)/(\d{3}/\d{6})$", initiative_key or "")
    return (int(m.group(1)), m.group(2)) if m else (None, None)


def legislative(initiative_key):
    return bool(re.match(r"^\d+/12[1-5]/\d{6}$", initiative_key or ""))


def bulletins(page):
    """[{number, date, page, label, url}] of a record page's Boletines (the
    Congreso's own; the Senate's entries carry no 'Núm. X-' and are left out)."""
    from src.pq_answers_es import _abs, _section, _text, iso
    out = []
    for li in re.findall(r"<li>(.*?)</li>", _section(page or "", "Boletines"), re.S):
        head = _BULLETIN.search(li)
        if not head:
            continue
        pdf = re.search(r'href="([^"]+\.PDF(?:#page=\d+)?)"', li, re.I)
        out.append({"number": head.group("number"), "date": iso(head.group("date")),
                    "page": int(head.group("page")) if head.group("page") else None,
                    "label": _text(head.group("label")), "url": _abs(pdf.group(1)) if pdf else None})
    return out


def motion_refs(row):
    """[initiative key, 'points' | 'whole', n ...] for a motion vote; [] for a
    sub-vote this reader cannot name (an amendment, 'el resto')."""
    if not split_key(row.get("initiative_key"))[0]:
        return []
    sub = " ".join((row.get("subgroup") or "").split())
    if not sub:
        return [row["initiative_key"], "whole"]
    if re.search(r"separada\s+por\s+puntos", sub, re.I):
        m = _POINTS.search(sub)
        if not m or re.search(r"\bresto\b", sub, re.I):
            return []
        nums = [str(int(x)) for x in re.split(r"\s*(?:,|\by\b)\s*", m.group(1)) if x.strip().isdigit()]
        return [row["initiative_key"], "points"] + nums
    return []


def _clean_d(text):
    """A Serie D text without its running heads and page marks."""
    t = re.sub(r"BOLET[ÍI]N OFICIAL DE LAS CORTES GENERALES\s*CONGRESO DE LOS DIPUTADOS\s*Serie D\s+N[úu]m\.\s*\d+"
               r"[^\n]*\n?", "\n", text or "", flags=re.I)
    t = re.sub(r"cve:\s*BOCG-[\w-]+", "\n", t)
    return re.sub(r"=====PAGE", "\n", t)


def motion_items(text, expediente):
    """Every item of a Serie D issue headed by `expediente` alone on its line,
    each to the next such heading, in order. One issue can print a motion
    more than once and differently: D-660 (2015) prints 162/001208's
    amendments and then the text the Pleno approved."""
    t = _clean_d(text)
    heads = list(_ITEM_HEAD.finditer(t))
    out = []
    for i, m in enumerate(heads):
        if m.group(1) == expediente:
            end = heads[i + 1].start() if i + 1 < len(heads) else len(t)
            out.append(t[m.end():end].strip())
    return out


def motion_item(text, expediente):
    """The first item of a Serie D issue headed by `expediente`, or None."""
    got = motion_items(text, expediente)
    return got[0] if got else None


_APPROVED_TEXT = re.compile(r"(?:ha\s+acordado\s+lo\s+siguiente|aprob[óo][^«]{0,300}?siguiente\s+texto)[^«]{0,160}«", re.I)
_OPENS = re.compile(r"«(?=[^«»]{0,240}?\b(?:el|del)\s+Congreso\s+de\s+los\s+Diputados)", re.I)
# "presenta la siguiente Moción ..., por la que se insta a este Gobierno a que ...: «1. ..." (Amaiur, 2015)
_LEAD_IN = re.compile(r"presenta\s+la\s+siguiente\s+Moci[óo]n[^«]{0,400}?\binsta\b[^«]{0,300}?:\s*«", re.I)
_MOCION_QUOTE = re.compile(r"\bMoci[óo]n\.\s*«")
_POR_TODO = re.compile(r"«(?=\s*Por\s+todo\s+ello[^«»]{0,160}?\b(?:insta|acuerda|manifiesta|reconoce|exige)\b)", re.I)
_UNQUOTED = re.compile(r"(?m)^[ \t]*El Congreso de los Diputados\s+(?:insta|acuerda|manifiesta|reconoce|exige|"
                       r"declara|rechaza|condena|muestra|expresa)\b")
_ORDINALS = ("Primero", "Segundo", "Tercero", "Cuarto", "Quinto", "Sexto", "Séptimo", "Octavo", "Noveno",
             "Décimo", "Undécimo", "Duodécimo")
_DASH = re.compile(r"(?:^|(?<=[:.;»”\"])\s*)[—–-]\s*(?=[A-ZÁÉÍÓÚÑ«“\"])")


def approved(item):
    t = " ".join((item or "").split())
    return bool(re.search(r"\baprob[óo]\b.{0,400}?(?:siguiente\s+texto|con\s+modificaciones|en\s+sus\s+propios\s+t[ée]rminos)",
                          t, re.I) or re.search(r"ha\s+acordado\s+lo\s+siguiente", t, re.I))


def _quoted(t, start):
    """The text from the « at `start` to the » that closes it (quotes inside,
    a «género», are skipped by counting), or to the end."""
    depth = 0
    for i in range(start, len(t)):
        if t[i] == "«":
            depth += 1
        elif t[i] == "»":
            depth -= 1
            if depth == 0:
                return t[start + 1:i].strip()
    return t[start + 1:].strip()


def operative_text(item, tabled=False):
    """The operative part, or None: the text the Pleno approved where the
    outcome prints it ('ha acordado lo siguiente: «...»', before or after the
    amendments), else the first «... el Congreso de los Diputados ...» before
    any amendment (never an amendment's own), up to its closing »."""
    t = " ".join((item or "").split())
    ap = None if tabled else _APPROVED_TEXT.search(t)
    if ap:
        return _quoted(t, ap.end() - 1) or None
    am = _AMENDMENTS.search(t)
    stop = am.start() if am else len(t)
    m = (_MOCION_QUOTE.search(t, 0, stop) or _OPENS.search(t, 0, stop) or _POR_TODO.search(t, 0, stop)
         or _LEAD_IN.search(t, 0, stop))
    if m:
        return _quoted(t, m.end() - 1) or None
    # unquoted: "El Congreso de los Diputados insta ..." opening a line, to the
    # amendments or the signature (Coalición Canaria, 14/173/000088)
    raw = item or ""
    ram = _AMENDMENTS.search(" ".join(raw.split()))
    u = _UNQUOTED.search(raw)
    if not u:
        return None
    body = " ".join(raw[u.start():].split())
    if ram:
        body = body[:max(0, len(body) - (len(" ".join(raw.split())) - ram.start()))]
    sig = re.search(r"Palacio del Congreso de los Diputados,", body)
    body = body[:sig.start()] if sig else body
    return body.strip() or None


def points(operative):
    """{n: text} of the numbered paragraphs 1, 2, 3 ... of an operative text,
    found in order (an 'artículo 150.2' or a date inside a point is not a new
    point: only the next number in sequence, after a sentence end or a colon,
    opens one). A motion set out in dashes ('— Acuerda ...') has its dashes
    counted 1, 2, 3 ... as the Pleno numbers them for separate votes."""
    t = operative or ""
    out, pos, n, starts = {}, 0, 1, []
    while True:
        m = re.compile(r"(?:^|(?<=[:.;»”\"])\s*|\s)" + str(n) + r"\.\s+(?=[A-ZÁÉÍÓÚÑ«“\"]|\[…\]|\[\.\.\.\])").search(t, pos)
        if not m:
            break
        starts.append((n, m.start(), m.end()))
        pos, n = m.end(), n + 1
    if not starts:                                   # "Primero. ... Segundo. ..."
        for k, word in enumerate(_ORDINALS, 1):
            m = re.compile(r"(?:^|(?<=[:.;»”\"])\s*|\s)" + word + r"[.:]\s+(?=[A-ZÁÉÍÓÚÑ«“\"])").search(t, pos)
            if not m:
                break
            starts.append((k, m.start(), m.end()))
            pos = m.end()
    if not starts:
        starts = [(k, m.start(), m.end()) for k, m in enumerate(_DASH.finditer(t), 1)]
    for i, (k, _s, e) in enumerate(starts):
        end = starts[i + 1][1] if i + 1 < len(starts) else len(t)
        out[k] = t[e:end].strip()
    return out


def amendments_part(item):
    """The amendments printed with a motion: from the first 'A la Mesa' after
    the outcome or the motion, each 'presenta la siguiente enmienda'; '' if none."""
    t = " ".join((item or "").split())
    m = _AMENDMENTS.search(t)
    return t[m.start():].strip() if m else ""



class SpainReader(amendtext.Reader):
    cc, table, key_col = "es", "es_divisions", "division_key"

    def __init__(self, client):
        self.client = client
        self._tax = None
        self._pubs = {}
        self._records = {}
        self._issues = {}
        self._vols = {}
        # the budget volumes' OCR cache: only where set (the Mini's backfill)
        self.ocr_dir = os.environ.get("ES_PGE_OCR_DIR") or None

    def taxonomy(self):
        if self._tax is None:
            import importlib.util
            spec = importlib.util.spec_from_file_location("es_rollcalls_for_amendtext",
                                                          os.path.join(ROOT, "tools", "es_rollcalls.py"))
            es = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(es)
            tax = es.load_taxonomy() or filt.Taxonomy(version="none", terms={}, exclusions=set())
            self._tax = (tax, es.empty_watchlist(), None)
        return self._tax

    def candidates(self, conn):
        out = self._amendment_candidates(conn)
        seen = {r["key"] for r in out}
        out += [r for r in self._initiative_candidates(conn) if r["key"] not in seen]
        seen = {r["key"] for r in out}
        out += [r for r in self._motion_candidates(conn) if r["key"] not in seen]
        return out

    def _motion_candidates(self, conn):
        """THE MOTIONS (20 December 2026: Chris, "work on scoring them"). A
        proposición no de ley (162) or a moción consecuencia de interpelación
        (173) put to the Pleno whole or point by point ("Votación separada por
        puntos. Punto 3.") was offered to the judge by its title alone. Its
        text is in the BOCG Serie D issues its record page lists."""
        rows = conn.execute(
            "SELECT d.division_key, d.date, d.title, d.subgroup, d.areas, d.initiative_key, d.legislature "
            "FROM es_divisions d WHERE d.initiative_key LIKE '%/162/%' OR d.initiative_key LIKE '%/173/%' "
            "ORDER BY d.date DESC, d.division_key DESC")
        out = []
        for r in rows:
            d = dict(zip(("key", "date", "bill", "subgroup", "areas", "initiative_key", "legislature"), r))
            d["title"] = "{0} {1}".format(d["bill"] or "", d["subgroup"] or "").strip()
            d["motion"] = True
            out.append(d)
        return out

    def _initiative_candidates(self, conn):
        """THE INITIATIVE ITSELF (23 October 2026: Chris, 'Do whatever else is
        possible for parity'). A vote on a bill as a whole (its toma en
        consideración, the totality debate on the bill itself, the dictamen, the
        votación de conjunto) put the initiative, and the judge saw only its
        title. Its text is its first BOCG publication (es_initiatives.bocg,
        BOCG-15-B-148-1: the proposición as presented, Exposición de motivos and
        articulado), linked by the vote's initiative_key alone."""
        rows = conn.execute(
            "SELECT d.division_key, d.date, d.title, d.subgroup, d.areas, d.initiative_key, i.bocg "
            "FROM es_divisions d LEFT JOIN es_initiatives i USING (initiative_key) "
            "WHERE (i.bocg IS NOT NULL OR (i.initiative_key IS NULL AND " + _LEGISLATIVE + ")) "
            "AND (COALESCE(TRIM(d.subgroup), '') = '' "
            "OR d.subgroup LIKE 'Votación del dictamen%' OR d.subgroup LIKE 'Votación de conjunto%' "
            "OR d.subgroup LIKE 'Votación final%') ORDER BY d.date DESC, d.division_key DESC")
        out = []
        for r in rows:
            d = dict(zip(("key", "date", "bill", "subgroup", "areas", "initiative_key", "bocg"), r))
            d["title"] = "{0} {1}".format(d["bill"] or "", d["subgroup"] or "").strip()
            d["whole"] = True
            out.append(d)
        return out

    def _amendment_candidates(self, conn):
        rows = conn.execute(
            "SELECT d.division_key, d.date, d.title, d.subgroup, d.areas, d.initiative_key, i.bocg "
            "FROM es_divisions d LEFT JOIN es_initiatives i USING (initiative_key) "
            "WHERE d.subgroup LIKE 'Enmienda%' ORDER BY d.date DESC, d.division_key DESC")
        out = []
        for r in rows:
            d = dict(zip(("key", "date", "bill", "subgroup", "areas", "initiative_key", "bocg"), r))
            d["title"] = "{0} {1}".format(d["bill"] or "", d["subgroup"] or "").strip()
            out.append(d)
        return out

    def refs(self, row):
        if row.get("motion"):
            return motion_refs(row)
        if row.get("whole"):
            if bocg_base(row.get("bocg")) or legislative(row.get("initiative_key")):
                return [row["initiative_key"], "the initiative's text"]
            return []
        return refs_of(row)

    # -- the initiative's record page (any legislature) ----------------------------------

    def _record(self, initiative_key):
        """The Boletines of an initiative's record page on www.congreso.es
        (src/pq_answers_es.record_url; asked through the guard), cached for the run."""
        if initiative_key in self._records:
            return self._records[initiative_key]
        leg, exp = split_key(initiative_key)
        if not leg:
            raise ValueError("not an initiative key: {0}".format(initiative_key))
        from src.pq_answers_es import record_url
        page = self.client.get_text(record_url(roman(leg), exp), FEED,
                                    "record-{0}-{1}".format(leg, exp.replace("/", "-")))
        # the Congreso's maintenance page answers 200 for every record page (22
        # December 2026, ~22:00Z): an outage, never "no publication"
        if re.search(r"no\s+est[áa]\s+disponible\s+por\s+razones\s+de\s+mantenimiento", page or "", re.I):
            raise RuntimeError("www.congreso.es is down for maintenance")
        got = bulletins(page)
        self._records[initiative_key] = got
        return got

    def _bocg(self, row):
        """The initiative's first BOCG publication: the stored one (XV), else
        the record page's Congreso Serie A or B publication numbered -1."""
        if bocg_base(row.get("bocg")):
            return row["bocg"]
        if not row.get("initiative_key"):
            return None
        for b in self._record(row["initiative_key"]):
            if re.match(r"^[AB]-\d+-1$", b["number"]) and bocg_base(b.get("url")):
                return b["url"]
        return self._guessed_bocg(row["initiative_key"])

    def _guessed_bocg(self, initiative_key):
        """A Government bill (121) whose record page lists no first publication:
        Serie A numbers it as the expediente from the X legislature on, so the
        A-N-1 file is asked for and kept only if it prints that expediente (a
        Serie B number never follows the expediente and is not guessed)."""
        leg, exp = split_key(initiative_key)
        if not leg or leg < 10 or not exp.startswith("121/"):
            return None
        url = "https://www.congreso.es/public_oficiales/L{0}/CONG/BOCG/A/BOCG-{0}-A-{1}-1.PDF".format(
            leg, int(exp.split("/")[1]))
        if url not in self._pubs:
            from src.prov_fetch import pdf_text
            try:
                raw = self.client.get_bytes(url, FEED, "bocg-{0}".format(url.rsplit("/", 1)[-1]), archive=False)
            except Exception as exc:                    # noqa: BLE001
                if "404" in str(exc):
                    raw = b""
                else:
                    raise
            self._pubs[url] = pdf_text(raw, limit_mb=BIG_PDF_MB) if raw[:5] == b"%PDF-" else ""
        return url if exp in (self._pubs[url] or "") else None

    # -- the motions ---------------------------------------------------------------------

    def _serie_d(self, url):
        """The text of a Serie D issue, kept for the last few issues read."""
        if url not in self._issues:
            from src.prov_fetch import pdf_text
            raw = self.client.get_bytes(url, FEED, "bocg-{0}".format(url.rsplit("/", 1)[-1]), archive=False)
            if raw[:5] != b"%PDF-":
                raise ValueError("not a PDF: {0}".format(url.rsplit("/", 1)[-1]))
            self._issues[url] = pdf_text(raw, limit_mb=BIG_PDF_MB)
            while len(self._issues) > ISSUE_CACHE:
                self._issues.pop(next(iter(self._issues)))
        return self._issues[url]

    def _fetch_motion(self, row, refs):
        key = row["initiative_key"]
        exp = split_key(key)[1]
        try:
            buls = [b for b in self._record(key) if b["number"].startswith("D-") and b.get("url")]
        except Exception as exc:                        # noqa: BLE001 - fail loud
            return amendtext.unreadable(refs, "record page of {0}: {1}".format(key, str(exc)[:140]))
        urls = []
        for b in buls:
            u = b["url"].split("#")[0]
            if u not in urls:
                urls.append(u)
        if not urls:
            return amendtext.unreadable(refs, "no Serie D publication on the record page of {0}".format(key))
        items, failed = [], []
        for u in urls[:MAX_MOTION_ISSUES]:
            # an issue that fails (D-637 of 2015 answers 404) is passed over:
            # the motion's other issues may print it
            try:
                text = self._serie_d(u)
            except Exception as exc:                    # noqa: BLE001
                failed.append("{0}: {1}".format(u.rsplit("/", 1)[-1], str(exc)[:140]))
                continue
            items += [(u, item) for item in motion_items(text, exp)]
        if not items:
            if failed and len(failed) == len(urls[:MAX_MOTION_ISSUES]):
                return amendtext.unreadable(refs, "; ".join(failed)[:280])
            return amendtext.unreadable(refs, "{0} not printed as an item of its Serie D issue(s){1}".format(
                exp, " ({0})".format("; ".join(failed)[:200]) if failed else ""))
        operative, tabled = None, None
        for u, item in items:
            op = operative_text(item)
            if op and (operative is None or approved(item)):
                operative = (u, op, approved(item))
            tb = operative_text(item, tabled=True)
            if tb and tabled is None:
                tabled = (u, tb)
        texts, wanted = [], [int(n) for n in refs[2:]]
        if operative:
            u, op, was_approved = operative
            issue = u.rsplit("/", 1)[-1][:-4]
            what = "the text approved" if was_approved else "the motion as published"
            if wanted:
                # A vote by points numbers the motion as tabled: the text approved
                # after such votes holds only the points that passed, renumbered.
                pu, pop, pwhat = (tabled[0], tabled[1], "the motion as published") if tabled else (u, op, what)
                pissue = pu.rsplit("/", 1)[-1][:-4]
                pts = points(pop)
                missing = [n for n in wanted if n not in pts]
                if missing:
                    return amendtext.unreadable(refs, "point(s) {0} not found in {1} of {2} ({3})".format(
                        ", ".join(str(n) for n in missing), pwhat, exp, pissue))
                for n in wanted:
                    texts.append(amendtext.entry("point {0} of {1} ({2})".format(n, pwhat, pissue), "point",
                                                 "{0} punto {1}".format(key, n), pu, pts[n], pts[n],
                                                 purpose_chars=amendtext.OPERATIVE_CHARS))
            texts.append(amendtext.entry("{0} ({1})".format(what, issue), "motion", key, u, op, op,
                                         purpose_chars=amendtext.OPERATIVE_CHARS))
        elif wanted:
            return amendtext.unreadable(refs, "no operative text («El Congreso de los Diputados ...») "
                                              "found for {0}".format(exp))
        for u, item in items:
            am = amendments_part(item)
            if am:
                # Review only: the amendments the groups put, not what the vote adopted.
                texts.append(amendtext.entry("amendments tabled ({0})".format(u.rsplit("/", 1)[-1][:-4]),
                                             "enmiendas", key, u, "", am))
        if not texts:
            return amendtext.unreadable(refs, "nothing readable in the Serie D item(s) of {0}".format(exp))
        return amendtext.Lookup("ok", refs=list(refs), texts=texts)

    def _fetch_initiative(self, row, refs):
        url = first_pub(row.get("bocg"))
        try:
            if url not in self._pubs:
                from src.prov_fetch import pdf_text
                raw = self.client.get_bytes(url, FEED, "bocg-{0}".format(url.rsplit("/", 1)[-1]), archive=False)
                self._pubs[url] = pdf_text(raw, limit_mb=BIG_PDF_MB) if raw[:5] == b"%PDF-" else ""
            text = " ".join(_HEADER.sub("\n", self._pubs[url] or "").split())
        except Exception as exc:                        # noqa: BLE001 - fail loud
            return amendtext.unreadable(refs, "BOCG of {0}: {1}".format(refs[0], str(exc)[:140]))
        if not text:
            return amendtext.unreadable(refs, "no text in {0}".format(url.rsplit("/", 1)[-1]))
        expo = re.search(r"EXPOSICI[ÓO]N\s+DE\s+MOTIVOS\s*(.*)$", text, re.I | re.S)
        purpose = (expo.group(1) if expo else text)[:PURPOSE_TEXT + PURPOSE_JUSTIFICATION]
        return amendtext.Lookup("ok", refs=list(refs), texts=[amendtext.entry(
            "the initiative as published ({0})".format(url.rsplit("/", 1)[-1][:-4]), "initiative",
            refs[0], url, purpose, text)])

    def _amendment_pubs(self, bocg):
        """[(url, {number: [block]})] for the amendments publications of the
        initiative whose first publication is `bocg`."""
        base = bocg_base(bocg)
        if not base:
            raise ValueError("no BOCG publication recorded for the initiative")
        if base in self._pubs:
            return self._pubs[base]
        from src.prov_fetch import pdf_text
        out = []
        part = _part(bocg)
        for k in range(1, MAX_PUBLICATIONS + 1):
            url = first_pub(bocg) if k == 1 else base.format(k)
            try:
                raw = self.client.get_bytes(url, FEED, "bocg-{0}".format(url.rsplit("/", 1)[-1]), archive=False)
            except Exception as exc:                    # noqa: BLE001
                if "404" not in str(exc):
                    raise
                raw = None
                if part and k > 1:
                    # printed in parts like the first: the same "-C1" name
                    url = url[:-4] + part + ".PDF"
                    try:
                        raw = self.client.get_bytes(url, FEED, "bocg-{0}".format(url.rsplit("/", 1)[-1]),
                                                    archive=False)
                    except Exception as exc2:           # noqa: BLE001
                        if "404" not in str(exc2):
                            raise
                if raw is None:
                    break
            if raw[:5] != b"%PDF-":
                break                                   # past the last publication: an HTML not-found page
            text = pdf_text(raw, limit_mb=BIG_PDF_MB)
            if re.search(r"ENMIENDAS\s+E\s+[ÍI]NDICE\s+DE\s+ENMIENDAS|ENMIENDA\s+N[ÚU]M\.", text[:3000], re.I):
                out.append((url, split_amendments(text)))
        self._pubs[base] = out
        return out

    def _volumes(self, key):
        """[(url, first, last)] of a budget's scanned amendment volumes, from
        the covers its record page lists."""
        if key in self._vols:
            return self._vols[key]
        out = []
        for b in self._record(key):
            if not b.get("url") or not re.search(r"enmiendas|[íi]ndice", b.get("label") or "", re.I):
                continue
            url = b["url"].split("#")[0]
            try:
                raw = self.client.get_bytes(url, FEED, "bocg-{0}".format(url.rsplit("/", 1)[-1]), archive=False)
            except Exception:                           # noqa: BLE001
                continue
            for v in volume_links(raw):
                rng = volume_range(v)
                if rng and all(v != o[0] for o in out):
                    out.append((v, rng[0], rng[1]))
        self._vols[key] = out
        return out

    def _volume_text(self, url):
        """(text, engine) of a scanned volume: the cache, else the text layer if
        it has one, else Tesseract (spa), saved to the cache."""
        import json
        from src import ocr
        from src.prov_fetch import pdf_text
        cache = self._cache_path(url)
        if os.path.exists(cache):
            with open(cache, encoding="utf-8") as fh:
                got = json.load(fh)
            return "\n".join(got["pages"]), got["engine"]
        raw = self.client.get_bytes(url, FEED, "pge-{0}".format(url.rsplit("/", 1)[-1]), archive=False)
        layer = pdf_text(raw, joiner="\n", limit_mb=BIG_PDF_MB) if raw[:5] == b"%PDF-" else ""
        if len(re.sub(r"\s", "", layer)) > 20000:
            pages, engine = [layer], "scanner text layer"
        else:
            if not ocr.available("spa"):
                raise ValueError(ocr.why_not("spa"))
            # rendered whole (pdftoppm), as the Xerox scans' layers read as noise one by one
            read = ocr.rendered_pdf_text(raw, "spa", max_pages=5000) or ocr.pdf_text(raw, "spa", max_pages=5000) or []
            pages, engine = [t for _, t in read], "tesseract {0} spa".format(ocr.version() or "")
        os.makedirs(self.ocr_dir, exist_ok=True)
        with open(cache + ".tmp", "w", encoding="utf-8") as fh:
            json.dump({"url": url, "engine": engine, "pages": pages}, fh, ensure_ascii=False)
        os.replace(cache + ".tmp", cache)
        return "\n".join(pages), engine

    def _carried(self, vols, vol):
        """The group whose series runs on into this volume: the last letter of
        the volume before it by range, read from the cache only (never OCRed
        for this; with no cached text nothing is carried)."""
        # only from the volume that ends just before this one starts: with one
        # missing between (2022 TOMO_VI is not linked) the series is unknown
        before = [v for v in vols if v[2] == vol[1] - 1]
        if not before:
            return ""
        prev = before[0][0]
        if not os.path.exists(self._cache_path(prev)):
            return ""
        try:
            return last_letter_group(self._volume_text(prev)[0])
        except Exception:                               # noqa: BLE001
            return ""

    def _cache_path(self, url):
        return os.path.join(self.ocr_dir, re.sub(r"[^\w.-]", "_", url.rsplit("/", 1)[-1]) + ".json")

    def _from_volumes(self, key, nums, gkey, group):
        """{n: entry} for the amendment numbers read clearly from the budget's
        scanned volumes, and [why] for the rest."""
        got, why = {}, []
        vols = self._volumes(key)
        for n in nums:
            vol = [v for v in vols if v[1] <= int(n) <= v[2]]
            if not vol:
                why.append("{0} (no scanned volume holds it)".format(n))
                continue
            url = vol[0][0]
            try:
                text, engine = self._volume_text(url)
            except Exception as exc:                    # noqa: BLE001
                why.append("{0} ({1})".format(n, str(exc)[:80]))
                continue
            blocks = split_volume(text, vol[0][1], vol[0][2], self._carried(vols, vol[0])).get(n, [])
            ok = [b for b, g in blocks if ocr_block_ok(b, gkey, g)]
            if len(ok) != 1:
                why.append("{0} (the scan's text has {1} clear block(s) by the {2})".format(n, len(ok), group))
                continue
            # every volume is a scan: a text layer there is the scanner's own OCR
            # (the 2022 Xerox volumes), so it is marked OCR the same way
            scanned = True
            label = "enmienda {0} (OCR of the scanned volume)".format(n)
            got[n] = (amendtext.entry(label, "enmienda", "{0} enmienda {1}".format(key, n), url,
                                      purpose_of(ok[0]), ok[0]), scanned)
        return got, why

    def fetch(self, row, refs):
        if row.get("motion"):
            return self._fetch_motion(row, refs)
        if row.get("whole"):
            try:
                row = dict(row, bocg=self._bocg(row))
            except Exception as exc:                    # noqa: BLE001 - fail loud
                return amendtext.unreadable(refs, "record page of {0}: {1}".format(refs[0], str(exc)[:140]))
            if not row["bocg"]:
                return amendtext.unreadable(refs, "no first BOCG publication on the record page of {0}".format(
                    refs[0]))
            return self._fetch_initiative(row, refs)
        key, group, nums = refs[0], refs[1], refs[2:]
        try:
            pubs = self._amendment_pubs(self._bocg(row))
        except Exception as exc:                        # noqa: BLE001 - fail loud
            if not self.ocr_dir:
                return amendtext.unreadable(refs, "BOCG of {0}: {1}".format(key, str(exc)[:140]))
            pubs = []
        if not pubs and not self.ocr_dir:
            return amendtext.unreadable(refs, "no amendments publication among the BOCG of {0}".format(key))
        texts, missing, unfound = [], [], []
        # the group's first word ("popular", "vox", "mixto", "junts"): the
        # BOCG prints "Grupo Parlamentario Mixto" or the member's name with it
        gkey = (_fold(group).replace("grupo parlamentario", "").split() or [""])[0].strip("().,")
        found = {}
        for n in nums:
            hits = [(url, b) for url, blocks in pubs for b in blocks.get(n, [])]
            mine = [(url, b) for url, b in hits if gkey and gkey in _fold(b[:200])]
            if len(mine) != 1:
                if not hits:
                    unfound.append(n)
                missing.append("{0} ({1} printed, {2} by the {3})".format(n, len(hits), len(mine), group))
                continue
            url, block = mine[0]
            found[n] = amendtext.entry("enmienda {0}".format(n), "enmienda", "{0} enmienda {1}".format(key, n),
                                       url, purpose_of(block), block)
        scanned = False
        if unfound and self.ocr_dir:
            try:
                got, why = self._from_volumes(key, unfound, gkey, group)
            except Exception as exc:                    # noqa: BLE001
                got, why = {}, ["record page: {0}".format(str(exc)[:80])]
            for n, (entry, was_ocr) in got.items():
                found[n] = entry
                scanned = scanned or was_ocr
            missing = [m for m in missing if m.split(" ", 1)[0] not in unfound] + why
        texts = [found[n] for n in nums if n in found]
        if not texts:
            return amendtext.unreadable(refs, "amendment(s) {0} of {1} not found once in its BOCG".format(
                "; ".join(missing), key))
        lk = amendtext.Lookup("ok", refs=list(refs) + ([OCR_MARK] if scanned else []), texts=texts)
        if missing:
            lk.reason = "partly read; missing {0}".format("; ".join(missing))
        return lk


# -- the budget's scanned amendment volumes (22 December 2026) ---------------------------
#
# A Presupuestos Generales bill's amendments to its articles and sections are
# not printed in the BOCG: the "Enmiendas al articulado" publications are
# one-page covers linking volumes under www.congreso.es/docu/pge<year>/enmiendas/
# (PRESUPUESTOS_2021_TOMO_5_ENMIENDAS_1401_A_1742.pdf), and those volumes are
# image-only scans (Xerox). Chris (via the project, 22 December 2026): OCR them
# on the Mini, votes on our ground first; nothing the OCR cannot read clearly
# is filled in, and every such text is marked OCR. A volume is OCRed once and
# kept in ES_PGE_OCR_DIR (only where that is set: the Mini's backfill), so the
# next vote on it reads the cache.

_VOLUME = re.compile(r"https?://www\.congreso\.es/docu/pge\d{4}/enmiendas/[^\s\"'<>)\]]+?\.pdf", re.I)
# 2021: PRESUPUESTOS_2021_TOMO_2_ENMIENDAS_293_A_622.pdf; 2022:
# Enmiendas_Presupuestos_2022_TOMO_II_259-570.pdf (the name is unquoted and its
# spaces dropped first, so a "%20" never reaches these)
_VOLUME_RANGE = re.compile(r"ENMIENDAS?_*(\d+)_(?:AL|A)_(\d+)|TOMO_[IVXLC\d]+_(\d+)-(\d+)", re.I)
OCR_MARK = "ocr:tesseract"
MIN_OCR_BLOCK = 120             # characters: a shorter block is a header the scan lost the body of


def volume_links(pdf_raw):
    """The budget volumes a cover publication links: its annotations' URIs and
    any URL in its text."""
    import io
    import pypdf
    out = []
    try:
        reader = pypdf.PdfReader(io.BytesIO(pdf_raw))
    except Exception:                                   # noqa: BLE001
        return out
    for page in reader.pages:
        for a in page.get("/Annots") or []:
            try:
                uri = a.get_object().get("/A", {}).get("/URI")
            except Exception:                           # noqa: BLE001
                uri = None
            if uri and _VOLUME.match(str(uri)) and str(uri) not in out:
                out.append(str(uri))
        try:
            text = page.extract_text() or ""
        except Exception:                               # noqa: BLE001
            text = ""
        for m in _VOLUME.finditer(text.replace("\n", "")):
            if m.group(0) not in out:
                out.append(m.group(0))
    return out


def volume_range(url):
    """(first, last) amendment numbers a volume's file name gives, or None."""
    from urllib.parse import unquote
    m = _VOLUME_RANGE.search(unquote(url.rsplit("/", 1)[-1]).replace(" ", ""))
    if not m:
        return None
    a, b = (m.group(1), m.group(2)) if m.group(1) else (m.group(3), m.group(4))
    return (int(a), int(b))


# In the volumes an amendment's own number is the register's six-digit stamp
# ("001705" on a line of its own in 2021, "000264 ENMIENDA N 2 6" in 2022; the
# "ENMIENDA Nº 7" beside it is the group's private count): probed on the Mini,
# 22 December 2026. The group is named by the covering letter before it ("El
# Grupo Parlamentario Popular en el Congreso, al amparo de ... presenta").
# PDeCAT's pages print it spaced: "ENMIENDA 0 0 3 8 1 4 / Que presenta el Grupo
# Parlamentario Plural, a instancias de FERRAN BEL i ACCENSI" (2022 TOMO_XII)
_STAMP = re.compile(r"(?<![\d.,/])(?:00(\d{4})|0 0 (\d) (\d) (\d) (\d))(?![\d.,/])")


def _stamp_number(m):
    return int(m.group(1) or "".join(m.group(i) for i in range(2, 6)))
# "El Grupo Parlamentario Plural, por iniciativa del Diputado del BLOQUE
# NACIONALISTA GALEGO, Néstor Rego Candamil, al amparo ..." (2022 TOMO_X)
_LETTER = re.compile(r"Grupo\s+Parlamentario\s+(?P<g>[^\n,]{2,80}?)\s*,?\s*"
                     r"(?:(?:por|a)\s+iniciativa\s+de[^.]{0,200}?,\s*)?(?:a\s+instancia|al\s+amparo)"
                     r"[\s\S]{0,600}?\bpresenta", re.I)
MAX_OCR_BLOCK = 12000


def last_letter_group(text):
    """The group of a volume's last covering letter ("" if none)."""
    got = [m.group("g") for m in _LETTER.finditer(text or "")]
    return got[-1] if got else ""


def split_volume(text, first, last, carried=""):
    """{n: [(block, group)]} of a scanned volume: each register stamp whose
    number falls in the volume's range, to the next such stamp (cut before
    the next covering letter), with the group of the last letter before it.
    A volume can open in the middle of a group's series, its letter in the
    volume before (2022 TOMO_III goes on with Ciudadanos' "ENMIENDA Nº 313"
    from TOMO_II): such stamps carry that volume's last letter's group."""
    stamps = [m for m in _STAMP.finditer(text or "") if first <= _stamp_number(m) <= last]
    letters = [(m.start(), m.group("g")) for m in _LETTER.finditer(text or "")]
    out = {}
    for i, m in enumerate(stamps):
        end = stamps[i + 1].start() if i + 1 < len(stamps) else len(text)
        block = text[m.start():min(end, m.start() + MAX_OCR_BLOCK)]
        cut = re.search(r"\bA\s+LA\s+MESA\b", block[20:], re.I)
        if cut:
            block = block[:20 + cut.start()]
        group = carried
        for pos, g in letters:
            if pos >= m.start():
                break
            group = g
        # a block naming its own group ("Que presenta el Grupo Parlamentario
        # Plural, a instancias de ...") goes by that, not the last letter
        own = re.search(r"presentan?\s+(?:el\s+)?Grupo\s+Parlamentario\s+([^\n,]{2,80})", block[:400], re.I)
        out.setdefault(str(_stamp_number(m)), []).append((block, own.group(1) if own else group))
    return out


def ocr_block_ok(block, gkey, group=None):
    """A scanned amendment taken only when read clearly: its own stamp, the
    group (named by its covering letter, or near the block's head), a body,
    and a text proposed or a justification."""
    named = _fold(group) if group else _fold(block[:300])
    return bool(block and len(block) >= MIN_OCR_BLOCK and gkey and gkey in named
                and purpose_of(block))


ES_PACE_S = 3.0                 # the Congreso's own pages and PDFs, as src/pq_answers_es.py


def make_reader(client):
    if client is not None and hasattr(client, "set_host_throttle"):
        client.set_host_throttle("www.congreso.es", ES_PACE_S)
    return SpainReader(client)
