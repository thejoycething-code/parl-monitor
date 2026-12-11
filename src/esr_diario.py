"""Spanish parliamentary transcripts (Diarios de Sesiones) cut into speaker turns, for the regional
parliaments (tools/esr_chamber.py, 11 December 2026). Every Spanish chamber prints a turn the same way,
with a few house variations, all seen in the scoped samples (tests/fixtures/es_regions_scope):

    El señor CURBELO CURBELO (desde su escaño): Gracias, presidenta.        Canarias (and the Congreso)
    La señora diputada TABANERA ASENSIO: Gracias, señora presidenta.        Aragón
    LA SEÑORA COTELO BALMASEDA: La inflación ...                            La Rioja
    LA SRA PRESIDENTA (González Revuelta): Gracias señora diputada.         Cantabria
    DOÑA MARÍA JOSÉ GIL MARTÍNEZ: Gracias.                                  Castilla-La Mancha
    La señora EXTREMERA LÓPEZ                                               Andalucía: the head alone on its
       —Sí, las he dicho. ...                                               line, the words below after a dash

The speaker's name is in capitals; a head in ordinary case ("El señor Moreno Moya ha hablado ...") is
prose, not a turn. The chair (presidente, vicepresidenta, secretario of the chamber) is marked 'chair' so
it is never stored; a member of the government (consejero, presidente de la Junta / del Gobierno) is
'government'; anyone else 'member'. The debate is the newest agenda line seen before the turn: an
expediente ('13-26/M-000003.', '11L/PO/P-2717') or a heading in capitals.
"""

from __future__ import annotations

import re
import unicodedata

_UP = "A-ZÁÉÍÓÚÑÜÇÀÈÒÏ"
HEAD = re.compile(
    r"^\s*(?:(?i:el|la|o|a)\s+)?(?i:señor|señora|sr\.?|sra\.?|don|doña|d\.|dña\.)\s+"
    r"(?:(?i:diputad[oa]|procurador[a]?|parlamentari[oa])\s+)?"
    r"(?P<name>[" + _UP + r"][" + _UP + r"'’.\- ]*[" + _UP + r".](?:,[^:(\[\n]*)?)"
    r"\s*(?:\((?P<paren>[^)]*)\)|\[[^\]]*\])?\s*(?:\((?:[^)]*)\))?\s*(?::\s*(?P<rest>.*)|$)")
AGENDA = re.compile(r"^\s*(?:\d{1,2}L?[-/][A-Z0-9/\-]+[\.\s]|\d{2}-\d{2}/[A-Z]+-\d+\.|[" + _UP + r"][" + _UP
                    + r" ,()\-]{30,}$)")
NOISE = re.compile(r"^\s*(?:cve:|Núm\.\s*\d|DIARIO DE SESIONES|Página \d|\d{1,4}\s*$|Pág\. \d)", re.I)
# Catalan forms too (the Illes Balears, 11 December 2026): PRESIDENT, SECRETÀRIA, CONSELLER, GOVERN.
CHAIR = re.compile(r"\b(PRESIDENT[AE]?|VICEPRESIDENT[AE]?|SECRETARI[AO]?)\b")
CHAIR_OF_HOUSE = re.compile(r"\b(PARLAMENTO?|CORTES|ASAMBLEA|C[AÁ]MARA|JUNTA GENERAL)\b")
GOVERNMENT = re.compile(r"\b(CONSEJER[AO]|CONSELLER[A]?|CONSELLEIR[AO]|PRESIDENT[AE] DA XUNTA|PRESIDENT[AE]? DEL GOVERN|PRESIDENT[AE] DE LA JUNTA|"
                        r"PRESIDENT[AE] DEL GOBIERNO|PRESIDENT[AE] DEL CONSEJO DE GOBIERNO|PRESIDENT[AE] DEL PRINCIPADO|"
                        r"PRESIDENT[AE] DE (?:LA )?(?:COMUNIDAD|REGI[OÓ]N|CANARIAS|CANTABRIA|ARAG[OÓ]N|"
                        r"EXTREMADURA|LA RIOJA|CASTILLA)|VICEPRESIDENT[AE] DEL GOBIERNO|MINISTR[AO])\b")
MONTHS = {"enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5, "junio": 6, "julio": 7, "agosto": 8,
          "septiembre": 9, "setiembre": 9, "octubre": 10, "noviembre": 11, "diciembre": 12,
          # Catalan
          "gener": 1, "febrer": 2, "març": 3, "maig": 5, "juny": 6, "juliol": 7, "agost": 8, "setembre": 9,
          "novembre": 11, "desembre": 12,
          # Galician (11 December 2026)
          "xaneiro": 1, "febreiro": 2, "maio": 5, "setembro": 9, "novembro": 11, "xuño": 6, "xullo": 7, "outubro": 10, "decembro": 12}
DATE = re.compile(r"\b(\d{1,2}) (?:de |d['’])(" + "|".join(MONTHS) + r") de (\d{4})\b", re.I)


def fold(text):
    text = unicodedata.normalize("NFKD", text or "")
    return "".join(c for c in text if not unicodedata.combining(c)).upper()


def first_date(text):
    """The first 'd de mes de aaaa' in a transcript's head, as ISO, else None."""
    m = DATE.search((text or "")[:6000])
    if not m:
        return None
    return "{0}-{1:02d}-{2:02d}".format(int(m.group(3)), MONTHS[m.group(2).lower()], int(m.group(1)))


def _role_and_name(name, paren):
    core, _, tail = name.partition(",")
    core, tail = core.strip(" ."), tail.strip()
    paren = re.sub(r"^(?i:don|doña|d\.|dña\.)\s+", "", (paren or "").strip())
    whole = fold(core + " " + tail)
    role_only = bool(CHAIR.match(fold(core)) or re.match(r"CONSEJER|CONSELLER|CONSELLEIR|MINISTR", fold(core)))
    if GOVERNMENT.search(whole):
        role = "government"
    elif CHAIR.search(whole) and (role_only or CHAIR_OF_HOUSE.search(whole) or not tail):
        role = "chair" if (role_only or CHAIR_OF_HOUSE.search(fold(tail)) or CHAIR.match(fold(tail))) else "member"
    else:
        role = "member"
    if role_only and paren and not re.search(r"escaño|esca.o", paren, re.I):
        speaker = paren
    else:
        speaker = core
    return role, " ".join(speaker.split())


def turns(lines):
    """[{speaker, role, debate, text}] from a transcript's lines (or paragraphs), in order. Words before
    the first turn (the agenda, the head) are dropped."""
    out, cur, debate = [], None, None
    for raw in lines:
        line = (raw or "").rstrip()
        if not line.strip() or NOISE.match(line):
            continue
        m = HEAD.match(line)
        if m and len(m.group("name").strip()) >= 4:
            role, speaker = _role_and_name(m.group("name"), m.group("paren"))
            cur = {"speaker": speaker, "role": role, "debate": debate, "text": []}
            out.append(cur)
            if m.group("rest"):
                cur["text"].append(m.group("rest").strip())
            continue
        if AGENDA.match(line):
            debate = " ".join(line.split()).rstrip(".")
            if cur is not None and cur["role"] != "chair":
                cur["text"].append(line.strip())
            continue
        if cur is not None:
            cur["text"].append(line.strip().lstrip("—–-").strip() if not cur["text"] else line.strip())
    for t in out:
        t["text"] = re.sub(r"-\n(?=[a-záéíóúñ])", "", "\n".join(x for x in t["text"] if x)).strip()
    return [t for t in out if t["text"]]
