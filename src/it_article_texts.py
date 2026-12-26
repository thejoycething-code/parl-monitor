"""The articles of the bills that Italian votes name (25 December 2026).

THE GAP. 862 Italian votes on our ground were judged UNCLEAR because the
record named an article and nothing else: "Articolo 5 - Votazione Articolo 5
DDL n. 2657", or an amendment that "deletes letter b of comma 1 of article
2". The amendment texts are stored (src/amendtext_it.py, src/it_amendments.py);
the article they change, or the article put to the vote, was not.

THE SOURCE. The Senate publishes every print of every bill it examines in
Akoma Ntoso, in its own repository on GitHub (SenatoDellaRepubblica/
AkomaNtosoBulkData, the one tools/it_senato_amendments.py reads; a documented
machine endpoint, no bot check). An act's folder (Leg18/Atto00051600) holds
ddlpres (the bill as presented: for a bill coming from the Camera, the text
the Camera approved), ddlcomm (the committee's text, for the Assembly) and
ddlmess (the text the Senate approved and sent on), each with <article>
elements. The Camera's own prints are not used: dati.camera.it's SPARQL
answered 503 on 25 December 2026 and its pages are not a machine source.

WHICH PRINT. A bill's stages share the Senate's idDdl (it_bills.id_ddl; the
Camera stage C.1455 and the Senate stage S.1200 are both 47156). For a vote:

  * in the Senate on act S.N: the committee's text if its print carries the
    articles, else the text as approved (ddlmess), else, only when the
    committee printed no text at all, the bill as presented;
  * in the Camera: the Senate's print of the same bill. When the Senate
    stage came after the Camera's, its ddlpres is the text the Camera
    approved; when it came before, its ddlmess is the text the Camera
    received. A bill that never reached the Senate has no print here.

The label says which print it is, so the judge knows it read a near text,
not the exact one put. An article is found by its number ("5", "7-bis");
a print without that number is a gap, never another article.
"""

from __future__ import annotations

import re
import xml.etree.ElementTree as ET

from src import it_amendments as ia

TEXT_CHARS = 6000          # one article's text, at most, as stored
JUDGE_CHARS = 3000         # as the judge is shown it

_LATIN = r"(?:bis|ter|quater|quinquies|sexies|septies|octies|novies|nonies|decies|undecies|duodecies|terdecies)"
# "Articolo 5", "ARTICOLO 12 - Votazione ...", "T.U. Pdl 1142-A - articolo 3",
# "mantenimento art. 5"; never "art. agg." (an article-adding amendment) or
# "articolo prem." (the premise).
_ARTICLE = re.compile(r"(?:^|[\s\-–(])(?:articolo|art\.)\s*(\d+(?:\s*-\s*" + _LATIN + r")?)\b(?!\s*\.\d)", re.I)
# "em. 2.100", "Emendamento 7-bis.1", "Ddl 1540-A – em. 2.100 - em. 4..."
_AMEND = re.compile(r"\b(?:em\.|emm\.|emendamento|subemendamento)\s*(\d+(?:-" + _LATIN + r")?)\.\d", re.I)


def norm_article(num):
    """'7 - bis' -> '7-bis'; '5.' -> '5'."""
    s = re.sub(r"\s+", "", str(num or "")).lower().strip(".")
    s = re.sub(r"^art(?:icolo|\.)?", "", s)
    return s or None


def article_named(title):
    """(article, 'article' | 'amendment') the vote's title names, or None.
    An article vote names it; an amendment numbered N.x amends article N."""
    t = title or ""
    m = _ARTICLE.search(t)      # "art. agg." and "articolo prem." have no number after them
    if m:
        return norm_article(m.group(1)), "article"
    m = _AMEND.search(t)
    if m:
        return norm_article(m.group(1)), "amendment"
    return None


def parse_articles(raw):
    """[(article, heading, text)] of an Akoma Ntoso bill print, in order;
    [] when the print carries no <article> elements."""
    try:
        root = ET.fromstring(raw if isinstance(raw, (bytes, bytearray)) else raw.encode("utf-8"))
    except ET.ParseError:
        return []
    out = []
    for el in root.iter():
        if ia._local(el.tag) != "article":
            continue
        num = heading = None
        for ch in el:
            name = ia._local(ch.tag)
            if name == "num" and num is None:
                num = ia._text_of(ch)
            elif name == "heading" and heading is None:
                heading = ia._text_of(ch).strip("() ")
        if not num:
            continue
        paras = []
        for ch in el:
            if ia._local(ch.tag) in ("num", "heading"):
                continue
            txt = ia._text_of(ch)
            if txt:
                paras.append(txt)
        out.append((norm_article(num), heading or None, "\n".join(paras)[:TEXT_CHARS]))
    return out


PRINTS = ("ddlcomm", "ddlmess", "ddlpres")

# A bill converting a decree-law has two articles of its own ("Il
# decreto-legge 14 agosto 2013, n. 93, ... è convertito in legge"); the
# amendments and votes name the DECREE's articles ("em. 4.1"), whose text the
# presented print carries in its annex as plain paragraphs ("Articolo 4.
# (Tutela per gli stranieri vittime di violenza domestica) 1. ..."). Stored
# as print kind "decree" (26 December 2026).
_CONVERTS = re.compile(r"decreto-legge\s+\d{1,2}\s+\w+\s+\d{4},\s*n\.\s*\d+.{0,600}?convertito\s+in\s+legge", re.I | re.S)
# a decree article's heading: "Articolo 4. (Tutela per ...)" -- capital A, a
# full stop and its title, so "articolo 572 del codice penale" in the text is not one
_DECREE_ART = re.compile(r"\bArticolo\s+(\d{1,3}(?:-\s?(?:bis|ter|quater|quinquies|sexies|septies|octies|novies|decies))?)\.\s*"
                         r"\(([^)]{3,200})\)\s*")


def converts_decree(text):
    """True when a bill's article text converts a decree-law."""
    return bool(_CONVERTS.search(" ".join(str(text or "").split())))


def parse_decree(raw):
    """[(article, heading, text)] of the decree-law in a conversion bill's
    annex, or []. The annex may print the decree twice (a report, then the
    text): for each article the longest block is kept."""
    t = raw.decode("utf-8", "replace") if isinstance(raw, (bytes, bytearray)) else str(raw or "")
    i = t.find("<an:attachments")
    if i < 0:
        return []
    plain = " ".join(re.sub(r"<[^>]+>", " ", t[i:]).split())
    heads = list(_DECREE_ART.finditer(plain))
    best = {}
    for n, m in enumerate(heads):
        end = heads[n + 1].start() if n + 1 < len(heads) else len(plain)
        body = plain[m.end():end].strip()
        # a heading printed twice: "Articolo 1. (Norme ...) (Norme ...) 1. ..."
        if m.group(2):
            body = re.sub(r"^\(\s*" + re.escape(m.group(2).strip()) + r"\s*\)\s*", "", body)
        num = norm_article(m.group(1))
        if len(body) > len(best.get(num, (None, ""))[1]):
            best[num] = ((m.group(2) or "").strip() or None, body)
    order = []
    for m in heads:
        num = norm_article(m.group(1))
        if num not in order:
            order.append(num)
    return [(num, best[num][0], best[num][1][:TEXT_CHARS]) for num in order if len(best[num][1]) >= 40]

_JOINT = re.compile(r"/Ddl/[\d-]+/(\d+)\s*,")


def lead_act(raw, leg):
    """'18/S.1200' when a committee print is the joint text of several bills
    (FRBRthis ".../Ddl/2019-07-11/1200, 174, 229 ... e 662-A/bis/main"), else
    None. The Assembly votes the joint text; when the committee's print
    carries no articles, the lead bill's text as approved is read
    (25 December 2026: 118 votes on S.174, absorbed into S.1200)."""
    try:
        text = raw.decode("utf-8", "replace") if isinstance(raw, (bytes, bytearray)) else str(raw)
    except Exception:                                       # noqa: BLE001
        return None
    m = re.search(r'FRBRthis\s+value="([^"]+)"', text)
    j = _JOINT.search(m.group(1)) if m else None
    return "{0}/S.{1}".format(int(leg), int(j.group(1))) if j else None


def prints_in_tree(data, folder):
    """{print kind: [path in repo]} of an act folder's tree answer, newest file last."""
    out = {}
    for t in data.get("tree") or []:
        path = str(t.get("path", ""))
        if t.get("type") != "blob" or not path.endswith(".xml"):
            continue
        top = path.split("/", 1)[0]
        if top in PRINTS:
            out.setdefault(top, []).append("{0}/{1}".format(folder, path))
    for k in out:
        out[k].sort()
    return out


def choose_print(chamber, available, senate_after_camera=None):
    """The print kind to read for a vote, from the kinds whose newest file
    carries articles ({kind: True/False}: False = printed, but no articles).
    None when no print fits (module docstring, WHICH PRINT)."""
    has = {k for k, v in available.items() if v}
    if chamber == "senato":
        if "ddlcomm" in has:
            return "ddlcomm"
        if "ddlmess" in has:
            return "ddlmess"
        if "ddlcomm" not in available and "ddlpres" in has:
            return "ddlpres"
        return None
    # the Camera
    if senate_after_camera is True:
        return "ddlpres" if "ddlpres" in has else None
    if senate_after_camera is False:
        return "ddlmess" if "ddlmess" in has else None
    return None


LABELS = {
    ("senato", "ddlcomm"): "the committee's text the Senate debated ({act})",
    ("senato", "ddlmess"): "the text as the Senate approved it ({act})",
    ("senato", "ddlpres"): "the bill as presented to the Senate ({act})",
    ("camera", "ddlpres"): "the text as the Camera approved it (the Senate's print, {act})",
    ("camera", "ddlmess"): "the text the Senate sent to the Camera ({act})",
    ("camera", "camera_comm"): "the committee's text the Camera debated ({act}, the Camera's print)",
    ("senato", "decree"): "the decree-law as issued, from the annex of the conversion bill ({act})",
    ("camera", "decree"): "the decree-law as issued, from the annex of the conversion bill ({act})",
}


def label(chamber, kind, act, article, heading, how, joint_of=None):
    what = "Article {0}".format(article) + (" ({0})".format(heading) if heading else "")
    lead = "the article this amendment changes, " if how == "amendment" else ""
    where = "{0}, the joint text with {1}".format(act, joint_of) if joint_of else act
    return "{0}{1}, from {2}".format(lead, what, LABELS[(chamber, kind)].format(act=where))


def chamber_of(division_key):
    return "senato" if str(division_key).startswith("senato") else "camera"


def texts_for(conn, division_key, chars=JUDGE_CHARS):
    """'label: text' for the judge, or None (src/vote_verdicts.amendment_texts)."""
    try:
        row = conn.execute(
            "SELECT v.label, a.text FROM it_article_votes v JOIN it_bill_articles a "
            "ON a.act = v.act AND a.print_kind = v.print_kind AND a.article = v.article "
            "WHERE v.division_key = ? AND v.status = 'linked'", (str(division_key),)).fetchone()
    except Exception:                                       # noqa: BLE001 - pre-migration store
        return None
    if not row or not row[1]:
        return None
    body = " ".join(str(row[1]).split())
    if len(body) > chars:
        body = body[:chars].rsplit(" ", 1)[0] + " ..."
    return "{0}: {1}".format(row[0], body)
