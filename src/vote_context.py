"""What a recorded vote was ON, for the vote-verdict judge (23 October 2026:
Chris, "Build 2 now").

    from src import vote_context as vc
    ctx = vc.context(conn, "us", row)     # {'lines': [...], 'hash': [...], 'mover': ...} or None
    vc.effect(src, row, kind, ctx)        # "A YES (Yea) vote passes ...; a NO (Nay) vote ..."
    vc.text_key("nl", row)                # the amendment_text key the vote's text is cached under

WHY. On the store of 23 October 2026 (sha 8a50c1681d20) the free session
judge (src/vote_verdicts.py) had answered UNCLEAR for 778 EP roll calls, 776
Slovak votes, 547 Dutch, 357 French, 309 Italian, 275 Polish, 252 Swiss,
222 Austrian, 188 Australian and 113 American, among others. Read item by
item, the reasons were of two kinds. Many votes are simply off the positions' topics
(a cystic fibrosis motion, a police pay bill): UNCLEAR is right, and better
inputs will not change it. The rest were unclear because the judge was given
only a title: a bare "poprawka 23", "APROBACIÓN DEL PREÁMBULO ... INICIATIVA
4712", "On Passage: ... Appropriations Act" with no summary, "on: BILLS", a
Dutch motion whose stored text was never shown. This module gives the judge
what the store ALREADY holds about the bill or motion a vote was on, and
says the vote's effect in one explicit sentence. No network, no paid AI.

WHAT IT READS, per country (the store's own tables, linked only by the
identifiers the vote row carries; never by guessing from a title):

  nl   the motion's or amendment's own text, cached per ZAAK by
       src/amendtext_nl.py (amendment_text.division_key is the zaak number,
       not the besluit id the vote is keyed by: until now the judge looked it
       up by the besluit and never found it; `text_key`), and the zaak's
       title and the cabinet's appraisal (nl_zaken.titel, kabinetsappreciatie)
  us   the bill's title and the Congressional Research Service summary
       (us_bills.title, summary, policy_area) and the amendment's sponsor
       (us_divisions.amendment_author)
  pl   the bill's process title and its "projekt dotyczy ..." description
       (pl_processes via process_keys) and the vote's own description
  at   the item's kind, title, description and vote text (at_items)
  au   the bill titles (au_bills via bill_ids): the record's subject is
       often only "BILLS"
  ie   the bill's long title (ie_bills.long_title)
  es   the initiative's object, author and type (es_initiatives)
  mx   the iniciativas' titles and presenters (mx_iniciativas via ini_keys)
       and the reservations put in the same vote (mx_reservas)
  gt   the initiative's summary (gt_initiatives.resumen)
  sk   the print's type and title and the excerpt read from its documents
       (sk_bills.type_name, title, doc_excerpt)
  ch   the business's type, author and titles (ch_businesses)
  it   the bill's short title, nature and initiative (it_bills)
  fr   the dossier's procedure and initiator (fr_dossiers)
  cl   the bill's subjects, authors and initiative (cl_bills); for a Cámara
       vote on a numbered resolution, its materia, status and authors
       (cl_resolutions, matched by number within the vote's legislative
       period; 23 October 2026: RIS-IT Support / Cámara Unidad de Informática replies)
  sv   the committee and its result (sv_dictamenes)
  eu   nothing new offline: the EP's amendment texts arrive through
       src/amendtext_eu.py (jobs/eu-weekly.sh, from 24 October 2026), and
       are shown as amendment text when they do

A line is shown only when it adds something the wording and subject do not
already say (`_new`), so a vote whose record was already complete is not
offered again for nothing.

OFFERED AGAIN. src/vote_verdicts.inputs_hash takes `ctx['hash']` (the new
lines, not the effect sentence, which is derived from the wording) under its
own key, and only when there is one: a vote with nothing new keeps its
fingerprint and is not offered again; an UNCLEAR whose record gained a
summary, a title or a text is (`reoffer`, 'inputs'), and a YES or NO given
with no text is offered again only when text arrives, as before.
"""

from __future__ import annotations

import json
import re
import sqlite3

LINE_CHARS = 600
SUMMARY_CHARS = 900


def clean(text):
    return " ".join(str(text or "").split())


def clip(text, n):
    text = clean(text)
    return text if len(text) <= n else text[:n - 1].rstrip() + "…"


def fold(text):
    import unicodedata
    t = unicodedata.normalize("NFKD", str(text or "").lower())
    return " ".join("".join(c for c in t if not unicodedata.combining(c)).split())


def _one(conn, sql, params=()):
    try:
        cur = conn.execute(sql, params)
        row = cur.fetchone()
        if row is None:
            return None
        return dict(zip([d[0] for d in cur.description], tuple(row)))
    except sqlite3.OperationalError:
        return None


def _all(conn, sql, params=()):
    try:
        cur = conn.execute(sql, params)
        names = [d[0] for d in cur.description]
        return [dict(zip(names, tuple(r))) for r in cur.fetchall()]
    except sqlite3.OperationalError:
        return []


def _json_list(raw):
    if isinstance(raw, (list, tuple)):
        return [str(x) for x in raw if x]
    try:
        got = json.loads(raw or "[]")
    except (TypeError, ValueError):
        return [str(raw)] if raw else []
    if isinstance(got, list):
        return [str(x) for x in got if x]
    return [str(got)] if got else []


# --- the amendment-text key -------------------------------------------------------------

def text_key(cc, row):
    """The key the vote's amendment or motion text is cached under in
    amendment_text: the zaak number for the Tweede Kamer (src/amendtext_nl.py
    caches per zaak, since one text is voted on by several besluiten), the
    division key everywhere else."""
    if cc == "nl" and row.get("zaak_nummer"):
        return str(row["zaak_nummer"])
    return str(row["key"])


# --- what the store holds about the bill or motion --------------------------------------
#
# Each reader returns ([(label, text, core)], mover). A CORE line says what
# the bill or motion is or does (a title, a summary, a description, a
# reservation's text): it is shown and fingerprinted. A META line (a
# procedure, a policy area, a kind of business, an author) is shown only:
# it helps the judge read the record but does not by itself make a vote
# worth offering again.

def _new(seen, text):
    """True when `text` says something the wording and subject do not."""
    t = fold(text)
    if len(t) < 8 or t in seen or t[:120] in seen:
        return False
    # The same title worded a little differently ("Sprawozdanie Komisji o
    # rządowym projekcie ustawy ..." against "Rządowy projekt ustawy ..."):
    # at least four in five of its words already in the record says nothing new.
    words = set(re.findall(r"\w{4,}", t))
    have = set(re.findall(r"\w{4,}", seen))
    return not words or len(words - have) > len(words) / 5.0


def _nl(conn, row):
    z = _one(conn, "SELECT soort, titel, onderwerp, kabinetsappreciatie FROM nl_zaken WHERE zaak_nummer = ?",
             (row.get("zaak_nummer"),)) if row.get("zaak_nummer") else None
    if not z:
        return [], None
    out = []
    if z.get("titel"):
        out.append(("title", z["titel"], True))
    k = clean(z.get("kabinetsappreciatie"))
    if k and not re.match(r"(?i)niet beschikbaar|geen", k):
        out.append(("the cabinet's appraisal (kabinetsappreciatie)", k, False))
    m = re.search(r"(?i)van (?:het lid|de leden) (.+?)(?: over | ter | tot |$)", clean(z.get("onderwerp")))
    return out, (m.group(1).strip() if m else None)


def _us(conn, row):
    out, mover = [], None
    d = _one(conn, "SELECT amendment_author FROM us_divisions WHERE division_key = ?", (row["key"],))
    if d and d.get("amendment_author"):
        mover = clean(d["amendment_author"])
    if row.get("bill_key"):
        b = _one(conn, "SELECT title, policy_area, summary FROM us_bills WHERE bill_key = ?", (row["bill_key"],))
        if b:
            if b.get("title"):
                out.append(("bill {0}".format(row["bill_key"]), b["title"], True))
            if b.get("policy_area"):
                out.append(("policy area", b["policy_area"], False))
            if b.get("summary"):
                out.append(("the bill's summary (Congressional Research Service)", b["summary"], True))
    return out, mover


def _pl(conn, row):
    out = []
    d = _one(conn, "SELECT description FROM pl_divisions WHERE division_key = ?", (row["key"],))
    if d and d.get("description"):
        out.append(("the vote's description", d["description"],
                    not re.match(r"(?i)\s*wniosek z druku", clean(d["description"]))))
    for k in _json_list(row.get("process_keys"))[:2]:
        p = _one(conn, "SELECT title, description, document_type FROM pl_processes WHERE process_key = ?", (k,))
        if not p:
            continue
        if p.get("title"):
            out.append(("bill {0}{1}".format(k, " ({0})".format(clean(p["document_type"]))
                                             if p.get("document_type") else ""), p["title"], True))
        if p.get("description"):
            out.append(("what the bill does (the Sejm's summary)", p["description"], True))
    return out, None


def _at(conn, row):
    if not row.get("item_key"):
        return [], None
    i = _one(conn, "SELECT art_long, title, description, vote_text, klubs FROM at_items WHERE item_key = ?",
             (row["item_key"],))
    if not i:
        return [], None
    out = []
    if i.get("title"):
        out.append(("item {0}{1}".format(row["item_key"], " ({0})".format(clean(i["art_long"]))
                                         if i.get("art_long") else ""), i["title"], True))
    elif i.get("art_long"):
        out.append(("item {0}".format(row["item_key"]), i["art_long"], False))
    desc = clean(i.get("description"))
    if desc:
        # "Antrag der Abgeordneten X, Kolleginnen und Kollegen betreffend <the
        # title>" names the movers, not what it does: meta unless it is longer.
        out.append(("what it does (the Parliament's description)", desc,
                    len(desc) > len(clean(i.get("title"))) + 150))
    if i.get("vote_text"):
        out.append(("the Parliament's note on the vote", i["vote_text"], True))
    m = re.search(r"der Abgeordneten (.+?)(?:,? Kolleginnen| betreffend|$)", desc)
    return out, (m.group(1).strip() if m else (", ".join(_json_list(i.get("klubs"))[:4]) or None))


def _au(conn, row):
    out = []
    for b in _json_list(row.get("bill_ids"))[:3]:
        got = _one(conn, "SELECT title FROM au_bills WHERE bill_id = ?", (b,))
        if got and got.get("title"):
            out.append(("bill {0}".format(b), got["title"], True))
    return out, None


def _ie(conn, row):
    if not row.get("bill_key"):
        return [], None
    b = _one(conn, "SELECT title, long_title, source FROM ie_bills WHERE bill_key = ?", (row["bill_key"],))
    out = []
    if b:
        if b.get("title"):
            out.append(("bill{0}".format(" ({0} bill)".format(b["source"]) if b.get("source") else ""),
                        b["title"], True))
        if b.get("long_title"):
            out.append(("the bill's long title", b["long_title"], True))
    return out, None


def _es(conn, row):
    if not row.get("initiative_key"):
        return [], None
    i = _one(conn, "SELECT tipo, objeto, autor FROM es_initiatives WHERE initiative_key = ?",
             (row["initiative_key"],))
    if not i or not i.get("objeto"):
        return [], None
    return ([("the initiative ({0})".format(clean(i.get("tipo")) or row["initiative_key"]), i["objeto"], True)],
            clean(i.get("autor")) or None)


def _mx(conn, row):
    out = []
    keys = _json_list(row.get("ini_keys"))
    for k in keys[:3]:
        i = _one(conn, "SELECT title, presenter, party FROM mx_iniciativas WHERE ini_key = ?", (k,))
        if i and i.get("title"):
            who = ", ".join(x for x in (clean(i.get("presenter")), clean(i.get("party"))) if x)
            out.append(("iniciativa {0}{1}".format(k, " ({0})".format(who) if who else ""), i["title"], True))
    if len(keys) > 3:
        out.append(("and", "{0} more iniciativas reported together".format(len(keys) - 3), False))
    for r in _all(conn, "SELECT presenter, party, fate, text FROM mx_reservas WHERE division_key = ? "
                        "ORDER BY seq", (row["key"],))[:4]:
        if r.get("text"):
            out.append(("reservation by {0}{1}{2}".format(
                clean(r.get("presenter")) or "a deputy", " ({0})".format(r["party"]) if r.get("party") else "",
                ", " + clean(r["fate"]) if r.get("fate") else ""), clip(r["text"], 400), True))
    return out, None


def _gt(conn, row):
    if not row.get("iniciativa"):
        return [], None
    i = _one(conn, "SELECT resumen FROM gt_initiatives WHERE numero = ?", (str(row["iniciativa"]),))
    return ([("iniciativa {0}".format(row["iniciativa"]), i["resumen"], True)]
            if i and i.get("resumen") else []), None


def _sk(conn, row):
    m = re.search(r"(?i)posl\.\s*([^,\-–]+?)(?:,|\s+-|\s+–|$)", clean(row.get("question")))
    mover = m.group(1).strip() if m else None
    if not row.get("bill_key"):
        return [], mover
    b = _one(conn, "SELECT type_name, title, doc_excerpt FROM sk_bills WHERE bill_key = ?", (row["bill_key"],))
    out = []
    if b:
        if b.get("title"):
            out.append(("print {0}{1}".format(row["bill_key"], " ({0})".format(clean(b["type_name"]))
                                              if b.get("type_name") else ""), b["title"], True))
        if b.get("doc_excerpt"):
            # Meta: the excerpt the collector kept is the passage its terms
            # matched, often a footnote citing a law, not what the bill does.
            out.append(("from the print's documents (an excerpt)", clip(b["doc_excerpt"], 500), False))
    return out, mover


def _ch(conn, row):
    if not row.get("business_id"):
        return [], None
    b = _one(conn, "SELECT short_number, business_type, title_de, title_fr, submitted_by FROM ch_businesses "
                   "WHERE business_id = ?", (row["business_id"],))
    if not b:
        return [], None
    out = []
    if b.get("title_de"):
        out.append(("business {0}{1}".format(clean(b.get("short_number")) or row["business_id"],
                                             " ({0})".format(clean(b["business_type"]))
                                             if b.get("business_type") else ""), b["title_de"], True))
    if b.get("title_fr"):
        out.append(("in French", b["title_fr"], False))
    return out, clean(b.get("submitted_by")) or None


def _it(conn, row):
    if not row.get("bill_key"):
        return [], None
    b = _one(conn, "SELECT title, short_title, nature, initiative FROM it_bills WHERE bill_key = ?",
             (row["bill_key"],))
    out = []
    if b:
        if b.get("title"):
            out.append(("bill {0}".format(row["bill_key"]), b["title"], True))
        if b.get("short_title"):
            out.append(("short title", b["short_title"], True))
        if b.get("nature") or b.get("initiative"):
            out.append(("kind of bill", ", ".join(clean(x) for x in (b.get("nature"), b.get("initiative")) if x),
                        False))
    return out, None


def _fr(conn, row):
    m = re.search(r"\bde (M\.|Mme) (.+?) (?:et les|à l|a l|au |aux |apr[eè]s)", clean(row.get("question")))
    mover = "{0} {1}".format(m.group(1), m.group(2)) if m else None
    if not row.get("dossier_ref"):
        return [], mover
    d = _one(conn, "SELECT title, procedure, initiator FROM fr_dossiers WHERE dossier_ref = ?", (row["dossier_ref"],))
    out = []
    if d:
        if d.get("title"):
            out.append(("dossier", d["title"], True))
        if d.get("procedure"):
            out.append(("procedure", d["procedure"], False))
        if d.get("initiator"):
            out.append(("tabled by", d["initiator"], False))
    return out, mover


def _cl_resolution(conn, row):
    """A Cámara vote on "Proyecto de Resolución N° 76": the resolution of that
    number IN THE PERIOD of the vote's date (numbers restart each period),
    from cl_resolutions (tools/cl_resolutions.py, the Cámara's Open Data;
    23 October 2026: RIS-IT Support / Cámara Unidad de Informática replies)."""
    from src import cl_store
    if row.get("chamber") not in (None, "camara"):
        return [], None
    key = cl_store.resolution_key(row.get("date"), row.get("question"))
    if not key:
        return [], None
    r = _one(conn, "SELECT number, period, status, materia, authors FROM cl_resolutions WHERE res_key = ?", (key,))
    if not r or not r.get("materia"):
        return [], None
    out = [("resolución N° {0} ({1})".format(r["number"], r["period"]), r["materia"], True)]
    if r.get("status"):
        out.append(("the resolution's status", r["status"], False))
    names = []
    for a in json.loads(r.get("authors") or "[]") if r.get("authors") else []:
        if isinstance(a, dict) and a.get("name"):
            names.append(a["name"])
    return out, ", ".join(names[:4]) + (" and {0} more".format(len(names) - 4) if len(names) > 4 else "") or None


def _cl(conn, row):
    if not row.get("boletin"):
        return _cl_resolution(conn, row)
    b = _one(conn, "SELECT title, subjects, authors, initiative FROM cl_bills WHERE boletin = ?", (row["boletin"],))
    if not b:
        return [], None
    out = []
    if b.get("title"):
        out.append(("boletín {0}".format(row["boletin"]), b["title"], True))
    if b.get("subjects"):
        out.append(("subjects", ", ".join(_json_list(b["subjects"])[:8]) or b["subjects"], False))
    if b.get("initiative"):
        out.append(("initiative", b["initiative"], False))
    return out, ", ".join(_json_list(b.get("authors"))[:4]) or None


def _sv(conn, row):
    if not row.get("item_key"):
        return [], None
    d = _one(conn, "SELECT comision, resultado, extracto FROM sv_dictamenes WHERE dictamen_key = ?",
             (row["item_key"],))
    out = []
    if d:
        if d.get("comision"):
            out.append(("committee", "{0}{1}".format(clean(d["comision"]), ", report " + clean(d["resultado"])
                                                     if d.get("resultado") else ""), False))
        if d.get("extracto"):
            out.append(("the report's extract", d["extracto"], True))
    return out, None


READERS = {"nl": _nl, "us": _us, "pl": _pl, "at": _at, "au": _au, "ie": _ie, "es": _es, "mx": _mx,
           "gt": _gt, "sk": _sk, "ch": _ch, "it": _it, "fr": _fr, "cl": _cl, "sv": _sv}
SOURCES = {"nl": "nl_zaken", "us": "us_bills, us_divisions", "pl": "pl_processes, pl_divisions",
           "at": "at_items", "au": "au_bills", "ie": "ie_bills", "es": "es_initiatives",
           "mx": "mx_iniciativas, mx_reservas", "gt": "gt_initiatives", "sk": "sk_bills",
           "ch": "ch_businesses", "it": "it_bills", "fr": "fr_dossiers", "cl": "cl_bills, cl_resolutions",
           "sv": "sv_dictamenes"}


def context(conn, cc, row):
    """{'lines': [(label, text)], 'hash': [[label, text]] (the CORE lines; [] when
    only meta is new), 'mover': str|None, 'source': tables} for one vote, or
    None when the store holds nothing the wording and subject do not already
    say."""
    fn = READERS.get(cc)
    if fn is None or conn is None:
        return None
    try:
        got, mover = fn(conn, row)
    except Exception:            # a store without a column is a gap, not a lost queue
        return None
    seen = fold(" ".join(str(row.get(k) or "") for k in ("question", "subject")))
    lines, core = [], []
    for label, text, is_core in got:
        text = clip(text, SUMMARY_CHARS)
        if text and _new(seen, text):
            lines.append((label, text))
            if is_core:
                core.append([label, text])
            seen += " " + fold(text)
    if not lines and not mover:
        return None
    return {"lines": lines, "hash": core, "mover": mover, "source": SOURCES.get(cc)}


# --- the vote's effect, said explicitly ---------------------------------------------------

def _what(row, ctx):
    """How the effect sentence names the text voted on."""
    for label, text in (ctx or {}).get("lines") or []:
        if label.startswith(("bill", "print", "iniciativa", "boletín", "resolución", "item", "the initiative", "business",
                             "dossier", "title")):
            return "“{0}”".format(clip(text, 140))
    subject = clean(row.get("subject"))
    if subject and len(subject) > 12 and fold(subject) not in ("bills", "documents", "motions"):
        return "“{0}”".format(clip(subject, 140))
    return "the text named in the wording"


def _part(row):
    """'amendment 23', 'point 14', 'article 9' ... from the wording, or None."""
    q = fold(row.get("question"))[:600]
    for pat, word in ((r"\b(?:am|amendment|amendement|emendamento|enmienda|poprawk[ai]|poprawki)\.?\s*(?:n[°o.]?\s*)?"
                       r"(\d[\w./-]*)", "amendment"),
                      (r"\bpunto\s+(\d+)", "point"), (r"\bbody?\s+(\d[\d ,a-z]*?)(?:\.|$| -)", "point(s)"),
                      (r"\b(?:article|articolo|articulo|artículo|art)\.?\s+(\d+\w*)", "article")):
        m = re.search(pat, q)
        if m:
            return "{0} {1}".format(word, m.group(1).strip(" ,"))
    return None


def effect(src, row, kind, ctx=None):
    """One sentence saying what each lobby did, in the form the judge is
    asked to apply: 'A YES (For) vote adopts amendment 4 to "..."; a NO
    (Against) vote leaves the text as it stood.' Derived from the vote's kind
    (src/vote_verdicts.kind_of) and its wording; it adds no information the
    record does not hold, so it is not part of the fingerprint."""
    yes, no = src.labels
    what = _what(row, ctx)
    mover = (ctx or {}).get("mover")
    by = " (moved by {0})".format(clip(mover, 80)) if mover else ""
    part = _part(row)
    if kind == "final":
        return ("A YES ({0}) vote passes or adopts {1} as a whole{2}; a NO ({3}) vote rejects it."
                .format(yes, what, by, no))
    if kind in ("reject", "inverted"):
        return ("A YES ({0}) vote REJECTS {1} (a motion to reject, or a vote whose Yes rejects); a NO ({2}) "
                "vote keeps it going. The sides are swapped against the text.".format(yes, what, no))
    if kind == "withdraw":
        return ("A YES ({0}) vote withdraws {1}; a NO ({2}) vote keeps it. The sides are swapped against "
                "the text.".format(yes, what, no))
    if kind == "restore":
        return "A YES ({0}) vote restores {1}; a NO ({2}) vote leaves it out.".format(yes, what, no)
    if kind == "amendment":
        return ("A YES ({0}) vote adopts {1}{2} to {3}, changing the text as the amendment or motion text "
                "says; a NO ({4}) vote leaves the text as it stood. Judge the CHANGE, not the bill."
                .format(yes, part or "the amendment, article or point put", by, what, no))
    return ("A YES ({0}) vote agrees to what the wording puts{1}, on {2}; a NO ({3}) vote refuses it. The "
            "record does not name the kind of vote: read the wording.".format(yes, by, what, no))
