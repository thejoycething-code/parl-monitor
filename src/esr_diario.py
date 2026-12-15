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


COVER = re.compile(r"\b(\d{1,2}) (?:de |d['’])?(" + "|".join(MONTHS) + r"|otubre) (?:de|do|del) (\d{4})\b", re.I)
SIGNED = re.compile(r"\bData: (\d\d)/(\d\d)/(\d{4})")


def cover_date(text):
    """The sitting's date as a Galician or Catalan cover prints it: the first date there is, in the page's own order.
    Slips of the cover are allowed for ('2 juliol de 2025', 'd’otubre'), and a day after the transcript was signed
    cannot be the sitting's (Galicia's number 35 says 2025 for 2024)."""
    text = " ".join((text or "").split())[:4000]
    signed = SIGNED.search(text)
    signed = "-".join(reversed(signed.groups())) if signed else None
    for m in COVER.finditer(text):
        day = "{0}-{1:02d}-{2:02d}".format(int(m.group(3)), MONTHS.get(m.group(2).lower(), 10), int(m.group(1)))
        if not signed or day <= signed:
            return day
    return None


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


def _join(out):
    for t in out:
        t["text"] = re.sub(r"-\n(?=[a-zà-ÿ])", "", "\n".join(x for x in t["text"] if x)).strip()
    return [t for t in out if t["text"]]


# --- Parlamento Vasco (13 December 2026): the verbatim transcript, in both languages as spoken ----------
#     LEGEBILTZARBURUA (Bakartxo Tejeria Otermin): Egun on guztioi.        the chair, by office in Basque
#     EKAIN RICO LEZAMA: Muchas gracias, presidenta.                       a member, the whole name
#     OSASUNEKO SAILBURUAK (Alberto Martínez Ruiz): ...                    the government, by office
PV_HEAD = re.compile(r"^\s*(?P<name>[" + _UP + r"][" + _UP + r"'’.,\- ]{5,110}?)\s*(?:\((?P<paren>[^)]{5,80})\))?\s*:"
                     r"\s*(?P<rest>.*)$")
PV_CHAIR = re.compile(r"LEGE?G?BILTZARBURU|BATZORDEBURU|MAHAIBURU|IDAZKARI|ADIN-?MAHAI")
PV_GOVERNMENT = re.compile(r"SAILBURU|LEHENDAKARI")
PV_NOISE = re.compile(r"^\s*(?:[–—-]\s*\d+\s*[–—-]\s*$|Publicación provisional de la transcripción|"
                      r"Bilkuraren hitzez hitzeko transkripzioaren|Bere garaian behin|Su publicación definitiva)")
PV_ITEM = re.compile(r"puntua[^:\"“]{0,60}:\s*[\"“](.+?)[\"”]", re.S | re.I)


def basque_turns(lines):
    """Turns of a Parlamento Vasco transcript. The debate is the item the chair last read out."""
    out, cur = [], None
    for raw in lines:
        line = (raw or "").strip()
        if not line or PV_NOISE.match(line):
            continue
        m = PV_HEAD.match(line)
        if m:
            name = " ".join(m.group("name").split())
            role = ("chair" if PV_CHAIR.search(fold(name)) else
                    "government" if PV_GOVERNMENT.search(fold(name)) else "member")
            speaker = m.group("paren") if role != "member" and m.group("paren") else name
            cur = {"speaker": " ".join(speaker.split()), "role": role, "debate": None, "text": [m.group("rest").strip()]}
            out.append(cur)
        elif cur is not None:
            cur["text"].append(line)
    out, debate = _join(out), None
    for t in out:
        if t["role"] == "chair":
            items = PV_ITEM.findall(t["text"])
            debate = " ".join(items[-1].split())[:400] if items else debate
        t["debate"] = debate
    return out


# --- Corts Valencianes (13 December 2026): the head alone on its line, in ordinary case, over two lines
#     when long ("La senyora vicepresidenta primera i consellera de Vivenda," / "Ocupació, Joventut i Igualtat:")
VC_HEAD = re.compile(r"^(?:El senyor|La senyora|El señor|La señora) (?P<name>[^.:;¿?¡!]{3,220}):$")


def valencian_turns(lines):
    out, cur, k = [], None, 0
    lines = [" ".join((x or "").split()) for x in lines]
    while k < len(lines):
        line, k = lines[k], k + 1
        if not line or re.match(r"^(Número \d+\s*¦|Pàg\. \d+|Pág\. \d+)", line):
            continue
        head = None
        if re.match(r"^(?:El senyor|La senyora|El señor|La señora) ", line):
            for more in range(3):
                joined = " ".join([line] + lines[k:k + more])
                if joined.endswith(":"):
                    head = VC_HEAD.match(joined)
                    break
        if head:
            k += more
            name = head.group("name")
            role = ("chair" if re.search(r"(?i)\b(les )?corts\b|secret[aà]ri", name) else
                    "government" if re.match(r"(?i)(vice)?president|conseller|conseje?r", name) else "member")
            cur = {"speaker": name, "role": role, "debate": None, "text": []}
            out.append(cur)
        elif cur is not None:
            cur["text"].append(line)
    return _join(out)


# --- Castilla y León (14 December 2026): a deputy's head is the common one, but the chair and the Junta
#     speak under their office with the name in brackets, over up to four lines, and HEAD does not know
#     them, so their words were credited to the deputy before:
#     EL PRESIDENTE (SEÑOR POLLÁN FERNÁNDEZ):
#     LA CONSEJERA DE FAMILIA E IGUALDAD DE OPORTUNIDADES (SEÑORA / BLANCO LLAMAS):
CL_OFFICE = re.compile(r"^\s*(?:EL|LA) (?P<office>(?:VICE)?(?:PRESIDENT|SECRETARI|CONSEJER|PROCURADOR|LETRAD)[" + _UP
                       + r" ,.\-_]*?)\s*\((?:SEÑOR|SEÑORA) (?P<name>[^)]{4,80})\)\s*:\s*(?P<rest>.*)$")
CL_OFFICE_START = re.compile(r"^\s*(?:EL|LA) (?:VICE)?(?:PRESIDENT|SECRETARI|CONSEJER|PROCURADOR|LETRAD)[" + _UP + r" ,.(\-_]*")




# La Rioja, Navarra and Aragón (14 December 2026): an officer's head that HEAD does not know, because the
# brackets run on to the next line or the office is in ordinary case, mostly a vice-president in the chair:
#     LA SEÑORA VICEPRESIDENTA PRIMERA (D.ª María Teresa Antoñanzas Garro, actuando como / presidenta): ...
#     SRA. CONSEJERA DE DERECHOS SOCIA - / LES, ECONOMÍA SOCIAL Y EMPLEO (Sra. / Maeztu Villafranca): ...
#     El señor consejero de Desregulación, Bienestar Social y Familia (NOLASCO ASENSIO) [desde el escaño]: ...
OFFICER = re.compile(r"^\s*(?:(?i:el|la)\s+)?(?i:señora?|sra?\.?)\s+(?P<office>(?i:vice)?(?i:president|secretari|consejer)"
                     r"[^():]{0,160}?)\s*\((?P<name>[^)]{4,120})\)\s*(?:\[[^\]]*\])?\s*:\s*(?P<rest>.*)$")
OFFICER_START = re.compile(r"^\s*(?:(?i:el|la)\s+)?(?i:señora?|sra?\.?)\s+(?i:vice)?(?i:president|secretari|consejer)")


# 2022-23 Diarios (15 December 2026) break a minister's head over lines, or leave "SR." alone at the end of one:
#     SEÑORA CONSEJERA DE EDUCACIÓN, CULTURA Y DEPORTES (Doña Rosa Ana Rodríguez / Pérez): Muchas gracias.
#     O señor CONSELLEIRO DE CULTURA, EDUCACIÓN, FORMACIÓN PROFESIONAL E UNIVER - / SIDADES (Rodríguez González): ...
BROKEN_HEAD = re.compile(r"^\s*(?:(?i:el|la|o|a)\s+)?(?i:señora?|sra?\.?)\s*(?:$|[" + _UP + r"][" + _UP
                         + r"'’.,\- ]{3,}(?:\([^):]*)?$)")


def _join_marked(lines):
    """[(line, mark)]: each broken head put back on one line. mark: None, "old" for a head `turns` finds in pieces
    (its first line alone is a head), "new" for one it does not."""
    out, k = [], 0
    while k < len(lines):
        line, k = lines[k], k + 1
        mark = None
        if BROKEN_HEAD.match((line or "").rstrip()):
            for more in range(1, 4):
                joined = re.sub(r"\s+", " ", re.sub(r" ?-\s+", "", " ".join(x.strip() + " " for x in
                                                                        [line] + lines[k:k + more]))).strip()
                m = HEAD.match(joined)
                if m and m.group("rest") is not None:
                    first = HEAD.match(line.rstrip())
                    mark = "old" if first and len(first.group("name").strip()) >= 4 else "new"
                    line, k = joined, k + more
                    break
                if ":" in joined or k + more >= len(lines) or HEAD.match(lines[k + more - 1] or ""):
                    break
        out.append((line, mark))
    return out


def join_heads(lines):
    """The lines, with each broken head put back on one. Only for transcripts never read before: a head found that
    was not found before changes the numbers of the turns after it."""
    return [line for line, _ in _join_marked(lines)]


def joined_turns(lines):
    """`turns` with the broken heads put back, for transcripts read before: a turn `turns` finds keeps its number as
    `id`, so a re-read corrects the stored speech in place; a head it missed is 'g1', 'g2', ..."""
    lines = [x for x in lines if (x or "").strip() and not NOISE.match(x)]
    out, cur, debate, fresh = [], None, None, 0
    for line, mark in _join_marked(lines):
        line = line.rstrip()
        m = HEAD.match(line)
        if m and len(m.group("name").strip()) >= 4:
            role, speaker = _role_and_name(m.group("name"), m.group("paren"))
            fresh += mark == "new"
            cur = {"speaker": speaker, "role": role, "debate": debate, "text": [], "mark": mark,
                   "id": "g{0}".format(fresh) if mark == "new" else None}
            out.append(cur)
            if m.group("rest"):
                cur["text"].append(m.group("rest").strip())
        elif AGENDA.match(line):
            debate = " ".join(line.split()).rstrip(".")
            if cur is not None and cur["role"] != "chair":
                cur["text"].append(line.strip())
        elif cur is not None:
            cur["text"].append(line.strip().lstrip("—–-").strip() if not cur["text"] else line.strip())
    n = 0
    for i, t in enumerate(out):
        mark = t.pop("mark")
        if t["id"] is None and (any(t["text"]) or mark == "old" or (i + 1 < len(out) and out[i + 1]["id"])):
            n += 1                                # `turns` skips a head with no words at all
            t["id"] = str(n)
    return _join(out)


def castilla_leon_turns(lines):
    return office_turns(lines, CL_OFFICE, CL_OFFICE_START)


def officer_turns(lines):
    return office_turns(lines, OFFICER, OFFICER_START)


def office_turns(lines, pattern, start):
    """`turns`, and the officers' heads `pattern` knows. Each turn carries an `id`: one `turns` finds keeps the
    number it gave, so a transcript read again corrects its stored speeches in place; the others are new ('g1',
    'g2', ...)."""
    lines = [(x or "").rstrip() for x in lines]
    lines = [x for x in lines if x.strip() and not NOISE.match(x)]
    out, cur, debate, k, offices = [], None, None, 0, 0
    while k < len(lines):
        line, k = lines[k], k + 1
        m, office = HEAD.match(line), None
        if m and len(m.group("name").strip()) < 4:
            m = None
        if not m and start.match(line):
            for more in range(4):
                if more and (k + more > len(lines) or HEAD.match(lines[k + more - 1])
                             or start.match(lines[k + more - 1])):
                    break                         # prose that names an officer, then another speaker's head
                joined = re.sub(r"\s+", " ", re.sub(r" ?-\s+", "", " ".join([line] + lines[k:k + more])))
                office = pattern.match(joined)
                if office or ":" in joined:
                    break
            if office:
                k += more
        if office:
            title = fold(office.group("office"))
            offices += 1
            name = re.sub(r"^(?:[Dd]\.\s*ª?|[Dd]oña|[Dd]on|[Ss]ra?\.)\s+", "", office.group("name").strip()).split(",")[0]
            cur = {"speaker": " ".join(name.replace("_", "-").split()),
                   "role": ("government" if GOVERNMENT.search(title) or "JUNTA" in title else
                            "member" if title.startswith("PROCURADOR") else "chair"),
                   "debate": debate, "text": [], "id": "g{0}".format(offices)}
            out.append(cur)
            rest = office.group("rest")
        elif m:
            role, speaker = _role_and_name(m.group("name"), m.group("paren"))
            cur = {"speaker": speaker, "role": role, "debate": debate, "text": [], "id": None}
            out.append(cur)
            rest = m.group("rest")
        elif AGENDA.match(line):
            debate = " ".join(line.split()).rstrip(".")
            rest = line if cur is not None and cur["role"] != "chair" else None
        else:
            rest = (line.strip().lstrip("—–-") if cur is not None and not cur["text"] else line)
        if cur is not None and (rest or "").strip():
            cur["text"].append(rest.strip())
    n = 0
    for i, t in enumerate(out):
        if t["id"] is None and (t["text"] or (i + 1 < len(out) and out[i + 1]["id"] is not None)):
            n += 1                                # `turns` skips a head with no words at all
            t["id"] = str(n)
    return _join(out)
