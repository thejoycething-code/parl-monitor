"""The Országgyűlés's W-API: client and parsers (20 October 2026).

The Office of the National Assembly (Országgyűlés Hivatala, OGYH) registered
this project for its Web API ("W-API"; HU1 in docs/hungary-scope.md): the
registration was accepted, the Mac Mini's IP address was exempted from the
CAPTCHA that fronts www.parlament.hu on 14 October 2026, and the personal
access code ("token") was issued on 20 October 2026. That grant is recorded in
src/robots_guard.DOCUMENTED_APIS and docs/robots-runtime.md.

THE API. https://www.parlament.hu/cgi-bin/web-api-pub/<service>.cgi, XML,
with `access_token=<token>` as a GET parameter (the manual, v2.5, is handed
to each registrant and is not redistributed; the parameter names below are
the manual's, as karzat's client transcribes them, and were checked live on
20 October 2026):

    kepviselok                       the sitting members (p_azon, name, group,
                                     county and constituency)
    kepviselo   p_azon               one member: seat, group history, offices
    szavazasok  p_datum_tol, p_datum_ig  ('ÉÉÉÉ.HH.NN'): the votes of a date
                                     range, with tally and motion (asked DAY BY
                                     DAY: karzat met a 400-row cap)
    szavazas    p_szavdatum          one vote by its timestamp
                                     ('ÉÉÉÉ.HH.NN.ÓÓ:PP:MM'): tally by group and
                                     every member's position by NAME
    iromanyok   [p_all]              every paper of the current term
    iromany     p_izon               one paper: properties, events, the votes
                                     on the paper itself, committees, the PDF
    ulesnap     p_ckl                the sitting days of a term ('43')
    bizottsagok                      the standing, inquiry and ad hoc committees
                                     and their sub-committees (id, title)
    bizottsag   p_biz                one committee: kind, parent, chair, vice-
                                     chairs, members (p_azon, name, group), the
                                     next meeting's invitation (21 October 2026)
    felszolalasok/felszolalas, szoszolok (not read yet)

THE TOKEN IS NEVER WRITTEN DOWN. It is read from the environment
(HU_WAPI_TOKEN: ~/runner/env on the Mini, the Actions secret of the same name
on GitHub) and goes only into the URL of the request itself. Everything else
is token-free:

  * `redact()` takes `access_token=...` out of any text, and the token's own
    value wherever it appears (a reply that echoed it, an error message);
  * a failed request raises WapiError with a REDACTED message, `from None`,
    so src/http.FetchError (whose message and `.url` carry the full URL) is
    never logged, stored as a gap or shown in a traceback;
  * a reply is archived under a slug built from the service and its other
    parameters only (`slug()`), and its bytes are archived with any echo of
    the token replaced;
  * provenance URLs (`public_url()`) are the request without the token.

The one place the full URL exists is src/http's request. (Its last-resort
curl fallback, which would put a URL on a command line, fires only for one
TLS failure the Mini's and GitHub's Pythons never meet.)

A CAPTCHA OR HTML ANSWER IS A GAP, never worked around. The Mini's IP is
exempt; GitHub's runners may still be met by the bot-management page (HTTP
200, "CAPTCHA Ellenőrzés"), and a bad token or parameter is answered with an
HTML page or a bare string. `Blocked` says which; the collector records it
and stops asking.

THE RECORD'S SHAPE (measured live 20 October 2026, term 43):
  * a vote is keyed by its timestamp; its properties are name/value pairs
    (`<tulajdonsag nev="Szavazási mód" ertek="Listás az összes képviselő
    2/3-ával"/>`); what was put is one or more `<inditvany>` (the motion's
    paper number, '324/14', its title, its submitters and the record's
    words for the outcome, `ok`);
  * positions are by NAME with the group in brackets ("Dr. Árvay Nikolett
    (TISZA)", "Igen"), not by p_azon: the collector joins them to the
    members' list by name (FORMER members, absent from kepviselok, are found
    among the stored members, karzat's included);
  * a paper's `<szavazasok>` are the votes on the paper itself (its urgency,
    its final vote when the paper is put); votes on its sub-documents (an
    amendment '324/5', the consolidated text '324/14') are joined to it by
    the paper's number in the term, never by title.
"""

from __future__ import annotations

import html.entities
import os
import re
import xml.etree.ElementTree as ET
from urllib.parse import urlencode

BASE = "https://www.parlament.hu/cgi-bin/web-api-pub/"
TOKEN_ENV = "HU_WAPI_TOKEN"
FEED = "hu-wapi"
THROTTLE_S = 1.0          # karzat paces at 0.6 s; we ask at most once a second
TERM = "43"               # the 43rd Országgyűlés, from 9 May 2026
SERVICES = ("kepviselok", "kepviselo", "szavazasok", "szavazas", "iromanyok", "iromany",
            "bizottsagok", "bizottsag", "szoszolok", "ulesnap", "felszolalasok", "felszolalas")

_TOKEN_PARAM = re.compile(r"(access_token(?:=|%3D))[^&\s'\"<>#]*", re.I)
REDACTED = "REDACTED"


class WapiError(Exception):
    """A W-API request that failed. The message is always redacted."""


class NoToken(WapiError):
    pass


class Blocked(WapiError):
    """The host answered with a CAPTCHA or an HTML page, not the API's XML."""


def token_from_env(environ=None):
    return ((environ if environ is not None else os.environ).get(TOKEN_ENV) or "").strip() or None


def redact(text, token=None):
    """`text` with every access_token value, and the token itself, taken out."""
    if text is None:
        return text
    if isinstance(text, bytes):
        text = text.decode("utf-8", "replace")
    out = _TOKEN_PARAM.sub(r"\1" + REDACTED, str(text))
    token = token if token is not None else token_from_env()
    if token:
        from urllib.parse import quote, quote_plus
        for form in {token, quote(token, safe=""), quote_plus(token)}:
            if form:
                out = out.replace(form, REDACTED)
    return out


def scrub_bytes(raw, token):
    """A reply's bytes with any echo of the token replaced (before archiving)."""
    if not token or not raw:
        return raw
    from urllib.parse import quote, quote_plus
    for form in {token, quote(token, safe=""), quote_plus(token)}:
        if form:
            raw = raw.replace(form.encode("utf-8"), REDACTED.encode())
    return raw


def public_url(service, **params):
    """The request's URL WITHOUT the token: for provenance and logs."""
    q = {k: v for k, v in params.items() if v not in (None, "") and k != "access_token"}
    return BASE + service + ".cgi" + ("?" + urlencode(q) if q else "")


def slug(service, **params):
    """The raw-archive name of a request: the service and its other
    parameters, never the token."""
    parts = [service] + ["{0}-{1}".format(k.replace("p_", ""), v) for k, v in sorted(params.items())
                         if v not in (None, "") and k != "access_token"]
    return "_".join(parts)


def is_blocked(raw):
    """The reason a reply is not the API's XML, or None."""
    head = (raw or b"").lstrip()[:2048]
    low = head.lower()
    if not head:
        return "an empty reply"
    if b"captcha" in low or b"bnis_" in low or b"x-bni" in low:
        return "a CAPTCHA page (the bot-management layer in front of www.parlament.hu)"
    if b"<html" in low or b"<!doctype" in low:
        return "an HTML page, not the API's XML"
    if not head.startswith(b"<"):
        return "a non-XML reply ({0} bytes)".format(len(raw))
    return None


class Wapi:
    """The W-API over a (robots-guarded) src/http client. The token comes
    from the environment unless given; requests are paced by the client's
    host throttle, at least THROTTLE_S."""

    def __init__(self, client, token=None, log=print, environ=None):
        self.client = client
        self.token = token or token_from_env(environ)
        self.log = log
        self.requests = 0
        self.blocked = None
        if hasattr(client, "set_host_throttle"):
            client.set_host_throttle("www.parlament.hu", THROTTLE_S)

    def _url(self, service, params):
        q = {"access_token": self.token}
        q.update({k: v for k, v in params.items() if v not in (None, "")})
        return BASE + service + ".cgi?" + urlencode(q)

    def raw(self, service, archive=True, **params):
        """The reply's bytes (token-scrubbed). Raises NoToken, Blocked or WapiError."""
        if service not in SERVICES:
            raise WapiError("unknown W-API service {0!r}".format(service))
        if not self.token:
            raise NoToken("no W-API token: {0} is not set".format(TOKEN_ENV))
        if self.blocked:
            raise Blocked("not asked: the host already answered {0} this run".format(self.blocked))
        name = slug(service, **params)
        from src.http import FetchError
        self.requests += 1
        try:
            got = self.client.get_bytes(self._url(service, params), FEED, name, archive=False)
        except FetchError as exc:
            cause = getattr(exc, "cause", exc)
            raise WapiError(redact("{0}: {1}".format(public_url(service, **params), cause),
                                   self.token)) from None
        except Exception as exc:                        # noqa: BLE001 - never let a URL out
            raise WapiError(redact("{0}: {1}: {2}".format(public_url(service, **params),
                                                          type(exc).__name__, exc),
                                   self.token)) from None
        why = is_blocked(got)
        if why:
            self.blocked = why
            raise Blocked("{0} answered {1}".format(public_url(service, **params), why))
        got = scrub_bytes(got, self.token)
        if archive:
            self.client.archive(got, FEED, name)
        return got

    def get(self, service, archive=True, **params):
        """The reply parsed (an ElementTree root)."""
        raw = self.raw(service, archive=archive, **params)
        try:
            return ET.fromstring(raw)
        except ET.ParseError:
            pass
        try:
            return ET.fromstring(repair_xml(raw))
        except ET.ParseError:
            pass
        try:
            return ET.fromstring(repair_xml(flatten_speech_body(raw)))
        except ET.ParseError as exc:
            raise WapiError("{0}: the reply is not well-formed XML ({1})".format(
                public_url(service, **params), exc)) from None


_BODY = re.compile(rb"(<felsz_szovege[^>]*>)(.*?)(</felsz_szovege>)", re.S)
_PARA_BREAK = re.compile(rb"</p\s*>|<p\b[^>]*>|<br\s*/?>", re.I)
_TAG = re.compile(rb"<[^>]*>")


def flatten_speech_body(raw):
    """The speech text is the parliament's own HTML pasted in, and some of it
    is not well-formed (6 December 2026: 446 speeches of the 2014-18 term with
    page-number spans opened and never closed, '<span class="Page_20_Number">
    </p>'). The body is rebuilt as plain <p> paragraphs: split where the source
    breaks a paragraph, every other tag dropped, the text kept as it was."""
    def body(m):
        parts = [_TAG.sub(b"", x) for x in _PARA_BREAK.split(m.group(2))]
        parts = [x.replace(b"<", b"&lt;").replace(b">", b"&gt;") for x in parts if x.strip()]
        return m.group(1) + b"".join(b"<p>" + x + b"</p>" for x in parts) + m.group(3)
    return _BODY.sub(body, raw)


_XML_ENTITIES = {b"amp", b"lt", b"gt", b"quot", b"apos"}


def repair_xml(raw):
    """The W-API pastes speech text into its XML unescaped (3 December 2026:
    5,750 speeches of the 2018-22 term refused): HTML entities such as
    &ndash; that XML does not know, bare ampersands ("K&H") and stray control
    characters. Named HTML entities become numeric ones, a bare & becomes
    &amp;, control characters go. The archived reply is left as it came."""
    def entity(m):
        name = m.group(1)
        if name in _XML_ENTITIES:
            return m.group(0)
        cp = html.entities.name2codepoint.get(name.decode("ascii", "replace"))
        return b"&#%d;" % cp if cp else b"&amp;" + name + b";"
    raw = re.sub(rb"&([A-Za-z][A-Za-z0-9]*);", entity, raw)
    raw = re.sub(rb"&(?!(?:[A-Za-z][A-Za-z0-9]*|#[0-9]+|#x[0-9A-Fa-f]+);)", b"&amp;", raw)
    return re.sub(rb"[\x00-\x08\x0b\x0c\x0e-\x1f]", b"", raw)


# --- parsing (pure functions over the replies) ------------------------------------

def _t(text):
    return " ".join((text or "").replace("\xa0", " ").split())


def iso(value):
    """'2026.07.04.' / '2026.07.04' -> '2026-07-04'; None when it is not a date."""
    m = re.match(r"^\s*(\d{4})\.\s*(\d{1,2})\.\s*(\d{1,2})\.?", value or "")
    if not m:
        return None
    return "{0}-{1:0>2}-{2:0>2}".format(*m.groups())


def api_date(iso_date):
    """'2026-07-04' -> '2026.07.04', the form szavazasok takes."""
    return iso_date.replace("-", ".")


def _int(value):
    try:
        return int(str(value).strip())
    except (TypeError, ValueError):
        return None


def props(el):
    """{name: value} of an element's <tulajdonsagok>; hrefs as '<name>#href'."""
    out = {}
    for p in el.iter("tulajdonsag"):
        name = _t(p.get("nev"))
        out[name] = _t(p.get("ertek"))
        if p.get("href"):
            out[name + "#href"] = p.get("href").strip()
    return out


def parse_members(root):
    """kepviselok -> [{member_id, name, faction, county, constituency_no}]."""
    out = []
    for k in root.iter("kepviselo"):
        if not k.get("p_azon"):
            continue
        out.append({"member_id": k.get("p_azon").strip(), "name": _t(k.get("nev")),
                    "faction": _t(k.get("kepv_csop")) or None,
                    "county": _t(k.get("vmegye")) or None,
                    "constituency_no": _int(k.get("vkorzet"))})
    return out


def parse_mandate(root, term_from="2026"):
    """kepviselo -> {mandate_from, mandate_to, mandate_kind, district} for the
    term starting in `term_from` (its `valasztasok`), or None. Only the
    mandate is kept: the record's pay, asset declarations and schooling are
    not read into the store. (The latest mandate of that term, when a
    member held two in it.)"""
    got = [m for m in parse_mandates(root)["mandates"] if (m["ciklus"] or "").startswith(term_from)]
    if not got:
        return None
    m = got[-1]
    return {"mandate_from": m["start"], "mandate_to": m["end"],
            "mandate_kind": "egyeni" if m["kind"] == "egyeni" else (
                "lista" if (m["kind"] or "").endswith("lista") else None),
            "district": m["district"]}


# EVERY TERM (20 October 2026, the earlier-terms fill). The kepviselo record
# carries each of the member's mandates since 1990, not only this term's:
#
#     <valasztas ciklus="2010-2014" megvalasztas_napja="2010.04.25."
#                valasztokerulet="Vas területi lista"
#                mandatum_kezdete="2010.05.14." mandatum_vege="2014.05.05."/>
#
# and the parliamentary group for each stretch of each term, dated:
#
#     <kepvcsop-tagsagok><tagsag ciklus="2018-2022" kepvcsop="független"
#                tol_datum="2018.10.08." ig_datum="2022.05.01."/>
#
# A term is named by its years ('2022-2026'; the current one '2026-'), and
# numbered here as the House numbers its terms (the 43rd from 2026, the
# 34th from 1990: the paper archives are irom34 ... irom43). The record
# says how a member was elected only through the seat's name, so the kind
# is read off it (MANDATE_KINDS) and the name is kept verbatim beside it.
TERM_NUMBERS = {"1990": 34, "1994": 35, "1998": 36, "2002": 37, "2006": 38, "2010": 39,
                "2014": 40, "2018": 41, "2022": 42, "2026": 43}

# How a mandate was won, from the seat's name, in this order (first match):
#   '... nemzetiségi lista'                nemzetisegi_lista (a nationality's list, from 2014)
#   'Vas 2. OEVK'                          egyeni            (a single-member
#                                          constituency, országgyűlési egyéni
#                                          választókerület, from 2014)
#   'Vas területi lista'                   teruleti_lista    (a county list, 1990 to 2014)
#   'Országos lista'                       orszagos_lista    (the national list)
#   'Budapest 5. vk.', 'Vas 3. sz. vk.'    egyeni            (a guard: measured on
#                                          20 October 2026, the record names the
#                                          constituencies of 1990 to 2014 'OEVK'
#                                          too, by their own numbering then:
#                                          'Budapest 32. OEVK' in 1998)
# Anything else keeps kind None and its name verbatim (the collector counts
# them; never guessed).
MANDATE_KINDS = (
    (re.compile(r"nemzetiségi", re.I), "nemzetisegi_lista"),
    (re.compile(r"\bOEVK\b"), "egyeni"),
    (re.compile(r"területi\s+lista", re.I), "teruleti_lista"),
    (re.compile(r"országos\s+lista", re.I), "orszagos_lista"),
    (re.compile(r"\d+\.\s*(?:sz\.\s*)?(?:vk|evk|választókerület|egyéni)", re.I), "egyeni"),
)
KIND_WORDS = {"egyeni": "constituency", "teruleti_lista": "county list",
              "orszagos_lista": "national list", "nemzetisegi_lista": "nationality list"}


def mandate_kind(district):
    d = _t(district)
    for pat, kind in MANDATE_KINDS:
        if pat.search(d):
            return kind
    return None


def term_number(ciklus):
    """'2022-2026' -> 42; None for a term the table does not number."""
    m = re.match(r"\s*(\d{4})", ciklus or "")
    return TERM_NUMBERS.get(m.group(1)) if m else None


def parse_mandates(root):
    """kepviselo -> {'name', 'mandates': [{ciklus, term, elected_on, start,
    end, district, kind}], 'groups': [{ciklus, term, group, start, end}]},
    oldest first. Only the mandates and the groups: the record's pay, asset
    declarations, schooling and languages are not read."""
    name = _t(root.findtext("nev")) if root is not None else ""
    mandates, groups = [], []
    for v in (root.iter("valasztas") if root is not None else ()):
        ciklus = _t(v.get("ciklus"))
        district = _t(v.get("valasztokerulet")) or None
        start = iso(v.get("mandatum_kezdete"))
        if not (ciklus or start):
            continue
        mandates.append({"ciklus": ciklus or None, "term": term_number(ciklus),
                         "elected_on": iso(v.get("megvalasztas_napja")), "start": start,
                         "end": iso(v.get("mandatum_vege")), "district": district,
                         "kind": mandate_kind(district)})
    box = root.find("kepvcsop-tagsagok") if root is not None else None
    for g in (box.iter("tagsag") if box is not None else ()):
        group = _t(g.get("kepvcsop"))
        if not group:
            continue
        ciklus = _t(g.get("ciklus"))
        groups.append({"ciklus": ciklus or None, "term": term_number(ciklus), "group": group,
                       "start": iso(g.get("tol_datum")), "end": iso(g.get("ig_datum"))})

    def order(x):
        return (x["start"] or "", x["ciklus"] or "")
    return {"name": name, "mandates": sorted(mandates, key=order),
            "groups": sorted(groups, key=order)}


def parse_sittings(root):
    """ulesnap -> [{date, day_no, weekday, session, kind, note}]."""
    out = []
    for u in root.iter("ulesnap"):
        d = iso(u.findtext("datum"))
        if not d:
            continue
        out.append({"date": d, "day_no": _int(u.findtext("ulnap")), "weekday": _t(u.findtext("nap")),
                    "session": _t(u.findtext("ulszak")) or None,
                    "kind": _t(u.findtext("ulesjelleg")) or None,
                    "note": _t(u.findtext("megjegyzes")) or None})
    return out


# The vote properties, by the record's own names.
P_MODE, P_YES, P_NO = "Szavazási mód", '"Igen"-ek száma', '"Nem"-ek száma'
P_ABSTAIN, P_TOTAL, P_RESULT, P_NOTE = "Tartózkodások", "Összes szavazat", "Elfogadás", "Megjegyzés"


def _motions(v):
    out = []
    for i in v.iter("inditvany"):
        by = [_t(b.text) or _t(b.get("nev")) for b in i.iter("benyujto")]
        out.append({"iromany": _t(i.findtext("iromany")), "point": _t(i.findtext("pont")) or None,
                    "title": _t(i.findtext("cim")) or None, "by": [b for b in by if b],
                    "outcome": _t(i.findtext("ok")) or None,
                    "member": _t(i.findtext("kepviselo")) or None})
    return out


def _vote(v):
    p = props(v)
    ts = (v.get("idopont") or "").strip()
    return {"ts": ts, "date": iso(ts), "time": ts[11:] or None, "mode": p.get(P_MODE) or None,
            "yes": _int(p.get(P_YES)), "no": _int(p.get(P_NO)), "abstain": _int(p.get(P_ABSTAIN)),
            "total": _int(p.get(P_TOTAL)), "result": p.get(P_RESULT) or None,
            "note": p.get(P_NOTE) or None, "motions": _motions(v)}


def parse_vote_list(root):
    """szavazasok -> [vote dicts] (no positions)."""
    return [_vote(v) for v in root.iter("szavazas") if v.get("idopont")]


# A member's name as the vote lists it: "Dr. Árvay Nikolett (TISZA)".
_NAME_GROUP = re.compile(r"^(?P<name>.*?)\s*\((?P<group>[^()]*)\)\s*$")


def split_name(display):
    """('Dr. Árvay Nikolett', 'TISZA') from the vote's display name."""
    m = _NAME_GROUP.match(_t(display))
    return (m.group("name"), m.group("group") or None) if m else (_t(display), None)


GROUP_TOTAL = "Összesen"


def parse_vote(root):
    """szavazas -> one vote dict with `groups` [{faction, igen, nem,
    tartozkodott, igazoltan_tavol, nem_szavazott, osszesen}] and `positions`
    [(name, faction, the record's word)]; None when the reply has no vote."""
    inner = [v for v in root.iter("szavazas") if v.get("idopont")]
    if not inner:
        return None
    v = inner[0]
    out = _vote(v)
    groups = []
    for s in v.iter("szavazat"):
        if s.get("frakcio") is None:
            continue
        name = _t(s.get("frakcio"))
        if name.startswith(GROUP_TOTAL):
            continue
        groups.append({"faction": name, "igen": _int(s.findtext("igen_db")),
                       "nem": _int(s.findtext("nem_db")),
                       "tartozkodott": _int(s.findtext("tart_db")),
                       "igazoltan_tavol": _int(s.findtext("igtav_db")),
                       "nem_szavazott": _int(s.findtext("nemszav_db")),
                       "osszesen": _int(s.findtext("osszesen"))})
    positions = []
    for s in v.iter("szavazat"):
        if s.get("kepviselo") is None:
            continue
        name, group = split_name(s.get("kepviselo"))
        positions.append((name, group, _t(s.get("szavazat"))))
    out["groups"], out["positions"] = groups, positions
    return out


def parse_papers(root):
    """iromanyok -> [{paper_key, izon, title, status_kind, submitters, page_url}]."""
    out = []
    for i in root.iter("iromany"):
        if not i.get("szam"):
            continue
        out.append({"paper_key": _t(i.get("szam")), "izon": _t(i.get("izon")),
                    "title": _t(i.findtext("cim")) or None,
                    "status_kind": _t(i.findtext("allapottipus")) or None,
                    "submitters": [_t(b.get("nev")) for b in i.iter("benyujto") if b.get("nev")],
                    "page_url": (i.get("href") or "").strip() or None})
    return out


SITE = "https://www.parlament.hu"


def _abs(href):
    href = (href or "").strip()
    if not href:
        return None
    return href if href.startswith("http") else SITE + href


def parse_paper(root):
    """iromany -> {paper_key, izon, title, type, main_type, character, submitted_on,
    status, procedure, mk_issue, promulgated_on, promulgation_no, submitters,
    text_url, page_url, events [{seq, date, description, related, note, speech}],
    votes [{ts, outcome, yes, no, abstain, result}], committees [...], substats}."""
    if root.tag != "iromany" or not root.get("szam"):
        got = root.find(".//iromany[@szam]")
        if got is None:
            return None
        root = got
    p = props(root)
    events = []
    for n, e in enumerate(root.iter("esemeny"), 1):
        events.append({"seq": n, "date": iso(e.findtext("datum")),
                       "description": _t(e.findtext("leiras")) or None,
                       "related": _t(e.findtext("kapcsolodik")) or None,
                       "note": _t(e.findtext("megjegyzes")) or None,
                       "speech": _t(e.findtext("felszolalas")) or None})
    votes = []
    sv = root.find("szavazasok")
    for s in (sv.findall("szavazas") if sv is not None else []):
        votes.append({"ts": _t(s.findtext("datum")), "outcome": _t(s.findtext("ok")) or None,
                      "yes": _int(s.findtext("igen_db")), "no": _int(s.findtext("nem_db")),
                      "abstain": _int(s.findtext("tart_db")),
                      "result": _t(s.findtext("eredmeny")) or None})
    committees = []
    tb = root.find("targyalao_bizottsagok")
    for b in (tb.findall("bizottsag") if tb is not None else []):
        committees.append({"name": _t(b.findtext("nev")), "role": _t(b.findtext("jogcim")) or None,
                           "state": _t(b.findtext("allapot")) or None})
    stats = {}
    st = root.find("nem_onallo_ind_stat")
    if st is not None:
        for s in st.findall("stat"):
            stats[_t(s.get("tipus"))] = _int(s.get("osszesen"))
    subs = p.get("Benyújtó(k)") or ""
    return {"paper_key": _t(root.get("szam")), "izon": _t(root.get("izon")),
            "title": _t(root.findtext("cim")) or None, "type": p.get("Típus") or None,
            "main_type": p.get("Főtípus") or None, "character": p.get("Jelleg") or None,
            "submitted_on": iso(p.get("Benyújtva")), "status": p.get("Állapot") or None,
            "procedure": p.get("Tárgyalási mód") or None, "mk_issue": _int(p.get("MK száma")),
            "promulgated_on": iso(p.get("Kihirdetés dátuma")),
            "promulgation_no": p.get("Kihirdetés száma") or None,
            "addressee": p.get("Címzett") or None,
            "submitters": [s.strip() for s in re.split(r";\s*", subs) if s.strip()],
            "text_url": _abs(p.get("Irományszöveg#href")), "page_url": _abs(root.get("href")),
            "last_sub": _int(st.get("utolso_sorszam")) if st is not None else None,
            "events": events, "votes": votes, "committees": committees, "substats": stats}


# --- committees (21 October 2026, UK-parity package 7) ------------------------------
#
# MEASURED on 21 October 2026 (the Mini, term 43). `bizottsagok` (no
# parameter) lists 27 committees, each with its sub-committees nested:
#
#     <bizottsag id="002J" title="Agrár- és Élelmiszergazdasági Bizottság">
#         <albizottsagok><albizottsag id="003E" title="Ellenőrző Albizottság"/>
#
# and `bizottsag` takes the id as p_biz (p_azon, p_biz_azon and p_id answer
# 404) and gives one committee or sub-committee:
#
#     <bizottsag nev="..." tipus="állandó" letrehozas="2026.05.09.">
#         <fobizottsag id="" nev=""/>            the parent of a sub-committee
#         <elerhetoseg email="..." telefon="..."/>  the committee office (not kept)
#         <elnok p_azon="0038" nev="Kovács Petra Judit" frakcio="TISZA"/>
#         <alelnokok><alelnok p_azon=... nev=... frakcio=.../>...
#         <tagok><tag p_azon=... nev=... frakcio=.../>...
#         <albizottsagok><albizottsag id="003E" nev="..."/>...
#         <meghivo_datum>2026.10.27.09:00:00</meghivo_datum>
#         <meghivo_URL>/web/guest/egy_bizottsagi_meghivo_mobil?meghivo=...</meghivo_URL>
#
# The kinds (tipus) seen: állandó (19 standing), vizsgáló (5 inquiry),
# Albizottság, nemzetiségi, törvényalkotási, eseti (ad hoc). p_azon is the
# kepviselok key (hu_members.member_id). The meghivo is the NEXT meeting's
# invitation only (3 of the 28 bodies had one that day): a date and a link to
# the invitation page on parlament.hu, which carries the agenda but sits
# behind the CAPTCHA and is not read; the collector keeps every invitation it
# has seen (hu_committee_meetings), so a meeting stays on the agenda after the
# API has moved on to the next one.

ROLE_CHAIR, ROLE_VICE, ROLE_MEMBER = "elnök", "alelnök", "tag"
INQUIRY_KINDS = ("vizsgáló",)


def parse_committees(root):
    """bizottsagok -> [{committee_id, name, parent_id}], committees first,
    each followed by its sub-committees."""
    out = []
    for b in root.findall("bizottsag") if root is not None else ():
        cid = _t(b.get("id"))
        if not cid:
            continue
        out.append({"committee_id": cid, "name": _t(b.get("title") or b.get("nev")), "parent_id": None})
        for a in b.iter("albizottsag"):
            if _t(a.get("id")):
                out.append({"committee_id": _t(a.get("id")),
                            "name": _t(a.get("title") or a.get("nev")), "parent_id": cid})
    return out


def iso_datetime(value):
    """'2026.10.27.09:00:00' -> ('2026-10-27', '09:00'); (None, None) when it is not one."""
    d = iso(value)
    if not d:
        return None, None
    m = re.search(r"(\d{1,2}):(\d{2})(?::\d{2})?\s*$", value or "")
    return d, ("{0:0>2}:{1}".format(*m.groups()) if m else None)


def parse_committee(root, committee_id):
    """bizottsag -> {committee_id, name, kind, created, parent_id, parent_name,
    seats [{member_id, name, faction, role}], subcommittees [{id, name}],
    meeting_date, meeting_time, invitation_url}; None when the reply holds no
    committee. The office's e-mail and telephone are not read."""
    if root is None or root.tag != "bizottsag" or not _t(root.get("nev")):
        return None
    parent = root.find("fobizottsag")
    seats = []
    for tag, role in (("elnok", ROLE_CHAIR), ("alelnok", ROLE_VICE), ("tag", ROLE_MEMBER)):
        for e in root.iter(tag):
            mid = _t(e.get("p_azon"))
            if mid or _t(e.get("nev")):
                seats.append({"member_id": mid or None, "name": _t(e.get("nev")),
                              "faction": _t(e.get("frakcio")) or None, "role": role})
    date, time_ = iso_datetime(root.findtext("meghivo_datum"))
    return {"committee_id": committee_id, "name": _t(root.get("nev")),
            "kind": _t(root.get("tipus")) or None, "created": iso(root.get("letrehozas")),
            "parent_id": (_t(parent.get("id")) or None) if parent is not None else None,
            "parent_name": (_t(parent.get("nev")) or None) if parent is not None else None,
            "seats": seats,
            "subcommittees": [{"id": _t(a.get("id")), "name": _t(a.get("nev") or a.get("title"))}
                              for a in root.iter("albizottsag") if _t(a.get("id"))],
            "meeting_date": date, "meeting_time": time_,
            "invitation_url": _abs(root.findtext("meghivo_URL")) if date else None}
