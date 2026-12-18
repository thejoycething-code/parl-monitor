#!/usr/bin/env python3
"""Mexico, Chamber of Deputies: the reservas decided before a vote on the
reserved articles, from the Gaceta Parlamentaria (20 October 2026, branch
gaps-latam). RUNS ON GITHUB'S RUNNERS (jobs/mx-collect.sh): the Chamber's
hosts do not answer UK addresses.

    python3 tools/mx_reservas.py                    # the step: votes without reservas, newest first
    python3 tools/mx_reservas.py --budget-seconds 600 --db /tmp/mx.db

THE GAP. A vote "EN LO PARTICULAR LOS ARTÍCULOS RESERVADOS" (mx_divisions,
tools/mx_rollcalls.py) names no reserva: which articles were reserved, who
proposed what, and what the plenary did with each are nowhere in SITL's
record.

THE SOURCE. Every day issue of the Gaceta Parlamentaria
(gaceta.diputados.gob.mx/Gaceta/66/<yyyy>/<mon>/<yyyymmdd>.html, static HTML,
ISO-8859-1) prints the "Proyecto de Acta" of the previous sitting, which
narrates, per dictamen discussed in particular: "se han reservado para su
discusión en lo particular los artículos ...", then each reserva ("• <deputy>,
de <group>, ... se desecha / se acepta y se incorpora / retira ..."), then the
nominal votes WITH THEIR COUNTS ("En votación nominal, por 351 votos a favor y
124 votos en contra, se aprueban ... los artículos reservados ..."). The
reservas' own DICE / DEBE DECIR texts are the day's Anexos R<L> PDFs, one per
group; they are not read here.

THE LINK. The acta of the sitting of day D is printed in the issue of the
NEXT SITTING, which can be a week or more later (the morning and afternoon
actas of one day in different issues). The reader asks for the issues of D+1
to D+LOOKAHEAD days (a 404 is a day with no issue), reads in each only the
acta(s) headed "celebrada el <weekday> <D>", and stops once every vote of D
has its block. A block opens at the nominal vote on "lo no reservado" and
closes at the next nominal vote (the one on the reserved articles). It is
tied to a stored vote ONLY when that vote has the same favor and contra
counts as exactly one stored vote of D, or, failing any exact match, is
within NEAR votes of exactly one (SITL's electronic tally and the acta can
differ by a late vote or two); anything else is a gap ("no acta block
matches"), never a guess. Joint debates (several laws' "lo no reservado"
voted together, then all their reservas, then the reserved votes) stay gaps:
their reservas cannot be told apart.

25 October 2026 (Chris, "fix the reservas matching now"): the first reader
took the first issue with any reservas, so a vote was matched against
another day's acta; it read only "se han reservado ..." blocks, numeric
"N votos a favor y M en contra" counts and bulleted reservas, and dropped
each block's last reserva when the closing sentence began in lower case.
33 of the Chamber's reserved-articles votes stood as gaps; replayed over the
archived issues, 3 remain. Reservas stored before REREAD_BEFORE are read
once more.

UNMEASURED FROM HERE: the hosts time out from the UK (TCP connect, 20
October 2026), so robots.txt is asked on the runner, through the guard, and
the counts are not known yet. Built and tested on Wayback copies of the
issue of 25 June 2025 (the Guardia Nacional law of 24 June 2025: 46
reservas, 30 desechadas, 13 retiradas, 3 aceptadas; votes 349-132 and
351-124, stored as dip-66-118 and dip-66-119).

CLASSIFIED: taxonomy-es for mx over the acta's words on each reserva,
stored for review only; a division's areas are not changed here.

ONE WRITER AT A TIME on data/parl-monitor.db. Exit 3: stored what it could
and recorded gaps.
"""

from __future__ import annotations

import argparse
import datetime
import html
import json
import os
import re
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import chamber_store as cs, courts, db, mx_store  # noqa: E402
from src.http import FetchError, HttpClient  # noqa: E402
from src.robots_guard import guard  # noqa: E402

FEED = "mx-reservas"
BASE = "https://gaceta.diputados.gob.mx"
MONTHS = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]
LOOKAHEAD = 14                          # the next sitting can be a week or more away
RESERVED = "%ARTÍCULOS RESERVADOS%"
REREAD_BEFORE = "2026-10-25"            # reservas read before the matching fix dropped each block's last one

RESERVA = re.compile(
    r"• ([A-ZÁÉÍÓÚÑ][^•;]{3,80}?), (?:de |del )(Morena|Partido [A-Za-zÁÉÍÓÚáéíóúñ ]+?|Movimiento Ciudadano)"
    r"(?=[,.;]| misma| quien| que)(.{0,4000}?)(?=• |[Ll]a Presidencia, de conformidad|$)")
PARTY = r"(?:de |del )(Morena|Partido [A-Za-zÁÉÍÓÚáéíóúñ ]+?|Movimiento Ciudadano)(?=[,.;:]| misma| quien| que)"
NAME = r"(?:(?<=[.:] )|(?<= - ))[A-ZÁÉÍÓÚÑ][^•;,.:]{3,60}?"     # the LXIV dashes each reserva
UNBULLETED = re.compile(r"(" + NAME + r"), " + PARTY + r"(.{0,4000}?)(?=" + NAME + r", (?:de |del )(?:Morena|"
                        r"Partido|Movimiento Ciudadano)|[Ll]a Presidencia, de conformidad|$)")
# 11 December 2026: some actas narrate a lone reserva in prose ("se concede el
# uso de la palabra a la diputada X, de Morena, para presentar propuestas de
# modificación ...", "interviene la diputada X, de Morena, quien solicita ...
# que sus propuestas de modificación ... sean retiradas"), and the LXIV's dash
# a presenter and bullet each of their reservas ("- X, del PRI: • Al artículo
# ..."). Read only when no bulleted or dashed reserva is.
PROSE = re.compile(r"(?:a la diputada|al diputado|interviene la diputada|interviene el diputado) "
                   r"([A-ZÁÉÍÓÚÑ][^•;,.:]{3,60}?), " + PARTY +
                   r"(,? (?:para presentar propuestas? de modificación|quien solicita[^.]{0,200}?propuestas? de "
                   r"modificación).{0,4000}?)(?=[Ee]n votación nominal|$)")
NOMINAL = re.compile(r"[Ee]n votación nominal,? por (.{3,220}?),? se aprueba[n]?,? ([^.]{0,400})")
UNANIMOUS = re.compile(r"unanimidad (?:y mayoría calificada )?de (\S+(?: \S+){0,5}?) votos")
COUNT = re.compile(r"(\d+|[a-záéíóúñ]+(?: [a-záéíóúñ]+){0,5}?) (?:votos? )?"   # "veintidós" (16 Dec 2026)
                   r"(?:a favor|en pro|en contra|(?:en |de )?abs?t?enci\w*)")
NEAR = 3                                # SITL's tally and the acta's may differ by a late vote or two
# The LXIV's actas say "... en lo general y en lo particular los artículos no
# reservados" where the LXVI's say "lo no reservado" (10 December 2026). The
# LXV's say "se aprueban" too, and the LXIV's often open the vote mid-sentence
# ("Sin más oradores registrados en votación nominal, ...") (11 December 2026).
NO_RESERVADO = re.compile(r"(?=[Ee]n votación nominal,? por [^.]{3,220}?,? se aprueban?,? en lo general y en lo "
                          r"particular,? (?:lo no reservado|los artículos no reservados))")
SESSION = re.compile(r"Cámara de Diputados del Congreso de la Unión,? celebrada el (?:lunes|martes|miércoles|"
                     r"jueves|viernes|sábado|domingo) (\d{1,2}|primero|[a-záéíóúñ]+(?: y [a-z]+)?) de ([a-z]+) de "
                     r"(\d{4}|dos mil(?: [a-záéíóúñ]+(?: y [a-z]+)?)?)")
# THE LXI-LXIII's ACTAS (15 December 2026): dates spelled out ("celebrada el
# miércoles diez de marzo de dos mil diez"), the votes told in the past or
# present tense with the tally after the articles ("Se aprobaron en lo general
# y en lo particular los artículos no reservados por 359 votos, 3 en contra",
# "los artículos no impugnados por 380 votos en pro", "en votación nominal se
# aprobó el artículo 20 Bis, en términos del dictamen por 358 votos a favor"),
# and each reserva in prose ("Se concedió el uso de la palabra al diputado X,
# del Partido Y, para presentar propuesta de modificación al artículo ..., en
# votación económica ... se desechó"). Read only when no block opens the
# newer way.
# A sentence character, letting through an ordinal's point ("los artículos
# 1o., 2o. y 6o.") and a semicolon before the contra/abstention counts
# ("trescientos ochenta y nueve votos a favor; tres en contra").
_CH = r"(?:[^.;]|(?<=\d[oa])\.|; (?=[^.;]{0,40}?(?:en contra|abstenc)))"
OLD_VOTE = re.compile(r"(?:[Ee]n votación nominal,? )?(?:[Ss]e |[Ff]ue(?:ron)? )(?:aprueban?|aprob(?:ó|aron|ados?)),? "
                      r"(" + _CH + r"{0,400}?),? por ((?:mayoría calificada de |unanimidad de )?[^.;]{1,160}?votos"
                      + _CH + r"{0,120})")
# The count first: "En votación nominal, por 351 votos a favor, 130 en contra
# y 10 abstenciones, se aprobó en lo general, y en lo particular los
# artículos no impugnados ..." (the LXII, 28 September 2012).
OLD_VOTE_PRE = re.compile(r"[Ee]n votación nominal,? por ([^.;]{1,160}?votos" + _CH + r"{0,120}?),? se "
                          r"(?:aprueban?|aprob(?:ó|aron)),? (" + _CH + r"{0,400})")


# A nominal vote on one reserva: "... la propuesta de adición al artículo
# setenta y uno presentada por el diputado X, del Partido Y. En votación
# nominal se desecha por ciento sesenta y cinco votos a favor; doscientos trece
# en contra" (the LXI-LXIII, 16 December 2026). Its presenter is the last one
# named before it.
RVOTE = re.compile(r"[Ee]n votación nominal,? (no se admite|se desech\w+|se acept\w+|se admit\w+|se rechaz\w+)"
                   r"(?: a discusión)?,? por ([^.;]{1,160}?votos" + _CH + r"{0,120})")
RNAME = re.compile(r"([A-ZÁÉÍÓÚÑ][a-záéíóúñ]+(?: (?:de la |del |de |y )?[A-ZÁÉÍÓÚÑ][a-záéíóúñ]+){1,5}),? " + PARTY)


def reserva_votes(t):
    """[block] with one vote and its one reserva, per nominal vote on a reserva."""
    out, prev = [], 0
    for m in RVOTE.finditer(t):
        before = t[max(prev, m.start() - 1500):m.start()]
        prev = m.end()
        names = list(RNAME.finditer(before))
        tally = tally_of(m.group(2), "reserva")
        if not names or not tally:
            continue
        n = names[-1]
        verb = m.group(1).lower()
        fate = ("desechada" if "desech" in verb or "rechaz" in verb or verb.startswith("no ")
                else "aceptada" if "acept" in verb else "admitida")
        out.append({"reserved": "", "votes": [tally],
                    "reservas": [{"presenter": n.group(1).strip(), "party": n.group(2).strip(), "fate": fate,
                                  "text": (before[n.start():] + " " + m.group(0)).strip()[-600:]}]})
    return out


class _Vote:
    """An OLD_VOTE_PRE match read like an OLD_VOTE one: group(1) what, group(2) count."""
    def __init__(self, m):
        self.m = m

    def group(self, i):
        return self.m.group(2 if i == 1 else 1)

    def start(self):
        return self.m.start()

    def end(self):
        return self.m.end()


def old_votes(t):
    out = list(OLD_VOTE.finditer(t)) + [_Vote(m) for m in OLD_VOTE_PRE.finditer(t)]
    out.sort(key=lambda m: m.start())
    keep = []
    for m in out:                       # the two patterns can overlap on one sentence
        if keep and m.start() < keep[-1].end():
            continue
        keep.append(m)
    return keep
OLD_OPENS = re.compile(r"no reservad|no impugnad")
# The purpose first: "Se concedió el uso de la palabra para presentar sus
# propuestas de modificación a los artículos reservados 2o. y 6o. transitorios
# al diputado X, del Partido Y." (the LXI, 20 October 2011).
OLD_PURPOSE = re.compile(r"uso de la palabra (para (?:presentar|realizar|proponer|formular|referirse)[^•]{0,300}?) "
                         r"(?:al|a la) diputad[oa] ([A-ZÁÉÍÓÚÑ][^•;,.:]{3,60}?), " + PARTY +
                         r"(.{0,1500}?)(?=Se conced|Intervin|[Ee]n votación nominal|Se aprueb|Se aprob|$)")
# The LXI also lists them: "Presentan propuestas de modificación los
# diputados: X, del Partido Y, al artículo 5o., que ... se desechan; Z, ..."
# (an item names the article it is about, so a list of general-debate
# speakers never matches).
OLD_LIST = re.compile(r"(?:(?<=: )|(?<=; )|(?<= y ))([A-ZÁÉÍÓÚÑ][^•;,.:]{3,60}?), " + PARTY +
                      r"(,? (?:al artículo|a los artículos|en relación|con relación|para (?:presentar|proponer))"
                      r"(?:[^;]|;(?! [A-ZÁÉÍÓÚÑ][^;,.:]{3,60}?, (?:de |del )(?:Morena|Partido|Movimiento))){0,1500}?)"
                      r"(?=; [A-ZÁÉÍÓÚÑ]|\. En votación|\. Se aprob|$)")
OLD_RESERVA = re.compile(r"(?:\bal|\ba la|[Ii]ntervin\w+ (?:el|la)) diputad[oa] ([A-ZÁÉÍÓÚÑ][^•;,.:]{3,60}?), " + PARTY +
                         r"(,? (?:para (?:presentar|realizar|proponer|formular|referirse)|en relación)(?:.{0,1500}?))"
                         r"(?=Se conced|Intervin|Rectific|[Ee]n votación nominal|Se aprueb|Se aprob|$)")
MONTH_NAMES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre",
               "octubre", "noviembre", "diciembre"]
UNITS = {"un": 1, "uno": 1, "una": 1, "dos": 2, "tres": 3, "cuatro": 4, "cinco": 5, "seis": 6, "siete": 7,
         "ocho": 8, "nueve": 9, "diez": 10, "once": 11, "doce": 12, "trece": 13, "catorce": 14, "quince": 15,
         "dieciséis": 16, "dieciseis": 16, "diecisiete": 17, "dieciocho": 18, "diecinueve": 19, "veinte": 20,
         "veintiún": 21, "veintiuno": 21, "veintiuna": 21, "veintidós": 22, "veintidos": 22, "veintitrés": 23,
         "veintitres": 23, "veinticuatro": 24, "veinticinco": 25, "veintiséis": 26, "veintiseis": 26,
         "veintisiete": 27, "veintiocho": 28, "veintinueve": 29, "treinta": 30, "cuarenta": 40,
         "cincuenta": 50, "sesenta": 60, "setenta": 70, "ochenta": 80, "noventa": 90, "cien": 100,
         "ciento": 100, "doscientos": 200, "trescientos": 300, "cuatrocientos": 400, "quinientos": 500,
         "seiscientos": 600}


# The Gaceta files each day issue under the legislature sitting that day
# (10 December 2026: the LXIV's actas read too, and the LXV's once its votes
# carry their real titles; before, every day was asked under /Gaceta/66/ and
# the older votes' days were 404s or "unreadable").
LEGISLATURES = (61, 62, 63, 64, 65, 66)   # back to 2009 (15 December 2026)
LEGISLATURE = 66                        # the current one (kept for callers)


def day_url(iso):
    y, m, d = iso.split("-")
    return "{0}/Gaceta/{1}/{2}/{3}/{2}{4}{5}.html".format(BASE, leg_of(iso), y, MONTHS[int(m) - 1], m, d)


def is_reserved(title):
    """A vote on reserved articles, in any legislature's wording: the LXVI's
    "EN LO PARTICULAR LOS ARTÍCULOS RESERVADOS", the LXI-LXIII's mixed-case
    "en lo particular los artículos reservados, en sus términos" or "en lo
    particular, el artículo 35, fracción VIII, reservado" (15 December 2026);
    never the vote on "los artículos no reservados"."""
    t = (title or "").upper()
    return "EN LO PARTICULAR" in t and "RESERVAD" in t and "NO RESERVAD" not in t


def is_reserva_vote(title):
    """A nominal vote on one reserva itself: "(en lo particular, el artículo
    35, fracción VI, si se acepta la modificación propuesta)" (the LXI-LXIII,
    16 December 2026: 2011-10-25 held 45 such votes)."""
    t = (title or "").upper()
    return "SI SE ACEPTA" in t or "SI SE ADMITE" in t or "SI SE APRUEBA LA PROPUESTA" in t


def is_asked(title):
    return is_reserved(title) or is_reserva_vote(title)


def leg_of(iso):
    """The legislature sitting on an ISO date (LXI from 1 Sept 2009 to LXVI
    from 1 Sept 2024)."""
    for leg, start in ((66, "2024-09-01"), (65, "2021-09-01"), (64, "2018-09-01"), (63, "2015-09-01"),
                       (62, "2012-09-01")):
        if iso >= start:
            return leg
    return 61


def text_of(page):
    t = html.unescape(re.sub(r"<[^>]+>", " ", page or ""))
    return re.sub(r"\s+", " ", t).strip()


def fate_of(s):
    s = s.lower()
    if "se acepta y se incorpora" in s or ("se admite a discusión" in s and "se acepta" in s):
        return "aceptada"
    if "no se admite" in s or "se desecha" in s or "se desechó" in s or "no se admitió" in s:
        return "desechada"
    if "retira" in s or "retiró" in s:
        return "retirada"
    if "se aceptó" in s or "y acepta" in s:     # the LXI-LXIII, past tense (15 December 2026)
        return "aceptada"
    if "se admite a discusión" in s:
        return "admitida"
    if "se acepta" in s:                # "la propuesta de modificación, que, en votación económica, se acepta"
        return "aceptada"
    return None


def number(words):
    """A count as the acta prints it: "351", or spelled out ("trescientos
    cuarenta y dos", "una"). None when the words are not all a number."""
    if words.isdigit():
        return int(words)
    # "cincuentainueve" (an acta of 29 October 2015) is "cincuenta y nueve".
    words = re.sub(r"\b(treinta|cuarenta|cincuenta|sesenta|setenta|ochenta|noventa)i(?=[a-z])", r"\1 y ", words)
    total = 0
    for w in words.split():
        if w == "y":
            continue
        if w not in UNITS:
            return None
        total += UNITS[w]
    return total or None


def tally_of(counts, what):
    """The acta's counts in any of its wordings: "351 votos a favor y 124 en
    contra", "278 votos a favor, 25 en contra y 136 en abtención", "324 votos a
    favor, 119 en contra y una abstención", "368 votos a favor y 104
    abstenciones" (no contra), "unanimidad de 421 votos". None when no favor
    count is legible."""
    u = UNANIMOUS.search(counts)
    if u and number(u.group(1)):
        return {"favor": number(u.group(1)), "contra": 0, "abstencion": 0, "what": what.strip()}
    got = {}
    for m in COUNT.finditer(counts):
        words = m.group(1).split()
        n = None
        for i in range(len(words)):           # the longest tail that is a number ("de trescientos ...")
            n = number(" ".join(words[i:]))
            if n is not None:
                break
        if n is None:
            continue
        kind = m.group(0)
        key = "favor" if ("favor" in kind or "en pro" in kind) else "contra" if "contra" in kind else "abstencion"
        got.setdefault(key, n)
    if got and "favor" not in got:      # "por 359 votos, 3 en contra y 2 abstenciones" (the LXI)
        lead = re.match(r"(?:mayoría calificada de |unanimidad de )?(\S+(?: \S+){0,5}?) votos\b", counts)
        n = number(lead.group(1)) if lead else None
        if n:
            got["favor"] = n
    if not got:                         # "por 483 votos, se aprueba"
        n = number(re.sub(r"^(?:mayoría calificada )?de ", "", counts)[:-len(" votos")]) \
            if counts.endswith(" votos") else None
        got = {"favor": n} if n else {}
    if "favor" not in got:
        return None
    return {"favor": got["favor"], "contra": got.get("contra", 0), "abstencion": got.get("abstencion", 0),
            "what": what.strip()}


def spelled(words):
    """'10', 'primero', 'diez', 'veintiuno', '2010', 'dos mil diez' -> int, or None."""
    w = (words or "").strip()
    if w.isdigit():
        return int(w)
    if w == "primero":
        return 1
    if w.startswith("dos mil"):
        rest = w[len("dos mil"):].strip()
        n = number(rest) if rest else 0
        return 2000 + n if n is not None else None
    return number(w)


def narrating(text, date):
    """The parts of an issue's text that narrate the sitting(s) of `date`:
    from each acta heading of that day to the next acta heading. None of the
    text when no acta of that day is printed."""
    heads = []
    for m in SESSION.finditer(text):
        day, year = spelled(m.group(1)), spelled(m.group(3))
        if m.group(2) in MONTH_NAMES and day and year:
            heads.append((m.start(), "{0}-{1:02d}-{2:02d}".format(year, MONTH_NAMES.index(m.group(2)) + 1, day)))
    return " ".join(text[a:(heads[i + 1][0] if i + 1 < len(heads) else len(text))]
                    for i, (a, day) in enumerate(heads) if day == date)


def parse_acta(page, date=None):
    """Per dictamen discussed in particular: the reserved articles, the
    reservas (presenter, group, fate, words) and the nominal votes. A block
    opens at the vote on "lo no reservado" (every acta prints it, whatever
    else it says about the reservas) and runs to the next such vote or the
    next point of business. With `date`, only the acta(s) of that sitting."""
    t = text_of(page)
    if date:
        t = narrating(t, date)
    out = []
    starts = [m.start() for m in NO_RESERVADO.finditer(t)]
    if not starts:
        return parse_old(t) + [b for b in reserva_votes(t)]
    for i, a in enumerate(starts):
        blk = t[a:starts[i + 1] if i + 1 < len(starts) else len(t)]
        end = blk.find("El siguiente punto del orden del día")
        blk = blk if end < 0 else blk[:end]
        later = [m for m in NOMINAL.finditer(blk) if m.start() > 0]
        if later:                       # the block closes with the vote on the reserved articles,
            blk = blk[:later[0].end()]  # not the next dictamen's votes "en un solo acto"
        before = t[max(0, a - 3000):a]
        r = before.rfind("se han reservado")
        votes = [v for v in (tally_of(c, w) for c, w in NOMINAL.findall(blk)) if v]
        reservas = []
        for rx in ((RESERVA, UNBULLETED, PROSE) if "•" in blk else (UNBULLETED, PROSE)):
            reservas = [{"presenter": re.sub(r"^(?:El|La) diputad[oa] ", "", m.group(1).strip()),
                         "party": m.group(2).strip(),
                         "fate": fate_of(m.group(3)), "text": m.group(3).strip()[:600]}
                        for m in rx.finditer(blk)]
            if reservas:
                break
        block = {"reserved": before[r:][:1500] if r >= 0 else "", "votes": votes, "reservas": reservas}
        if block not in out:            # an issue can print the same acta twice
            out.append(block)
    return out + [b for b in reserva_votes(t) if b not in out]


def parse_old(t):
    """parse_acta for the LXI-LXIII's wording (OLD_VOTE, OLD_RESERVA): a
    dictamen opens at a vote on the articles "no reservados" / "no impugnados";
    each later vote up to the next such vote (or the next point of business)
    is a vote on reserved articles, and owns the reservas narrated since the
    vote before it (the old actas vote article by article)."""
    votes = old_votes(t)
    out = []
    for i, m in enumerate(votes):
        if not OLD_OPENS.search(m.group(1)):
            continue
        opening = tally_of(m.group(2), "no reservado")
        before = t[max(0, m.start() - 1500):m.start()]
        prev = m.end()
        for nxt in votes[i + 1:]:
            if OLD_OPENS.search(nxt.group(1)):
                break                   # the next dictamen
            seg = t[prev:nxt.start()]
            if "El siguiente punto del orden del día" in seg:
                break
            closing = tally_of(nxt.group(2), nxt.group(1))
            reservas = []
            for rx in ((RESERVA, OLD_RESERVA, OLD_LIST) if "•" in seg else (OLD_RESERVA, OLD_LIST)):
                reservas = [{"presenter": re.sub(r"^(?:El|La) diputad[oa] ", "", r.group(1).strip()),
                             "party": r.group(2).strip(), "fate": fate_of(r.group(3)),
                             "text": r.group(3).strip()[:600]} for r in rx.finditer(seg)]
                if reservas:
                    break
            if not reservas:
                reservas = [{"presenter": r.group(2).strip(), "party": r.group(3).strip(),
                             "fate": fate_of(r.group(4)), "text": (r.group(1) + r.group(4)).strip()[:600]}
                            for r in OLD_PURPOSE.finditer(seg)]
            prev = nxt.end()
            block = {"reserved": before, "votes": [v for v in (opening, closing) if v], "reservas": reservas}
            if closing and block not in out:
                out.append(block)
    return out


def match(block, divisions):
    """The one stored vote whose (favor, contra) equal the block's nominal vote
    on the reserved articles (never the 'lo no reservado' vote), else the one
    within NEAR votes of it, else None."""
    votes = [v for v in block["votes"] if "no reservado" not in v["what"]]
    keys = {d["division_key"] for v in votes for d in divisions
            if (d["favor"], d["contra"]) == (v["favor"], v["contra"])}
    if not keys:                        # SITL counted a vote or two the acta did not (or the reverse)
        keys = {d["division_key"] for v in votes for d in divisions
                if abs(d["favor"] - v["favor"]) + abs(d["contra"] - v["contra"]) <= NEAR}
    return keys.pop() if len(keys) == 1 else None


# ONE VOTE, ONE BLOCK, A FEW VOTES APART (18 December 2026): the acta's count
# can differ from SITL's by more than NEAR when late votes are added (Ley de
# Ingresos 2017: SITL 250-198, acta 248-193). When the day's minutes narrate
# exactly one vote on reserved articles, and no other reserved-articles vote
# of that day comes near it, that block is the vote's if the two differ by
# no more than DRIFT votes and 3 per cent of the vote.
DRIFT = 10


def lone_drift(c, blocks, divs):
    particular = [(day, b, v) for day, b in blocks for v in b["votes"]
                  if "no reservado" not in v["what"] and "general" not in v["what"]]
    if len({(v["favor"], v["contra"]) for _d, _b, v in particular}) != 1:
        return []
    day, b, v = particular[0]
    gap = abs(c["favor"] - v["favor"]) + abs(c["contra"] - v["contra"])
    if gap > DRIFT or gap > 0.03 * (c["favor"] + c["contra"]):
        return []
    near = [d for d in divs if d["division_key"] != c["division_key"]
            and abs(d["favor"] - v["favor"]) + abs(d["contra"] - v["contra"]) <= 2 * DRIFT]
    if near:
        return []
    return [(day, b)]


def candidates(conn):
    """Reserved-articles votes with a tally and no reservas stored (or only
    reservas stored before REREAD_BEFORE: read once more, then restamped),
    newest first."""
    return [dict(zip(("division_key", "date", "favor", "contra"), r[:4])) for r in conn.execute(
        "SELECT d.division_key, d.date, d.favor, d.contra, d.title FROM mx_divisions d WHERE d.chamber='diputados' "
        "AND d.legislature IN ({0}) AND (d.title LIKE '%reservad%' OR d.title LIKE '%si se acept%' OR "
        "d.title LIKE '%si se admit%' OR d.title LIKE '%si se aprueba la propuesta%') AND d.favor IS NOT NULL AND COALESCE((SELECT MAX(r.first_seen) FROM mx_reservas r "
        "WHERE r.division_key = d.division_key), '') < ? ORDER BY d.date DESC, d.division_key DESC".format(
        ",".join(str(n) for n in LEGISLATURES)),
        (REREAD_BEFORE,)) if is_asked(r[4])]


# THE VOTE'S OWN TITLE NAMES THE RESERVA (18 December 2026): "(en lo
# particular el artículo 6, si se admite a discusión la modificación propuesta
# por la diputada Verónica Delgadillo García)" is a roll call on one deputy's
# reserva; "con la modificación propuesta por el diputado X y aceptada por la
# asamblea" an article voted with one accepted. 42 of 294 votes still asked
# (mostly LXII-LXIII) need no acta: the official title and tally are the record.
TITLE_ASKED = re.compile(
    r"si se (acepta|admite)( a discusi[oó]n)?,? (?:la |las )?(?:modificaci[oó]n(?:es)?|propuestas?|"
    r"adici[oó]n(?:es)?|reserva)?\s*(?:propuesta\s+|presentada\s+)?(?:por|de|del)\s+(?:el |la )?"
    r"diputad[oa]s?\s+([A-ZÁÉÍÓÚÑ][^,;().]+?)(?=[,;).]|\s+del\s+Grupo|\s+y\s+|$)", re.I)
# "si se admite a discusión la modificación al anexo 18, propuesta por el
# diputado Ricardo Monreal Avila"; "si se admiten ... propuestas por los
# diputados X y Y" (one reserva each).
TITLE_ASKED_LATE = re.compile(
    r"si se (acepta|admite)n?( a discusi[oó]n)?[^()]{0,300}?\bpropuestas?\s+(?:por|de|del)\s+"
    r"(?:el |la |los |las )?diputad[oa]s?\s+([A-ZÁÉÍÓÚÑ][^,;().]+?)(?=[,;).]|\s+del\s+Grupo|$)", re.I)
TITLE_ACCEPTED = re.compile(r"con la modificaci[oó]n propuesta por (?:el |la )?diputad[oa] ([A-ZÁÉÍÓÚÑ][^,;()]+?) "
                            r"y aceptada por la asamblea", re.I)


def _fold(text):
    import unicodedata
    return "".join(ch for ch in unicodedata.normalize("NFKD", text or "") if not unicodedata.combining(ch)).lower()


def title_reserva(title, favor, contra):
    """{presenter, fate, text} when the vote's title names one deputy's reserva, else None."""
    m = TITLE_ASKED.search(title or "") or TITLE_ASKED_LATE.search(title or "")
    if m and favor is not None and contra is not None:
        won = favor > contra
        fate = ("admitida" if m.group(2) or m.group(1).lower() == "admite" else "aceptada") if won else "desechada"
        return {"presenter": m.group(3).strip(), "fate": fate, "text": m.group(0)}
    m = TITLE_ACCEPTED.search(title or "")
    if m:
        return {"presenter": m.group(1).strip(), "fate": "aceptada", "text": m.group(0)}
    return None


def member_party(conn, legislature, name):
    """The party of the one member of the legislature whose listed name holds
    every word of `name`, else None."""
    words = set(_fold(name).split())
    hits = {p for n, p in conn.execute("SELECT name, party FROM mx_members WHERE legislature = ?", (legislature,))
            if words <= set(_fold(n).replace(",", " ").split())}
    return hits.pop() if len(hits) == 1 else None


def from_titles(conn, todo, tax, today, log=print):
    """Store the reservas the votes' titles name; returns the keys done."""
    done = set()
    for c in todo:
        row = conn.execute("SELECT title, legislature, gaceta_tabla FROM mx_divisions WHERE division_key = ?",
                           (c["division_key"],)).fetchone()
        r = title_reserva(row[0], c["favor"], c["contra"]) if row else None
        if not r:
            continue
        names = [n.strip() for n in re.split(r"\s+y\s+", r["presenter"])]
        if len(names) > 1 and not all(len(n.split()) >= 2 for n in names):
            names = [r["presenter"]]
        rows = [dict(r, presenter=n, party=member_party(conn, row[1], n)) for n in names]
        url = ("https://gaceta.diputados.gob.mx" + row[2]) if row[2] else None
        store(conn, c["division_key"], {"reservas": rows}, url, tax, today)
        cs.mark_read(conn, "mx", "reservas/" + c["division_key"], "reservas", c["date"], "from title", 1, 0, 0,
                     today, "asked")
        conn.commit()
        done.add(c["division_key"])
        log("  [reservas] {0} {1}: {2} reserva(s) from the vote's title".format(c["division_key"], c["date"],
                                                                                len(rows)))
    return done


def store(conn, key, block, url, tax, today):
    conn.execute("DELETE FROM mx_reservas WHERE division_key = ?", (key,))
    for i, r in enumerate(block["reservas"], 1):
        areas, terms, tier = courts.classify(tax, r["text"] or "")
        conn.execute("INSERT OR REPLACE INTO mx_reservas (division_key, seq, presenter, party, fate, text, "
                     "acta_url, areas, matched_terms, tier, first_seen) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                     (key, i, r["presenter"], r["party"], r["fate"], r["text"], url, json.dumps(areas),
                      json.dumps(terms, ensure_ascii=False), tier, today))
    conn.commit()


def run(conn, client, today, tax, budget=None, log=print):
    """(votes read, reservas stored, gaps)."""
    started = time.monotonic()
    todo = candidates(conn)
    # Never-asked votes first, then the longest since asked (15 December 2026:
    # with the LXI-LXIII added, every run spent its clock re-asking the same
    # newest gaps and never reached 2009). Each ask is noted in mx_record_reads
    # ('reservas/<division_key>', status 'asked'); a vote with reservas stored
    # leaves the candidates as before.
    cs.ensure_schema(conn, ("mx",))
    titled = from_titles(conn, todo, tax, today, log)
    todo = [c for c in todo if c["division_key"] not in titled]
    asked = dict(conn.execute("SELECT doc_id, read_on FROM mx_record_reads WHERE doc_id LIKE 'reservas/%'"))
    by_date = {}
    for c in todo:
        by_date.setdefault(c["date"], []).append(c)
    rank = {d: min(asked.get("reservas/" + c["division_key"], "") for c in cs_) for d, cs_ in by_date.items()}
    order = sorted(by_date, key=lambda d: (rank[d], [-ord(ch) for ch in d]))

    def note(c, outcome, n=0):
        cs.mark_read(conn, "mx", "reservas/" + c["division_key"], "reservas", c["date"], outcome, n, 0, 0,
                     today, "asked")
        conn.commit()

    read, stored, gaps = len(titled), len(titled), 0
    for date in order:
        if budget and time.monotonic() - started > budget:
            log("  mx-reservas: budget spent; {0} vote day(s) wait for next run".format(len(by_date)))
            break
        # Only the day's reserved-articles votes: a "lo no reservado" vote or
        # another law's vote with the same tally (both unanimous, 481-0) made
        # the match ambiguous and left the reservas a gap (11 December 2026).
        divs = [dict(zip(("division_key", "favor", "contra"), r[:3])) for r in conn.execute(
            "SELECT division_key, favor, contra, title FROM mx_divisions WHERE chamber='diputados' AND "
            "legislature=? AND date=?", (leg_of(date), date)) if is_asked(r[3])]
        blocks, days = [], []           # (issue day, block): every acta of `date`, wherever printed
        d = datetime.date.fromisoformat(date)
        for k in range(1, LOOKAHEAD + 1):
            day = (d + datetime.timedelta(days=k)).isoformat()
            if day > today:
                break
            try:
                page = client.get_text(day_url(day), FEED, "gaceta-{0}".format(day), fallback_encoding="cp1252")
            except FetchError as exc:
                if "404" in str(exc):
                    continue
                db.record_gap(conn, FEED, "Gaceta of {0} unreadable: {1}".format(day, str(exc)[:110]), today)
                gaps += 1
                break
            got = parse_acta(page, date)
            if got:
                days.append(day)
                blocks += [(day, b) for b in got]
                if all(any(match(b, divs) == c["division_key"] for _, b in blocks) for c in by_date[date]):
                    break               # every vote of the day has its block
        if not blocks:
            for c in by_date[date]:     # no acta yet (or none narrated): asked again, after the others
                note(c, "no acta")
            continue
        for c in by_date[date]:
            read += 1
            hits = [(day, b) for day, b in blocks if match(b, divs) == c["division_key"]]
            # Two reserva votes with one tally but different presenters are
            # not one acta printed twice: left a gap (16 December 2026).
            if len({tuple((v["favor"], v["contra"]) for v in b["votes"]) for _, b in hits}) == 1 and not (
                    any(v["what"] == "reserva" for _, b in hits for v in b["votes"])
                    and len({tuple(r["presenter"] for r in b["reservas"]) for _, b in hits}) > 1):
                hits = [max(hits, key=lambda h: len(h[1]["reservas"]))]    # one dictamen, printed twice
            if not hits:
                hits = lone_drift(c, blocks, divs)
            if len(hits) != 1:
                db.record_gap(conn, FEED, "{0} ({1}): no acta block of {2} matches its tally {3}-{4}".format(
                    c["division_key"], date, ", ".join(days), c["favor"], c["contra"]), today)
                gaps += 1
                note(c, "no matching acta block")
                continue
            day, hit = hits[0]
            store(conn, c["division_key"], hit, day_url(day), tax, today)
            stored += len(hit["reservas"])
            note(c, "read", len(hit["reservas"]))
            log("  [reservas] {0} {1}: {2} reserva(s)".format(c["division_key"], date, len(hit["reservas"])))
    return read, stored, gaps


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--raw-dir", default=os.path.join(ROOT, "data", "raw"))
    ap.add_argument("--budget-seconds", type=float, default=600)
    args = ap.parse_args(argv)
    today = datetime.date.today().isoformat()
    conn = db.init_db(db.connect(args.db))
    mx_store.ensure_schema(conn)
    client = guard(HttpClient(raw_dir=args.raw_dir), FEED)
    read, stored, gaps = run(conn, client, today, courts.load_taxonomy("mx"), args.budget_seconds)
    print("mx-reservas: {0} reserved-articles vote(s) read, {1} reserva(s) stored, {2} gap(s).".format(
        read, stored, gaps))
    conn.close()
    return 3 if gaps else 0


if __name__ == "__main__":
    sys.exit(main())
