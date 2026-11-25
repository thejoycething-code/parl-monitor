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
PARSER_VERSION = 2       # 2 (25 November 2026): absent lists, the 32-seat check
SECTION_END = re.compile(r"\n\s*\d+\.(?:\d+)?\s+[A-ZÁÉÍÓÚ]")
VOTE = re.compile(
    r"Votaci[óo]n\s+(?:electr[óo]nica\s+)?(\d{3})\.\s+(Sometid[ao](?!\s+a\s+votaci[óo]n\s+de\s+mano).*?)\s(\d+)\s+votos?\s+a\s+favor,\s+(\d+)\s+"
    r"senadores?\s+presentes\s+para\s+esta\s+votaci[óo]n\.\s*([^.]{0,300})", re.S)
# The result is the sentence after the counts ('Aprobada en segunda
# discusión'); 2022 boxes end 'La información detallada de esta votación
# electrónica está adjunta', not 'Votación adjunta al acta'.
INICIATIVA = re.compile(r"Iniciativa\s+n[úu]m\.\s*(?:Iniciativa\s+n[úu]m\.\s*)?(\d{5}-\d{4})")
NAME_LINE = re.compile(r"^[A-ZÁÉÍÓÚÑ][A-Za-zÁÉÍÓÚÑáéíóúñü.' -]+$")


def member_key(name):
    """Accent-, case- and spelling-tolerant key: the actas spell the same
    senator 'Velásquez' and 'Velázquez', 'Johnson' and 'Jonhson'."""
    s = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode().lower()
    s = re.sub(r"[^a-z ]", " ", s).replace("z", "s").replace("nh", "hn")
    return " ".join(s.split())


def _names(block):
    out = []
    for line in block.splitlines():
        line = line.strip()
        if not line or line.startswith("No hay"):
            continue
        line = re.sub(r"^Senadora?\s+", "", line)
        line = re.split(r"\s{2,}|\s+:\s*", line)[0].strip()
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


def parse(text):
    """One acta's text -> dict(acta, date, opening, late, final, votes)."""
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
    votes = []
    for v in VOTE.finditer(flat):
        ini = INICIATIVA.search(v.group(2))
        votes.append({"n": v.group(1), "motion": v.group(2).strip(), "iniciativa": ini.group(1) if ini else None,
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
    if all(c is not None and c == len(names) for c, names in (
            (acta["opening_count"], acta["opening"]), (acta["late_count"] or 0, acta["late"]),
            (acta["final_count"], acta["final"]))):
        return True
    named = acta["opening"] + acta.get("opening_absent", []) + acta["late"] + acta["final"] + acta.get("final_absent", [])
    return len({member_key(n) for n in named}) == SEATS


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
    for v in acta["votes"]:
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
