"""The Senato della Repubblica's recorded votes from its own open data on
GitHub (13 December 2026).

dati.senato.it refuses us (docs/italy-scope.md), and the store held no Senate
vote of the 16th or 17th legislature. The Senate's IT service publishes the
same dataset as files: github.com/SenatoDellaRepubblica/OpenData, CC BY 3.0,
one folder per legislature, RDF/XML in zips. A vote there has the same
identifier ('16-860-2') and a senator the same number as on dati.senato.it, so
every key is the one tools/it_rollcalls.py writes.

Pure reading: nothing here fetches or stores (tools/it_senato_dump.py does).
The rows returned are shaped like the SPARQL answers tools/it_rollcalls.py
parses, so its parsers and its store functions do the rest.

THE FILES are Sesame's flat output: one <rdf:Description> per subject and run
of triples, the same subject in several places, one property a line. They are
read as a stream of those blocks (the 17th's votes are 1.3 GB unzipped).

TESEO, the Senate's subject thesaurus, is in the files as numbers only.
config/it-teseo-labels.json names the numbers we could tell; the rest are
left out (its "_about" says how they were told).
"""

from __future__ import annotations

import array
import html
import io
import json
import os
import re
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TESEO = os.path.join(ROOT, "config", "it-teseo-labels.json")
REPO = "SenatoDellaRepubblica/OpenData"
# The repository's last commit, of 8 May 2024: the files never change under us.
COMMIT = "1d7714d13bed935c7c90c03d6fbdf2b2b7602498"
URL = "https://raw.githubusercontent.com/" + REPO + "/" + COMMIT + "/Leg{0}/dump-{1}-{0}.zip"
PARTS = ("sedute", "composizione", "ddl", "oggetti_trattazione", "votazioni")

_ABOUT = re.compile(r'rdf:(?:about|nodeID)="([^"]*)"')
_PROP = re.compile(r'<([\w:.-]+)(?: xmlns="[^"]*")?(?: rdf:(?:resource|nodeID)="([^"]*)"\s*/>'
                   r'|[^>]*?>(.*?)</\1>)', re.S)

# The lists that say what a senator did (tools/it_rollcalls.SENATE_POSITIONS),
# and the one that says only that they voted: a secret ballot has no other.
LISTS = ("favorevole", "contrario", "astenuto", "presenteNonVotante", "richiedenteNonVotante",
         "inCongedoMissione", "votante")


def blocks(fh):
    """(subject, [(property, value)]) for each <rdf:Description> of one file.
    A resource's or node's value is its whole identifier."""
    held = None
    for line in fh:
        if held is None:
            if line.startswith("<rdf:Description "):
                held = [line]
            continue
        if line.startswith("</rdf:Description>"):
            hit = _ABOUT.search(held[0])
            props = [(name, html.unescape(ref or text or "").strip())
                     for name, ref, text in _PROP.findall("".join(held[1:]))]
            yield (hit.group(1) if hit else ""), props
            held = None
        else:
            held.append(line)


def read_zip(path):
    """The blocks of every RDF file in one zip."""
    with zipfile.ZipFile(path) as z:
        for name in sorted(z.namelist()):
            if name.endswith(".rdf"):
                with z.open(name) as raw:
                    yield from blocks(io.TextIOWrapper(raw, encoding="utf-8", errors="replace"))


def tail(iri):
    return iri.rsplit("/", 1)[-1]


def teseo_labels(path=TESEO):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)["labels"]


def bills(path, leg, labels=None):
    """({uri: reading}, SPARQL-shaped bill rows, SPARQL-shaped subject rows)."""
    labels = teseo_labels() if labels is None else labels
    fields = {"idDdl": "iddl", "titolo": "titolo", "titoloBreve": "breve", "natura": "natura",
              "descrIniziativa": "iniz", "dataPresentazione": "pres", "statoDdl": "stato",
              "dataStatoDdl": "statodata", "numeroLegge": "nlegge", "dataLegge": "dlegge",
              "fase": "fase", "legislatura": "leg"}
    rows, general, owner = {}, {}, {}
    for subject, props in read_zip(path):
        if "/classificazione/" in subject:
            got = dict(props)
            if got.get("livello") == "Generale" and got.get("subject"):
                general[subject] = tail(got["subject"])
        elif "/ddl/" in subject:
            for name, value in props:
                if name == "classificazione":
                    owner.setdefault(subject, []).append(value)
                elif name in fields and value and "://" not in value[:8]:
                    rows.setdefault(subject, {"d": subject}).setdefault(fields[name], value)
    rows = {k: r for k, r in rows.items() if r.get("leg") == str(leg) and r.get("fase") and r.get("titolo")}
    terms = [{"d": uri, "label": labels[general[c]]} for uri in rows for c in owner.get(uri, ())
             if c in general and general[c] in labels]
    return {uri: r["fase"] for uri, r in rows.items()}, list(rows.values()), terms


def names(path):
    """{senator's number: name} from one legislature's composition."""
    return {tail(s): v for s, props in read_zip(path) if "/senatore/" in s
            for n, v in props if n == "label"}


def senators(path, leg, others=None):
    """SPARQL-shaped rows, one per group spell of each senator. A senator of a
    later legislature too is named only in that one's file: `others`."""
    names, joins, spells, groups, titles = {}, {}, {}, {}, {}
    for subject, props in read_zip(path):
        for name, value in props:
            if "/senatore/" in subject:
                if name == "label":
                    names[subject] = value
                elif name == "aderisce":
                    joins.setdefault(subject, []).append(value)
            elif "/gruppo/" in subject and name == "denominazione":
                groups.setdefault(subject, []).append(value)
            elif name in ("gruppo", "legislatura", "inizio", "fine"):
                spells.setdefault(subject, {})[name] = value
            elif name == "titoloBreve":
                titles[subject] = value
    ends = {node: s.get("fine") for node, s in spells.items()}

    def group(uri, day):
        """The group's short name on the day the senator joined, as its
        denominations are dated; the last one when none covers it."""
        dated = sorted((spells.get(n, {}).get("inizio") or "", ends.get(n) or "9999", titles[n])
                       for n in groups.get(uri, ()) if n in titles)
        return next((t for a, b, t in dated if a <= (day or "") <= b), dated[-1][2] if dated else None)
    out = []
    for uri in sorted(joins):
        name = names.get(uri) or (others or {}).get(tail(uri))
        for node in joins[uri]:
            s = spells.get(node) or {}
            if s.get("legislatura") == str(leg) and s.get("gruppo") and name:
                out.append({"s": uri, "name": name, "inizio": s.get("inizio"), "fine": s.get("fine"),
                            "grp": group(s["gruppo"], s.get("inizio"))})
    return out


def sittings(path):
    """{uri: (number, date)} of the Assembly's sittings."""
    out = {}
    for subject, props in read_zip(path):
        if "/sedutaassemblea/" in subject:
            out.setdefault(subject, {}).update(props)
    return {k: (v.get("numeroSeduta"), v.get("dataSeduta")) for k, v in out.items()}


def subjects_of(path):
    """{what was debated: [the acts it relates to]}."""
    out = {}
    for subject, props in read_zip(path):
        acts = [v for n, v in props if n == "relativoA"]
        if acts:
            out.setdefault(subject, []).extend(acts)
    return out


def votes(path):
    """({vote uri: its fields}, {vote uri: {list: senators' numbers}})."""
    meta, lists = {}, {}
    for subject, props in read_zip(path):
        if "/votazione/" not in subject:
            continue
        for name, value in props:
            if name in LISTS:
                who = tail(value)
                if who.isdigit():
                    lists.setdefault(subject, {}).setdefault(name, array.array("I")).append(int(who))
            elif name == "oggetto":
                meta.setdefault(subject, {}).setdefault("oggetto", []).append(value)
            else:
                meta.setdefault(subject, {}).setdefault(name, value)
    return meta, lists


def vote_rows(meta, sitting, acts, readings):
    """SPARQL-shaped rows, one per vote and reading voted on."""
    for uri, m in meta.items():
        _number, date = sitting.get(m.get("seduta"), (None, None))
        row = {"v": uri, "label": m.get("label"), "date": date, "esito": m.get("esito"),
               "fav": m.get("favorevoli"), "con": m.get("contrari"), "ast": m.get("astenuti")}
        fasi = sorted({readings[a] for o in m.get("oggetto", ()) for a in acts.get(o, ()) if a in readings})
        for fase in fasi or [None]:
            yield dict(row, fase=fase)


def secret(m):
    return "segret" in (m.get("tipoVotazione") or "").lower()


def adds_up(m, lists):
    """True when the names listed are as many as the totals printed. A secret
    ballot's names are checked against the number who voted."""
    n = lambda name: len(set(lists.get(name, ())))  # noqa: E731
    total = lambda name: int(m.get(name) or 0)      # noqa: E731
    if secret(m):
        return n("votante") == total("votanti")
    return (n("favorevole") == total("favorevoli") and n("contrario") == total("contrari")
            and n("astenuto") == total("astenuti"))


SHORT_MAX = 12


def short_by(m, lists):
    """How many names an open vote's lists leave out, when that alone is why
    they do not add up: no list longer than its total, at most SHORT_MAX names
    missing. Else 0."""
    if secret(m):
        return 0
    gaps = [int(m.get(total) or 0) - len(set(lists.get(name, ()))) for name, total in
            (("favorevole", "favorevoli"), ("contrario", "contrari"), ("astenuto", "astenuti"))]
    return sum(gaps) if min(gaps) >= 0 and 0 < sum(gaps) <= SHORT_MAX else 0


def position_rows(lists, ballot):
    """SPARQL-shaped rows of one vote's lists. `votante` is read only for a
    secret ballot, where it is all there is."""
    return [{"p": "http://dati.senato.it/osr/" + name, "s": "http://dati.senato.it/senatore/{0}".format(who)}
            for name in LISTS if name != "votante" or ballot
            for who in lists.get(name, ())]
