"""Slovakia: collective comments of the public (hromadné pripomienky) on
Slov-Lex, the government's legislative portal.

Probed 21 October 2026 (parity package 8, branch petitions-more).

WHAT A HROMADNÁ PRIPOMIENKA IS. Anyone may comment on a draft law or
regulation while it is in the inter-ministerial comment procedure
(pripomienkové konanie, MPK; src/gov_doc_sources/sk.py lists those
processes and their deadlines). A comment from the public that gathers at
least 500 supporters (podporovatelia) on Slov-Lex is a collective comment:
when the ministry does not accept it, it must hold a dispute meeting
(rozporové konanie) with the public's representative and say so in the
material it sends to the government (the Legislative Rules of the
Government; docs/slovakia-scope.md, "Government consultations and
publications"). That makes it Slovakia's nearest thing to a petition with a
signature threshold: a named text, a supporter count, a threshold that
obliges the government to answer, and a deadline (the end of the MPK, after
which no one can add support).

THE ROUTE. Slov-Lex's comment-management module (www.slov-lex.sk/
pripomienky-fe/, the public "Pripomienky" pages) reads its data from
https://api-gateway.slov-lex.sk/internal/sprava-pripomienok, the JSON the
public pages load (no key, no login; api-gateway.slov-lex.sk has no
robots.txt, a 404, and www.slov-lex.sk's is "Disallow:" with nothing after
it). One listing call, then one call per process (about 80 a run):

  * POST .../internal/elegislativa/legislativne-materialy/filter?page=1&size=1000
    with {"datumZmenyOd": <today - LOOKBACK_DAYS>}: the legislative processes
    whose record changed in the window (the call src/gov_doc_sources/sk.py
    makes), each with its number (LP/2026/441), title, stage and MPK
    closing date (datumUkonceniaPkMpk). Kept: the 'LP' processes whose MPK
    closes today or later, or closed in the last GRACE_DAYS (79 on
    21 October 2026). EU acts (LPEU) and preliminary information (PI) take
    no comments.
  * POST .../internal/sprava-pripomienok/HROMADNA_PRIPOMIENKA/LP/{year}/{n}/filter?page=1&size=50
    with the public page's default filter (every field null): the
    process's collective comments, each with its text (textPripomienky),
    what it comments on (pripomienkaK), the date it was filed, who filed it
    (pripomienkujuciSubjekt: an organisation, or "Verejnosť" for the
    public) and the supporter count (pocetPodporovatelov). Pages start at 1
    (page=0 answers 422); a body without every field answers 500.

The live run of 21 October 2026 asked 79 processes and found 5 collective
comments on 4 of them: 4 kept (the e-Government bill twice, the health
insurance bill, the population register act), with 0 to 4 supporters on the
portal, none near 500, and one test row ("test") skipped (TEST_TEXT). None on our ground that day.

WHAT IS KEPT, AND WHAT IS NOT. Kind 'petition', item id
'hp:<the comment's uuid>', title "Hromadná pripomienka: <the process's
title> (LP/2026/441)", the comment's own text (capped, for classification)
and its first lines as the summary, the supporter count as signatures, the
threshold of 500, the MPK closing date as `closes`, the process's stage as
the status, the filing organisation as the author. PERSONAL DATA: a
collective comment names the public's representative and often a contact
in its text ("Zástupca verejnosti: Mgr. ..."), and "Verejnosť" filings are
private people. Those lines (PRIVATE_LINE: representative, contact,
address, e-mail, telephone) are dropped from the text before it is kept,
and no author is stored for a "Verejnosť" filing; organisations
(associations, chambers, NGOs) are stored by the name the portal gives.

Not covered, and why (21 October 2026):

  * The Národná rada's petitions and the President's referendum petitions:
    www.nrsr.sk has served a BunkerWeb bot check with robots.txt
    "Disallow: /" since 20 October 2026; not asked. www.prezident.sk
    answers every request, robots.txt included, with an F5 "Request
    Rejected" page; recorded, not worked around.
  * The Government Office's petition-outcome notices (Petition Act
    85/1990 Coll., §5(7)): www.vlada.gov.sk and vlada.gov.sk reset the
    connection on robots.txt from the UK laptop (Errno 54), so nothing was
    read. Worth one retry from the Mini (another network) before writing
    to the Úrad vlády.
"""

from __future__ import annotations

import datetime
import json
import re

from src import petitions as P

CC = "sk"
API = "https://api-gateway.slov-lex.sk/internal"
PROCESSES = API + "/elegislativa/legislativne-materialy/filter?page=1&size=1000"
COMMENTS = API + "/sprava-pripomienok/HROMADNA_PRIPOMIENKA/{0}/{1}/{2}/filter?page={3}&size={4}"
PAGE = "https://www.slov-lex.sk/elegislativa/legislativne-procesy/SK/{0}"
LOOKBACK_DAYS = 120       # processes whose record changed in this window are asked about
GRACE_DAYS = 30           # and kept while their MPK closes today or closed this recently
PAGE_SIZE = 50
MAX_PAGES = 4             # 200 collective comments on one process is far beyond any seen
FILTER = {"typyPripomienok": None, "pripomienkujuceSubjekty": None,
          "datumDoruceniaOd": None, "datumDoruceniaDo": None, "hladanyVyraz": None,
          "vyhodnotenia": None, "priradeniPouzivatelia": None,
          "nepriradenyPouzivatel": False}
THRESHOLD = 500
THRESHOLDS = ((THRESHOLD, "if the ministry does not accept the comment, it must hold a "
                          "dispute meeting (rozporové konanie) with the public's representative"),)
PUBLIC = re.compile(r"(?i)^\s*verejnos[tť]\b")
TEST_TEXT = re.compile(r"(?i)^\W*(test\w*|skúška)?\W*$")
# Lines that name or reach a private person: the public's representative, a
# contact, an address, an e-mail or telephone number.
PRIVATE_LINE = re.compile(
    r"(?i)z[áa]stupc|kontakt|zastúpen|zastupen|adres|bydlisk|e-?mail|@|tel\.|telef[óo]n|"
    r"\+421|\b0\d{3}\s?\d{3}\s?\d{3}\b|predkladate[lľ] hromadnej")


def processes(reply, today):
    """The 'LP' processes whose MPK closes today or later, or closed within
    GRACE_DAYS: [(number, title, stage, closes), ...]."""
    cut = (datetime.date.fromisoformat(today) - datetime.timedelta(days=GRACE_DAYS)).isoformat()
    out = []
    for m in (reply or {}).get("legMaterialList") or []:
        num = m.get("cisloLegislativnehoMaterialu") or ""
        closes = (m.get("datumUkonceniaPkMpk") or "")[:10]
        if not re.match(r"LP/\d{4}/\d+$", num) or not closes or closes < cut:
            continue
        out.append((num, P.one_line(m.get("nazov")), (m.get("stadium") or {}).get("nazov"),
                    closes))
    return out


def clean_text(text):
    """The comment's text without the lines that name or reach a private
    person (PRIVATE_LINE)."""
    keep = [ln for ln in str(text or "").replace("\r", "").split("\n")
            if not PRIVATE_LINE.search(ln)]
    return re.sub(r"\n{3,}", "\n\n", "\n".join(keep)).strip()


def summary_of(text):
    lines = [P.one_line(ln) for ln in text.split("\n") if P.one_line(ln)]
    return " ".join(lines)[:P.SUMMARY_CAP] or None


def parse_comments(reply, process):
    """One process's collective comments as entries."""
    num, title, stage, closes = process
    out = []
    for c in (reply or {}).get("pripomienkaList") or []:
        if c.get("typPripomienky") not in (None, "HROMADNA") or not c.get("uuid"):
            continue
        text = clean_text(c.get("textPripomienky"))
        if TEST_TEXT.match(text) or len(text) < 20:
            continue
        who = P.one_line(c.get("pripomienkujuciSubjekt"))
        status = stage or ""
        if c.get("pripomienkaK"):
            status = "{0}; k: {1}".format(status, P.one_line(c["pripomienkaK"])[:120]).strip("; ")
        out.append(P.entry("hp", c["uuid"], "Hromadná pripomienka: {0} ({1})".format(title, num),
                           kind="petition", summary=summary_of(text), text=text,
                           status=status, opened=c.get("datumPripomienky"), closes=closes,
                           signatures=c.get("pocetPodporovatelov"), thresholds=THRESHOLDS,
                           body="Slov-Lex, pripomienkové konanie",
                           author=None if PUBLIC.match(who) else who,
                           url=PAGE.format(num), refs=[num]))
    return out


def fetch(client, today, log=print):
    start = (datetime.date.fromisoformat(today)
             - datetime.timedelta(days=LOOKBACK_DAYS)).isoformat()
    try:
        reply = client.post_json(PROCESSES, json.dumps({"datumZmenyOd": start}), "sk-petitions",
                                 "processes")
    except Exception as exc:                        # noqa: BLE001
        return P.fetched([], gaps=["Slov-Lex processes unreadable: {0}".format(str(exc)[:140])])
    procs = processes(reply, today)
    entries, gaps = [], []
    for proc in procs:
        kind, year, n = proc[0].split("/")
        for page in range(1, MAX_PAGES + 1):
            try:
                got = client.post_json(COMMENTS.format(kind, year, n, page, PAGE_SIZE),
                                       json.dumps(FILTER), "sk-petitions",
                                       "hp-{0}-{1}-{2}".format(year, n, page))
            except Exception as exc:                # noqa: BLE001
                gaps.append("collective comments of {0} unreadable: {1}".format(
                    proc[0], str(exc)[:120]))
                break
            entries += parse_comments(got, proc)
            if page * PAGE_SIZE >= int((got or {}).get("totalElements") or 0):
                break
    return P.fetched(entries, gaps=gaps, note="{0} processes with the comment procedure open or "
                     "closed within {1} days asked".format(len(procs), GRACE_DAYS))


SOURCES = (
    P.Source(code="hp", name="collective comments of the public on Slov-Lex (hromadné pripomienky)",
             kind="petition", fetch=fetch, thresholds=THRESHOLDS,
             url="https://www.slov-lex.sk/elegislativa"),
)
