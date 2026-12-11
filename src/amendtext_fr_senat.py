"""France's Senat: the amendment a scrutin numbers (11 December 2026).

src/amendtext_fr.py is the reader; this is the Senat's half. The Senat's own
page for a scrutin links each amendment put to that vote, so nothing is
matched by guess:

    https://www.senat.fr/scrutin-public/2025/scr2025-96.html
      -> https://www.senat.fr/amendements/2025-2026/138/Amdt_II-559.html

and the amendment's page marks its parts with comments (debut_dispositif,
debut_objet, ...). The number the title names first is the one read, as for
the Assemblee: "les amendements identiques" share its text.
"""

from __future__ import annotations

import html
import re

from src import amendtext

SCRUTIN = "https://www.senat.fr/scrutin-public/{0}/scr{0}-{1}.html"
FEED = "fr-senat-amendment-text"
PURPOSE_OBJET = 400          # characters of the "Objet" the gate reads
PURPOSE_DISPOSITIF = 250

_KEY = re.compile(r"^senat-(\d{4})-(\d+)$")
_NUM = re.compile(r"^(?:sur\s+)?(?:l'|le\s+|les\s+)(?P<kind>sous-amendements?|amendements?)(?:\s+identiques?)?"
                  r"(?:\s+de\s+suppression)?,?\s*n[°o]s?\s*(?P<num>(?:[A-Z]+-)?\d+)\b", re.I)
_LINK = re.compile(r'href="(?P<url>(?:https://www\.senat\.fr)?/amendements/[^"]+/Amdt_(?P<num>[^"/]+)\.html)"')


def refs_of(title):
    """['amendement II-559'] from a Senat scrutin's title, or []."""
    m = _NUM.match(" ".join((title or "").replace("’", "'").split()))
    if not m:
        return []
    kind = "sous-amendement" if m.group("kind").lower().startswith("sous") else "amendement"
    return ["{0} {1}".format(kind, m.group("num").upper())]


def links(page, num):
    """The distinct amendment pages a scrutin's page links under this number."""
    out = []
    for m in _LINK.finditer(page):
        url = m.group("url")
        url = url if url.startswith("http") else "https://www.senat.fr" + url
        if m.group("num").upper() == num and url not in out:
            out.append(url)
    return out


def plain(raw):
    text = re.sub(r"(?i)<(?:/p|/div|/tr|br\s*/?|/li)>", "\n", raw or "")
    text = html.unescape(re.sub(r"<[^>]+>", " ", text)).replace("\xa0", " ")
    return "\n".join(x for x in (" ".join(line.split()) for line in text.split("\n")) if x)


def part(page, name):
    m = re.search(r"<!--\s*debut_{0}\s*-->(.*?)<!--\s*fin_{0}\s*-->".format(name), page, re.S)
    return plain(m.group(1)) if m else ""


def parse(page):
    """{'number', 'authors', 'article', 'dispositif', 'objet'} of an amendment's page."""
    m = re.search(r"<strong>\s*N°\s*(?:&nbsp;)?\s*([A-Z]*-?\d+)", page)
    return {"number": m.group(1) if m else None, "authors": part(page, "signataires"),
            "article": part(page, "subdivision"), "dispositif": part(page, "dispositif"),
            "objet": part(page, "objet")}


def fetch(client, row, refs, opening):
    m = _KEY.match(str(row.get("key") or ""))
    if not m:
        return amendtext.unreadable(refs, "not a Senat scrutin's key")
    kind, num = refs[0].split(" ", 1)
    try:
        found = links(client.get_text(SCRUTIN.format(*m.groups()), FEED,
                                      "scrutin-{0}-{1}".format(*m.groups())), num)
        if len(found) != 1:
            return amendtext.unreadable(refs, "the scrutin's page links {0} amendment(s) n° {1}".format(
                len(found), num))
        got = parse(client.get_text(found[0], FEED, "amdt-{0}-{1}-{2}".format(*m.groups(), num)))
    except Exception as exc:                            # noqa: BLE001 - fail loud
        return amendtext.unreadable(refs, str(exc)[:140])
    if got["number"] != num or not (got["dispositif"] or got["objet"]):
        return amendtext.unreadable(refs, "the page for n° {0} reads as n° {1}{2}".format(
            num, got["number"], "" if got["dispositif"] or got["objet"] else ", with no text"))
    purpose = " ".join(x for x in (opening(got["objet"], PURPOSE_OBJET),
                                   opening(got["dispositif"], PURPOSE_DISPOSITIF)) if x)
    text = "{0}\n{1}\nObjet: {2}".format(got["article"], got["dispositif"], got["objet"]).strip()
    sid = re.sub(r"^.*/amendements/(.*)\.html$", r"\1", found[0])
    return amendtext.Lookup("ok", refs=refs + [sid], texts=[amendtext.entry(
        "{0} n° {1}".format(kind, num), kind, sid, found[0], purpose, text)])
