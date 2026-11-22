"""Brazil (Câmara dos Deputados and Senado Federal): the emenda a nominal
vote puts (19 October 2026).

src/amendtext.py is the design; this is the two houses' sources and
identifiers. The first Latin American reader: of the fourteen Latam
parliaments whose roll calls the store holds, Brazil is the one whose votes
name a separately published text by the chamber's own number AND whose
chambers serve that text through their open-data APIs (the measurement for
the others is in docs/brazil-scope.md, "Amendment text, the other Latam
parliaments").

THE GAP. A Câmara vote on an emenda is stored in the chamber's words, which
name the amendment and nothing of what it says: "Rejeitada a Emenda de
Plenário nº 85. Sim: 126; não: 335", "Aprovada a Emenda de Comissão nº 15",
"Mantido o texto." (a destaque: the House kept the words a party asked to
strike). A Senate one reads "Votação nominal da Emenda nº 587 ao Projeto de
Lei Complementar nº 108, de 2024, destacada." Such a vote takes its areas
from the bill it amends; an emenda putting abortion or gender into a fiscal
bill was invisible. Measured on store sha 6875186d5594: 1,597 Câmara and 426
Senate nominal votes; 188 Câmara votes name an emenda, about 190 more are
destaques, and 74 Senate votes name an emenda.

THE SOURCES, both documented open-data APIs (src/robots_guard.DOCUMENTED_APIS),
keyless:
  * Câmara: dadosabertos.camara.leg.br/api/v2/votacoes/<id> -- the vote's
    detail: `descUltimaAberturaVotacao`, the chair's own words opening the
    vote ("Votação do DTQ 2: PL: Emenda de Plenário nº 85 (art. 161, II)."),
    and `objetosPossiveis`, every proposição that could be put at that
    sitting with its type and number (EMP 85 -> proposição 2364595). Then
    /api/v2/proposicoes/<id> for the emenda's `urlInteiroTeor`, the signed
    PDF on www.camara.leg.br/proposicoesWeb/prop_mostrarintegra (not an API:
    robots.txt is asked, and allows it).
  * Senado: legis.senado.leg.br/dadosabertos/processo/emenda?codigoMateria=
    <the bill's codigoMateria, br_bills.senado_codigo> -- every emenda to
    the bill, numbered, with `urlDocumentoEmenda` (legis.senado.leg.br/
    sdleg-getter/..., outside the API prefix: robots.txt asked). The URLs are
    printed with a plain-HTTP scheme; they are fetched over https on the same
    host and path (src/http's rule: https only).

THE LINK, by the chambers' own identifiers, never a title:
  * Câmara, a vote naming an emenda ("a Emenda de Plenário nº 85"): the one
    proposição in that vote's objetosPossiveis of that type (EMP Plenário,
    EMC Comissão, EMA Aglutinativa, EMS do Senado Federal; any EM* when the
    description names no kind) and that number. None, or more than one, is a
    gap.
  * Câmara, a destaque ("Mantido o texto.", "Suprimido o texto.", "Rejeitado
    o Destaque."): the chair's opening words are read from the detail. When
    they name an emenda ("Destaque ... da Emenda de Plenário nº 12") that
    emenda is linked as above. The opening words themselves are always kept
    as a text: when the destaque is of an expression they quote it ("da
    expressão "os Presidentes Nacionais de partidos políticos ...""), and the
    quoted words are what the vote keeps or strikes; a destaque of a bare
    provision ("do § 2º do art. 3º do Substitutivo") quotes nothing, gives no
    purpose and is matched for review only.
  * Senado, a vote naming "Emenda nº N" to the bill the vote is recorded
    under: the one emenda of that bill's codigoMateria numbered N. None, or
    more than one, is a gap; a bill with no codigoMateria stored is a gap.

Known unreadable shapes, said so up front: a Subemenda Substitutiva Global
and a Substitutivo (the rapporteur's whole text: the bill's own words, read
with the bill), "Emendas ... ressalvados os destaques" (a block of
amendments, not one), and an emenda whose PDF has no text layer (a scan:
not OCRed here, a gap that says so). They are not candidates, or they are
gaps.

THE PURPOSE for the ledger gate: the emenda's operative words -- from its
own heading ("EMENDA Nº", "EMENDA ADITIVA", ...; the Câmara's PDF opens
with the BILL's title and ementa, which are not the emenda's) to its
JUSTIFICAÇÃO, the first PURPOSE_TEXT characters -- and the JUSTIFICAÇÃO's
opening, the author's own statement of what it is for (PURPOSE_JUSTIFICATION
characters), the Spanish reader's rule (src/amendtext_es.py). For a
destaque's opening words, only what they quote.

Matched with taxonomy-pt for `br` (tools/br_rollcalls.load_taxonomy, the
collector's own), so the [only: br] terms and the collector's exclusions
apply exactly as they do to the vote's own title.
"""

from __future__ import annotations

import importlib.util
import os
import re

from src import amendtext, filter as filt

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FEED = "br-amendment-text"
CAMARA_API = "https://dadosabertos.camara.leg.br/api/v2"
SENADO_API = "https://legis.senado.leg.br/dadosabertos"
PURPOSE_TEXT = 350
PURPOSE_JUSTIFICATION = 300
MIN_OPERATIVE = 40       # a heading followed by fewer characters before the JUSTIFICAÇÃO is a cover line

_NUM = r"n[º°o]?\.?\s*(?P<n>\d+(?:\.\d{3})*)"
# "a Emenda de Plenário nº 85", "a Emenda Aglutinativa de Plenário nº 1",
# "a Emenda do Senado Federal nº 1", "a Emenda nº 3 do Senado Federal", "a Emenda nº 5"
_CAMARA_EMENDA = re.compile(
    r"^(?:Aprovad[ao]|Rejeitad[ao])\s+a\s+(?:parte\s+da\s+)?(?P<kind>Emenda(?:\s+Aglutinativa)?(?:\s+de\s+Plen[áa]rio"
    r"|\s+de\s+Comiss[ãa]o|\s+do\s+Senado\s+Federal)?)\s+" + _NUM + r"(?P<sf>\s+do\s+Senado\s+Federal)?\b", re.I)
_CAMARA_DESTAQUE = re.compile(r"^(?:Mantid[ao]s?|Suprimid[ao]s?)\s+(?:o|a|os|as)\s+(?:texto|express[ãa]o|dispositivos?)"
                              r"|^(?:Aprovad|Rejeitad)[ao]s?\s+o\s+Destaque", re.I)
# In the chair's opening words: "... Destaque para Votação em Separado da Emenda de Plenário nº 12"
_ABERTURA_EMENDA = re.compile(r"\b(?P<kind>Emenda(?:\s+Aglutinativa)?(?:\s+de\s+Plen[áa]rio|\s+de\s+Comiss[ãa]o"
                              r"|\s+do\s+Senado\s+Federal)?)\s+" + _NUM, re.I)
_SENADO_EMENDA = re.compile(r"\bEmenda\s+" + _NUM + r"(?P<sub>\s*\(Substitutivo\))?", re.I)
_QUOTED = re.compile(r"[\"“”]([^\"“”]{3,})[\"“”]")

# The Câmara's proposição types for each kind the description names.
SIGLAS = {"plenario": ("EMP",), "comissao": ("EMC",), "aglutinativa": ("EMA", "EAG"),
          "senado": ("EMS",), "": None}


def _int(text):
    try:
        return int(str(text).replace(".", ""))
    except (TypeError, ValueError):
        return None


def _fold(s):
    import unicodedata
    t = unicodedata.normalize("NFKD", s or "")
    return " ".join("".join(c for c in t if not unicodedata.combining(c)).lower().split())


def kind_of(text, sf=False):
    """'plenario' | 'comissao' | 'aglutinativa' | 'senado' | '' for the words naming an emenda."""
    k = _fold(text)
    if "aglutinativa" in k:
        return "aglutinativa"
    if "senado" in k or sf:
        return "senado"
    if "comissao" in k:
        return "comissao"
    if "plenario" in k:
        return "plenario"
    return ""


def refs_of(row):
    """The chamber's identifiers a vote names, or [] when it is not one this reader reads:
        ['camara', '<idVotacao>', 'emenda', kind, '85']
        ['camara', '<idVotacao>', 'destaque']
        ['senado', '<codigoMateria or empty>', '587']"""
    desc = " ".join((row.get("description") or "").split())
    if row.get("chamber") == "camara":
        if re.search(r"Proposta\s+de\s+Emenda|Subemenda|ressalvad", desc[:120], re.I):
            return []
        m = _CAMARA_EMENDA.match(desc)
        if m:
            return ["camara", str(row.get("source_id")), "emenda", kind_of(m.group("kind"), bool(m.group("sf"))),
                    str(_int(m.group("n")))]
        if _CAMARA_DESTAQUE.match(desc):
            return ["camara", str(row.get("source_id")), "destaque"]
        return []
    if row.get("chamber") == "senado":
        if re.search(r"Proposta\s+de\s+Emenda", desc.split(" ao ")[0].split(" à ")[0], re.I):
            return []
        m = _SENADO_EMENDA.search(desc)
        if not m or re.match(r"\s*à\s+Constitui", desc[m.end():]):
            return []
        # A vote ON the emenda ("Votação nominal da Emenda nº 587 ..."), never a
        # request naming one; and not an emenda "(Substitutivo)", the
        # rapporteur's whole text, read with the bill (the Câmara's
        # Substitutivo and Subemenda Substitutiva Global are not read either).
        if not re.match(r"^(?:Votação\s+nominal\s+d[ao]s?\s+)?Emenda\b", desc, re.I) or m.group("sub") \
                or re.match(r"\s*\(Substitutivo\)", desc[m.end():], re.I):
            return []
        return ["senado", str(row.get("senado_codigo") or ""), str(_int(m.group("n")))]
    return []


_HEADING = re.compile(r"(?<!DE )\bEMENDA\b(?!\s+[ÀA]\s+CONSTITUI)(?:\s+(?:ADITIVA|SUPRESSIVA|MODIFICATIVA|"
                      r"SUBSTITUTIVA|AGLUTINATIVA|DE\s+PLEN[ÁA]RIO|DE\s+COMISS[ÃA]O|DE\s+REDA[ÇC][ÃA]O))*"
                      r"(?:\s+N[º°O]\.?\s*\d*)?(?:\s*[–-]\s*PLEN)?(?:\s*\((?:SUBSTITUTIVO|ao\s+[^)]{1,40})\))?"
                      r"(?:\s+(?:[ÀA]|AO)\s+(?:PROPOSTA|PROJETO|MEDIDA)[^\n]{0,80}?N[º°]\s*[\d.]+,?\s*(?:DE\s+\d{4})?)?")
_JUSTIFICA = re.compile(r"\bJUSTIFICA(?:[ÇC][ÃA]O|TIVA)\b\s*:?", re.I)
_FURNITURE = re.compile(r"\*CD\d+\*|Assinad[oa] eletronicamente pel[oa]\(a\)[^\n]*|Para verificar a[s]? assinatura[s]?"
                        r"[^\n]*|Apresenta[çc][ãa]o: \d{2}/\d{2}/\d{4}[^\n]*|\b[A-Z]{2,4} n\.\d+\b|"
                        r"\b[A-Z]{2,4} \d+ => [^\n]*|SF/\d{5}\.\d{5}-\d{2}[^\n]*|=====PAGE", re.I)


_EMS_HEADING = re.compile(r"(?im)^[ \t]*emenda\s+n[º°o]\.?\s*(\d+)[ \t]*$")
_EMS_END = re.compile(r"(?im)^[ \t]*Senado\s+Federal,\s+em\b")


def ems_section(text, n):
    """The words of Emenda nº n in the Senate's amendments paper (EMS): from
    its own heading line to the next heading, or to the closing 'Senado
    Federal, em ...'. Headings are 'Emenda nº 18' or 'EMENDA Nº 3'. None
    when the paper has no such heading, or more than one."""
    heads = list(_EMS_HEADING.finditer(text or ""))
    mine = [i for i, m in enumerate(heads) if int(m.group(1)) == n]
    if len(mine) != 1:
        return None
    i = mine[0]
    start = heads[i].start()
    end = heads[i + 1].start() if i + 1 < len(heads) else len(text)
    closing = _EMS_END.search(text, heads[i].end(), end)
    return text[start:closing.start() if closing else end].strip()


def ems_purpose(part):
    """An EMS amendment's operative words: everything after its heading line
    (the Senate's papers carry no JUSTIFICAÇÃO), the first PURPOSE_TEXT
    characters."""
    body = _EMS_HEADING.sub("", part or "", count=1)
    return " ".join(clean(body).split())[:PURPOSE_TEXT]


def clean(text):
    return _FURNITURE.sub(" ", text or "")


def purpose_of(text):
    """The emenda's operative words (from its own heading to the JUSTIFICAÇÃO)
    and the JUSTIFICAÇÃO's opening; '' when the paper has no EMENDA heading."""
    t = " ".join(clean(text).split())
    first_j = _JUSTIFICA.search(t)
    end = first_j.start() if first_j else len(t)
    # The LAST heading before the JUSTIFICAÇÃO with words after it: a Câmara
    # paper prints a cover ("EMENDA DE PLENÁRIO AO PROJETO ...", "EMENDA Nº",
    # the author, the bill's ementa) before its own "EMENDA ADITIVA".
    heads = [h for h in _HEADING.finditer(t, 0, end) if len(t[h.end():end].strip()) >= MIN_OPERATIVE]
    if not heads:
        return ""
    rest = t[heads[-1].end():]
    j = _JUSTIFICA.search(rest)
    op = rest[:j.start()] if j else rest
    just = rest[j.end():] if j else ""
    return " ".join(x for x in (op.strip()[:PURPOSE_TEXT], just.strip()[:PURPOSE_JUSTIFICATION]) if x)


def https(url):
    return re.sub(r"^ht" r"tp:(?=//(?:legis\.senado\.leg\.br|www\.camara\.leg\.br)/)", "https:", url or "")


class BrazilReader(amendtext.Reader):
    cc, table, key_col = "br", "br_divisions", "division_key"

    def __init__(self, client):
        self.client = client
        self._tax = None
        self._senado = {}

    def taxonomy(self):
        if self._tax is None:
            spec = importlib.util.spec_from_file_location("br_rollcalls_for_amendtext",
                                                          os.path.join(ROOT, "tools", "br_rollcalls.py"))
            br = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(br)
            tax = br.load_taxonomy() or filt.Taxonomy(version="none", terms={}, exclusions=set())
            self._tax = (tax, br.empty_watchlist(), None)
        return self._tax

    def candidates(self, conn):
        rows = conn.execute(
            "SELECT d.division_key, d.chamber, d.source_id, d.date, d.description, d.areas, d.bill_key, "
            "b.senado_codigo, b.camara_id FROM br_divisions d LEFT JOIN br_bills b USING (bill_key) "
            "WHERE d.description LIKE '%Emenda%' OR d.description LIKE '%texto%' OR d.description LIKE '%Destaque%' "
            "OR d.description LIKE '%express%' OR d.description LIKE '%dispositivo%' "
            "ORDER BY d.date DESC, d.division_key DESC")
        out = []
        for r in rows:
            d = dict(zip(("key", "chamber", "source_id", "date", "description", "areas", "bill_key",
                          "senado_codigo", "camara_id"), r))
            d["title"] = "{0} ({1})".format(" ".join((d["description"] or "").split())[:160], d["bill_key"] or "-")
            out.append(d)
        return out

    def refs(self, row):
        return refs_of(row)

    # -- reading one emenda's paper --------------------------------------------

    def _paper(self, url, label):
        from src.prov_fetch import pdf_text
        raw = self.client.get_bytes(https(url), FEED, "emenda-{0}".format(re.sub(r"\W+", "-", label)[:40]),
                                    archive=False)
        if raw[:5] != b"%PDF-":
            text = raw.decode("utf-8", "replace")
            if "<html" in text[:500].lower():
                import html as _html
                text = _html.unescape(re.sub(r"<[^>]+>", " ", text))
            return text
        return pdf_text(raw)

    def _camara_emenda(self, objetos, kind, n, refs):
        siglas = SIGLAS.get(kind)
        hits = [o for o in objetos or [] if _int(o.get("numero")) == n
                and (o.get("siglaTipo") or "").upper().startswith("EM")
                and (siglas is None or (o.get("siglaTipo") or "").upper() in siglas)]
        if len(hits) != 1:
            return None, "{0} proposição(ões) {1} {2} among the vote's objetosPossiveis".format(
                len(hits), "/".join(siglas or ("EM*",)), n)
        o = hits[0]
        prop = self.client.get_json("{0}/proposicoes/{1}".format(CAMARA_API, o["id"]), FEED,
                                    "proposicao-{0}".format(o["id"]), archive=False)
        url = ((prop or {}).get("dados") or {}).get("urlInteiroTeor")
        label = "{0} {1}".format(o.get("siglaTipo"), n)
        if not url:
            return None, "{0} (proposição {1}) has no inteiro teor".format(label, o["id"])
        text = self._paper(url, label)
        if not text.strip():
            return None, "{0}'s paper is an image-only PDF ({1})".format(label, https(url))
        return amendtext.entry(label, "emenda", "camara:{0}".format(o["id"]), https(url), purpose_of(text),
                               clean(text)), None

    def _fetch_camara(self, row, refs):
        vid = refs[1]
        det = self.client.get_json("{0}/votacoes/{1}".format(CAMARA_API, vid), FEED, "votacao-{0}".format(vid),
                                   archive=False)
        det = (det or {}).get("dados") or {}
        abertura = " ".join((det.get("descUltimaAberturaVotacao") or "").split())
        objetos = det.get("objetosPossiveis") or []
        texts = []
        if refs[2] == "emenda":
            kind, n = refs[3], _int(refs[4])
        else:
            if not abertura:
                return amendtext.unreadable(refs, "votação {0} has no opening words (descUltimaAberturaVotacao)".format(
                    vid))
            quoted = " ".join(_QUOTED.findall(abertura))
            texts.append(amendtext.entry("destaque", "destaque", "camara-votacao:{0}".format(vid),
                                         "{0}/votacoes/{1}".format(CAMARA_API, vid), quoted, abertura))
            m = _ABERTURA_EMENDA.search(abertura)
            if not m:
                return amendtext.Lookup("ok", refs=refs, texts=texts)
            kind, n = kind_of(m.group("kind")), _int(m.group("n"))
        entry, why = self._camara_emenda(objetos, kind, n, refs)
        if entry is None and kind == "senado":
            # 13 November 2026: a vote on "a Emenda do Senado Federal nº 18"
            # never lists the EMS among its objetosPossiveis (14 of the 26
            # unread on 7 November). The Senate's amendments are ONE
            # proposição EMS of the bill, among its /relacionadas, whose PDF
            # holds every one under an "Emenda nº N" heading (probed from
            # the Mini, branch claude/br-senado-probe).
            ems, ems_why = self._ems_emenda(row, n)
            if ems is not None:
                entry = ems
            else:
                why = "{0}; the bill's EMS: {1}".format(why, ems_why)
        if entry is None and re.match(r"(?:MPV|PLV) ", row.get("bill_key") or ""):
            # An emenda to a medida provisória is filed with the Congress's
            # mixed committee and numbered there: the Senate's record of the
            # MPV lists it (casa CN), by the same number.
            sen = self._fetch_senado(row, ["senado", "", str(n)])
            if sen.status == "ok":
                return amendtext.Lookup("ok", refs=refs, texts=texts + sen.texts)
            why = "{0}; the MPV's congressional emendas: {1}".format(why, sen.reason)
        if entry is None:
            if texts:
                lk = amendtext.Lookup("ok", refs=refs, texts=texts)
                lk.reason = "partly read; the destaque's emenda: {0}".format(why)
                return lk
            return amendtext.unreadable(refs, "votação {0}: {1}".format(vid, why))
        return amendtext.Lookup("ok", refs=refs, texts=texts + [entry])

    def _ems_emenda(self, row, n):
        """Emenda nº n of the Senate's amendments to the vote's bill, from the
        bill's one EMS proposição. (entry, None) or (None, why)."""
        cid = row.get("camara_id")
        if not cid:
            return None, "no Câmara id stored for {0}".format(row.get("bill_key"))
        rel = self.client.get_json("{0}/proposicoes/{1}/relacionadas".format(CAMARA_API, cid), FEED,
                                   "relacionadas-{0}".format(cid), archive=False)
        ems = [o for o in ((rel or {}).get("dados") or []) if (o.get("siglaTipo") or "").upper() == "EMS"]
        if len(ems) != 1:
            return None, "{0} EMS among proposição {1}'s relacionadas".format(len(ems), cid)
        o = ems[0]
        prop = self.client.get_json("{0}/proposicoes/{1}".format(CAMARA_API, o["id"]), FEED,
                                    "proposicao-{0}".format(o["id"]), archive=False)
        url = ((prop or {}).get("dados") or {}).get("urlInteiroTeor")
        label = "Emenda nº {0} do Senado Federal".format(n)
        if not url:
            return None, "EMS (proposição {0}) has no inteiro teor".format(o["id"])
        text = self._paper(url, "EMS-{0}-{1}".format(o["id"], n))
        if not text.strip():
            return None, "the EMS paper is an image-only PDF ({0})".format(https(url))
        part = ems_section(text, n)
        if not part:
            return None, "no 'Emenda nº {0}' heading in the EMS paper ({1})".format(n, https(url))
        return amendtext.entry(label, "emenda", "camara:{0}:{1}".format(o["id"], n), https(url),
                               ems_purpose(part), clean(part)), None

    def _codigo(self, bill_key, stored=None):
        """The Senate's codigoMateria of a bill: the one stored, or the one
        /processo answers for its type, number and year (one match only)."""
        if stored:
            return str(stored)
        m = re.match(r"^(?:SF\s+)?([A-Z]+)\s+(\d+)/(\d{4})$", bill_key or "")
        if not m:
            return None
        found = self.client.get_json("{0}/processo?sigla={1}&numero={2}&ano={3}".format(SENADO_API, *m.groups()),
                                     FEED, "processo-{0}-{1}-{2}".format(*m.groups()), archive=False) or []
        codes = {str(p.get("codigoMateria")) for p in found if p.get("codigoMateria")}
        return codes.pop() if len(codes) == 1 else None

    def _fetch_senado(self, row, refs):
        codigo, n = refs[1] or self._codigo(row.get("bill_key")), _int(refs[2])
        if not codigo:
            return amendtext.unreadable(refs, "no Senate codigoMateria for {0}".format(row.get("bill_key")))
        if codigo not in self._senado:
            self._senado[codigo] = self.client.get_json(
                "{0}/processo/emenda?codigoMateria={1}".format(SENADO_API, codigo), FEED,
                "emendas-{0}".format(codigo), archive=False) or []
        hits = [e for e in self._senado[codigo] if _int(e.get("numero")) == n]
        if len(hits) != 1:
            return amendtext.unreadable(refs, "{0} emenda(s) numbered {1} on matéria {2} ({3})".format(
                len(hits), n, codigo, row.get("bill_key")))
        e = hits[0]
        url = e.get("urlDocumentoEmenda")
        label = e.get("identificacao") or "EMENDA {0} - {1}".format(n, row.get("bill_key"))
        if not url:
            return amendtext.unreadable(refs, "{0} has no document".format(label))
        text = self._paper(url, label)
        if not text.strip():
            return amendtext.unreadable(refs, "{0} is an image-only PDF ({1})".format(label, https(url)))
        return amendtext.Lookup("ok", refs=refs, texts=[amendtext.entry(
            " ".join(label.split()), "emenda", "senado:{0}".format(e.get("id")), https(url), purpose_of(text),
            clean(text))])

    def fetch(self, row, refs):
        try:
            if refs[0] == "camara":
                return self._fetch_camara(row, refs)
            return self._fetch_senado(row, refs)
        except Exception as exc:                        # noqa: BLE001 - fail loud
            return amendtext.unreadable(refs, "{0}: {1}".format(type(exc).__name__, str(exc)[:160]))


def make_reader(client):
    return BrazilReader(client)
