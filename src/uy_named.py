"""Uruguay: the votes the Diario de Sesiones prints by name (16 December 2026).

Uruguay votes by show of hands or an anonymous register, so the Diario prints
totals (tools/uy_diario.py). But the Cámara may resolve to vote BY NAME, as it
did on decriminalising abortion (4 November 2008, twice, 49 to 48) and on
euthanasia (5 October 2022, 57 to 39), and then each answer is printed:

     (Se toma en el siguiente orden:)
    SEÑOR ABDALA (don Pablo).- Negativa.
    SEÑORA LIBSCHITZ SUÁREZ (Margarita).- Con convicción mi voto es afirmativo.
      ...
     "Han votado noventa y siete señores Representantes: cuarenta y nueve lo
    han hecho por la afirmativa y cuarenta y ocho por la negativa".

THE COUNT DECIDES. A roll whose names add up to the printed totals is stored
('agrees'). One name short is stored too, marked 'one short', with the side the
missing member took; the one who answered without saying a side ('Voto
totalmente convencido este artículo') has a row with no position. Anything else keeps its totals and no
name at all ('does not add up'), and is a gap. A roll that prints no such
totals (the yearly election of the Cámara's president, by name) is not a vote
for or against, and is left out.

WHO. The roll prints surnames; the list of those present at the front of the
same Diario gives the full name, and config/former_members.yaml (or the current
roll) the party. A label two of those present could be keeps the label.
"""
import re
import unicodedata

from src import former_members

START = re.compile(r"\(\s*Se toma en el siguiente orden", re.I)
END = re.compile(r"Han\s+votado\s+(?P<all>[^:]{3,80}?)\s+se[ñn]\s?[^:]{8,45}:\s*"
                 r"(?P<yes>.{2,60}?)\s+(?:lo\s+han\s+hecho\s+)?por\s+la\s+afirmativa\s+y\s+"
                 r"(?P<no>.{2,60}?)\s+(?:lo\s+han\s+hecho\s+)?por\s+la\s+negativa", re.I | re.S)
TURN = re.compile(r"^[ \t]*(SEÑORA?)\s+([A-ZÁÉÍÓÚÑÜ][^\n(]{1,90}?)\s*(?:\(([^)\n]{1,80})\))?\s*\.\s*[-–—]", re.M)
HEAD = re.compile(r"^.*C[ÁA]MARA DE REPRESENTANTES.*$|^\s*\d{1,3}\s*$", re.M)
PRESENT = re.compile(r"Asisten\s+(?:los|las)\s+se[ñn]or(?:es|as)\s+representantes\s*:(.*?)(?=\n\s*2\s*\.-\s|\Z)", re.I | re.S)
PARTICLES = {"de", "del", "la", "las", "los", "y", "da", "do", "dos"}
MISSING_OK = 1
READER = "uy-named-1"


def flat(text):
    """The letters alone, unaccented: what pypdf's stray spaces cannot change."""
    plain = unicodedata.normalize("NFD", text or "")
    return re.sub(r"[^a-z]", "", "".join(c for c in plain if not unicodedata.combining(c)).lower())


def answer(text):
    """'Afirmativa' / 'Negativa', or None. An answer opens with its word, or says
    only one of the two ('Con convicción mi voto es afirmativo')."""
    said = flat(text)
    for word, position in (("afirmativ", "Afirmativa"), ("negativ", "Negativa")):
        if said.startswith((word, "votoporla" + word, "voto" + word)):
            return position
    both = {p for w, p in (("afirmativ", "Afirmativa"), ("negativ", "Negativa")) if w in said}
    return both.pop() if len(both) == 1 else None


def unhyphen(text):
    """Lines made one, the words broken across them made whole."""
    text = re.sub(r"(?<=[^\W\d_]) ?-[ \t]*\n[ \t]*(?=[a-záéíóúñü])", "", text)
    return re.sub(r"\s+", " ", text).strip()


def present(text):
    """(names present, names on leave or called in) from the front of the Diario."""
    m = PRESENT.search(text[:60000])
    if not m:
        return [], []
    block = unhyphen(HEAD.sub("", m.group(1)[:9000]))
    here, _, rest = block.partition("Con licencia")
    left = {n for n, note in re.findall(r"\((\d{1,2})\)\s*([^()]*)", rest)
            if re.match(r"a la hora [^;]*?ces[óo]\b", note.strip(), re.I) and "vuelve" not in note}

    def names(part):
        out = []
        for piece in re.split(r",|\sy\s(?=[A-ZÁÉÍÓÚÑ][a-záéíóúñü]+\s[A-ZÁÉÍÓÚÑa-z])", part):
            mark = re.search(r"\((\d{1,2})\)", piece)
            name = re.sub(r"\(\d{1,2}\)", "", piece).strip(" .:")
            if len(name.split()) >= 2:
                out.append((name, bool(mark and mark.group(1) in left)))
        return out
    away, _, notes = rest.partition("Observaciones")
    others = names(re.split(r"\b(?:Faltan?|Act[úu]an?|Sin aviso)\b", away)[0])
    others += [(n.strip(), False) for n in re.findall(
        r"(?:Sra?\.|Rep\.)\s+(?:Rep\.\s+)?([A-ZÁÉÍÓÚÑ][^.;,()]{5,50})", notes)]
    return names(here), others


def spelled(name, text, roster):
    """The name without pypdf's stray spaces ('Fernanda Ara újo'): as the term's
    list has it, else as the Diario prints it in the fewest words."""
    for known, _party in roster:
        if flat(known) == flat(name):
            return known
    letters = [re.escape(c) for c in re.sub(r"\s", "", name)]
    seen = re.findall(r"\s?".join(letters), text)
    return min([name] + [re.sub(r"\s+", " ", x) for x in seen], key=lambda x: (len(x.split()), x))


def tidy(name, label, given):
    """The surnames as the roll prints them, in place of the list's broken ones
    ('Rodrigo Albern az Pereira', 'ALBERNAZ PEREIRA (Rodrigo)')."""
    words, want = name.split(), flat(label)
    for i in range(1, len(words)):
        if flat("".join(words[i:])) == want:
            first = " ".join(words[:i])
            given = re.sub(r"^(?:don|doña)\s+", "", given or "", flags=re.I)
            return " ".join([given if flat(given) == flat(first) else first] + [
                w.lower() if w.lower() in PARTICLES else w.capitalize() for w in label.split()])
    return name


def _bears(name, label):
    """Is the label a surname (not the first name) of this full name? 'LONGO
    FONSALÍAS' is also the Fernando Longo of a list with one surname each."""
    words = name.split()
    want = flat(label)
    tails = [flat("".join(words[i:])) for i in range(1, len(words))]
    return any(t.startswith(want) for t in tails) or len(tails[-1]) > 4 and len(words) == 2 and want.startswith(tails[-1])


def who(label, given, female, pools, taken=()):
    """The one full name a printed label is, else None. `pools` in order: those
    present, those on leave or called in, the term's list. `taken`: the names other
    labels of the roll have, so that 'FERNÁNDEZ' is not Daniel Peña Fernández."""
    given = re.sub(r"^(?:don|doña)\s+", "", given or "", flags=re.I)
    if re.match(r"PRESIDENT[EA]\b", label):            # 'PRESIDENTE (Perdomo Gamarra)', '(Alfonso Lereté)'
        for pool in pools:
            hits = {n for n, _ in pool if flat(given) and (_bears(n, given) or flat(n).startswith(flat(given)))}
            if len(hits) == 1:
                return hits.pop()
        return None
    for pool in pools:
        hits = [(n, gone) for n, gone in pool if n not in taken and _bears(n, label)]
        if given:
            named = [h for h in hits if flat(h[0]).startswith(flat(given)) or
                     all(any(flat(w) == flat(g) for w in h[0].split()) for g in given.split())]
            hits = named or (hits if len(hits) == 1 and pool is pools[0] else [])     # 'MEDINA (Nino)' is Robert Medina
        tests = (lambda h: _ends(h[0], label), lambda h: not h[1],
                 lambda h: h[0].split()[0][-1:] == "a" if female else h[0].split()[0][-1:] != "a")
        for test in tests:
            if len({h[0] for h in hits}) > 1 and any(map(test, hits)):
                hits = [h for h in hits if test(h)]
        if len({h[0] for h in hits}) == 1:
            return hits[0][0]
        if hits:
            return None
    return None


def _ends(name, label):
    """Are the label's words all the surnames the name has ('RODRÍGUEZ', not 'RODRÍGUEZ GÁLVEZ')?"""
    words = name.split()
    return any(flat("".join(words[i:])) == flat(label) for i in range(1, len(words)))


def term_list(conn, date):
    """[(name, party)] of the legislature the date falls in."""
    out = []
    for term, parties in (former_members._file(former_members.PATH).get("uy") or {}).items():
        start, end = term.split("/")
        if start <= date <= end:
            out += [(n, p) for p, names in parties.items() for n in names]
    if not out and conn is not None:
        for name, party in conn.execute("SELECT name, party FROM uy_members WHERE chamber='representantes'"):
            sur, _, given = name.partition(",")
            out.append((" ".join((given + " " + sur).split()).title(), party))
    return out


def party(name, roster):
    """The party every member of the term whom the name fits was elected for."""
    def words(n):
        return {k for k in former_members.key(n) if len(k) > 1}
    mine, run_on = words(name), flat(name)
    fits = {p for n, p in roster for theirs in (words(n),)
            if min(len(mine), len(theirs)) >= 2 and (mine <= theirs or theirs <= mine)
            or min(len(run_on), len(flat(n))) >= 10 and (run_on.startswith(flat(n)) or flat(n).startswith(run_on))}
    return fits.pop() if len(fits) == 1 else None


def known(row, roster):
    """The row's name as the term's list or the roll spells it, its party, and the
    label whole ('CARDOSO (don Germán)')."""
    if row["name"]:
        row["party"] = party(row["name"], roster)
        if not row["party"]:                           # 'Jua n A. Roballo' is the list's Juan Andrés Roballo
            near = who(row["label"], row["given"], row["title"] == "SEÑORA", [[(n, False) for n, _p in roster]])
            if near and flat(near)[:4] == flat(row["name"])[:4]:
                row["name"], row["party"] = near, party(near, roster)
        if row["name"] not in {n for n, _p in roster}:
            row["name"] = tidy(row["name"], row["label"], row["given"])
    if row["given"]:
        row["label"] += " ({0})".format(row["given"])


def parse(text, number, roster):
    """[{yes, no, total, status, unknown, start, names: [...]}] for each vote by name."""
    here, away = [[(spelled(n, text, roster), gone) for n, gone in pool] for pool in present(text)]
    pools = [here, away, [(n, False) for n, _p in roster]]
    out = []
    for start in START.finditer(text):
        end = END.search(text, start.end())
        again = START.search(text, start.end())
        if not end or again and again.start() < end.start() or end.start() - start.end() > 200000:
            continue
        counts = [number(unhyphen(end.group(k))) for k in ("yes", "no", "all")]
        said = HEAD.sub("", text[start.end():end.start()])
        turns = list(TURN.finditer(said))
        names, vague = [], []
        for m, nxt in zip(turns, turns[1:] + [None]):
            words = unhyphen(said[m.end():nxt.start() if nxt else len(said)])
            if nxt is None:                            # the chair's own vote, then 'Dese cuenta del resultado'
                words = re.split(r"\s*Dese\s+cuenta", words)[0]
            row = {"label": re.sub(r"\s+", " ", m.group(2)).strip(), "given": m.group(3), "title": m.group(1),
                   "position": answer(words), "words": words[:600], "name": None, "party": None}
            if row["position"]:
                names.append(row)
            elif flat(words).startswith("voto"):       # 'Voto totalmente convencido este artículo': no side said
                vague.append(row)
            # else the chair calling order, or a point of order
        rows = names + vague
        for _pass in (1, 2):                           # the plain ones first, then those two people could be
            for row in rows:
                if not row["name"]:
                    row["name"] = who(row["label"], row["given"], row["title"] == "SEÑORA", pools,
                                      {r["name"] for r in rows if r["name"]})
        for row in rows:
            known(row, roster)
        out.append(check({"yes": counts[0], "no": counts[1], "total": counts[2], "start": start.start(),
                          "names": names, "vague": vague}))
    return out


def check(roll):
    """The roll with 'status' and 'unknown', its names dropped when they do not add up."""
    got = [sum(1 for n in roll["names"] if n["position"] == p) for p in ("Afirmativa", "Negativa")]
    short = [roll["yes"] - got[0], roll["no"] - got[1]] if None not in (roll["yes"], roll["no"]) else [99, 99]
    vague = roll.pop("vague")
    labels = [(n["title"], n["label"]) for n in roll["names"]]
    people = [n["name"] for n in roll["names"] if n["name"]]
    roll["counted"], roll["unknown"] = got, None
    if len(set(labels)) < len(labels) or len(set(people)) < len(people) or min(short) < 0 or sum(short) > MISSING_OK \
            or roll["total"] is not None and roll["total"] != roll["yes"] + roll["no"]:
        roll["status"], roll["names"] = "does not add up", []
    elif sum(short):
        roll["status"], roll["unknown"] = "one short", "Afirmativa" if short[0] else "Negativa"
        if len(vague) == 1 and vague[0]["label"] not in {n["label"] for n in roll["names"]}:
            roll["names"] = roll["names"] + vague      # who it must be, the side left blank as they left it
    else:
        roll["status"] = "agrees"
    return roll
