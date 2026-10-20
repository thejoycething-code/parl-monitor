"""The Netherlands: Staatsblad orders in council (AMvB) and royal decrees, and
draft orders laid before the Tweede Kamer (voorhang), 19 October 2026.

Mirrored from gov_docs (src/secondary_leg.from_gov_docs): nothing is fetched
here, and the gov docs step runs first in the weekly job. A draft and its
made regulation are one instrument only when their titles match exactly
(src/secondary_leg.norm_title).

DECREES. Orders in council (AMvB) and royal decrees from the Staatsblad
(gov_docs 'stb') are 'registered' on their Staatsblad date.

SCRUTINY. Many enabling Acts require a draft AMvB to be laid before both
Chambers first (voorhang, typically four weeks). The draft arrives as a
government letter to the Tweede Kamer, which the gov docs reader stores
(source 'kb', the Tweede Kamer's documented OData) when it is on our
ground. Source 'voorhang' re-files those letters whose subject says they
lay a draft ("ontwerpbesluit", "voorhang", "ontwerp van een algemene
maatregel van bestuur", "ontwerpregeling") as a 'laid' step (Tweede Kamer)
on the letter's date.

THE VOORHANG TERM, PRINTED (20 October 2026, branch gaps-europe). The
Tweede Kamer's OData records each voorhang as a Zaak with its enabling
provision (Grondslagvoorhang) and its TERM (Termijn), the date the Kamer
itself set: gov docs stores them as source 'vh' (src/gov_doc_sources/nl.py,
89 since April 2026, all with a Termijn). Each on our ground is an
instrument with a 'laid' step (Tweede Kamer) on the Zaak's start and a
'scrutiny_deadline' on the Termijn, so the countdown shows the last day.
The letters matched by words ('kb') remain as the fallback for a letter
with no voorhang Zaak (one whose document number a 'vh' Zaak holds is
dropped, so nothing prints twice). The Eerste Kamer's own term is not read.

CONSULTATION. internetconsultatie.nl is Disallow: / for every agent, but the
Wetgevingskalender (KOOP's repository, gov docs sources 'ic' and 'wgk')
names each draft's internet consultation with its start and, once closed,
its end: a draft order in council in preparation ('wgk') is mirrored by the
shared gov docs source below as 'proposed', its consultation's end a
'comment_closes' step when the calendar prints one (it does so only after
the consultation has closed, so an open consultation has no deadline here).
"""

from __future__ import annotations

import re

from src import secondary_leg as SL

VOORHANG = re.compile(r"ontwerpbesluit|voorhang|ontwerp[- ]?(?:van een )?(?:algemene maatregel van bestuur|amvb)|"
                      r"ontwerpregeling|ontwerp[- ]?besluit", re.I)
PROCEDURE_VH = "Voorhang: a draft order in council laid before both Chambers (term set by the enabling Act)"


def read_vh(conn, client, today, log):
    """The Kamer's voorhang Zaken (gov docs 'vh'): laid, and the printed term."""
    try:
        rows = [dict(zip(("doc_id", "title", "published", "closing_date", "url", "areas", "matched_terms",
                          "tier", "body", "watch_keys", "status"), r)) for r in conn.execute(
            "SELECT doc_id, title, published, closing_date, url, areas, matched_terms, tier, body, watch_keys, "
            "status FROM gov_docs WHERE cc='nl' AND source='vh'")]
    except Exception as exc:                                # noqa: BLE001
        return SL.got([], gaps=["gov_docs unreadable: {0}".format(str(exc)[:160])])
    out = []
    for r in rows:
        steps = [SL.step("laid", r["published"], house="Tweede Kamer", detail=r["status"], url=r["url"])]
        if r["closing_date"]:
            steps.append(SL.step("scrutiny_deadline", r["closing_date"], house="Tweede Kamer",
                                 detail="voorhang term (Termijn) printed by the Tweede Kamer", url=r["url"]))
        out.append(SL.instrument("vh", r["doc_id"].split(":", 1)[-1], r["title"], "Ontwerp-AMvB (voorhang)",
                                 steps, body=r["body"], url=r["url"], areas=r["areas"], terms=r["matched_terms"],
                                 tier=r["tier"], watch_keys=SL.loads(r["watch_keys"]),
                                 refs=[r["doc_id"]], procedure=PROCEDURE_VH))
    return SL.got(out, note="{0} voorhang Zaak(en) on file in gov docs, {1} with a term".format(
        len(rows), sum(1 for r in rows if r["closing_date"])))


def read_voorhang(conn, client, today, log):
    try:
        rows = [dict(zip(("doc_id", "title", "published", "url", "areas", "matched_terms", "tier", "body",
                          "watch_keys", "summary"), r)) for r in conn.execute(
            "SELECT doc_id, title, published, url, areas, matched_terms, tier, body, watch_keys, summary "
            "FROM gov_docs WHERE cc='nl' AND source='kb'")]
    except Exception as exc:                                # noqa: BLE001
        return SL.got([], gaps=["gov_docs unreadable: {0}".format(str(exc)[:160])])
    hits = [r for r in rows if VOORHANG.search(r["title"] or "")]
    # A letter whose voorhang Zaak 'vh' holds is that instrument already: the
    # letter's subject is the Zaak's (gov_docs keeps no document numbers).
    try:
        held = {SL.norm_title(t) for (t,) in conn.execute("SELECT title FROM gov_docs WHERE cc='nl' AND source='vh'")}
    except Exception:                                       # noqa: BLE001
        held = set()
    hits = [r for r in hits if SL.norm_title(r["title"]) not in held]
    out = [SL.instrument("vh", r["doc_id"].split(":", 1)[-1], r["title"], "Ontwerp-AMvB (voorhang)",
                         [SL.step("laid", r["published"], house="Tweede Kamer", detail="Letter laying the draft",
                                  url=r["url"])],
                         body=r["body"], url=r["url"], areas=r["areas"], terms=r["matched_terms"],
                         tier=r["tier"], watch_keys=SL.loads(r["watch_keys"]), refs=[r["doc_id"]],
                         procedure=PROCEDURE_VH) for r in hits]
    return SL.got(out, note="{0} government letter(s) on our ground in gov docs, {1} laying a draft".format(
        len(rows), len(hits)))



CC = "nl"
PROCEDURE = None

SOURCES = (
    SL.gov_docs_source(CC, "Staatsblad orders in council (AMvB) and royal decrees; draft orders in the "
                           "Wetgevingskalender (mirrored from gov docs)", procedure=PROCEDURE,
                       sources=("stb", "wgk")),
    SL.Source(code="vh", name="Draft orders laid for voorhang with the Kamer's printed term (from gov docs)",
              url="https://gegevensmagazijn.tweedekamer.nl/OData/v4/2.0/Zaak", read=read_vh,
              procedure="Voorhang: a draft order in council laid before both Chambers"),
    SL.Source(code="voorhang", name="Draft orders in council laid before the Tweede Kamer (from gov docs letters)",
              url="https://gegevensmagazijn.tweedekamer.nl/OData/", read=read_voorhang, procedure=PROCEDURE_VH),
)
