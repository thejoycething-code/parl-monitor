"""Dominican Republic: the modificaciones a Cámara de Diputados vote decided,
from the sitting's acta (20 October 2026, branch gaps-latam).

src/amendtext.py is the design; this is the Chamber's source and identifiers.

THE GAP. 182 recorded votes (173 in the store of 20 October 2026, sha
cd398c87f1c2, whose do_divisions stop at 8 July 2025) are on "las
modificaciones, leídas por Secretaría, propuestas por los diputados ..." or
"la propuesta de modificación presentada por el diputado ...": the SIL's vote
record (tools/do_rollcalls.py) carries the motion and the tally, never the
words that were read out, so their areas came only from the bills they named.

THE SOURCE. The sitting's acta, published by the Chamber's SIL Ciudadano two
to nine months after the sitting:

  * www.diputadosrd.gob.do/sil/api/sesion/documentos?page=1&id=<sesionId>&periodoId=2761
    lists the session's documents (JSON): "Acta N del ...", "Votaciones
    verificadas sesión N ...", the orden del día; `tagKey` is the sesionId;
  * s-sil.camaradediputados.gob.do:8095/ReportesGenerales/VerDocumento?documentoId=<id>
    serves the acta, a text PDF of 88 to 186 pages (2 to 3 MB), read with
    pypdf.

Neither host has a robots.txt (404: no rules); both are asked through the
guard on every run. The JSON is the backend the SIL's own pages load.

THE LINK, by the SIL's own identifiers only: the vote's sesionId lists the
acta (a session with no acta yet is unreadable and retried next run), and the
acta's body heads every vote "Votación NNN" with the number the SIL stores
(do_divisions.number). Before each such vote the acta prints what the
Secretaría read: "ENMIENDA (S) PRESENTADA (S) ... Proponente de la enmienda:
<name>", one block per modification, between the previous vote and this
one; a single modification's motion quotes its words ("que dice: “...”").
Measured on actas 12 (26 September 2024) and 16 (22 April 2025): 36 of 36
stored votes found by number, 31 with identical tallies (the other five are
tallies the acta prints as "VOTACIÓN NO VÁLIDA" or in a form not parsed).
The tallies are checked when both sides print them: a mismatch is a gap,
never a text filed against the wrong vote.

PURPOSE: each modification's own words (what it adds, removes or replaces).
Applied to do_divisions areas AND own_areas (the motion's own match, which
places members), union only, as amendtext does everywhere.

COST. One JSON and one PDF per session, cached per run (a session's several
modification votes share one acta).
"""

from __future__ import annotations

import io
import re

from src import amendtext

FEED = "do-amendment-text"
DOCS = "https://www.diputadosrd.gob.do/sil/api/sesion/documentos?page=1&id={0}&periodoId={1}"
# The SIL's periodoId for the session's period (tools/do_rollcalls.PERIODS).
# Until 13 November 2026 every request asked for 2761 (2024-2028); the
# 2020-2024 votes (PR #641) need their own period's id.
PERIOD_IDS = {"2024-2028": 2761, "2020-2024": 2760}
DEFAULT_PERIOD_ID = 2761
DOC_URL = "https://s-sil.camaradediputados.gob.do:8095/ReportesGenerales/VerDocumento?documentoId={0}"
# A vote on modifications read out or proposed (not "con sus modificaciones",
# a group voted with modifications already decided; not the Senate's
# modifications to a bill, printed in the bill's own file).
CANDIDATE = re.compile(r"(?i)modificaci[oó]n(?:es)?\b[^.]{0,120}?\b(propuestas?|presentadas?|le[ií]das?)")
SENATE = re.compile(r"(?i)introducidas\s+por\s+el\s+senado")
AGENDA = re.compile(r"(?i)modificaci[oó]n\s+al\s+orden\s+del\s+d[ií]a")     # the agenda, not a text

PAGE_MARK = re.compile(r"\f?\[\[page \d+\]\]")
HEADER = re.compile(r"^\s*(C[ÁA]MARA DE DIPUTADOS|ACTA NO\..*P[ÁA]GINA NO\..*|-\s*\d+\s*-|\|)\s*$")
HEAD = re.compile(r"^Votaci[óo]n (\d{3})\s*$", re.M)
RESULT = re.compile(
    r"(?:result(?:[óo]|aron)\s*)?:\s*(APROBAD[OA]S?|RECHAZAD[OA]S?|VOTACI[ÓO]N\s+NO\s+V[ÁA]LIDA)[^.]*\.?\s*(.*?)"
    r"(?:PRESENTES\s+PARA\s+ESTA\s+VOTACI[ÓO]N|VOTOS\s+EMITIDOS)\.?", re.S | re.I)
COUNTS = re.compile(r"(\d+)\s+DIPUTADOS?\s+A\s+FAVOR(?:,\s*(\d+)\s+(?:DIPUTADOS?\s+)?EN\s+CONTRA)?\s+DE\s+(\d+)", re.I)
ENMIENDA = re.compile(r"ENMIENDAS?\s*(?:\(S\))?\s*PRESENTADAS?\s*(?:\(S\))?\s*[:.]?(.*?)"
                      r"Proponente de la enmienda:\s*([^\n”\"]+)", re.S)
BILL = re.compile(r"\b(\d{5}-\d{4}-\d{4}-(?:CD|SEN))\b")
# A single modification's words, quoted in the motion ("que dice: “...”" or
# "que dice: ‘...’"), up to the result.
QUOTED = re.compile(r"que\s*d\s*i\s*c\s*e\s*:\s*(.+?)\s*[,:]?\s*(?:result(?:[óo]|aron)|VOTACI[ÓO]N\s+NO\s+V|APROBAD|RECHAZAD)",
                    re.S | re.I)
AGAIN = re.compile(r"(?i)por\s+(segunda|tercera|cuarta|quinta)\s+vez")


def one(s):
    return " ".join((s or "").split())


def clean(text):
    """The acta's text with page markers and running headers out, lines kept."""
    out = []
    for line in PAGE_MARK.sub("\n", text or "").split("\n"):
        if not HEADER.match(line):
            out.append(line.rstrip())
    return "\n".join(out)


_MODS = re.compile(r"(?i)m\s*o\s*d\s*i\s*f\s*i\s*c\s*a\s*c\s*i")      # pypdf splits words


def fold(text):
    import unicodedata
    t = unicodedata.normalize("NFKD", text or "")
    return " ".join("".join(c for c in t if not unicodedata.combining(c)).lower().split())


def squash(text):
    """Folded with every space out: pypdf splits words at random ('Gregor ina')."""
    return re.sub(r"\s+", "", re.sub(r"^diputad[oa]s?\s+", "", fold(text)))


def blocks(text):
    """The read-out modifications in a stretch of the acta: [{text, proposer, bill_refs}]."""
    out = []
    for e in ENMIENDA.finditer(text or ""):
        words = one(e.group(1))
        out.append({"text": words, "proposer": one(e.group(2)).rstrip(".”\" "),
                    "bill_refs": sorted(set(BILL.findall(words))),
                    "group": group_of((text or "")[max(0, e.start() - 500):e.start()])})
    return out


_GROUP = re.compile(r"(?i)\b([a-zé]+[ée]simo(?:\s+[a-zé]+)?)\s+grupo")


def group_of(text):
    """The last 'trigésimo noveno grupo' a stretch names, squashed, or None:
    the group of resolutions a reading or a vote is about."""
    got = _GROUP.findall(re.sub(r"\s+", " ", text or ""))
    return squash(got[-1]) if got else None


def votes(text):
    """Every vote in the acta's body, in order: {number, motion, result, yes,
    no, present, amendments: [{text, proposer, bill_refs}], quoted}."""
    body = clean(text)
    heads = list(HEAD.finditer(body))
    out, prev_end = [], 0
    for i, h in enumerate(heads):
        nxt = heads[i + 1].start() if i + 1 < len(heads) else len(body)
        seg = body[h.end():nxt]
        r = RESULT.search(seg)
        motion = seg[:r.end()] if r else seg[:1500]
        preamble = body[prev_end:h.start()]
        amend = blocks(preamble)
        if not amend and _MODS.search(seg[:600]):
            # Read out earlier in the sitting ("Se leyó más temprano por
            # Secretaría"): the blocks before this vote whose proposer the
            # motion names, latest reading first.
            said = squash(seg[:900])
            named = [a for a in blocks(body[:h.start()]) if squash(a["proposer"]) and squash(a["proposer"]) in said]
            grp = group_of(seg[:900])
            if grp:                     # the reading for this vote's group of resolutions
                named = [a for a in named if a["group"] == grp]
            seen, amend = set(), []
            for a in reversed(named):
                if a["proposer"] not in seen:
                    seen.add(a["proposer"])
                    amend.insert(0, a)
        yes = no = present = None
        if r:
            c = COUNTS.search(r.group(0))
            if c:
                yes, no, present = int(c.group(1)), int(c.group(2) or 0), int(c.group(3))
        q = QUOTED.search(motion)
        quoted = one(q.group(1)).strip("“”\"‘’' ") if q else None
        if not amend and not quoted and out and AGAIN.search(motion):
            # A vote taken again after a void one ("por segunda vez"): the
            # same modifications, read out once before the first attempt.
            amend, quoted = out[-1]["amendments"], out[-1]["quoted"]
        out.append({"number": h.group(1), "motion": one(motion), "result": r.group(1).upper() if r else None,
                    "yes": yes, "no": no, "present": present, "amendments": amend,
                    "quoted": quoted})
        prev_end = h.end() + (r.end() if r else 0)
    return out


def acta_doc(listing):
    """The acta's documento id from a session's document list, or None."""
    for d in (listing or {}).get("results") or []:
        if str(d.get("documento") or "").lower().startswith("acta"):
            return d.get("id")
    return None


def pdf_pages_text(data):
    import logging
    import pypdf
    logging.getLogger("pypdf").setLevel(logging.CRITICAL)
    reader = pypdf.PdfReader(io.BytesIO(data))
    return "\n".join("[[page {0}]]\n{1}".format(i + 1, p.extract_text() or "")
                     for i, p in enumerate(reader.pages))


def texts_for(vote, acta_id):
    url = DOC_URL.format(acta_id)
    out = []
    if vote["quoted"]:
        out.append(amendtext.entry("modificación (votación {0})".format(vote["number"]), "modificacion",
                                   "do-acta:{0}#{1}".format(acta_id, vote["number"]), url,
                                   vote["quoted"], vote["quoted"]))
    for i, a in enumerate(vote["amendments"], 1):
        label = "enmienda de {0}".format(a["proposer"]) + (
            " a " + ", ".join(a["bill_refs"]) if a["bill_refs"] else "")
        out.append(amendtext.entry(label, "enmienda", "do-acta:{0}#{1}/{2}".format(acta_id, vote["number"], i),
                                   url, a["text"], a["text"]))
    return out


class DominicanReader(amendtext.Reader):
    cc, table, key_col = "do", "do_divisions", "division_key"

    def __init__(self, client):
        self.client = client
        self._tax = None
        self._actas = {}

    def taxonomy(self):
        if self._tax is None:
            from src import courts
            from src import filter as filt
            tax = courts.load_taxonomy("do") or filt.Taxonomy(version="none", terms={}, exclusions=set())
            self._tax = (tax, courts.empty_watchlist(), None)
        return self._tax

    def candidates(self, conn):
        out = []
        for r in conn.execute("SELECT d.division_key, d.session_id, d.number, d.date, d.motion, "
                              "d.yes, d.no, d.areas, s.period FROM do_divisions d "
                              "LEFT JOIN do_sessions s ON s.session_id = d.session_id "
                              "WHERE d.motion LIKE '%modificaci%' "
                              "ORDER BY d.date DESC, d.division_key DESC"):
            d = dict(zip(("key", "session_id", "number", "date", "motion", "yes", "no", "areas",
                          "period"), r))
            if not CANDIDATE.search(d["motion"] or "") or SENATE.search(d["motion"] or "") \
                    or AGENDA.search(d["motion"] or ""):
                continue
            d["title"] = one(d["motion"])[:200]
            out.append(d)
        return out

    def refs(self, row):
        if not row.get("session_id") or not row.get("number"):
            return []
        return ["sesion {0}".format(row["session_id"]), "votación {0}".format(row["number"])]

    def _acta(self, session_id, period=None):
        if session_id in self._actas:
            return self._actas[session_id]
        listing = self.client.get_json(DOCS.format(session_id, PERIOD_IDS.get(period, DEFAULT_PERIOD_ID)),
                                       FEED, "sesion-docs-{0}".format(session_id))
        doc = acta_doc(listing)
        got = (None, None)
        if doc:
            data = self.client.get_bytes(DOC_URL.format(doc), FEED, "acta-{0}".format(doc), archive=False)
            if not data or data[:5] != b"%PDF-":
                raise ValueError("acta {0} is not a PDF".format(doc))
            got = (doc, pdf_pages_text(data))
        self._actas[session_id] = got
        return got

    def fetch(self, row, refs):
        try:
            doc, text = self._acta(row["session_id"], row.get("period"))
        except Exception as exc:                        # noqa: BLE001
            return amendtext.unreadable(refs, "{0}: {1}".format(type(exc).__name__, str(exc)[:160]))
        if not doc:
            return amendtext.unreadable(refs, "no acta published yet for session {0}".format(row["session_id"]))
        refs = refs + ["acta {0}".format(doc)]
        found = [v for v in votes(text) if v["number"] == str(row["number"])]
        if len(found) != 1:
            return amendtext.unreadable(refs, "acta {0} heads {1} vote(s) numbered {2}".format(
                doc, len(found), row["number"]))
        v = found[0]
        if v["yes"] is not None and row.get("yes") is not None and (v["yes"], v["no"]) != (row["yes"], row["no"] or 0):
            return amendtext.unreadable(refs, "acta {0} votación {1} prints {2}-{3}, the SIL {4}-{5}".format(
                doc, row["number"], v["yes"], v["no"], row["yes"], row["no"]))
        texts = texts_for(v, doc)
        if not texts:
            return amendtext.unreadable(refs, "acta {0} votación {1}: no modification text before it".format(
                doc, row["number"]))
        return amendtext.Lookup("ok", refs=refs, texts=texts)

    def apply(self, conn, row, result):
        changed = amendtext.apply_columns(conn, "do_divisions", "division_key", row["key"], result)
        return amendtext.apply_columns(conn, "do_divisions", "division_key", row["key"], result,
                                       areas_col="own_areas", terms_col=None, tier_col=None) or changed


def make_reader(client):
    return DominicanReader(client)
