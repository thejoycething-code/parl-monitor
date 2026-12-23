"""Who is given the floor in a Latin American sitting, from its words (15 December 2026).

src/es_youtube.py's `turns` reads a name on one side of "la palabra". Latin America's chairs use both, often in one
sitting: "Tiene la palabra el senador Renzo Trisotti" and "Senador Dionisio Amarilla, tiene la palabra"; and other
verbs: "ofrecemos la palabra al honorable diputado Raúl Pineda" (Panama), "dejo en el derecho de palabra al diputado
Orlando Camacho" (Venezuela), "se otorga el uso de la palabra a la asambleísta" (Ecuador). A name read on the wrong
side is the member who has just finished. Brazil's do the same ("Com a palavra, o senador Confúcio", "Deputado Hildo,
com a palavra"), and Mexico's and Argentina's local chairs "el uso de la voz". The captions also write names as they sound ("Rafael Yamalliro" for
Yamashiro), so a name is compared by sound and, where the chamber's roster is in the store, must be nearer to the
member asked for than to any other.
"""

from __future__ import annotations

import difflib
import functools
import re

from src import es_video as ev

TITLES = {"senador", "senadora", "senado", "diputado", "diputada", "representante", "legislador", "legisladora",
          "asambleista", "congresista", "parlamentario", "parlamentaria", "doctor", "doctora", "senor", "senora",
          "don", "dona", "honorable", "estimado", "estimada", "colega", "companero", "companera", "ciudadano",
          "ciudadana", "parlamentarios", "jefe", "jefa", "licenciado", "licenciada", "nacional", "deputado", "deputada", "doutor", "doutora", "nobre", "eminente", "ilustre", "nacionales", "ingeniero", "ingeniera",
          # the member's role in a committee, before the name (21 December 2026): "Passo a palavra ao relator, senador
          # Magno Malta", "tiene la palabra el ponente, representante ..."
          "relator", "relatora", "ponente", "autor", "autora",
          # ranks and ballot honorifics before the name (22 December 2026): "relator, deputado Coronel Alberto Feitosa",
          # "deputado professor Cleiton", "Delegado Waldir", "Pastor Eurico", "Capitán ..."
          "coronel", "capitao", "capitan", "tenente", "teniente", "sargento", "comandante", "delegado", "delegada",
          "pastor", "pastora", "professor", "professora", "profesor", "profesora"}
MEMBER = {"senador", "senadora", "senado", "diputado", "diputada", "representante", "legislador", "legisladora",
          "asambleista", "congresista", "deputado", "deputada"}
FLOOR = {"palabra", "palavra", "voz"}
FILLERS = {"ao", "o", "os", "as", "da", "do", "dos", "para", "pra", "vossa", "excelencia", "proximo", "ultimo",
           "el", "la", "al", "a", "los", "las", "ahora", "entonces", "eh", "tambien", "nuestro", "nuestra", "su",
           "distinguido", "distinguida", "hasta", "por", "favor", "del", "de"}
CUES = {"tiene", "tienen", "tenga", "tendra", "concedo", "concede", "concedemos", "conceder", "concederle", "ofrezco",
        "ofrecemos", "ofrecer", "doy", "damos", "dar", "darle", "dando", "da", "otorga", "otorgo", "otorgamos",
        "otorgar", "otorgarle", "otorgara", "dejo", "dejamos", "cedo", "cedemos", "paso", "pasamos", "demosle", "demos", "sede",
        "com", "passo", "passa", "tem", "dou", "devolvo", "devuelvo", "darei", "daremos", "concedida", "convido", "hara", "hace", "usara", "corresponde", "sigue"}
NOT_THEM = {"presidente", "presidenta", "ministro", "ministra", "viceministro", "viceministra", "vicepresidente",
            "vicepresidenta", "secretario", "secretaria", "canciller", "gobernador", "gobernadora"}
STOP = {"obrigado", "obrigada", "muito", "pelo", "pela", "seguido", "seguida", "depois", "sao", "senhor", "senhora",
        "partido", "bancada", "para", "quien", "que", "minutos", "minuto", "segundos", "presidente", "presidenta", "en",
        "se", "gracias", "muchas", "buenos", "buenas", "por", "sobre", "como", "con", "hasta", "tiene", "del", "y",
        "si", "no", "muy", "mientras", "adelante", "micrófono", "sonido", "dele", "tres", "cinco", "diez", "quince",
        "usted", "ustedes", "eh", "entonces", "ahora", "bien", "okay", "ya", "este", "esta", "es", "un", "una", "me",
        "senor", "senora", "senores", "palabra", "uso", "solicita", "pide"}
SMALL = {"de", "la", "del", "los", "las", "da", "do", "dos", "das", "e"}
THANKS = {"gracias", "obrigado", "obrigada"}
OPEN_END = 600                  # seconds given to the last turn, which no handover ends
LONGEST = 900
NEAR = 0.74                     # two words that sound the same name
CLEAR = 0.12                    # how much nearer another member must be before the turn is theirs


@functools.lru_cache(maxsize=200000)
def sound(word):
    """A word by its Spanish sound: "Yamashiro" and "Yamalliro" near, "Vial" and "Bial" the same."""
    w = re.sub(r"[^a-z]", "", ev.fold(word))
    w = re.sub(r"eaux?$", "o", w)               # a French surname as Spanish captions hear it: "Moreau", "Moró"
    for a, b in (("ll", "y"), ("sh", "s"), ("ph", "f"), ("qu", "k"), ("ck", "k"), ("ch", "x"), ("gue", "ge"),
                 ("gui", "gi"), ("h", ""), ("v", "b"), ("w", "gu"), ("z", "s"), ("ce", "se"), ("ci", "si"), ("c", "k"),
                 ("j", "y")):
        w = w.replace(a, b)
    return re.sub(r"(.)\1+", r"\1", w)


@functools.lru_cache(maxsize=400000)
def near(a, b):
    a, b = sound(a), sound(b)
    if not a or not b:
        return 0.0
    if a == b:
        return 1.0
    if abs(len(a) - len(b)) > 4:
        return 0.0
    r = difflib.SequenceMatcher(None, a, b).ratio()
    return r if a[0] == b[0] or r > 0.8 else r - 0.1


def tokens(name):
    """The words of a name that tell one member from another, in the order written."""
    return [w for w in re.sub(r"[^a-z ]", " ", ev.fold(name.replace("-", " "))).split()
            if len(w) > 2 and w not in ("del", "los", "las", "san", "von", "dos", "das")]


def _f(words, k):
    return re.sub(r"[^a-z0-9]", "", ev.fold(words[k][1])) if 0 <= k < len(words) else ""


def _ends(words, k):
    return bool(re.search(r"[.?!]$", words[k][1])) if 0 <= k < len(words) else True


def handovers(words, roster=()):
    """Every time the chair gives the floor -> [(index of the phrase's first word, index of the first word after the
    name, the name's words, member title heard?)]. A phrase with no name read ("tiene la palabra, por favor") still
    ends the turn before it."""
    out = []
    for i in range(1, len(words)):
        if _f(words, i) not in FLOOR:
            continue
        first = i
        while first > max(0, i - 7) and _f(words, first - 1) in {"la", "de", "uso", "el", "derecho", "en", "del", "su",
                                                                  "a", "da", "o"}:
            first -= 1
        cue = next((k for k in range(first - 1, max(-1, first - 4), -1) if _f(words, k) in CUES), None)
        bare = cue is None and first < i and (first == 0 or _ends(words, first - 1)) and _f(words, i + 1) in MEMBER
        if cue is None and not bare:
            continue
        begin = cue if cue is not None else first
        name, stop, title = _after(words, i)
        if not name:
            name, title = _before(words, begin)
            stop = i + 1
        if not name and not (cue is not None and _f(words, cue) in ("tiene", "tienen", "com") and _ends(words, i)):
            continue                             # "vamos a dar la palabra a todos": nobody given it yet
        if out and begin - out[-1][1] <= 3 and (not out[-1][2] or not name):     # "tiene la palabra, tiene la palabra el ..."
            last = out.pop()
            out.append((last[0], max(stop, last[1]), name or last[2], title or last[3]))
            continue
        out.append((begin, stop, name, title))
    taken = [(b, s) for b, s, _n, _t in out]
    out += [c for c in called(words, roster) if not any(b - 8 <= c[0] <= s + 4 for b, s in taken)]
    return sorted(out)


def called(words, roster=()):
    """The floor given with the title and name alone, answered to the chair: "Gracias, senadora. Diputado Sotelo.
    Gracias, señora presidenta."; or with the name alone where the roster knows it (the Dominican Cámara's
    "Eugenio Cedeño Areche. Gracias, mi presidente.")."""
    out = []
    for i in range(1, len(words) - 3):
        titled = _f(words, i) in MEMBER
        j = i - 1
        while titled and j > i - 3 and _f(words, j) == "eh":
            j -= 1                               # "Sí, adelante eh diputada Pérez Reyes." (Chihuahua, 17 December 2026)
        start = j if titled and _f(words, j) in ("si", "bien", "adelante") else i     # "Sí, diputada Moroa."
        # "Presidente Sí, adelante diputada ...": the member's aside, then the chair's "sí," with no stop before it
        yes = titled and _f(words, start) == "adelante" and _f(words, start - 1) == "si" and words[start - 1][1].endswith(",")
        if not (_ends(words, start - 1) or yes) or not titled and (not roster or not words[i][1][:1].isupper()) \
                or titled and _ends(words, i):
            continue
        k, name = i + 1 if titled else i, []
        while k < len(words) and len(name) < 5:
            w = _f(words, k)
            if w in SMALL and name:
                k += 1
                continue
            if not words[k][1][:1].isupper() or w in STOP or w in TITLES:
                break
            name.append(w)
            k += 1
            if _ends(words, k - 1):
                break
        invited = titled and start < i and _f(words, start) == "adelante"
        # the transcript may run the invitation into the member's reply, unstopped (Chihuahua's Programación,
        # Presupuesto y Hacienda Pública, 17 December 2026): "Sí, adelante diputada Pérez Reyes Gracias, solamente ..."
        unstopped = invited and words[min(k, len(words) - 1)][1][:1].isupper() and _f(words, k) in (
            "gracias", "muchas", "buenos", "buenas", "con")
        if not name or not (_ends(words, k - 1) or unstopped):
            continue
        reply = [_f(words, j) for j in range(k, k + 7)]     # "Sí, comenzamos. Sí. Muy breve, presidente."
        if titled and start < i and _f(words, start) == "adelante":
            # Yucatán's committee chair (22 December 2026): "Adelante, diputado Roger. Eh, mira, ..." and "Adelante,
            # diputada Larisa. Gracias, diputado.": the invitation itself, whatever the reply
            out.append((i, k, name, True))
            continue
        if titled and (start < i or reply[0] == "bueno") and (reply[:2] in (
                ["muy", "buenos"], ["muy", "buenas"], ["buenos", "dias"], ["buenas", "tardes"], ["buenas", "noches"])
                or reply[0] == "bueno" and reply[1] in ("sean", "buenos", "buenas", "muchas", "gracias", "senor", "presidente")):
            # and El Salvador's (22 December 2026): "Diputado Soriano. Bueno, sean bienvenidos a la comisión ..."
            # a Mexican state committee's chair (22 December 2026): "Sí, diputado Millán. Muy buenos días, tardes ya ..."
            out.append((i, k, name, True))
            continue
        if set(reply) & {"presidente", "presidenta"} and reply[0] in (
                "gracias", "muchas", "muchisimas", "obrigado", "obrigada", "muito", "senhor", "senhora", "presidente", "presidenta", "si", "senor", "senora", "buenos", "buenas",
                "eh", "bueno") and (titled or len(name) > 1 and max(score(name, n) for n in roster) >= 0.9):
            out.append((i, k, name, True))
    return out


# Honduras's chair gives the department before the name: "el diputado por el departamento del Paraíso Walter Chávez"
DEPARTMENTS = {tuple(d.split()) for d in (
    "atlantida", "choluteca", "colon", "comayagua", "copan", "cortes", "paraiso", "francisco morazan", "gracias a dios",
    "intibuca", "islas de la bahia", "la paz", "lempira", "ocotepeque", "olancho", "santa barbara", "valle", "yoro")}


def _past_department(words, k):
    """The index after "por (el departamento de) <department>", or k when it isn't that."""
    if _f(words, k) != "por":
        return k
    n = k + 1
    while _f(words, n) in ("el", "departamento", "de", "del"):
        n += 1
    for size in (4, 3, 2, 1):
        if tuple(_f(words, j) for j in range(n, n + size)) in DEPARTMENTS:
            return n + size
    return k


ORDER = {("pela", "ordem")}                     # a point of order: "a palavra, pela ordem, deputado ..."


def _after(words, i):
    """The name that follows "la palabra", through its titles -> (words, index after it, title heard?)."""
    k, title, led = i + 1, False, False
    if _ends(words, i):                          # "tiene la palabra. Gracias, presidente": named before
        return [], k, False
    while k < len(words) and k < i + 9 and (_f(words, k) in TITLES or _f(words, k) in FILLERS or _f(words, k) == "por"
                                            or (_f(words, k), _f(words, k + 1)) in ORDER):
        if (_f(words, k), _f(words, k + 1)) in ORDER:
            k += 2                               # "a palavra, pela ordem, deputado Sargento Lima" (Santa Catarina,
            continue                             # 15 December 2026): a point of order, the member's turn all the same
        past = _past_department(words, k)
        if past > k:
            k, led = past, True
            break
        if _f(words, k) == "por" and _f(words, k) not in FILLERS:
            break
        title = title or _f(words, k) in MEMBER
        led = True
        if _ends(words, k):
            return [], k, False
        k += 1
    if _f(words, k) in NOT_THEM:
        return [_f(words, k)], k + 1, False
    if not title and not words[min(k, len(words) - 1)][1][:1].isupper():
        return [], k, False
    name = []
    while k < len(words) and len(name) < 5:
        w = _f(words, k)
        if w in STOP or not w or w.isdigit():
            if w in ("eh", "el", "se") and not name:
                k += 1
                continue
            break
        if w in TITLES:
            if name:
                break
        elif not words[k][1][:1].isupper() and w not in SMALL and name:
            break
        elif name and words[k - 1][1].endswith(",") and words[k][1].strip(",.").isupper():
            break                                # "senadora Leila Barros, PSB, Distrito Federal"
        elif w not in SMALL:
            name.append(w)
        k += 1
        if _ends(words, k - 1) and len(words[k - 1][1]) > 2:
            break
    return name, k, title


def _before(words, begin):
    """The name in the same sentence just before "tiene la palabra" -> (words, title heard?)."""
    name, title, k = [], False, begin - 1
    while k >= 0 and k > begin - 9 and not (_ends(words, k) and len(words[k][1]) > 3):
        w = _f(words, k)
        if w in MEMBER or w in TITLES:
            title = w in MEMBER
            if name:
                break
        elif w in NOT_THEM:
            return [w], False
        elif w in STOP or not w or (not words[k][1][:1].isupper() and w not in SMALL):
            if name:
                break
        elif w not in SMALL:
            name.insert(0, w)
        k -= 1
    if len(name) > 2 and "paraiso" in name[:2]:              # "diputado por El Paraíso Gustavo González"
        name = name[name.index("paraiso") + 1:]
    return name[:5], title


def score(heard, person, given=""):
    """How near the words heard are to a person's name, 0 to 1: each heard word against the nearest of the name's.
    `given`: the person's given name, never enough alone ("Iván")."""
    own = tokens(person)
    heard = [h for h in heard if len(h) > 2]
    if not heard or not own:
        return 0.0
    got = [max(near(h, o) for o in own) for h in heard]
    if given and all(near(h, given) >= NEAR for h in heard) or max(got) < NEAR:
        return 0.0
    plain = sum(g if g >= 0.6 else 0.0 for g in got) / len(got)
    # every word of a name of two or more said, with one the request left out (22 December 2026: Sonora's chair
    # gave the floor to "Gabriela Daniza Félix", asked for as "Gabriela Félix"): near, short of a perfect match
    named = [o for o in own if len(o) > 2]
    if len(named) >= 2 and len(heard) == len(named) + 1 and all(max(near(h, o) for h in heard) >= NEAR for o in named):
        return max(plain, 0.9)
    return plain


def given_first(name):
    """"ABDALA SCHWARZ, PABLO DANIEL" -> "PABLO DANIEL ABDALA SCHWARZ"."""
    return " ".join(p.strip() for p in reversed(name.split(",", 1))) if "," in name else name


AGAIN = 60.0


def _called_again(heard, name):
    """The next handover is to the same member, by the whole name or either part of it ("Deputada Soraia")."""
    own = [w for w in tokens(name) if len(w) > 2]
    said = [w for w in tokens(" ".join(heard)) if len(w) > 2]
    return bool(said) and all(any(near(o, w) >= NEAR for o in own) for w in said)


def turns(words, name, roster=()):
    """The asked member's turns -> ([(from, to, heard name)], [other members of a name as near]). `roster`: the
    chamber's members' names; a turn nearer to another of them is that member's."""
    roster = [given_first(r) for r in roster]
    words = [w for w in words if re.search(r"\w", w[1]) and not w[1].startswith("[")]        # ">>", "[aplausos]"
    marks = handovers(words, roster)
    asked = [name] + [r for r in roster if same(name, r)]
    rest = [r for r in roster if r not in asked]
    out, alike = [], set()
    given = (tokens(name) + ["", ""])[0] if len(tokens(name)) > 1 else ""
    if rest and not any(near(given, w) >= NEAR for n in rest for w in tokens(n)):
        given = ""                               # "o senador Confúcio": the only one of that name
    again = False                                # the chair gives them the floor twice, talking in between
    for n, (begin, stop, heard, _title) in enumerate(marks):
        twice, again = again, False
        mine = 1.0 if twice else max(score(heard, a, given) for a in asked) if heard else 0.0
        if mine < NEAR:
            continue
        rivals = [(score(heard, r), r) for r in rest]
        best = max(rivals, default=(0.0, ""))
        if best[0] > mine + CLEAR or (best[0] > mine and best[0] >= 0.97):
            continue
        alike |= {r for s, r in rivals if s >= mine - 0.02 and s >= 0.9}
        lo = words[min(stop, len(words) - 1)][0]
        hi = words[marks[n + 1][0]][0] if n + 1 < len(marks) else lo + OPEN_END
        if hi - lo < AGAIN and n + 1 < len(marks) and _called_again(marks[n + 1][2], name):
            again = True                         # "a palavra à deputada Soraia Santos. Antes da deputada ... proferir seu
            continue                             # parecer, solicito ... Deputada Soraia com a palavra" (3 December 2026)
        hi = min(thanked(words, stop, hi), ruled(words, stop, hi))
        if hi - lo >= 4:
            out.append((lo, min(hi, lo + LONGEST), " ".join(heard)))
    return out, sorted(alike)


CLOSES = {("no", "habiendo"), ("agotada", "la"), ("se", "somete"), ("concluido", "el"), ("habiendo", "finalizado"),
          ("suficientemente", "discutido"), ("se", "entrara"), ("queda", "cerrado"), ("cerrado", "el"),
          ("passa-se", "a"), ("passase", "a"), ("declaro", "encerrada")}
MORE = {"minuto", "minutos", "segundos", "concluya", "concluir", "termine", "terminar", "redondee", "redondear", "continue",
        "continua", "adelante", "prosiga", "siga", "tiempo", "interrupcion"}


RULES = (("esta", "presidencia"), ("en", "virtud", "de", "la", "solicitud"), ("se", "instruye", "a", "la", "diputada"),
         ("se", "instruye", "al", "diputado"))


def ruled(words, start, hi):
    """Where the chair rules on what the member moved, or `hi`: "Solicito la dispensa de la segunda lectura. Muy bien, en virtud de
    la solicitud ... esta presidencia pondrá a consideración" (Baja California Sur, 14 December 2026, a 15-minute clip of a
    ten-second motion). Not "solicito a esta presidencia": that's the member."""
    since = words[min(start, len(words) - 1)][0] + 8
    for k in range(start, len(words) - 4):
        t = words[k][0]
        if t >= hi:
            break
        if t < since or not any(all(_f(words, k + n) == w for n, w in enumerate(rule)) for rule in RULES):
            continue
        if _f(words, k) == "esta" and _f(words, k - 1) in ("a", "ante", "con", "de", "por", "para", "que"):
            continue
        back = k
        while back > max(start, k - 45) and not _ends(words, back - 1):
            back -= 1                            # the chair's sentence starts here
        return max(words[back][0], since - 4)
    return hi


def thanked(words, start, hi):
    """The turn's end at the chair's "gracias, senadora", 45 seconds or more into it: the next handover may be long in
    coming, after a vote or a reading. Not when the chair then gives more time ("gracias, diputada, un minuto más")."""
    since = words[min(start, len(words) - 1)][0] + 45
    for k in range(start, len(words) - 2):
        t = words[k][0]
        if t >= hi:
            break
        if t >= since and _ends(words, k - 1) and (_f(words, k), _f(words, k + 1)) in CLOSES:
            return t                             # "No habiendo más solicitudes ...": the chair again
        if t < since or _f(words, k) not in THANKS:
            continue
        j = k + 1
        while j < k + 4 and _f(words, j) in ("a", "la", "el", "al", "senor", "senora", "estimado", "estimada", "honorable", "o", "ao", "nobre"):
            j += 1
        if _f(words, j) not in MEMBER or "por" in (_f(words, j + 1), _f(words, j + 2)):
            continue                             # "gracias, senador, por la interrupción": a member's own thanks
        if _f(words, j + 1) in ("presidente", "presidenta"):
            continue                             # "Gracias, diputada presidenta.": a member opening, after a long handover
        if {_f(words, n) for n in range(j + 1, j + 13) if n < len(words) and words[n][0] < hi} & MORE:
            continue
        return words[k - 1][0] if _f(words, k - 1) in ("muchas", "muchisimas", "muito") else t
    return hi


def same(asked, listed):
    """Whether a listed full name is the person asked for: every word asked, as written, in it."""
    own = set(tokens(listed))
    need = tokens(asked)
    return len(need) > 1 and all(w in own for w in need)


# --- the chambers' rosters in the store ---------------------------------------------------------------------------

PARTY = {"bo": {"PARTIDO DEMOCRATA CRISTIANO": "PDC", "ALIANZA LIBRE": "Libre", "ALIANZA UNIDAD": "Unidad",
                "AUTONOMÍA PARA BOLIVIA SÚMATE": "Súmate"},
         "cl": {"R.N.": "RN", "P.D.C.": "DC", "P.S.": "PS", "P.P.D.": "PPD", "U.D.I.": "UDI", "P.C.": "PC", "Independiente": "IND"},
         "co": {"PACTO HISTÓRICO": "Pacto Histórico", "CENTRO DEMOCRÁTICO": "Centro Democrático",
                "PARTIDO LIBERAL": "Partido Liberal", "CONSERVADOR": "Partido Conservador",
                "PARTIDO DE LA U": "Partido de la U", "CAMBIO RADICAL": "Cambio Radical",
                "ALIANZA VERDE": "Alianza Verde", "NUEVO LIBERALISMO": "Nuevo Liberalismo"},
         "gt": {"INDEPENDIENTE": "", "CABAL": "Cabal", "VALOR": "Valor", "VAMOS": "Vamos", "TODOS": "Todos"},
         "hn": {"PARTIDO NACIONAL DE HONDURAS": "Partido Nacional", "PARTIDO LIBERAL DE HONDURAS": "Partido Liberal",
                "PARTIDO LIBERTAD Y REFUNDACION": "Libre", "PARTIDO DEMOCRATA CRISTIANO DE HONDURAS": "DC",
                "PARTIDO INNOVACION Y UNIDAD SOCIAL DEMOCRATA": "PINU-SD"},
         "pa": {"Libre Postulación": "", "Partido Realizando Metas": "RM", "Partido Cambio Democrático": "CD",
                "Partido Revolucionario Democrático": "PRD", "Partido Panameñista": "Panameñista",
                "Partido Movimiento Otro Camino": "MOCA", "Partido Molirena": "Molirena", "Partido Popular": "PP"},
         "pe": {"fuerza-popular": "Fuerza Popular", "juntos-por-el-peru": "Juntos por el Perú",
                "partido-del-buen-gobierno": "Buen Gobierno", "renovacion-popular": "Renovación Popular",
                "partido-civico-obras": "Obras", "ahora-nacion": "Ahora Nación", "grupo-mixto": ""},
         "uy": {"Nacional": "Partido Nacional", "Colorado": "Partido Colorado", "Frente Amplio": "Frente Amplio",
                "Cabildo Abierto": "Cabildo Abierto", "Identidad Soberana": "Identidad Soberana"}}
PERU_TWO_HOUSES = "2026-07-26"
ROSTERS = {     # the chamber's members in the store; Paraguay, Costa Rica, Nicaragua and Venezuela have none there
    "bo": "SELECT name, party FROM bo_members WHERE chamber = 'diputados'",
    "bo-sen": "SELECT name, party FROM bo_members WHERE chamber = 'senado'",
    "cl": "SELECT name, party FROM cl_members WHERE chamber = 'camara'",
    "cl-sen": "SELECT name, party FROM cl_members WHERE chamber = 'senado'",
    "co": "SELECT name, party FROM co_members WHERE chamber = 'camara'",
    "co-sen": "SELECT name, party FROM co_members WHERE chamber = 'senado'",
    "do": "SELECT name, party FROM do_members WHERE role LIKE 'Diputad%'",
    "ec": "SELECT name, '' FROM ec_members",
    "gt": "SELECT name, bloque FROM gt_members",
    "hn": "SELECT display_name, party FROM hn_members",
    "pa": "SELECT name, party FROM pa_members",
    "sv": "SELECT name, party FROM sv_members",
    "ar-dip": "SELECT name, '' FROM ar_members WHERE chamber = 'diputados' AND current = 1",
    "ar-sen": "SELECT name, '' FROM ar_members WHERE chamber = 'senado' AND current = 1",
    "uy": "SELECT name, party FROM uy_members WHERE chamber = 'representantes'",
    "uy-sen": "SELECT name, party FROM uy_members WHERE chamber = 'senadores'",
    "br": "SELECT name, party FROM br_members WHERE chamber = 'camara' AND in_office = 1",
    "br-senado": "SELECT name, party FROM br_members WHERE chamber = 'senado' AND in_office = 1",
}


def roster(conn, cc, day):
    """[(name, party as a plate shows it)] of the chamber's members in the store, or []."""
    if conn is None:
        return []
    sql, args = ROSTERS.get(cc), ()
    if cc == "pe":
        new = day.isoformat() >= PERU_TWO_HOUSES
        sql = "SELECT name, bancada FROM pe_members WHERE period = ?"
        args = ("2026-2031" if new else "2021-2026",)
    if not sql:
        return []
    try:
        rows = conn.execute(sql, args).fetchall()
    except Exception:                                       # noqa: BLE001 - a store without the roster
        return []
    known = PARTY.get(cc.split("-")[0], {})
    best = {}
    for n, p in rows:
        short = known.get(p, p if p and (len(p) <= 6 or cc[:2] == "br") else "")
        n = " ".join(given_first(n or "").split())
        if n and not best.get(n):
            best[n] = short
    return list(best.items())


def party_of(members, name):
    """The party of the one member the asked name fits, else ""."""
    fit = {p for n, p in members if p and same(name, n)}
    return fit.pop() if len(fit) == 1 else ""


def misheard(heard, name, members):
    """Whether the name heard is one that only resembles the member's."""
    own = tokens(name) + [w for n in members if same(name, n) for w in tokens(n)]
    return any(max([near(h, o) for o in own] or [0]) < 0.9 for h in heard.split() if len(h) > 2)


# 17 December 2026: James Bot told a campaigner Cecilia Moreau hadn't been given the floor in Argentina's Diputados when
# she had ("Sí, diputada Moroa."). A search that finds no turn now says where the name WAS heard, so a reply is never a
# flat "she didn't speak": the near misses, each marked when it is a vote in a roll call rather than a speech.
VOTE_WORDS = {"afirmativo", "afirmativa", "negativo", "negativa", "abstencion", "abstenciones", "presente", "ausente",
              "sim", "nao", "abstencao", "si", "no", "favor", "contra", "vota", "voto"}


def heard_at(words, name, limit=6):
    """Where the member's surname (or whole name) is heard anywhere in a sitting's words, by sound -> [{"at", "heard",
    "context", "vote"}], at most `limit`, a minute apart. `vote`: said in a roll call ("Afirmativo, diputada Cecilia
    Moró."), not a turn."""
    own = tokens(name)
    if not own:
        return []
    last = own[-1]
    words = [w for w in words if re.search(r"\w", w[1]) and not w[1].startswith("[")]
    out = []
    for k in range(len(words)):
        w = _f(words, k)
        if len(w) < 3 or not words[k][1][:1].isupper() or near(w, last) < NEAR:
            continue
        before = _f(words, k - 1)                # "diputada Moroa", "Cecilia Moró": a name, not "el oro"
        if near(w, last) < 0.95 and before not in MEMBER and not (len(own) > 1 and near(before, own[0]) >= NEAR):
            continue
        if out and words[k][0] - out[-1]["at"] < 60:
            continue
        around = {_f(words, j) for j in range(max(0, k - 5), min(len(words), k + 4))}
        out.append({"at": float(words[k][0]), "heard": words[k][1].strip(".,;:?!"),
                    "context": " ".join(x for _t, x in words[max(0, k - 6):k + 8]),
                    "vote": len(around & VOTE_WORDS - {"si", "no", "favor", "contra"}) > 0})
        if len(out) >= limit:
            break
    return out


for _c in ("ar-sen", "ar-dip", "co", "co-sen", "cl-sen", "br", "br-senado", "py-sen", "cr", "pa", "gt", "sv", "pe",
           "br-sp", "br-mg", "br-rs", "br-go", "mx-cmx", "mx-jal", "mx-gua",
           "br-sc", "br-pe", "br-es", "br-mt", "mx-mex", "mx-chh", "mx-yuc", "mx-son", "ar-c", "br-ms", "br-df"):        # their committees, read against the same rosters (20 December 2026)
    if _c in ROSTERS:
        ROSTERS[_c + "-com"] = ROSTERS[_c]
