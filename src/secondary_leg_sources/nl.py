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
on the letter's date. The voorhang period is set by each enabling Act and
not printed in the letter's metadata, so NO deadline is computed; the
Eerste Kamer's copy is not read. internetconsultatie.nl (the consultation
portal with closing dates) is Disallow: / for every agent, so drafts out
to public consultation are not read either.
"""

from __future__ import annotations

import re

from src import secondary_leg as SL

VOORHANG = re.compile(r"ontwerpbesluit|voorhang|ontwerp[- ]?(?:van een )?(?:algemene maatregel van bestuur|amvb)|"
                      r"ontwerpregeling|ontwerp[- ]?besluit", re.I)
PROCEDURE_VH = "Voorhang: a draft order in council laid before both Chambers (term set by the enabling Act)"


def read_voorhang(conn, client, today, log):
    try:
        rows = [dict(zip(("doc_id", "title", "published", "url", "areas", "matched_terms", "tier", "body",
                          "watch_keys", "summary"), r)) for r in conn.execute(
            "SELECT doc_id, title, published, url, areas, matched_terms, tier, body, watch_keys, summary "
            "FROM gov_docs WHERE cc='nl' AND source='kb'")]
    except Exception as exc:                                # noqa: BLE001
        return SL.got([], gaps=["gov_docs unreadable: {0}".format(str(exc)[:160])])
    hits = [r for r in rows if VOORHANG.search(r["title"] or "")]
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
    SL.gov_docs_source(CC, "Staatsblad orders in council (AMvB) and royal decrees (mirrored from "
                           "gov docs)", procedure=PROCEDURE),
    SL.Source(code="voorhang", name="Draft orders in council laid before the Tweede Kamer (from gov docs letters)",
              url="https://gegevensmagazijn.tweedekamer.nl/OData/", read=read_voorhang, procedure=PROCEDURE_VH),
)
