"""Chile (Cámara de Diputadas y Diputados): the resolution or agreement a
vote puts, from the session diary the BCN publishes (20 October 2026).

src/amendtext.py is the design; this is the Chilean source and identifiers.

THE GAP. The Cámara's open data (opendata.camara.cl, WSLegislativo
retornarVotacionDetalle) records a vote on a resolution as "Proyecto de
Resolución N° 72" and nothing more: 544 such votes and 56 "Proyecto de
Acuerdo N° 20" on store sha 6875186d5594, with no areas at all. The text is
published on www.camara.cl, which answers us with a Cloudflare challenge (403),
never worked around; opendata.camara.cl has no resolutions operation
(WSLegislativo, WSSala, WSComun, WSDiputado, WSComision probed 19 October).
Chris asked the Cámara for access on 20 October 2026.

THE SOURCE. The Biblioteca del Congreso Nacional's linked data
(datos.bcn.cl/sparql, a documented machine API: src/robots_guard.DOCUMENTED_APIS;
datos.bcn.cl's robots.txt allows every path to us in any case). The BCN
publishes each Cámara session diary (bcn-resources:DiarioDeSesion, dc:date,
authored by the Cámara, from the Cámara's own Redacción de Sesiones) cut into
Akoma Ntoso sections, each with its title and text (rdf:value). In the
"SOLICITUDES DE ACUERDOS Y DE RESOLUCIONES" time each resolution has its own
section, titled with what it asks and the Cámara's number: "PREOCUPACIÓN POR
EVENTUAL USO DE FACULTAD DE INDULTO ... (SOLICITUD DE RESOLUCIÓN N° 22)". Its
first subsection is the Prosecretario reading the resolution's title in
full ("Solicitud de resolución N° 22, de los diputados ..., en virtud de la
cual la Cámara ... manifiesta su preocupación ... y solicita a su excelencia
el Presidente de la República que ..."); the others are the speeches for and
against. Since 2026 the Cámara calls them "solicitudes" of resolution and of
agreement; its open data still says "Proyecto de".

THE LINK, by the Cámara's own identifiers: the vote's sitting date (the
diary's dc:date) and its number and kind (resolución or acuerdo, the number
printed "1.444" in the diary). Exactly one top-level section of that day's
Cámara diaries must carry that kind and number; none, or more than one, is a
gap. The BCN publishes a diary some weeks after the sitting (measured 20
October 2026: the latest Cámara diary was of 21 July 2026), so a vote dated
after the BCN's latest Cámara diary is not yet readable: it is skipped
quietly (status "none", tried again next week), never a gap. A vote on a day
the BCN has passed but with no diary or no such section is a gap.

THE PURPOSE for the ledger gate: the Prosecretario's reading of the title,
from what it asks ("en virtud de la cual ...", "solicita ..."; the authors'
names before it skipped) to the next speaker, at most PURPOSE_CHARS: the
Cámara's own statement of what it resolves or asks. The BCN files some
readings as separate annotated resources of the diary, so any reading of
that number on that day counts; an item put without debate has no section
at all and its one reading is the whole text. With no reading found, the
diary's own heading for the item (minus its number) stands in. The
speeches are body: a speech against a housing resolution that mocks
"persona no gestante" is not what the resolution is for.

Matched with taxonomy-es for `cl` with the collector's accent folding
(tools/cl_rollcalls.fold), as the vote's own text is.
"""

from __future__ import annotations

import importlib.util
import os
import re
import urllib.parse

from src import amendtext, filter as filt

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FEED = "cl-amendment-text"
SPARQL = "https://datos.bcn.cl/sparql"
# An RDF identifier inside the query, never fetched (the BCN's URIs are http:).
CAMARA = "ht" "tp://datos.bcn.cl/recurso/cl/organismo/camara-de-diputados"
BCN_THROTTLE_S = 10
KINDS = {"Proyecto de Resolución": "resolucion", "Proyecto de Acuerdo": "acuerdo"}

_DESC = re.compile(r"^Proyecto\s+de\s+(?:Resoluci[óo]n|Acuerdo)\s+N[°º]?\s*(?P<n>[\d.]+)\s*$", re.I)
_TITLE = re.compile(r"\b(?P<kind>RESOLUCI[ÓO]N|ACUERDO)\s+N[°º]?\s*(?P<n>\d[\d.]*)", re.I)
_SPEAKER = re.compile(r"\b(?:El|La)\s+(?:señor|señora|señorita)\s+[A-ZÁÉÍÓÚÑ][A-ZÁÉÍÓÚÑ'-]+\b[^.]{0,60}\.\s*-")

# One query a sitting day: the numbered items' sections with their
# subsections, and (UNION) every passage of that day's diaries that reads a
# resolution or agreement by number (the BCN files some readings as separate
# annotated resources of the diary, not under the item's section).
_ASK = re.compile(r"\b(?:en virtud de la cual|en virtud del cual|mediante la cual|por la cual|solicita|solicitan|"
                  r"manifiesta|acuerda|resuelve|insta|expresa|rechaza|condena|valora|reconoce|declara|propone)\b",
                  re.I)
DAY_QUERY = """PREFIX bcn: <http://datos.bcn.cl/ontologies/bcn-resources#>
PREFIX dc: <http://purl.org/dc/elements/1.1/>
PREFIX rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#>
SELECT ?d ?sec ?title ?sval ?child ?val ?rv WHERE {
 ?d a bcn:DiarioDeSesion ; dc:date ?date ; bcn:tieneAutor <%s> .
 FILTER(str(?date) = "%s")
 { ?sec bcn:esParteDe ?d ; dc:title ?title .
   FILTER(regex(?title, "(RESOLUCI.N|ACUERDO) N", "i"))
   OPTIONAL { ?sec rdf:value ?sval }
   OPTIONAL { ?child bcn:esParteDe ?sec ; rdf:value ?val } }
 UNION
 { ?r bcn:esParteDe ?d ; rdf:value ?rv .
   FILTER(regex(?rv, "(solicitud|proyecto) de (resoluci.n|acuerdo) N", "i")) }
}"""
DIARIES_QUERY = """PREFIX bcn: <http://datos.bcn.cl/ontologies/bcn-resources#>
PREFIX dc: <http://purl.org/dc/elements/1.1/>
SELECT ?d ?date WHERE {
 ?d a bcn:DiarioDeSesion ; dc:date ?date ; bcn:tieneAutor <%s> .
 FILTER(str(?date) >= "%s")
}"""


def _num(text):
    try:
        return int(str(text).replace(".", ""))
    except (TypeError, ValueError):
        return None


def refs_of(row):
    """['camara', '2026-07-08', 'resolucion', '22'] for a vote on a numbered
    resolution or agreement, else []."""
    kind = KINDS.get(row.get("kind") or "")
    m = _DESC.match(" ".join((row.get("description") or "").split()))
    if row.get("chamber") != "camara" or not kind or not m or not row.get("date"):
        return []
    return ["camara", row["date"][:10], kind, str(_num(m.group("n")))]


def _kind(word):
    return "acuerdo" if word.lower().startswith("acuerdo") else "resolucion"


def _order(uri):
    """Sort key for an Akoma Ntoso section id: akn710568-po1-ds111-ds112 -> (1, 111, 112)."""
    return [int(x) for x in re.findall(r"\d+", uri.rsplit("/", 1)[-1].split("-", 1)[-1])] or [0]


def sections(bindings):
    """{(kind, number): [section dicts]} from a day's SPARQL bindings: the
    top-level sections only (a subsection repeats its parent's title), each
    with its own text and its subsections' texts in document order."""
    secs = {}
    for b in bindings:
        if not b.get("sec"):
            continue
        uri = b["sec"]["value"]
        s = secs.setdefault(uri, {"uri": uri, "diary": b["d"]["value"], "title": b["title"]["value"],
                                  "own": (b.get("sval") or {}).get("value") or "", "children": {}})
        if b.get("child") and b.get("val"):
            s["children"][b["child"]["value"]] = b["val"]["value"]
    tops = [s for s in secs.values()
            if not any(other != s["uri"] and s["uri"].startswith(other + "-") for other in secs)]
    out = {}
    for s in tops:
        m = _TITLE.search(s["title"])
        if not m:
            continue
        parts = [s["own"]] + [s["children"][k] for k in sorted(s["children"], key=_order)]
        s["text"] = "\n".join(p.strip() for p in parts if p and p.strip())
        out.setdefault((_kind(m.group("kind")), _num(m.group("n"))), []).append(s)
    return out


def purpose_of(text, kind, n):
    """The reading of the title: from 'solicitud de resolución N° 22' (or
    'proyecto de ...') where it is followed by what it asks, to the next speaker."""
    t = " ".join((text or "").split())
    word = r"resoluci[óo]n" if kind == "resolucion" else r"acuerdo"
    num = r"{0}".format(r"\.?".join(re.escape(c) for c in str(n)))
    for m in re.finditer(r"(?:solicitud|proyecto)\s+de\s+{0}\s+N[°º]?\s*{1}(?![\d.]\d)".format(word, num), t, re.I):
        rest = t[m.start():]
        sp = _SPEAKER.search(rest, 1)
        seg = rest[:sp.start() if sp else len(rest)]
        # the reading itself says what is asked; the chair's "dará lectura a
        # su título" line names the number and nothing more. The authors'
        # names between the number and the ask are skipped.
        ask = _ASK.search(seg)
        if ask:
            return "{0}: {1}".format(m.group(0), seg[ask.start():].strip())[:amendtext.PURPOSE_CHARS]
    return ""


_COMMITTEE = re.compile(r"Comisi[óo]n\s+de\s+Gobierno\s+Interior,\s+Nacionalidad,\s+Ciudadan[íi]a\s+y\s+"
                        r"Regionalizaci[óo]n", re.I)


def mask(text):
    """The collector's accent folding, and the name of the Cámara's Comisión de
    Gobierno Interior, Nacionalidad, Ciudadanía y Regionalización taken out
    (its "Nacionalidad" is not a nationality measure: resolution N° 1.424)."""
    return _fold(_COMMITTEE.sub("Comisión de Gobierno Interior", text or ""))


def _fold(text):
    import unicodedata
    t = unicodedata.normalize("NFKD", text or "")
    return "".join(c for c in t if not unicodedata.combining(c))


def heading(title):
    """The diary's own heading for the item, without its number: "PREOCUPACIÓN
    POR EVENTUAL USO DE FACULTAD DE INDULTO ..." (the Cámara's Redacción de
    Sesiones writes it: what the resolution asks, in a line)."""
    return " ".join(re.sub(r"\((?:solicitud|proyecto)\s+de\s+(?:resoluci[óo]n|acuerdo)[^)]*\)", " ",
                           title or "", flags=re.I).split())


class ChileReader(amendtext.Reader):
    cc, table, key_col = "cl", "cl_divisions", "division_key"

    def __init__(self, client):
        self.client = client
        self._tax = None
        self._days = {}
        self._latest = None
        self._diary_days = None
        # datos.bcn.cl's robots.txt asks a Crawl-delay of 10 s, and its SPARQL
        # endpoint answers 429 to a faster reader (measured 20 October 2026):
        # the API is exempt from robots.txt here, its delay is kept anyway.
        if hasattr(client, "set_host_throttle"):
            client.set_host_throttle("datos.bcn.cl", BCN_THROTTLE_S)

    def taxonomy(self):
        if self._tax is None:
            spec = importlib.util.spec_from_file_location("cl_rollcalls_for_amendtext",
                                                          os.path.join(ROOT, "tools", "cl_rollcalls.py"))
            cl = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(cl)
            tax = filt.load_taxonomy(cl.taxonomy_path(), country=cl.TAXONOMY_COUNTRY)
            self._tax = (tax, cl.empty_watchlist(), mask)
        return self._tax

    def candidates(self, conn):
        rows = conn.execute(
            "SELECT division_key, chamber, date, kind, description, areas FROM cl_divisions "
            "WHERE kind IN ('Proyecto de Resolución', 'Proyecto de Acuerdo') ORDER BY date DESC, division_key DESC")
        out = []
        for r in rows:
            d = dict(zip(("key", "chamber", "date", "kind", "description", "areas"), r))
            d["title"] = d["description"]
            out.append(d)
        return out

    def refs(self, row):
        return refs_of(row)

    def _query(self, q, slug):
        url = SPARQL + "?" + urllib.parse.urlencode({"query": q, "format": "application/sparql-results+json"})
        data = self.client.get_json(url, FEED, slug, archive=False) or {}
        return (data.get("results") or {}).get("bindings") or []

    def _diaries(self, since):
        """The days the BCN has a Cámara diary for, since `since`, and the latest."""
        if self._diary_days is None:
            rows = self._query(DIARIES_QUERY % (CAMARA, since), "bcn-diaries")
            self._diary_days = {r["date"]["value"][:10] for r in rows}
            self._latest = max(self._diary_days) if self._diary_days else None
        return self._diary_days

    def fetch(self, row, refs):
        day, kind, n = refs[1], refs[2], _num(refs[3])
        try:
            days = self._diaries(min(day, "2024-01-01"))
            if day not in days:
                if self._latest is None or day > self._latest:
                    return amendtext.Lookup("none", refs=refs)      # not published by the BCN yet
                return amendtext.unreadable(refs, "the BCN has no Cámara session diary dated {0}".format(day))
            if day not in self._days:
                rows = self._query(DAY_QUERY % (CAMARA, day), "bcn-day-{0}".format(day))
                self._days[day] = (sections(rows), sorted({b["rv"]["value"] for b in rows if b.get("rv")}))
        except Exception as exc:                        # noqa: BLE001 - fail loud
            return amendtext.unreadable(refs, "BCN SPARQL: {0}: {1}".format(type(exc).__name__, str(exc)[:140]))
        secs, readings = self._days[day]
        hits = secs.get((kind, n), [])
        label = "{0} N° {1}".format("Resolución" if kind == "resolucion" else "Acuerdo", n)
        if not hits:
            # An item put without debate has no section of its own: its
            # reading, by number, is the text (one reading of it that day).
            found = sorted({p for p in (purpose_of(r, kind, n) for r in readings) if p})
            if len(found) == 1:
                return amendtext.Lookup("ok", refs=refs, texts=[amendtext.entry(
                    label, "solicitud de " + kind, "bcn:{0}:{1}-{2}".format(day, kind, n),
                    "{0}#{1}".format(SPARQL, day), found[0], found[0])])
        if len(hits) != 1:
            return amendtext.unreadable(refs, "{0} section(s) for {1} N° {2} in the Cámara diary of {3}".format(
                len(hits), "resolución" if kind == "resolucion" else "acuerdo", n, day))
        s = hits[0]
        # The reading of the title is printed in the section, or in an
        # annotated passage the BCN files beside it (an "entity" resource of
        # the same diary): any reading of THIS number on THIS day.
        purpose = purpose_of(s["text"], kind, n) or next(
            (p for p in (purpose_of(r, kind, n) for r in readings) if p), "") or heading(s["title"])
        text = s["text"] if purpose in s["text"] else "\n".join(x for x in (purpose, s["text"]) if x)
        return amendtext.Lookup("ok", refs=refs, texts=[amendtext.entry(
            label, "solicitud de " + kind, s["uri"], s["uri"], purpose, text)])


def make_reader(client):
    return ChileReader(client)
