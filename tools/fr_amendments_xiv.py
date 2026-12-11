#!/usr/bin/env python3
"""France's 14th legislature (2012-17): its amendments, in the shape the later
legislatures' archives have, so src/amendtext_fr.py reads them as it does those
(11 December 2026).

    python3 tools/fr_amendments_xiv.py Amendements_XIV.json.zip \\
        Dossiers_Legislatifs_XIV.json.zip ~/runner/cache/fr-amendments/an14.zip

The Assemblee publishes that legislature's 167,420 amendments as one JSON
document of 677 MB, with no dossier on them; its bill file says which dossier
each text belongs to. This writes one small JSON a seance amendment, at
json/<dossier>/<text>/<uid>.json. By hand, once, offline: both files are final
(repository/14/loi/amendements_legis_XIV and dossiers_legislatifs). An
amendment whose text no dossier names is written under 'none', where only a
vote with no dossier of its own looks."""

import json
import os
import re
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import amendtext_fr  # noqa: E402

SEANCE = amendtext_fr.SEANCES[14]
_UID = re.compile(r"^AMANR5L14(?:PO|SEA)\d+(B\w+?P\d+D\d+N)\d+$")


def load(path):
    with zipfile.ZipFile(path) as z:
        return json.load(z.open(z.infolist()[0]))


def listed(x):
    return x if isinstance(x, list) else [] if x is None else [x]


def dossiers(doc):
    """{text uid: dossier uid} from the bill file."""
    texts = listed((doc["export"].get("textesLegislatifs") or {}).get("document"))
    return {t["uid"]: t["dossierRef"] for t in texts
            if isinstance(t.get("dossierRef"), str)}


def amendments(doc):
    for text in listed(doc["textesEtAmendements"]["texteleg"]):
        for a in listed((text.get("amendements") or {}).get("amendement")):
            yield a


def member(a, dossier_of):
    """(member name, the amendment as the later archives hold it), or None when
    it is not the seance's."""
    ident = a.get("identifiant") or {}
    saisine = ident.get("saisine") or {}
    uid = _UID.match(a.get("uid") or "")
    num = str(ident.get("numero") or "")
    if saisine.get("organeExamen") != SEANCE or not uid or not num.isdigit():
        return None
    text = saisine.get("refTexteLegislatif") or ""
    sort = a.get("sort") if isinstance(a.get("sort"), dict) else {}
    corps = a.get("corps") or {}
    name = "json/{0}/{1}/AMANR5L14{2}{3}{4}.json".format(
        dossier_of.get(text) or "none", text, SEANCE, uid.group(1), num)
    return name, {"amendement": {
        "uid": a["uid"],
        "identification": {"numeroLong": num},
        "texteLegislatifRef": text,
        "examenRef": a.get("seanceDiscussion"),
        "cycleDeVie": {"dateSort": sort.get("dateSaisie"), "dateDepot": a.get("dateDepot"),
                       "sort": sort.get("sortEnSeance")},
        "signataires": {"libelle": (a.get("signataires") or {}).get("texteAffichable")},
        "pointeurFragmentTexte": {"division": (a.get("pointeurFragmentTexte") or {}).get("division")},
        "corps": {"contenuAuteur": {"dispositif": corps.get("dispositif"),
                                    "exposeSommaire": corps.get("exposeSommaire")}}}}


def convert(amdt_doc, dossier_doc, out):
    """Write the zip; returns (amendments written, with a dossier)."""
    dossier_of = dossiers(dossier_doc)
    n = known = 0
    seen = set()
    with zipfile.ZipFile(out + ".part", "w", zipfile.ZIP_DEFLATED) as z:
        for a in amendments(amdt_doc):
            got = member(a, dossier_of)
            if not got or got[0] in seen:
                continue
            seen.add(got[0])
            z.writestr(got[0], json.dumps(got[1], ensure_ascii=False))
            n += 1
            known += not got[0].startswith("json/none/")
    os.replace(out + ".part", out)
    return n, known


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) != 3:
        print(__doc__)
        return 2
    n, known = convert(load(argv[0]), load(argv[1]), argv[2])
    print("fr-amendments-xiv: {0} seance amendment(s) written, {1} with their dossier".format(n, known))
    return 0


if __name__ == "__main__":
    sys.exit(main())
