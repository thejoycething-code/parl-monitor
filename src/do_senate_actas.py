"""Dominican Senate: who voted, worked out from the plenary actas
(19 November 2026; docs/do-senate-probe-2026-11-19.md).

The Senate publishes no per-senator votes. Its actas (PDF with a text layer,
on the DSpace archive memoriahistorica.senadord.gob.do) print each
electronic vote as a box with two numbers only:

    Votación electrónica 002. Sometida a votación la Iniciativa núm.
    01717-2026, ... 25 votos a favor, 28 senadores presentes para esta
    votación. Aprobada en segunda discusión. Votación adjunta al acta.

and name, for the whole sitting, the senators present at the opening roll
(1.1), those who arrived later with the time (1.4), and those present at the
final roll (11.1 or whichever section is "Pase de lista final").

WHAT CAN BE PROVEN. Everyone who was in the chamber at any point of the
sitting is in one of those three lists, so their union U holds every senator
who could have voted. When a vote's "presentes" equals |U|, the voters are
exactly U (tier 'proven'). When it equals the final roll's size, the voters
are probably the final roll, but a senator may have left and another
stayed in the count (tier 'probable'). Anything else: tier None, nothing is
named.

When "a favor" equals "presentes", every voter voted yes. Otherwise only the
count of not-yes (against, abstained or did not press: the acta does not
say which) is known; the dissenters stay unnamed unless another source names
them (`apply_named_dissent`).

Nothing here fetches, stores or scores. Pure parsing over pdftotext -layout
text; the caller decides what a tier may be used for.
"""
import re
import unicodedata

# The running page header/footer that pdftotext puts mid-list.
FOOTER = re.compile(
    r"\n[^\n]*Av\. Enrique Jim[ée]nez Moya.*?p[áa]g\.\s*(?:n[úu]m\.\s*)?\d+\s+de\s+\d+[^\n]*\n", re.S)
ACTA_NO = re.compile(r"Acta\s+n[úu]m\.\s*(\d+),\s+(?:del\s+)?\w+\s+(\d{1,2})\s+de\s+(\w+)\s+de\s+(\d{4})")
MONTHS = {m: i for i, m in enumerate(
    "enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre".split(), 1)}
OPENING = re.compile(r"\n\s*1\.1\s+Senadores\s+presentes\s*\((\d+)\)")
LATE = re.compile(r"\n\s*1\.4\s+Senadores\s+incorporados[^(]*\((\d+)\)")
FINAL = re.compile(r"\n\s*\d+\.\s+Pase\s+de\s+lista\s+final\s*\n")
FINAL_PRESENT = re.compile(r"\n\s*\d+\.1\s+Senadores\s+presentes\s*\((\d+)\)")
# The absent lists under each roll call (1.2/1.3 and 11.2/11.3): with them a
# roll call can be checked against the 32 seats when its printed count is a
# clerical slip ('(21)' over twenty names that, with the absent, make 32).
ABSENT = re.compile(r"\n\s*\d+\.[23]\s+Senadores\s+ausentes\s+(?:con|sin)\s+excusa[^(\n]*\((\d+)\)")
SEATS = 32
PARSER_VERSION = 4       # 2 (25 November 2026): absent lists, the 32-seat check; 3 (11 December): vote headings;
                         # 4 (13 December): the 2020-21 form, name variants
SECTION_END = re.compile(r"\n\s*\d+\.(?:\d+)?\s+[A-ZÁÉÍÓÚ]")
# The actas punctuate the heading every way: 'electrónica.004', 'electrónica
# .005', '018 Sometida', '016.Sometida', '24.'; and a count can touch the quote
# before it ('Dajabón”.28 votos'). The motion never runs past the next vote's
# heading (or it would take that vote's counts), and the result is only looked
# at, never consumed, so a vote that follows at once is still found. An
# annulled vote ('Anulada. Sometida ...', '00 votos a favor, 00 presentes')
# is no vote.
VOTE = re.compile(
    r"Votaci[óo]n\s+(?:electr[óo]nica\s*\.?\s*)?(\d{2,3})(?:\.\s*|\s+)([Ss]ometid[ao](?!\s+a\s+votaci[óo]n\s+de\s+mano)"
    r"(?:(?!Votaci[óo]n\s+electr[óo]nica\s*\.?\s*(?:anulada\s+)?\d{2,3}).)*?)(?<![\d.,])\.?(\d+)\s+votos?\s+a\s+favor,?\s*(?:y\s+)?(\d+)\.?\s+"
    r"[Ss]enadores?\s+presentes\s+para\s+esta\s+votaci[óo]n\.\s*(?=([^.]{0,300}))", re.S)
# The result is the sentence after the counts ('Aprobada en segunda
# discusión'); 2022 boxes end 'La información detallada de esta votación
# electrónica está adjunta', not 'Votación adjunta al acta'.
INICIATIVA = re.compile(r"Iniciativa\s+n[úu]m\.\s*(?:Iniciativa\s+n[úu]m\.\s*)?(\d{5}-\d{4})")
NAME_LINE = re.compile(r"^[A-ZÁÉÍÓÚÑ][A-Za-zÁÉÍÓÚÑáéíóúñü.' -]+$")


# The same senator under another spelling, or a name the clerks cut short or
# ran together (13 December 2026: two spellings in one acta made 33 or 34
# names of 32 seats, so nothing in it could be proven).
ALIASES = {
    "antonio rafael taveras gusman": "antonio manuel taveras gusman",
    "aris ivan lorenso suero": "aris yvan lorenso suero",
    "cristobal venerado castillo liriano": "cristobal venerado antonio castillo liriano",
    "estrella virella": "rafael eduardo estrella virella",
    "faride virginina raful soriano": "faride virginia raful soriano",
    "franklin isaias pena villalona": "franklin ysaias pena villalona",
    "ginnette alt bournigal socias de jimenes": "ginnette altagracia bournigal socias de jimenes",
    "ginnette alta bournigal socias de jimenes": "ginnette altagracia bournigal socias de jimenes",
    "ginnette altagrcia bournigal socias de jimenes": "ginnette altagracia bournigal socias de jimenes",
    "jose manuel castillo savinon": "jose manuel del castillo savinon",
    "jose manuel del castillo savion": "jose manuel del castillo savinon",
    "julito furcal encarnacion": "julito fulcar encarnacion",
    "lia ynocencia dias santana": "lia ynocencia dias santana de dias",
    "martin edilberto nolasco vasques": "martin edilberto nolasco vargas",
    "melania salvador de jimenes": "melania salvador jimenes",
    "milciades aneudi ortis sajiun": "milciades aneudy ortis sajiun",
    "milciades aneudyortis sajiun": "milciades aneudy ortis sajiun",
    "moises ayala p eres": "moises ayala peres",
    "odalis rafael rodrigues": "odalis rafael rodrigues rodrigues",
    "rafael baron duluc": "rafael baron duluc rijo",
}


def member_key(name):
    """Accent-, case- and spelling-tolerant key: the actas spell the same
    senator 'Velásquez' and 'Velázquez', 'Johnson' and 'Jonhson'."""
    s = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode().lower()
    s = re.sub(r"[^a-z ]", " ", s).replace("z", "s").replace("nh", "hn")
    s = " ".join(s.split())
    return ALIASES.get(s, s)


def _names(block):
    out = []
    for line in block.splitlines():
        line = line.strip()
        if not line or line.startswith("No hay"):
            continue
        line = re.sub(r"^Senadora?\s+", "", line)
        line = re.split(r"\s{2,}|\s+:\s*", line)[0].strip()
        if re.match(r"(?i)rep[úu]blica\s+dominicana$|departamento\s+elaboraci[óo]n", line):
            continue                    # a page heading the footer pattern left (acta 0109 of 2026)
        if NAME_LINE.match(line) and len(line.split()) >= 2:
            out.append(line)
    return out


def _list_after(text, head):
    m = head.search(text)
    if not m:
        return None, []
    rest = text[m.end():]
    e = SECTION_END.search(rest)
    return int(m.group(1)), _names(rest[:e.start()] if e else rest)


# The actas of August 2020 to early 2022 are set in capitals: 'ACTA NO. 026
# DEL JUEVES 07 DE ENERO DE 2021, PÁGINA NO. 4 DE 14', 'SENADORES PRESENTES:
# (27)' under '1.1) PRIMER PASE DE LISTA' and again under 'PASE DE LISTA
# FINAL', and 'Votación 001 "Sometida a votación ... 25 VOTOS A FAVOR, 26
# SENADORES PRESENTES PARA ESTA VOTACIÓN. APROBADO."'
OLD_HEAD = re.compile(r"ACTA\s+(?:N(?:[Oo]|[ÚU]M)\.?\s*)?0*(\d+),?\s+DEL\s+(?:D[ÍI]A\s+)?\w+,?\s+(\d{1,2})[º°]?\s+DE\s+(\w+)\s+(?:DE|DEL)\s+(\d{4}),?\s+"
                      r"P[ÁA]G(?:INA|\.)")           # capitals only: the later actas head their pages in small letters
OLD_FOOTER = re.compile(r"\n[^\n]*Av\. Enrique Jim[ée]nez Moya(?:[^\n]*\n){1,14}?[^\n]*P[ÁA]G(?:INA|\.)\s+(?:NO\.?\s*)?\d+\s+DE\s+\d+[^\n]*\n", re.I)
OLD_PRESENT = re.compile(r"\n[ \t]*(?:\d[\d.]*\)?\s*)?SENADORES\s+PRESENTES\s*:?\s*\((\d*)\)")
OLD_LATE = re.compile(r"\n[ \t]*(?:\d[\d.]*\)?\s*)?SENADORES\s+INCORPORADOS[^(]{0,120}\((\d*)\)")
OLD_ABSENT = re.compile(r"\n[ \t]*(?:\d[\d.]*\)?\s*)?SENADORES\s+AUSENTES\s+(?:CON|SIN)\s+EXCUSAS?[^(\n]*\((\d*)\)")
OLD_FINAL = re.compile(r"\n[ \t]*[\d.)]*\s*PASE\s+DE\s+LISTA\s+FINAL\b(?![^\n]*\.\.\.)")
OLD_FIRST_LIST = re.compile(r"\n[ \t]*(?:\d[\d.]*\)?\s*)?PRIMER\s+PASE\s+DE\s+LISTA\s*:?\s*\((\d+)\)")
OLD_FINAL_LIST = re.compile(r"\n[ \t]*(?:\d[\d.]*\)?\s*)?PASE\s+DE\s+LISTA\s+FINAL\s*:?\s*\((\d+)\)")
OLD_END = re.compile(r"\n[ \t]*(?:\d[\d.]*\)?\s*)?(?:SENADORES\s+(?:PRESENTES|AUSENTES|INCORPORADOS)|HORA:)|\n[ \t]*\d+[.)]")
OLD_VOTE = re.compile(
    r"Votaci[óo]n\s+(?:electr[óo]nica\s+)?(\d{2,3})[.:]?\s*[“”\"]?\s*(Sometid[ao]s?\b(?:(?!Votaci[óo]n\s+\d{2,3}\W{0,4}Sometid).)*?)"
    r"(?<![\d.,])(\d+)\s+VOTOS?\s+A\s+FAVOR,?\s*(?:Y\s+)?(?:DE\s+)?(\d+)\s+SENADORES?\s+PRESENTES(?:\s+PARA\s+ESTA\s+VOTACI[ÓO]N)?"
    r"\s*[.,]\s*(?=([^.”\"]{0,300}))", re.S | re.I)


def _proper(name):
    """'RICARDO DE LOS SANTOS POLANCO' as the later actas print it."""
    if name != name.upper():
        return name
    words = [w if w in ("de", "del", "y") else w.capitalize() for w in name.lower().split()]
    return " ".join(words).replace("de Los Santos", "De Los Santos")


def _old_names(text, m):
    """(printed count, names) of the capital-letter list that starts at `m`."""
    if not m:
        return None, []
    rest = text[m.end():]
    e = OLD_END.search(rest)
    block = rest[:e.start()] if e else rest[:3000]
    block = re.sub(r"\([A-ZÁÉÍÓÚÑ][^()]{20,400}\)", "\n", block)         # '(EN LA PRESENTE SESIÓN, LA SENADORA ...)'
    lines = [re.sub(r"\s*(?::|…|\s\d{1,2}[:.]\d{2}).*$", "", ln) for ln in block.splitlines()]
    return int(m.group(1) or 0), [_proper(n) for n in _names("\n".join(lines))]


def parse_old(text):
    """parse() for the capital-letter actas, or None when `text` is not one."""
    heads = [m.groups() for m in OLD_HEAD.finditer(text)]
    if not heads or OPENING.search(text):
        return None
    acta, day, month, year = max(set(heads), key=heads.count)       # the page heading, not an acta it cites
    mon = MONTHS.get(month.lower())
    t = OLD_FOOTER.sub("\n", text)
    fin = [m.start() for m in OLD_FINAL.finditer(t)]
    first = OLD_PRESENT.search(t)
    start = OLD_FIRST_LIST.search(t) or first
    cut = fin[-1] if fin and start and fin[-1] > start.start() else len(t)
    top, end = t[:cut], t[cut:]
    n_open, opening = _old_names(top, OLD_FIRST_LIST.search(top) or OLD_PRESENT.search(top))
    n_late, late = _old_names(top, OLD_LATE.search(top))
    n_final, final = _old_names(end, OLD_PRESENT.search(end) or OLD_FINAL_LIST.search(end))
    gone = [n for m in OLD_ABSENT.finditer(end) for n in _old_names(end, m)[1]]
    away = {member_key(n) for n in gone}
    here = [n for n in final if member_key(n) not in away]
    if n_final == len(here) != len(final):      # acta 0052 lists its absentees as present too; its count does not
        final = here
    flat, votes = re.sub(r"\s+", " ", t), []
    for v in OLD_VOTE.finditer(flat):
        if int(v.group(4)) == 0 or re.match(r"anulad", v.group(5), re.I):
            continue
        ini = re.search(r"\b(\d{5}-\d{4})\b", v.group(2))
        same = [x for x in votes if x["n"] == v.group(1).zfill(3)
                and (x["yes"], x["present"]) == (int(v.group(3)), int(v.group(4)))]
        if same:            # one vote on several initiatives, its box printed once for each
            if v.group(2).strip() not in same[0]["motion"]:
                same[0]["motion"] += " " + v.group(2).strip()
            continue
        votes.append({"n": v.group(1).zfill(3), "motion": v.group(2).strip(), "iniciativa": ini.group(1) if ini else None,
                      "yes": int(v.group(3)), "present": int(v.group(4)), "result": v.group(5).strip().capitalize()})
    return {"acta": acta, "date": "%s-%02d-%02d" % (year, mon, int(day)) if mon else None,
            "opening": opening, "opening_count": n_open, "late": late, "late_count": n_late,
            "final": final, "final_count": n_final, "votes": votes,
            "opening_absent": [n for m in OLD_ABSENT.finditer(top) for n in _old_names(top, m)[1]],
            "final_absent": gone, "old_form": True, "parser": PARSER_VERSION}


def parse(text):
    """One acta's text -> dict(acta, date, opening, late, final, votes)."""
    old = parse_old(text)
    if old:
        return old
    t = FOOTER.sub("\n", text)
    m = ACTA_NO.search(t)
    acta = date = None
    if m:
        acta = m.group(1)
        mon = MONTHS.get(m.group(3).lower())
        date = "%s-%02d-%02d" % (m.group(4), mon, int(m.group(2))) if mon else None
    # The table of contents repeats every heading; the body starts at the
    # first roll call that is followed by names.
    body_at = [x.start() for x in OPENING.finditer(t)]
    body = t[body_at[-1] - 1:] if body_at else t
    n_open, opening = _list_after(body, OPENING)
    n_late, late = _list_after(body, LATE)
    fin = [x.start() for x in FINAL.finditer(body)]
    n_final, final = _list_after(body[fin[-1]:], FINAL_PRESENT) if fin else (None, [])
    late_at = LATE.search(body)
    opening_absent = _absent(body[:late_at.start()] if late_at else body[:4000])
    final_absent = _absent(body[fin[-1]:]) if fin else []
    flat = re.sub(r"\s+", " ", t)
    # a page heading the footer pattern left in the middle of a sentence
    flat = re.sub(r"SENADO REP[ÚU]BLICA DOMINICANA Acta n[úu]m\. \d+, del \w+ \d+ de \w+ de \d{4},? p[áa]g\.(?: n[úu]m\.)? ?\d+ "
                  r"de \d+ ?", "", flat)
    flat = re.sub(r"(\d+) votos (\d+) a favor, senadores", r"\1 votos a favor, \2 senadores", flat)   # acta 0129, 2022
    votes = []
    for v in VOTE.finditer(flat):
        if int(v.group(4)) == 0 or re.match(r"(?:Votaci[óo]n\s+)?anulada", v.group(5), re.I):
            continue
        ini = INICIATIVA.search(v.group(2))
        votes.append({"n": v.group(1).zfill(3), "motion": v.group(2).strip(), "iniciativa": ini.group(1) if ini else None,
                      "yes": int(v.group(3)), "present": int(v.group(4)), "result": v.group(5).strip()})
    return {"acta": acta, "date": date, "opening": opening, "opening_count": n_open,
            "late": late, "late_count": n_late, "final": final, "final_count": n_final, "votes": votes,
            "opening_absent": opening_absent, "final_absent": final_absent, "parser": PARSER_VERSION}


def _absent(block):
    """Names in the 'ausentes con/sin excusa' lists of one roll call."""
    out = []
    for m in ABSENT.finditer(block):
        rest = block[m.end():]
        e = SECTION_END.search(rest)
        out += _names(rest[:e.start()] if e else rest)
    return out


def complete(acta):
    """True when the union of the roll calls can be trusted. A list that
    lost a name makes everything unprovable. A sitting with no final roll
    is never complete.

    Trusted when every roll call parsed to its printed count, or (parser 2,
    25 November 2026) when the opening roll, its absent lists, the late
    arrivals, the final roll and its absent lists name the 32 seats between
    them. The clerks' slips that this absorbs: a wrong printed count (acta
    0229 of 23 July 2024 prints '(21)' over twenty names; 0160 prints '(00)'
    over eleven late arrivals), a senator left off the opening lists who is
    at the final roll (0136), a late arrival listed twice (0191) or who left
    before the final roll (0207). Each senator still appears in some list,
    so the union of those present stays whole."""
    if acta["final_count"] is None and not acta["final"]:
        return False
    if acta.get("old_form") and {member_key(n) for n in acta["final"]} & {member_key(n) for n in acta["final_absent"]}:
        return False
    if all(c is not None and c == len(names) for c, names in (
            (acta["opening_count"], acta["opening"]), (acta["late_count"] or 0, acta["late"]),
            (acta["final_count"], acta["final"]))):
        return True
    named = acta["opening"] + acta.get("opening_absent", []) + acta["late"] + acta["final"] + acta.get("final_absent", [])
    return len({member_key(n) for n in named}) == SEATS


def numbered(votes):
    """The votes with one number each. The clerks now and then give two votes
    the same number (acta 0079 of 2025: two votes 012, 29 of 29 and 28 of 29).
    The last keeps it, as the store always held that one; an earlier vote with
    other counts becomes 012a. A box printed again with the same counts is the
    same vote, taken on several initiatives at once."""
    groups = {}
    for v in votes:
        seen = groups.setdefault(v["n"], [])
        if (v["yes"], v["present"]) not in seen:
            seen.append((v["yes"], v["present"]))
    out = []
    for v in votes:
        seen = groups[v["n"]]
        i = seen.index((v["yes"], v["present"]))
        out.append(v if i == len(seen) - 1 else dict(v, n=v["n"] + "abcdefghijklmnopqrstuvwxyz"[i]))
    return out


def resolve(acta):
    """Per vote: tier, the voters (when known) and their positions.

    positions: {member_key: 'SI'} when every voter voted yes; {} otherwise
    (the not-yes voters are unnamed). voters: [names] for proven/probable."""
    union = {}
    for name in acta["opening"] + acta["late"] + acta["final"]:
        union.setdefault(member_key(name), name)
    final = {member_key(n): n for n in acta["final"]}
    ok = complete(acta)
    out = []
    for v in numbered(acta["votes"]):
        tier, voters = None, {}
        if ok and v["present"] == len(union):
            tier, voters = "proven", union
        elif ok and v["present"] == len(final):
            tier, voters = "probable", final
        positions = {k: "SI" for k in voters} if voters and v["yes"] == v["present"] else {}
        out.append(dict(v, tier=tier, voters=sorted(voters.values()), not_yes=v["present"] - v["yes"],
                        positions=positions))
    return out


def apply_named_dissent(vote, dissenters):
    """Another source (press, a senator's own statement) names exactly the
    not-yes voters of a proven/probable vote: everyone else voted yes.
    Returns positions, or {} when the names do not fit the count or the
    voters. The dissenters' own position stays 'NO_O_ABST' (the acta cannot
    say whether they voted no, abstained or did not press)."""
    keys = {member_key(d) for d in dissenters}
    voters = {member_key(n) for n in vote["voters"]}
    if not vote["tier"] or len(keys) != vote["not_yes"] or not keys <= voters:
        return {}
    return {k: ("NO_O_ABST" if k in keys else "SI") for k in voters}


# --- the electronic-vote sheets (27 November 2026) ----------------------------
#
# Each acta's index lists "Anexos (votaciones electrónicas)" and every vote box
# says "Votación adjunta al acta", but the published PDFs leave the sheets out:
# acta 0104 of 2022 ends on an empty boxed page, the 2026 actas end on the
# signatures (docs/do-senate-probe-2026-11-19.md). Chris (27 November 2026):
# "create a job that will automatically look for those sheets and do the
# desired work when it first comes up". So every acta read is searched for a
# sheet after its signature page, as text or (tools/do_senate_actas.py) as an
# image read by OCR, and a sheet whose tallies fit one vote box names every
# senator's vote. The format is unknown until one appears, so the reader is
# lenient about layout and strict about the arithmetic: a sheet is used only
# when its yes count and its voters equal one vote box's two numbers.

# the heading in the body, not its index line ("15. Firmables del acta .....")
SIGN_HEAD = re.compile(r"^\s*\d+\.\s+Firma(?:bles|s\s+responsables)\s+del\s+acta(?![^\n]*\.{4})", re.I | re.M)
VOTE_WORD = (r"S[ÍIíi]|NO|No|A\s+favor|A\s+FAVOR|En\s+contra|EN\s+CONTRA|Abstenci[óo]n|ABSTENCI[ÓO]N|Abst\.?|"
             r"ABST\.?|Se\s+abstuvo|No\s+vot[óo]|NO\s+VOT[ÓO]|Ausente|AUSENTE")
SHEET_LINE = re.compile(
    r"^[ \t]*(?:\d{1,2}[.)\-]?[ \t]+)?(?:Senadora?[ \t]+)?"
    r"([A-ZÁÉÍÓÚÑ][A-Za-zÁÉÍÓÚÑáéíóúñü.'\-]+(?:[ \t][A-Za-zÁÉÍÓÚÑáéíóúñü.'\-]+){1,7})"
    r"(?:[ \t]{2,}.*?)?[ \t]{2,}((?i:" + VOTE_WORD + r"))[ \t.]*$", re.M)   # OCR lower-cases 'sí'
SHEET_HEAD = re.compile(r"^.*Votaci[óo]n\s+(?:electr[óo]nica\s+)?(?:n[úu]m\.?\s*|No\.?\s*|#\s*)?:?\s*(\d{1,3})\b.*$",
                        re.I | re.M)
SHEET_MIN_ROWS = 8           # a sheet names most of a 32-seat chamber; fewer lines is prose
# What follows the signatures without being a sheet: the running header and
# footer, the certification, and (on short lines only) the signatories'
# names and posts.
BOILER = re.compile(r"^\s*SENADO\s*$|REP[ÚU]BLICA DOMINICANA\s*$|Acta\s+n[úu]m\.\s*\d+,|Av\.\s+Enrique|"
                    r"Domingo de Guzm|Departamento Elaboraci[óo]n de Actas|^\s*\d+\s*$|\.{4}|Certificaci[óo]n|"
                    r"certificamos|copia fiel|Anexos?\s*\(?votaciones|os \(votaciones|Distrito Nacional, Rep[úu]blica|Tel\.:")
# the certification paragraph that closes most actas ("Nosotros, ...,
# certificamos que la presente acta número ... del año dos mil veinticinco (2025).")
CERTIFICATION = re.compile(r"(?:Nosotros\b|certificamos|que la presente acta).*?\(\d{4}\)\.", re.S | re.I)
ROLE = re.compile(r"Firma|Director|Encargad|Coordinador|Corrector|Taqu[íi]graf|Transcriptor|Bufete|Presidente|"
                  r"Vicepresident|Secretari|legislatura|celebrada|parlamentaria", re.I)


def position_of(word):
    w = unicodedata.normalize("NFKD", word).encode("ascii", "ignore").decode().lower()
    w = " ".join(w.replace(".", "").split())
    if w in ("si", "a favor"):
        return "SI"
    if w in ("no", "en contra"):
        return "NO"
    if w.startswith("abst") or w == "se abstuvo":
        return "ABST"
    if w == "no voto":
        return "NO_VOTO"
    return "AUSENTE"


def sheet_region(text):
    """(first page index, text) of what follows the acta's signature page:
    where the annexes would go. An item with no signature heading (a sheet
    uploaded on its own) is all region."""
    pages = text.split("\f")
    at = None
    for i, page in enumerate(pages):
        if SIGN_HEAD.search(page):
            at = i
    if at is None:
        return (0, text) if not ACTA_NO.search(text) else (len(pages), "")
    # the signature page itself may carry the first sheet below the names
    return at, "\f".join(pages[at:])


def residual(region):
    """The region's text that is not header, footer or signatory: what a
    sheet would add. The 2022-2026 actas have none."""
    out = []
    for line in CERTIFICATION.sub("\n", region).splitlines():
        line = line.strip()
        if not line or BOILER.search(line) or NAME_LINE.match(line) or re.match(r"^[\d\s.,:/-]+$", line) \
                or (len(line) < 80 and ROLE.search(line)):
            continue
        out.append(line)
    return "\n".join(out)


def parse_sheets(region):
    """[{"n": '002' or None, "rows": [(name, position)]}] for each block of
    at least SHEET_MIN_ROWS 'name ... vote' lines in the region. A block
    starts at a 'Votación ... NNN' heading line, or at the region's start."""
    cuts = [(m.start(), "%03d" % int(m.group(1))) for m in SHEET_HEAD.finditer(region)
            if not SHEET_LINE.match(m.group(0))]
    spans = [(0, None)] + cuts
    out = []
    for i, (start, n) in enumerate(spans):
        end = spans[i + 1][0] if i + 1 < len(spans) else len(region)
        rows, seen = [], set()
        for m in SHEET_LINE.finditer(region[start:end]):
            name = re.sub(r"\s+", " ", m.group(1)).strip()
            key = member_key(name)
            if key in seen or BOILER.search(name) or ROLE.search(name):
                continue
            seen.add(key)
            rows.append((name, position_of(m.group(2))))
        if len(rows) >= SHEET_MIN_ROWS:
            out.append({"n": n, "rows": rows})
    return out


def match_sheets(sheets, votes):
    """{vote n: rows} for the sheets whose arithmetic fits exactly one vote
    box: yes count equal to 'votos a favor' and voters (everyone not absent)
    equal to 'senadores presentes'. A sheet's own vote number, when it has
    one, must be that box. Returns (matched, unmatched count)."""
    matched, unmatched = {}, 0
    for s in sheets:
        yes = sum(p == "SI" for _n, p in s["rows"])
        voters = sum(p != "AUSENTE" for _n, p in s["rows"])
        fits = [v for v in votes if v["yes"] == yes and v["present"] == voters and v["n"] not in matched]
        if s["n"]:
            fits = [v for v in fits if v["n"] == s["n"]]
        if len(fits) == 1:
            matched[fits[0]["n"]] = s["rows"]
        else:
            unmatched += 1
    return matched, unmatched


def read_sheets(text, ocr_text="", votes=None):
    """The sheet search for one acta: {"found": bool, "lines": n, "residual":
    chars, "sheets": {vote n: rows}, "unmatched": n}. `found` is the alarm:
    a sheet-like table, or anything but boilerplate after the signatures."""
    _page, region = sheet_region(text)
    # no signature heading and no acta number: either a sheet on its own or a
    # document we cannot place (an older acta, a misfiled upload). Its prose is
    # not "text after the signatures", so only a real sheet table counts there.
    standalone = not SIGN_HEAD.search(text) and not ACTA_NO.search(text)
    region = region + ("\f" + ocr_text if ocr_text else "")
    sheets = parse_sheets(region)
    matched, unmatched = match_sheets(sheets, votes or [])
    rest = residual(region)
    lines = sum(len(s["rows"]) for s in sheets)
    found = bool(sheets) or (not standalone and len(rest) > 400)
    return {"found": found, "lines": lines, "residual": len(rest),
            "sheets": matched, "unmatched": unmatched}
