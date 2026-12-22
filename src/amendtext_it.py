"""Italy (Camera): the amendment, order of the day, motion or resolution a
vote names (16 October 2026).

src/amendtext.py is the design; this is the Camera dei deputati's source and
identifiers. (The Senate's amendment texts are read from its own GitHub
repository by tools/it_senato_amendments.py into it_senate_amendments; Senate
votes linked there are matched here from the store, with no network.)

THE GAP. Camera votes are titled by the item put, not what it says:
"Emendamento 7-bis.1 ORRICO ANNA LAURA (M5S) - Votazione Emendamento 7-bis.1
DDL n. 2662", "Ordine del giorno n. 9/1866/11 BONETTI ELENA ...", "Mozione n.
1-00517 BOSCHI ...", "Risoluzione n. 6-00213 ...". 3,788 of the Camera's
3,912 amendment votes carried no area (store sha 12dfcd342515).

THE SOURCE. The Camera prints every amendment, order of the day, motion and
resolution put to the Assembly in the Allegato A to the sitting's record, on
documenti.camera.it (robots.txt allows it; aic.camera.it and
banchedati.camera.it disallow us and are not used; dati.camera.it's SPARQL
answered 502 on 16 October 2026 and is the FALLBACK since 20 October, below):

    https://documenti.camera.it/leg19/resoconti/assemblea/html/sed0554/allegato_a.htm

and marks each with the Camera's own identifier in the HTML:

    <p id="eme.1.28._1.29._ac.2662">   amendments 1.28 and 1.29 (identical) to A.C. 2662
    <div id="si.9_ac.2662_1">          order of the day 9/2662/1
    <div id="si.1-00517">              motion 1-00517 (".mod.v1": as reformulated)
    <div id="si.6-00213">              resolution 6-00213

THE LINK: the vote's sitting (its key, camera-vs19_<sitting>_<n>) and the
identifiers its title names (amendment number + A.C. number, ODG
9/<act>/<n>, motion 1-<n>, resolution 6-<n>). The texts of a bill's
amendments are printed in the Allegato A of the sitting where its examination
in the Assembly began, so the vote's own sitting is read first and then the
earlier ones, back at most LOOKBACK sittings; the first that carries the
identifier is used. A reformulated text (".mod.vN") printed in the same
Allegato A is preferred, highest N first. No identifier found in that window
is a gap. A vote on a part ("limitatamente al capoverso terzo", "premessa",
"dispositivo") is linked to the whole text, said so in the label; which
words the part was is never guessed.

TITLES THAT MISPRINT THE NUMBER (20 October 2026, branch gaps-europe). Four
votes were gaps "not printed in the Allegato A" although the text was there,
in the vote's own sitting: the title had the number wrong. "Mozione n.
1-000112" pads the motion (1-00112); "Ordine del giorno n. 9/129 E ABB/15
... DDL n. 1294" and "9/77/21 ... DDL n. 0771" truncate the act. So a
motion or resolution number is read as digits with its leading zeros
dropped and printed back in five, and an ODG's act is the title's own "DDL
n." when that number starts with the ODG's act and is longer (never another
number). And an order of the day on a DOCUMENT ("Ordine del giorno n.
9/Doc. VIII, n. 4/67": the Camera's internal budget), which had no ref at all
(177 votes skipped silently), is linked to its own div
(`si.9_doc.008.num004_67`).

THE SPARQL FALLBACK (20 October 2026). dati.camera.it's documented SPARQL
endpoint (src/robots_guard.DOCUMENTED_APIS) does carry the texts, against
what this note said before: each atto di indirizzo e controllo is an
ocd:aic whose dc:identifier is the Camera's number ("1/00112", "6/00091",
"9/01294-A/015", "9/DOC.VIII,N.4/067"), filtered on ocd:ramo "Camera dei
Deputati" (the Senate's acts share the numbers) and the legislature, and
whose dc:description is a one-line header ("Atto Camera Mozione 1-00112
presentato da ... seduta n. 92") followed by the WHOLE text (measured 20
October 2026, leg. XIX: 607 motions, 308 resolutions, 10,486 ODGs, every
one with its text; 20 of 20 sampled motions and resolutions matched the
Allegato A's within 1%). It holds the LATEST version only, so it is read
only when the Allegato A window has no text for the identifier: the
Allegato A stays first because it prints every version and part votes are
numbered on the one put. A text from SPARQL says so in its label, with
the sitting its header names.

THE PURPOSE for the ledger gate is the OPERATIVE part (17 October 2026,
Chris): what the House is asked to decide, never the premises.

  * An order of the day, motion or resolution: from the line that opens the
    dispositive part to the signature, WHOLE. The Allegato A prints that
    opening on a line of its own after "La Camera, premesso che: ...":
    "impegna il Governo:", "impegna il Governo a:", "impegna il Governo"
    + "a valutare l'opportunità di ...", "impegnano il Governo", "impegna
    altresì il Governo", "impegna il Governo e il Ministro ...", "invita il
    Governo", on the Camera's internal budget (Doc. VIII, 20 October 2026)
    "invita l'Ufficio di Presidenza" and "... il Collegio dei Questori",
    "delibera", and a missions resolution's "autorizza" / "non
    autorizza". Only a LINE that opens with one counts: a premise citing
    another motion "che impegna il Governo alla stabilizzazione" mid-line is
    not the operative part (598_004). With no such line, the last mid-text
    "impegna il Governo" is used. The premises stay in the body as context:
    a tier-1 term there is review only.
    Version 4 clipped this purpose at 3,000 characters, so a commitment past
    it (motion 1-00545's "legge n. 194 del 1978", 5,400 characters into its
    operative part; 1-00526's, 4,000) never reached the gate. Now the whole
    operative part does (at most amendtext.TEXT_CHARS).
  * A vote on some commitments only reads those (vote_part); a vote on the
    premises reads none; a vote on "la premessa della parte dispositiva"
    reads only the opening line(s) before the first commitment.
  * An amendment: its whole operative text ("sostituire ...", "sopprimere
    ...", "aggiungere il seguente: ..."), up to its signature line ("1.30.
    Dori, Borrelli.") and without the financial-cover sentence ("Agli oneri
    derivanti ... si provvede ..."), which names the fund cut, not what the
    amendment is for.
"""

from __future__ import annotations

import html
import json
import os
import re

from src import amendtext, filter as filt

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LEGISLATURE = 19
# The legislatures read (20 December 2026): the XVIII (2018-2022) prints the
# same Allegato A ids and its vote titles take the same forms as the XIX; 681
# of its votes on our ground had been judged "unclear" for want of their text.
# The XVII (2013-2018, 22 December 2026) prints the same ids too, but titles
# its votes otherwise ("Pdl 3558-A - subem. 0.5.201.1", "odg 9/624-A/4"):
# old_title puts them in the long form; 746 of its votes on our ground were
# "unclear". The XVI (2008-2013, 22 December 2026) titles its votes as the
# XVII does, but its Allegato A carries no ids: parse_allegato_xvi reads it. A
# sitting ref is "seduta <n>" in the XIX (as stored since October) and
# "seduta <leg>/<n>" in another.
LEGISLATURES = (16, 17, 18, 19)
ALLEGATO = "https://documenti.camera.it/leg{leg}/resoconti/assemblea/html/sed{sed:04d}/allegato_a.htm"
FEED = "it-amendment-text"
LOOKBACK = 25            # earlier sittings searched for a bill's amendment texts
PURPOSE_CHARS = amendtext.TEXT_CHARS   # a whole operative part (or amendment) is the purpose

_KEY = re.compile(r"^camera-vs(?P<leg>\d+)_(?P<sed>\d+)_\d+$")
_DDL = re.compile(r"\b(?:DDL|PDL|DOC|C\.)\s*n\.?\s*0*(?P<n>\d+)", re.I)
_AMD_NUM = r"\d+(?:-[a-z]+)*(?:\.\d+(?:-[a-z]+)*)+|\d+(?:-[a-z]+)+-0\d+"
_AMEND = re.compile(r"^(?:Identici\s+)?(?:emendament[oi](?:\s+premissiv[oi])?|articol[oi]\s+aggiuntiv[oi]|"
                    r"subemendament[oi])\s+(?:n\.\s*)?(?P<num>{0})".format(_AMD_NUM), re.I)
_ADDED_DASH = re.compile(r"^(?P<art>\d+(?:-[a-z]+)+)-(?P<n>0\d+)$")   # "1-ter-01": article 1-ter, added 01
# "9/1060/R/10" (a bill sent back, 'R'), "9/T.U.384/1" (a consolidated text): the act and the item's number.
_ODG = re.compile(r"^Ordine del giorno n\.\s*9/(?:T\.\s*U\.\s*)?0*(?P<act>\d+)[^/]*(?:/R)?/(?P<n>\d+)", re.I)
_ODG_DOC = re.compile(r"^Ordine del giorno n\.\s*9/Doc\.\s*(?P<roman>[IVXLC]+)\s*,\s*n\.\s*0*(?P<num>\d+)"
                      r"\s*/\s*0*(?P<n>\d+)", re.I)
_ATTO = re.compile(r"^(?P<kind>Mozione|Risoluzione) n\.\s*(?P<t>[16])-0*(?P<n>\d{1,5})\b", re.I)
_DDL_ONLY = re.compile(r"\bDDL\s*n\.?\s*0*(?P<n>\d+)", re.I)
_ROMAN = {"I": 1, "V": 5, "X": 10, "L": 50, "C": 100}


def roman(text):
    vals = [_ROMAN[c] for c in (text or "").upper() if c in _ROMAN]
    return sum(-v if i + 1 < len(vals) and v < vals[i + 1] else v for i, v in enumerate(vals))
_ATTO_SHORT = re.compile(r"^(?P<kind>MOZ|RIS)\.?\s+(?P<t>[16])-0*(?P<n>\d{1,5})\b", re.I)
_PART = re.compile(r"limitatamente\s+[^-]+?(?=\s+[A-Z' ]{3,}\s*\(|\s+-\s+Votazione|$)|"
                   r",\s*(?:premessa|dispositivo)\b", re.I)
_IMPEGNA = re.compile(r"\bimpegna(?:no)?\s+il\s+Governo\b", re.I)
_OPENS = re.compile(
    r"^(?:(?:e|ed)\s+)?(?:"
    r"(?:impegna(?:no)?|invita(?:no)?)(?:\s*,?\s*(?:altres[iì]|inoltre|pertanto|quindi|conseguentemente)\s*,?)?"
    r"\s+(?:il\s+Governo|l['’]\s*Esecutivo|il\s+Presidente\s+del\s+Consiglio|"
    r"l['’]\s*Ufficio\s+di\s+Presidenza|il\s+Collegio\s+dei\s+Questori)\b"
    r"|delibera\b|(?:non\s+)?autorizza\b)", re.I | re.M)
_SIGNED = re.compile(r"^(?:\((?:[16]-\d{3,5}|\d+/)|9/\d)", re.M)     # "(1-00191)(Nuova ...", "9/1866-A/2. L'Abbate."


# THE SHORT TITLES (23 October 2026: Chris, 'Do whatever else is possible for
# parity'). From the 19th legislature's later sittings the Camera's open data
# titles a vote by the item's code alone: "EM 3.8 - Votazione", "EM 2.19, 2.20 -
# Votazione", "SUBEM 0.1.600.5 - Votazione", "ART AGG 8.03 - Votazione", "ODG
# 9/2528/21 - Votazione Ordine del giorno 9/2528/21", sometimes after the act
# ("DDL 2528 - EM 1.1 - Votazione", "DDL 2423-A E ABB - EM 1.144", "PDL 1693-A -
# ODG 9/1693-A/1"). 5,600 such votes (2,940 EM, 1,905 ODG, 626 ART AGG) were never
# candidates. They are spelt out to the long forms the reader knows, the act taken
# from the title's own "DDL/PDL n" or, when the title names none, from the bill the
# vote was recorded under (it_divisions.bill_key '19/C.3118'); with neither, an
# amendment is not read (its number alone is not unique).
_SHORT_ACT = re.compile(r"^(?:DDL|PDL|DOC)\s+0*(?P<act>\d+)(?:-[A-Z]+)?(?:\s+E\s+ABB?\.?)?\s+-\s+", re.I)
_SHORT = re.compile(r"^(?P<code>EM|SUBEM|ART\.?\s*AGG\.?|ODG)\s+(?P<rest>\S.*)$")
_SHORT_WORDS = {"EM": "Emendamento", "SUBEM": "Subemendamento", "ODG": "Ordine del giorno n."}
_BILL_ACT = re.compile(r"(?:^|/)C\.\s*0*(?P<act>\d+)", re.I)


# THE SHORT ORDERS OF THE DAY (13 November 2026). The open data also titles an
# order of the day by its own number alone, the act only before it: "DDL 2809-A
# - ODG 9/2 - Votazione Ordine del giorno 9/2" (read as order 2 of act 2 before),
# "DDL 2420 - ODG N 2", "DDL 2384-A - ODG 2", "ODG /2225-A E ABB/1" (the 9
# dropped), "ODG 9/DOC VIII, N 6/19" (the Camera's internal budget).
_ODG_OWN_N = re.compile(r"^(?:9/|N\.?\s*)?(?P<n>\d+)(?=\s+-\s|\s*$)", re.I)
_ODG_SHORT_DOC = re.compile(r"^9/DOC\.?\s*(?P<roman>[IVXLC]+)\s*,\s*N\.?\s*(?P<num>\d+)\s*/\s*(?P<n>\d+)", re.I)


def bill_act(bill_key):
    """The A.C. number of a store bill key ('19/C.3118' -> '3118'), or None."""
    b = _BILL_ACT.search(str(bill_key or ""))
    return b.group("act") if b else None


def expand_short(title, bill_key=None, context_act=None):
    """A short Camera title in the long form refs_of reads, or the title as it was.

    The act is the title's own; else the one the sitting's earlier votes named
    for the bill under examination (context_act, see context_acts); else the
    bill the vote was recorded under."""
    t = " ".join((title or "").split())
    act = None
    m = _SHORT_ACT.match(t)
    if m:
        act, t = m.group("act"), t[m.end():]
    s = _SHORT.match(t)
    if not s:
        return title
    code = re.sub(r"[\s.]", "", s.group("code").upper())
    word = _SHORT_WORDS.get(code, "Articolo aggiuntivo")
    rest = s.group("rest")
    act = act or context_act or bill_act(bill_key)
    if code == "ODG":
        d = _ODG_SHORT_DOC.match(rest)
        if d:
            return "{0} 9/Doc. {1}, n. {2}/{3}".format(word, d.group("roman"), d.group("num"), d.group("n"))
        if rest.startswith("/"):
            rest = "9" + rest
        own = _ODG_OWN_N.match(rest)
        if own:
            if not act:
                return title
            rest = "9/{0}/{1}{2}".format(act, own.group("n"), rest[own.end():])
        return "{0} {1}".format(word, rest)
    return "{0} {1}{2}".format(word, rest, " DDL n. {0}".format(act) if act else "")


# THE SITTING'S BILL (13 November 2026). 3,602 short amendment votes name no act
# ("EM 1.7 - Votazione"), and the bill they are recorded under is missing for
# 788 of them and, at a bill's edges, sometimes the neighbouring bill (sitting
# 714: "EM 1.7" to "EM 1.51" sit between "PDL 2225-A E ABB - EM 1.6" and
# 2225's own orders of the day, recorded under 2628). The sitting's own titles
# say which bill is under examination: the act the nearest earlier vote named,
# until a final vote (a bill's own title) closes it. Measured on the store of 13
# November 2026: where both exist they agree on every one of the 2,392 votes
# already read, and the context names an act for 693 of the 788 without one.
_NAMED = re.compile(r"^(?:EM|SUBEM|ART\.?\s*AGG|ODG|ARTICOL[OI]|DDL|PDL|DOC|Emendament|Identic|Articol|"
                    r"Subemendament|Ordine del giorno|Ordini del giorno|Mozione|Risoluzione|MOZ|RIS|Tab)\b", re.I)
_ODG_ACT = re.compile(r"^(?:ODG|Ordine del giorno n\.)\s*9/(?:T\.\s*U\.\s*)?0*(?P<act>\d+)"
                      r"(?:-[A-Z]+)?(?:\s+E\s+ABB?\.?)?(?:-[A-Z]+)?(?:/R)?/\d", re.I)   # never "9/2 - ..." (own number)


def title_act(title):
    """The A.C. number a vote's own title names, or None."""
    t = " ".join((title or "").split())
    for rx in (_SHORT_ACT, _ODG_ACT, _DDL_ONLY):
        m = rx.match(t) if rx is not _DDL_ONLY else rx.search(t)
        if m:
            return str(int(m.group("act" if rx is not _DDL_ONLY else "n")))
    return None


def context_acts(rows):
    """{division key: the act under examination} from a sitting's votes in order.

    rows: (key, title) of the Camera's votes, any order. A vote whose title
    names an act sets it; a vote whose title is none of the item codes (a
    final vote on a bill, a procedural question) ends it."""
    by_sed = {}
    for key, title in rows:
        m = re.match(r"^camera-vs(\d+)_(\d+)_(\d+)$", key or "")
        if m:
            by_sed.setdefault((m.group(1), m.group(2)), []).append((int(m.group(3)), key, title))
    out = {}
    for votes in by_sed.values():
        act = None
        for _, key, title in sorted(votes):
            own = title_act(title)
            if own:
                act = own
            elif not _NAMED.match((title or "").strip()):
                act = None
                continue
            if act:
                out[key] = act
    return out


# THE XVII'S TITLES (22 December 2026): the act first, then the item, with a
# hyphen or an en dash between ("Ddl 1540-A \u2013 em. 2.100", "T.U. pdl 3466-A -
# em. 1.20", "TU PdL 1142 e a.-A - em. pr. 01.06", "Pdl 2350 abb.-A - articolo
# prem. 01.0266", "Pdl 3558-A - art. agg. 7.050"); orders of the day are "odg
# 9/624-A/4".
_OLD_ACT = re.compile(r"^(?:T\.?\s*U\.?\s+)?(?:DDL|PDL)\s+0*(?P<act>\d+)", re.I)
_OLD_ITEM = re.compile(r"[-\u2013]\s*(?P<code>subem\.|em\.(?:\s*pr\.)?|art(?:\.|icolo)\s+agg\.|articolo\s+prem\.)"
                       r"\s*(?P<num>{0})\b".format(_AMD_NUM), re.I)
_OLD_WORDS = {"subem": "Subemendamento", "em": "Emendamento", "art": "Articolo aggiuntivo",
              "articolo agg": "Articolo aggiuntivo", "articolo prem": "Emendamento"}
_OLD_ODG = re.compile(r"^odg\s+(?P<rest>9/.*)$", re.I)


def old_title(title):
    """An XVII vote title in the long form refs_of reads, or the title as it was."""
    t = " ".join((title or "").split())
    o = _OLD_ODG.match(t)
    if o:
        return "Ordine del giorno n. {0}".format(o.group("rest"))
    a = _OLD_ACT.match(t)
    if not a:
        return title
    m = _OLD_ITEM.search(t, a.end())
    if not m:
        return title
    code = re.sub(r"\s+", " ", m.group("code").lower().rstrip(".")).split(".")[0].strip()
    word = _OLD_WORDS.get(code, "Emendamento")
    return "{0} {1} DDL n. {2}".format(word, m.group("num"), int(a.group("act")))


def refs_of(title, key, bill_key=None, context_act=None):
    """The Camera identifiers a vote names: ['seduta 554', 'eme 7-bis.1 ac 2662'] etc., or []."""
    m = _KEY.match(key or "")
    if not m or int(m.group("leg")) not in LEGISLATURES:
        return []
    leg = int(m.group("leg"))
    if leg in (16, 17):
        title = old_title(title)
    t = " ".join(expand_short(title, bill_key, context_act).split())
    sed = "seduta {0}".format(int(m.group("sed"))) if leg == LEGISLATURE else \
        "seduta {0}/{1}".format(leg, int(m.group("sed")))
    a = _AMEND.match(t)
    if a:
        num = a.group("num").lower()
        dash = _ADDED_DASH.match(num)
        if dash:
            num = "{0}.{1}".format(dash.group("art"), dash.group("n"))
        ddl = _DDL.search(t)
        if ddl:
            act = int(ddl.group("n"))
        elif "(Doc." in t:
            return []                     # an amendment to a document (Doc. XXII), not to a bill
        else:
            # "Emendamento 1.1 CASO ANTONIO (M5S)": the long title without its act
            # (13 November 2026), which the sitting or the recorded bill gives.
            act = context_act or bill_act(bill_key)
            if not act:
                return []
            act = int(act)
        return [sed, "eme {0} ac {1}".format(num, act)]
    d = _ODG_DOC.match(t)
    if d:
        return [sed, "odgdoc {0}/{1}/{2}".format(roman(d.group("roman")), int(d.group("num")),
                                                 int(d.group("n")))]
    o = _ODG.match(t)
    if o:
        act = str(int(o.group("act")))
        ddl = _DDL_ONLY.search(t)
        if ddl and ddl.group("n") != act and ddl.group("n").startswith(act):
            act = ddl.group("n")          # "9/129 E ABB/15 ... DDL n. 1294": the title truncated the act
        return [sed, "odg 9/{0}/{1}".format(act, int(o.group("n")))]
    s = _ATTO.match(t)
    if s:
        return [sed, "{0} {1}-{2:05d}".format(s.group("kind").lower(), s.group("t"), int(s.group("n")))]
    s = _ATTO_SHORT.match(t)
    if s:
        kind = "mozione" if s.group("kind").upper() == "MOZ" else "risoluzione"
        return [sed, "{0} {1}-{2:05d}".format(kind, s.group("t"), int(s.group("n")))]
    return []


_ORD = ("primo secondo terzo quarto quinto sesto settimo ottavo nono decimo undicesimo dodicesimo "
        "tredicesimo quattordicesimo quindicesimo sedicesimo diciassettesimo diciottesimo "
        "diciannovesimo").split()
for _tens in ("vent", "trent", "quarant", "cinquant"):           # ventesimo ... cinquantanovesimo
    _v = "i" if _tens == "vent" else "a"
    _ORD += [_tens + "esimo"]
    _ORD += [_tens + x for x in ("unesimo", _v + "duesimo", _v + "treesimo", _v + "quattresimo", _v + "cinquesimo",
                                 _v + "seiesimo", _v + "settesimo", "ottesimo", _v + "novesimo")]
_ORD += ["sessantesimo"]
ORDINALS = {w: i + 1 for i, w in enumerate(_ORD)}
_NUM = r"(?:\d+(?:\s*-\s*\d+)?|{0})".format("|".join(sorted(ORDINALS, key=len, reverse=True)))
_NUMS = r"{0}(?:\s*(?:,|e)\s*{0})*".format(_NUM)
_ITEMS = re.compile(r"\b(?:CPV|capovers[oi]|IMP|impegn[oi])\s*(?:nn?\.\s*)?(?P<nums>{0})".format(_NUMS), re.I)
_ORDS = r"(?:{0})".format("|".join(sorted(ORDINALS, key=len, reverse=True)))
_ITEMS_AFTER = re.compile(r"\b(?P<nums>{0}(?:\s*(?:,|e)\s*{0})*)\s+(?:capovers[oi]|impegn[oi])\b".format(_ORDS), re.I)
_EXCEPT = re.compile(r"\b(?:ad\s+eccezion[ei]|eccetto|NO)\b", re.I)
_PREMISE = re.compile(r"\bpremess[ae]\b", re.I)
# a part the title names but the Allegato A does not number: a missions
# resolution's "IMP AGG SCHEDA 3" (the added commitment on mission 3) or "DISP
# AFRICA 22", "PARTE NON PRECLUSA", "CPV PREM E DISP" (unnumbered paragraphs),
# "la restante parte" (the complement of another part vote)
_UNLOCATED = re.compile(r"\bSCHED[AE]\b|\bIMP\s+AGG\b|\bDISP\s+(?:AFRICA|GDF|EUROPA|ASIA|AMERICA)\b|"
                        r"\bPARTE\s+NON\s+PRECLUSA\b|\bCPV\s+PREM|\brestante\s+parte\b", re.I)
# "PREM NO CPV 4, 5, 16 E 18": the premises, all but those paragraphs
_PREM_EXCEPT = re.compile(r"(?<!NO )\bPREM\w*\s+(?:NO|ad\s+eccezione)\b", re.I)
_ALINEA = re.compile(r"\bpremessa\s+(?:della|alla)\s+parte\s+dispositiva\b", re.I)
_DISPOSITIVE = re.compile(r"\b(?:dispositiv[oa]|impegn[oi]|IMP|CPV|capovers[oi])\b", re.I)


_DISP_ITEM = re.compile(r"\bsul\s+capoverso\s+(?P<n>\d+|{0})\)?\s+della\s+parte\s+dispositiva\b".format(
    "|".join(sorted(ORDINALS, key=len, reverse=True))), re.I)
# the premises named first, then the paragraphs: "sulla premessa, ad eccezione dei capoversi", "PREMESSA RIF, NO CPV"
_PREMISE_FIRST = re.compile(r"\b(?:sull[ae]\s+premess[ae]|limitat\w*\s+alla\s+premessa|PREMESSA\s+RIF)\s*,?\s+"
                            r"(?:ad\s+eccezione|eccetto|NO\b|sui\s+capoversi|sul\s+capoverso)", re.I)
# "sui capoversi diciottesimo, ventiaquattresimo (sic), ... della premessa": a misspelt ordinal breaks the list
_PREMISE_PARAS = re.compile(r"\bsu[il]\s+capovers[oi]\b[^()]*?\bdell[ae]\s+premess[ae]\b", re.I)
_DISPOSITIVE_WORD = re.compile(r"\bdispositiv|\bDISP\b", re.I)


def vote_part(title):
    """What part of a motion or resolution a vote put: ('whole', []), ('premise', []),
    ('alinea', []), ('part', []) (named but not locatable: review only), ('items', [n, ...]) or ('except', [n, ...]), from the Camera's
    own wording: "limitatamente al capoverso terzo della parte dispositiva", "MOZ
    1-593 CPV 4, 5, 16, 18", "RIS 6-254 NO IMP 3, 4 E PREMESSE", "RIS 6-285,
    PREMESSA", "MOZ 1-526 RIF CPV 6 E 16 PREMESSA" (paragraphs of the premises),
    "sulla premessa della parte dispositiva" (the operative part's opening)."""
    t = " ".join((title or "").split())
    head = t.split(" - Votazione")[0]
    if _ALINEA.search(head):
        return "alinea", []
    if _UNLOCATED.search(head):
        return "part", []
    # PREMISE PARAGRAPHS BY NUMBER (13 November 2026). "sulla premessa, ad eccezione
    # dei capoversi diciassettesimo ...", "sulle premesse, ad eccezione del capoverso
    # diciottesimo", "MOZ 1-344 PREMESSA RIF, NO CPV 13": the numbers are premise
    # paragraphs, never commitments, so the vote is on the premises (context only).
    # With "e sul capoverso 2) della parte dispositiva" the commitment named there
    # is what the vote decided.
    disp = _DISP_ITEM.search(head)
    if disp and _PREMISE.search(head[:disp.start()]):
        n = disp.group("n").lower()
        return "items", [int(n) if n.isdigit() else ORDINALS[n]]
    if (_PREMISE_FIRST.search(head) or _PREMISE_PARAS.search(head)) and not _DISPOSITIVE_WORD.search(head):
        return "premise", []
    m = _ITEMS.search(head) or _ITEMS_AFTER.search(head)       # "CPV 4", "al ventunesimo capoverso"
    nums = []
    if m:
        for x in re.split(r"\s*(?:,|\be\b)\s*", m.group("nums"), flags=re.I):
            x = x.strip().lower()
            r = re.match(r"^(\d+)\s*-\s*(\d+)$", x)
            if r and int(r.group(1)) < int(r.group(2)) <= 60:
                nums.extend(range(int(r.group(1)), int(r.group(2)) + 1))
            elif x.isdigit():
                nums.append(int(x))
            elif x in ORDINALS:
                nums.append(ORDINALS[x])
    if nums:
        how = "except" if _EXCEPT.search(head[:m.start()][-40:]) else "items"
        if _PREM_EXCEPT.search(head[:m.start()]) and not re.match(r"\W*DIS", head[m.end():], re.I):
            return "premise", []
        if re.match(r"\W*(?:capovers\w*\s+)?(?:(?:della|delle|dalla|dalle)\s+)?(?:premess|P(?:REM\w*)?\b)",
                    head[m.end():], re.I):
            # paragraphs of the PREMISES: a vote on them is on context only;
            # all but some of them leaves the operative part whole, unless the
            # vote was limited to the premises as well
            if how == "items" or re.search(r"limitatamente\s+alla\s+premessa", head, re.I):
                return "premise", []
            return "whole", []
        if re.search(r"limitatamente\s+alla\s+premessa", head, re.I):
            return "premise", []
        return how, nums
    if _PREMISE.search(head) and not _DISPOSITIVE.search(head):
        return "premise", []
    return "whole", []


_ITEM_NO = re.compile(r"(?:(?<=\s)|(?<=:)|^)(\d{1,2})\)\s")


def capoversi(operative_text):
    """{n: paragraph} of an operative part whose commitments are unnumbered
    paragraphs, after the "impegna il Governo" line and before the signature."""
    lines = [l for l in (operative_text or "").split("\n")[1:] if l.strip()]
    lines = [l for l in lines if not re.match(r"^\((?:\d|[16]-\d)", l.strip())]
    return {i + 1: l for i, l in enumerate(lines)}


def operative_items(operative_text):
    """{n: text} of the numbered commitments "1) a ...; 2) a ..."."""
    marks = [(int(m.group(1)), m.start()) for m in _ITEM_NO.finditer(operative_text or "")]
    out = {}
    for i, (n, pos) in enumerate(marks):
        end = marks[i + 1][1] if i + 1 < len(marks) else len(operative_text)
        out.setdefault(n, operative_text[pos:end].strip())
    return out


def _plain(fragment):
    text = re.sub(r"<\s*(?:br|/p)\s*/?>", "\n", fragment, flags=re.I)
    text = re.sub(r"<[^>]+>", "", text)
    text = html.unescape(text).replace("\xa0", " ")
    return "\n".join(" ".join(p.split()) for p in text.splitlines() if p.strip())


_BOUND = re.compile(r"<p\s+id=\"|<p\s+class=\"(?:center|tipologia|titoloSezione|sottoTitolo)|<div\b|</div>", re.I)
# a bold amendment number, as printed: "3.201.", "*3.2.", "13-<em>bis</em>.01."
_SFX = r"(?:-(?:<em>)?[a-z]+(?:</em>)?)*"
_PRINTED_NUM = r"\d+{0}(?:\.\d+{0})+".format(_SFX)
_TRAILER = re.compile(r"<strong>\s*\**\s*{0}\.".format(_PRINTED_NUM), re.I)


def _eme_end(page, pos):
    """Where the amendment whose <p id="eme..."> ends at pos stops.

    ADDED ARTICLES (13 November 2026). An article an amendment adds is printed
    inside it, under a centred heading of its own: "Dopo l'articolo 13-bis,
    aggiungere il seguente:" then <p class="center">Art. 13-bis.1. ...</p>, the
    article's text, and only then the bold number and signatories. A centred
    paragraph was read as the end of the amendment, so every added article's
    text was its opening line alone (91 of the 359 amendments of sitting 499,
    56 of 251 of sitting 503). A centred paragraph ends the amendment only
    after its bold number has been printed (it is then the next article's
    heading, "ART. 2.")."""
    first = end = _BOUND.search(page, pos)
    while end and re.match(r"<p\s+class=\"center", page[end.start():end.start() + 20], re.I):
        if _TRAILER.search(page, pos, end.start()):
            break
        end = _BOUND.search(page, end.end())
    stop = end.start() if end else len(page)
    if not _TRAILER.search(page, pos, stop):
        return first.start() if first else len(page)   # no bold number: the first boundary, as before
    return stop


def parse_allegato(page):
    """{identifier: text} for the amendments ('eme <num> ac <n>', one per number
    in an identical group) and the 'si' items ('si.9_ac.2662_1', 'si.1-00517',
    with '.mod.vN' kept) of one Allegato A page."""
    out = {}
    for m in re.finditer(r"<p\s+id=\"eme\.(?P<ids>[^\"]+?)_ac\.0*(?P<ac>\d+)(?:-[A-Za-z0-9-]+)?\"", page):
        body = _plain(page[m.start():_eme_end(page, m.end())])
        nums = [x.strip(".").lower() for x in m.group("ids").split("._") if x.strip(".")]
        for n in nums:
            out.setdefault("eme {0} ac {1}".format(n, int(m.group("ac"))), body)
    for m in re.finditer(r"<div\s+id=\"(?P<id>si\.[^\"]+)\"[^>]*>", page):
        end = page.find("</div>", m.end())
        out[m.group("id")] = _plain(page[m.end():end if end >= 0 else len(page)])
    for key, body in _unmarked_amendments(page):
        out.setdefault(key, body)
    return out


# THE XVI'S ALLEGATO A (22 December 2026) has no eme.* or si.* ids. A bill is
# a <div id="AC235000" class="sezione"> (A.C. 2350, two digits of suffix), or
# from 2011 a <div id="ac.3466-A" class="sezione">; its
# amendments follow each "PROPOSTE EMENDATIVE RIFERITE ALL'ARTICOLO N" heading,
# one <p> each, the text first and the number in bold with a space after each
# point ("<strong>*3. 2022.</strong> Castellani."); an order of the day is a
# <p id="si9-624-2" class="documento"> and the paragraphs after it. A number
# printed twice with two different texts under one bill is left out, never
# guessed.
_XVI_BILL = re.compile(r"<div\s+id=\"(?:AC0*(?P<ac>\d+)|ac\.0*(?P<act>\d+)[^\"]*)\"\s+class=\"sezione\"\s*>")
_XVI_HEAD = re.compile(r"<p\s+(?:id=\"[^\"]*\"\s+)?class=\"tipologia\"[^>]*>\s*PROPOST[AE]\s+EMENDATIV", re.I)
_XVI_STOP = re.compile(r"<p\s+class=\"tipologia\"|<p\s+id=\"|<div\b|</div>", re.I)
_XVI_PARA = re.compile(r"<p>(?P<body>.*?)</p>", re.I | re.S)
_XVI_NUM = re.compile(r"<strong>\s*\**\s*(?P<nums>\d+(?:-[a-z]+)*(?:\.\s*\d+(?:-[a-z]+)*)+\.(?:\s*,\s*\**\s*"
                      r"\d+(?:-[a-z]+)*(?:\.\s*\d+(?:-[a-z]+)*)+\.)*)\s*</strong>", re.I)
_XVI_ODG = re.compile(r"<p\s+id=\"si9-0*(?P<ac>\d+)(?:-[A-Za-z]+)*-0*(?P<n>\d+)\"[^>]*class=\"documento\"[^>]*>", re.I)
_XVI_ODG_END = re.compile(r"<p\s+id=\"si|<p\s+class=\"tipologia\"|<div\b|</div>", re.I)
_XVI_OUTCOME = re.compile(r"<strong>\s*<em>\s*\((?:Approvato|Respinto|Ritirato|Inammissibile)[^<]*</em>\s*</strong>", re.I)


def parse_allegato_xvi(page):
    """{identifier: text} of an XVI Allegato A page, in parse_allegato's keys."""
    out, bad = {}, set()

    def put(key, text):
        if key in out and " ".join(out[key].split()) != " ".join(text.split()):
            bad.add(key)
        out.setdefault(key, text)

    bills = list(_XVI_BILL.finditer(page))
    for i, b in enumerate(bills):
        act = int(b.group("ac")) // 100 if b.group("ac") else int(b.group("act"))
        body = page[b.end():bills[i + 1].start() if i + 1 < len(bills) else len(page)]
        for h in _XVI_HEAD.finditer(body):
            end = _XVI_STOP.search(body, h.end() + 1)
            sec = body[body.find("</p>", h.end()) + 4:end.start() if end else len(body)]
            for para in _XVI_PARA.finditer(sec):
                m = _XVI_NUM.search(para.group("body"))
                if not m:
                    continue
                text = _plain(_XVI_OUTCOME.sub("", para.group("body")))
                for n in re.split(r"\s*,\s*", m.group("nums")):
                    n = re.sub(r"[\s*]", "", n).strip(".").lower()
                    if n:
                        put("eme {0} ac {1}".format(n, act), text)
        for o in _XVI_ODG.finditer(body):
            end = _XVI_ODG_END.search(body, o.end())
            put("si.9_ac.{0}_{1}".format(int(o.group("ac")), int(o.group("n"))),
                _plain(body[o.end():end.start() if end else len(body)]))
    for key in bad:
        del out[key]
    return out


# AMENDMENTS PRINTED WITHOUT AN ID (13 November 2026). Some Allegati A print a
# bill's amendments with no eme.* id at all: sitting 527 (10 September 2025)
# has none on the page, and the art. 86 c.4-bis amendments 3.200, 3.201, 4.200
# and 4.201 to A.C. 1451, 1501 and 1502 were gaps "not printed in the
# Allegato A" although they are there. Each sits in its article's "PROPOSTE
# EMENDATIVE" section (<p id="ac.1451-A.eme_art_3" class="tipologia">), its
# text first and then its number in bold ("<strong>3.201. (da votare ai sensi
# dell'articolo 86, comma 4-bis, del Regolamento)</strong>"), the outcome after
# it ("(Approvato)"). So a section whose amendments carry no eme.* id is cut at
# each bold number; an amendment that has an id is always read from its id.
_EME_SECTION = re.compile(r"<p\s+id=\"ac\.0*(?P<ac>\d+)(?:-[A-Za-z0-9-]+)?\.eme_art_[^\"]*\"[^>]*>.*?</p>",
                          re.I | re.S)
_SECTION_END = re.compile(r"<p\s+id=\"|<div\b|</div>", re.I)
_BOLD_NUM = re.compile(r"<strong>\s*\**\s*(?P<nums>(?:{0})\.(?:\s*,\s*\**(?:{0})\.)*)(?P<rest>.*?)</strong>(?P<tail>.*?)</p>"
                       .format(_PRINTED_NUM), re.I | re.S)
_OUTCOME = re.compile(r"<p\s+class=\"(?:right|center)\"[^>]*>.*?</p>", re.I | re.S)


def _unmarked_amendments(page):
    """[(identifier, text)] of the amendments in the PROPOSTE EMENDATIVE
    sections whose amendments carry no eme.* id."""
    found = []
    for sec in _EME_SECTION.finditer(page):
        end = _SECTION_END.search(page, sec.end())
        if end and page.startswith('<p id="eme.', end.start()):
            continue                      # this section's amendments have their ids
        body = page[sec.end():end.start() if end else len(page)]
        start = 0
        for m in _BOLD_NUM.finditer(body):
            text = _plain(_OUTCOME.sub("", body[start:m.start()]) + "<br />" + m.group(0))
            start = m.end()
            for n in re.split(r"\s*,\s*", re.sub(r"<[^>]+>", "", m.group("nums"))):
                n = n.strip().strip("*.").lower()
                if n:
                    found.append(("eme {0} ac {1}".format(n, int(sec.group("ac"))), text))
    return found


# NEAR MISSES IN THE VOTE'S OWN SITTING (13 November 2026). Two kinds of
# amendment vote were gaps although the vote's own Allegato A prints the text:
#   * the title drops a trailing zero: "EM 1.100" (sitting 625, A.C. 2713) and
#     "EM 5.100" (668, A.C. 2669) are the committee's 1.1000 and 5.1000, the
#     only ones printed; a number ending in 00 is tried with one more 0, to
#     the same act, when the exact one is absent (PR #656 first, folded in here);
#   * the act is the wrong one of two bills examined together: sitting 625's
#     "EM 2.1" to "EM 2.5" and "ART AGG 2.01" are recorded under A.C. 2067,
#     whose amendments run 1.500, 2.1000, 3.1000 ..., and are printed under
#     A.C. 2304, which has exactly 2.1 to 2.5 and 2.01. The number is taken
#     under another act only when exactly one act on the page has it.
#   * an added article's title drops the leading zero: "Articolo aggiuntivo
#     13-bis.1 SIMIANI" (sitting 503) is 13-bis.01, Simiani's; tried only for
#     a title that says it is an added article (ART AGG, Articolo aggiuntivo).
# Only the vote's own sitting is read for any of these, and the label says which.
_ADDED_TITLE = re.compile(r"^\s*(?:ART\.?\s*AGG|Articol[oi]\s+aggiuntiv)", re.I)


def near_miss(ref, page, added=False):
    """(identifier, label note) of the text a vote names under a misprinted
    number or the other act of its sitting, or None. added: the vote's title
    names an added article."""
    m = re.match(r"^eme (?P<num>\S+) ac (?P<ac>\d+)$", ref)
    if not m or ref in page:
        return None
    num, ac = m.group("num"), m.group("ac")
    alts = []
    if num.endswith("00"):
        alts.append((num + "0", " (printed as {0}0: the vote's title drops its last zero)".format(num)))
    if added:
        alt = re.sub(r"\.([1-9]\d*)$", r".0\1", num)
        alts.append((alt, " (printed as {0}: the added article's title drops its leading zero)".format(alt)))
    for alt, note in alts:
        key = "eme {0} ac {1}".format(alt, ac)
        if alt != num and key in page:
            return key, note
    others = [k for k in page if k.startswith("eme {0} ac ".format(num)) and k != ref]
    if len(others) == 1:
        return others[0], " (printed under A.C. {0})".format(others[0].rsplit(" ", 1)[1])
    return None


def _si_ids(ref):
    """The div id a 'si' reference is printed under, as a regex."""
    if ref.startswith("odgdoc "):
        doc, num, n = ref[7:].split("/")
        return re.compile(r"^si\.9_doc\.0*{0}\.num0*{1}_0*{2}(?:\.mod\.v(\d+))?$".format(doc, num, n), re.I)
    if ref.startswith("odg "):
        act, n = ref[4:].split("/")[1:]
        return re.compile(r"^si\.9_ac\.0*{0}(?:[-_][a-z0-9]+)*_{1}(?:\.mod\.v(\d+))?$".format(act, n), re.I)
    num = ref.split(" ", 1)[1]
    return re.compile(r"^si\.{0}(?:\.mod\.v(\d+))?$".format(re.escape(num)), re.I)


def operative(text):
    """The dispositive part of an order of the day, motion or resolution: from
    the line that opens it ("impegna il Governo:", "autorizza", ...) to the
    signature, or "" when there is none."""
    text = text or ""
    m = _OPENS.search(text)
    if m is None:
        mids = list(_IMPEGNA.finditer(text))
        if not mids:
            return ""
        m = mids[-1]               # the operative part comes last; an earlier one is a premise citing another text
    op = text[m.start():]
    end = _SIGNED.search(op)
    return (op[:end.start()] if end else op).strip()


def alinea(operative_text):
    """The opening of an operative part, before its first commitment: the
    lines up to "1)" when the commitments are numbered, else the first line."""
    lines = [l for l in (operative_text or "").split("\n") if l.strip()]
    if not lines:
        return ""
    out = [lines[0]]
    if operative_items(operative_text):
        for l in lines[1:]:
            if _ITEM_NO.match(l.strip()):
                break
            out.append(l)
    return "\n".join(out).strip()


_SIGNATURE = re.compile(r"^\*?\d+(?:-[a-z]+)*\.\s?0?\d+(?:-[a-z]+)*\.\s+\S", re.M)
_COVER = re.compile(r"(?:^|(?<=[.;:]\s))(?:Ai\s+|Agli\s+)(?:relativi\s+|maggiori\s+)?oneri\b[^\n]*?"
                    r"si\s+provvede\b[^\n]*?(?:\.(?=\s|$)|$)", re.I | re.M)


def amendment_operative(text):
    """An amendment's operative text: up to its signature line ("1.30. Dori,
    Borrelli."), without the financial-cover sentence."""
    text = text or ""
    end = _SIGNATURE.search(text)
    body = text[:end.start()] if end else text
    return _COVER.sub("", body).strip()


# FALSE FRIENDS in long Italian texts (17 October 2026). A whole operative
# part or amendment carries words a title never does; two tier-1 terms meet
# them in the stored Camera texts:
#   * "cittadinanza" (migration, tier 1, bare) for social citizenship: "favorire
#     il pieno sviluppo della persona, la cittadinanza, attraverso l'inclusione
#     sociale" (motion 1-00444 on the minimum wage), "reddito di cittadinanza",
#     "cittadinanza attiva / digitale". Masked in a text with no migration word.
#   * "silenzio-assenso" (organ donation, guarded by "organi") for the
#     administrative device: "si applica il meccanismo del silenzio-assenso"
#     to appointing an Agency's "organi" (amendment 1.64 to A.C. 2586).
#     Masked in a text with no donation or transplant word.
_CITIZEN_FF = re.compile(r"\b(?:reddito|pensione)\s+di\s+cittadinanza\b|"
                         r"\bcittadinanza\s+(?:attiva|digitale|scientifica|economica|sociale|consapevole|"
                         r"responsabile|onoraria|europea|democratica|globale|sanitaria)\b|"
                         r"\beducazione\s+(?:civica\s+e\s+)?alla\s+cittadinanza\b", re.I)
_MIGRATION = re.compile(r"stranier|migra|naturalizza|apolid|rifugiat|richiedent|\bius\s+(?:soli|scholae|culturae|"
                        r"sanguinis)\b|\b91\s+del\s+1992\b|91/1992|permess[oi]\s+di\s+soggiorno|"
                        r"cittadinanza\s+italiana|(?:domand|istanz|richiest|pratich|procediment)\w*\s+di\s+"
                        r"cittadinanza|cittadinanza\s+per\s+(?:matrimonio|residenza|discendenza|nascita)|(?:acquisto|concessione|conferimento|riconoscimento|revoca|"
                        r"perdita)\s+della\s+cittadinanza", re.I)
_CITIZEN = re.compile(r"\bcittadinanza\b", re.I)
_SILENZIO = re.compile(r"\bsilenzio[\s-]+assenso\b", re.I)
_DONATION = re.compile(r"donazion|donator|trapiant|espiant|prelievo\s+di\s+organi|organi\s+e\s+(?:di\s+)?tessuti", re.I)


def mask(text):
    """A text with the false friends above blanked, as the matcher sees it."""
    text = _CITIZEN_FF.sub(" ", text or "")
    if not _MIGRATION.search(text):
        text = _CITIZEN.sub(" ", text)
    if not _DONATION.search(text):
        text = _SILENZIO.sub(" ", text)
    return text


# -- the SPARQL fallback (dati.camera.it, documented) --------------------------------

SPARQL = "https://dati.camera.it/sparql"
_HEAD = r"^Atto Camera\s+(?:Mozione|Risoluzione[^0-9]*|Ordine del Giorno)\s+\S+\s+presentat[oa]\s+da\s+"
_HEADERS = (re.compile(_HEAD + r".*?seduta\s+n\.\s*\d+\s+(?=\S)", re.I | re.S),
            re.compile(_HEAD + r".*?\b(?:19|20)\d\d\s+(?=\S)", re.I | re.S))
# The description is one flat line; operative() counts only a LINE that opens
# with the verb, so the breaks the Allegato A prints are put back.
_BREAKS = re.compile(r"(?:(?<=^)|(?<=[:;,.]\s)|(?<=La Camera\s))(?=(?:(?:e|ed)\s+)?(?:impegna(?:no)?|"
                     r"invita(?:no)?|delibera|(?:non\s+)?autorizza)\b)|(?<=[:;.]\s)(?=\d{1,2}\)\s)|"
                     r"(?<=,\s)(?=premess[oa]\s+che\b)|\s(?=\([16]-\d{5}\)|9/\d+[^ ]*/\s*\d+\s*\.)", re.I)


def sparql_filter(ref):
    """The FILTER on dc:identifier for one ref."""
    kind, num = ref.split(" ", 1)
    if kind in ("mozione", "risoluzione"):
        return '?id = "{0}"'.format(num.replace("-", "/"))
    if kind == "odgdoc":
        doc, n, item = num.split("/")
        rom = [k for k in ("C", "XC", "L", "XL", "X", "IX", "V", "IV", "I")]
        val, out = int(doc), ""
        for sym, v in zip(rom, (100, 90, 50, 40, 10, 9, 5, 4, 1)):
            while val >= v:
                out, val = out + sym, val - v
        return 'REGEX(?id, "^9/DOC[.]{0},N[.]0*{1}/0*{2}$", "i")'.format(out, n, item)
    _nine, act, n = num.split("/")
    return 'REGEX(?id, "^9/0*{0}(-[A-Za-z0-9-]+)?/0*{1}$")'.format(act, n)


def sparql_query(ref, leg=LEGISLATURE):
    return ("PREFIX ocd: <http://dati.camera.it/ocd/>\n"
            "PREFIX dc: <http://purl.org/dc/elements/1.1/>\n"
            "SELECT DISTINCT ?a ?id ?date ?descr ?sed WHERE {\n"
            "  ?a a ocd:aic ; dc:identifier ?id ; ocd:ramo \"Camera dei Deputati\" ;\n"
            "     ocd:rif_leg <http://dati.camera.it/ocd/legislatura.rdf/repubblica_%d> ;\n"
            "     dc:date ?date ; dc:description ?descr .\n"
            "  OPTIONAL { ?a ocd:rif_seduta ?sed }\n"
            "  FILTER(%s)\n}" % (leg, sparql_filter(ref)))


def relined(text):
    return "\n".join(p.strip() for p in _BREAKS.sub("\n", text).split("\n") if p.strip())


def parse_sparql(reply, leg=LEGISLATURE):
    """[(aic uri, identifier, sitting or None, text)] of the Camera's acts in a SPARQL JSON reply."""
    out = []
    for b in ((reply or {}).get("results") or {}).get("bindings") or []:
        v = {k: x.get("value") for k, x in b.items()}
        if (v.get("a") or "").endswith("_S"):
            continue
        descr = " ".join(html.unescape(v.get("descr") or "").replace("\xa0", " ").split())
        header, text = "", descr
        for h in _HEADERS:
            m = h.match(descr)
            if m:
                header, text = descr[:m.end()], descr[m.end():]
                break
        sed = None
        m = re.search(r"/s{0}_(\d+)$".format(leg), v.get("sed") or "") or re.search(r"seduta n\.\s*(\d+)", header)
        if m:
            sed = int(m.group(1))
        out.append((v.get("a"), v.get("id"), sed, relined(text)))
    return out


class ItalyReader(amendtext.Reader):
    cc, table, key_col = "it", "it_divisions", "division_key"
    version = "6"     # (unchanged 20 October 2026: the title fixes and SPARQL only reach votes not yet read)
                      # 2: premises / named commitments only; 3: capoversi; 4: capoversi of the premises;
                      # 5: the whole operative part (no 3,000-character clip), line-opening verbs, amendments' whole text
                      # 6 (13 November 2026): added articles read to their bold number, not cut at their heading

    def __init__(self, client):
        self.client = client
        self._tax = None
        self._pages = {}

    def taxonomy(self):
        if self._tax is None:
            import importlib.util
            spec = importlib.util.spec_from_file_location(
                "it_rollcalls_for_amendtext", os.path.join(ROOT, "tools", "it_rollcalls.py"))
            it = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(it)
            self._tax = (filt.load_taxonomy(it.taxonomy_path(), country=it.TAXONOMY_COUNTRY),
                         it.empty_watchlist(), mask)
        return self._tax

    def candidates(self, conn):
        rows = conn.execute(
            "SELECT division_key, date, title, areas, bill_key FROM it_divisions WHERE chamber='camera' AND "
            "(title LIKE 'Emendament%' OR title LIKE 'Identici%' OR title LIKE 'Articol_ aggiuntiv%' "
            "OR title LIKE 'Subemendament%' OR title LIKE 'Ordine del giorno n.%' "
            "OR title LIKE 'Mozione n.%' OR title LIKE 'Risoluzione n.%' OR title LIKE 'MOZ %' "
            "OR title LIKE 'RIS %' "
            # the short titles (expand_short; 23 October 2026)
            "OR title LIKE 'EM %' OR title LIKE 'SUBEM %' OR title LIKE 'ART AGG %' OR title LIKE 'ODG %' "
            "OR title LIKE 'DDL % - EM %' OR title LIKE 'PDL % - EM %' OR title LIKE 'DDL % - SUBEM %' "
            "OR title LIKE 'PDL % - SUBEM %' OR title LIKE 'DDL % - ART AGG %' OR title LIKE 'PDL % - ART AGG %' "
            "OR title LIKE 'DDL % - ODG %' OR title LIKE 'PDL % - ODG %' "
            # the XVII's titles (old_title; 22 December 2026)
            "OR ((division_key LIKE 'camera-vs17%' OR division_key LIKE 'camera-vs16%') AND (title LIKE 'DDL %' OR title LIKE 'PDL %' "
            "OR title LIKE 'T.U.%' OR title LIKE 'TU %'))) "
            "ORDER BY date DESC, division_key DESC")
        out = [dict(zip(("key", "date", "title", "areas", "bill_key"), r)) for r in rows]
        ctx = context_acts(conn.execute("SELECT division_key, title FROM it_divisions WHERE chamber='camera'"))
        for row in out:
            row["context_act"] = ctx.get(row["key"])
        return out

    def refs(self, row):
        return refs_of(row.get("title"), row.get("key"), row.get("bill_key"), row.get("context_act"))

    def _page(self, sed):
        leg = getattr(self, "_leg", LEGISLATURE)
        cache = sed if leg == LEGISLATURE else (leg, sed)   # the XIX's pages keep their old keys
        if cache not in self._pages:
            url = ALLEGATO.format(leg=leg, sed=sed)
            slug = "allegato-a-{0}".format(sed) if leg == LEGISLATURE else "allegato-a-{0}-{1}".format(leg, sed)
            try:
                raw = self.client.get_bytes(url, FEED, slug, archive=False)
                page = raw.decode("utf-8", "replace")
                self._pages[cache] = parse_allegato_xvi(page) if leg == 16 else parse_allegato(page)
            except Exception as exc:                    # noqa: BLE001 - a missing sitting is not fatal
                if "404" in str(exc):
                    self._pages[cache] = {}
                else:
                    raise
        return self._pages[cache]

    def _sparql(self, ref):
        """(sitting, aic id, text, [(aic id, text)]) of the Camera act from SPARQL, or None."""
        import urllib.parse
        leg = getattr(self, "_leg", LEGISLATURE)
        url = "{0}?query={1}&format={2}".format(SPARQL, urllib.parse.quote(sparql_query(ref, leg)),
                                                urllib.parse.quote("application/sparql-results+json"))
        reply = self.client.get_json(url, FEED, "sparql-{0}".format(re.sub(r"\W+", "-", ref)), archive=False)
        hits = [h for h in parse_sparql(reply, leg) if h[3]]
        if len(hits) != 1:
            return None
        aic, ident, sed, text = hits[0]
        return sed, ident, text, [(ident, text)]

    def fetch(self, row, refs):
        where = refs[0].split()[1]
        if "/" in where:
            leg, sed = (int(x) for x in where.split("/"))
        else:
            leg, sed = LEGISLATURE, int(where)
        self._leg = leg
        ref = refs[1]
        found = None
        try:
            for s in range(sed, max(0, sed - LOOKBACK), -1):
                page = self._page(s)
                if ref.startswith("eme "):
                    if ref in page:
                        found = (s, ref, page[ref], [(ref, page[ref])])
                else:
                    pat = _si_ids(ref)
                    hits = sorted(((int((pat.match(k).group(1) or 0)), k) for k in page if pat.match(k)),
                                  reverse=True)
                    if hits:
                        found = (s, hits[0][1], page[hits[0][1]], [(k, page[k]) for _, k in hits])
                if found:
                    break
        except Exception as exc:                        # noqa: BLE001 - fail loud
            return amendtext.unreadable(refs, "Allegato A unavailable: {0}".format(str(exc)[:140]))
        note = ""
        if not found and ref.startswith("eme "):
            near = near_miss(ref, self._page(sed), bool(_ADDED_TITLE.match(row.get("title") or "")))
            if near:
                key, note = near
                page = self._page(sed)
                found = (sed, key, page[key], [(key, page[key])])
        via = None
        if not found and not ref.startswith("eme "):
            try:
                found = self._sparql(ref)
            except Exception as exc:                    # noqa: BLE001 - fail loud
                return amendtext.unreadable(refs, "{0} not printed in the Allegato A of sittings {1} to {2}; "
                                                  "SPARQL unavailable: {3}".format(
                                                      ref, max(1, sed - LOOKBACK + 1), sed, str(exc)[:100]))
            via = "dati.camera.it SPARQL" if found else None
        if not found:
            return amendtext.unreadable(refs, "{0} not printed in the Allegato A of sittings {1} to {2}{3}".format(
                ref, max(1, sed - LOOKBACK + 1), sed, "" if ref.startswith("eme ") else ", nor in dati.camera.it"))
        s, ident, text, versions = found
        part = _PART.search(row.get("title") or "")
        label = ref + note + (" (part put to the vote: '{0}'; whole text read)".format(part.group(0).strip(" ,"))
                              if part else "")
        limit = PURPOSE_CHARS
        if via:
            label += " (text from {0}, latest version{1})".format(via, ", sitting {0}".format(s) if s else "")
        if ref.startswith("eme "):
            kind = "amendment"
            purpose = amendment_operative(text)
        else:
            kind = {"odgdoc": "odg"}.get(ref.split()[0], ref.split()[0])
            purpose = operative(text)
            how, nums = vote_part(row.get("title"))
            if how != "whole":
                label = "{0} (vote on {1}{2}; whole text read)".format(
                    ref, {"premise": "the premises", "items": "commitment(s) ",
                          "except": "all but commitment(s) ",
                          "alinea": "the opening of the operative part",
                          "part": "a part not numbered in the text"}[how], ", ".join(str(n) for n in nums))
            if how in ("premise", "part"):
                purpose = ""              # the premises are context, and a part we cannot find is never guessed
            elif how == "alinea":
                purpose = alinea(purpose)
            elif how in ("items", "except"):
                # The commitments are numbered "1) ..." or are the operative
                # part's paragraphs (capoversi). A reformulated text printed
                # after the vote may have dropped the ones voted on, so the
                # newest version that has them all is used.
                chosen = None
                for vid, vtext in versions:
                    op = operative(vtext)
                    for items in (operative_items(op), capoversi(op)):
                        if all(n in items for n in nums):
                            chosen = (vid, vtext, items)
                            break
                    if chosen:
                        break
                if chosen is None:
                    return amendtext.unreadable(refs, "{0}: commitment(s) {1} not found in the operative part of "
                                                      "any printed version ({2})".format(
                                                          ref, ", ".join(str(n) for n in nums),
                                                          ", ".join(v for v, _ in versions)))
                ident, text, items = chosen
                purpose = " ".join(items[n] for n in sorted(items) if (n in nums) == (how == "items"))
        url = (ALLEGATO.format(leg=leg, sed=s) + ("" if via else "#" + ident)) if s else ident
        return amendtext.Lookup("ok", refs=refs + [ident], texts=[amendtext.entry(
            label, kind, ident, url, purpose, text, purpose_chars=limit)])


def make_reader(client):
    return ItalyReader(client)
