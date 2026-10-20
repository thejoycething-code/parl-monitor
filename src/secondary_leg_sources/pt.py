"""Portugal: Diário da República portarias and regulations, draft decrees on
ConsultaLEX, and decree-laws called for apreciação parlamentar (19 October 2026).

Mirrored from gov_docs (src/secondary_leg.from_gov_docs): nothing is fetched
here, and the gov docs step runs first in the weekly job. A draft and its
made regulation are one instrument only when their titles match exactly
(src/secondary_leg.norm_title).

DECREES. Portarias, decretos regulamentares, resoluções and despachos of
the Diário da República (gov_docs 'dr1', 'dr2c') are 'registered' on their
DR date; draft decree-laws and portarias on ConsultaLEX (gov_docs 'clex')
are 'proposed', the consultation's end a 'comment_closes' DEADLINE (worked
out by the gov docs reader from the portal's countdown).

SCRUTINY. Any ten deputies may call a decree-law for apreciação
parlamentar within thirty days of its publication, not counting the
Assembleia's suspensions (art. 169 of the Constitution); the Assembleia may
amend it or end its validity (cessação de vigência). Source 'ap' mirrors the
requests the Portuguese collector stores (pt_initiatives, type A
"Apreciação Parlamentar", the Assembleia's open data): each decree-law
called is one instrument keyed on its number ('DL 143/2026'; two requests
on the same decree are one instrument), 'registered' on the date its title
gives ("de 16 de julho"), a 'motion' for each request on the date it was
entered (the groups that signed it in the detail), and the request's
latest phase verbatim: 'disallowed' when it says cessação de vigência,
'motion_failed' when rejected, else a 'committee' step. The thirty days
exclude suspensions the open data does not list, so NO deadline is computed.
Checked 20 October 2026 (branch gaps-europe): the Regimento (art. 189.1, and
art. 54.3: a term ending on a Saturday, Sunday or holiday moves to the next
parliamentary day) gives consecutive days less the "períodos de suspensão";
the Assembleia publishes no list of those suspensions (no Diário da
República resolution, no open-data field; its 2025 calendar note says only
that the Plenary extended its work "até ao final de julho", and February
2026's pause for the presidential run-off may or may not be one), and no
initiative page prints the prazo. A rule of thirty days skipping 1 August to
14 September fits all 19 requests stored when each request's own date is
used, but three requests' later "Entrada" dates would then be late, so which
date and which breaks count cannot be settled from public sources. This
clock is also a deadline for deputies to REQUEST scrutiny, not the end of a
disallowance period, and would need its own words if it were ever shown.
Its areas are the request's own classification.
"""

from __future__ import annotations

import re

from src import secondary_leg as SL

DL = re.compile(r"Decreto[- ]de[- ]Lei n\.?\s*º?\s*([\d-]+[A-Z]?)/(\d{4}),?\s+de\s+(\d{1,2})\s+de\s+([a-zç]+)",
                re.I)
AR = "https://www.parlamento.pt/ActividadeParlamentar/Paginas/DetalheIniciativa.aspx?BID={0}"
PROCEDURE_AP = "Apreciação parlamentar of decree-laws (art. 169 CRP)"


def build_ap(rows):
    from src import gov_docs as G
    out = {}
    for r in sorted(rows, key=lambda r: r["entered"] or ""):
        m = DL.search((r["title"] or "").replace("Decreto-Lei", "Decreto-de-Lei"))
        if not m:
            continue
        key = "DL {0}/{1}".format(m.group(1), m.group(2))
        url = AR.format(r["ini_id"]) if r["ini_id"] else None
        groups = ", ".join(SL.loads(r["authors_gp"])) or (r["author_other"] or "")
        inst = out.get("ap:" + key)
        if inst is None:
            published = G.long_date("{0} {1} {2}".format(m.group(3), m.group(4), m.group(2)))
            inst = SL.instrument("ap", key, r["title"], "Decreto-Lei",
                                 [SL.step("registered", published, detail="Diário da República")],
                                 body="Governo", url=url, areas=r["areas"], terms=r["matched_terms"],
                                 tier=r["tier"], procedure=PROCEDURE_AP)
            out[inst["inst_id"]] = inst
        inst["refs"].append(r["ini_key"])
        inst["areas"] = sorted(set(inst["areas"]) | {int(a) for a in SL.loads(r["areas"])})
        inst["steps"].append(SL.step("motion", r["entered"], house="Assembleia",
                                     detail="Apreciação parlamentar {0} requested ({1})".format(
                                         r["ini_key"], groups),
                                     url=url))
        phase = (r["latest_phase"] or "").strip()
        if phase and r["latest_phase_at"]:
            low = phase.lower()
            kind = "disallowed" if "cessação" in low or "cessacao" in low else \
                "motion_failed" if "rejei" in low else "committee"
            inst["steps"].append(SL.step(kind, r["latest_phase_at"], house="Assembleia",
                                         detail="{0}: {1}".format(r["ini_key"], phase), url=url))
    return out


def read_ap(conn, client, today, log):
    try:
        cur = conn.execute("SELECT * FROM pt_initiatives WHERE ini_type = 'A'")
        cols = [c[0] for c in cur.description]
        rows = [dict(zip(cols, r)) for r in cur.fetchall()]
    except Exception as exc:                                # noqa: BLE001
        return SL.got([], gaps=["pt_initiatives unreadable: {0}".format(str(exc)[:160])])
    insts = build_ap(rows)
    return SL.got(insts.values(), note="mirrored from pt_initiatives: {0} request(s), {1} decree-law(s)".format(
        len(rows), len(insts)))


CC = "pt"
PROCEDURE = None

SOURCES = (
    SL.gov_docs_source(CC, "Diário da República portarias and regulations; draft decrees on ConsultaLEX "
                           "(mirrored from gov docs)", procedure=PROCEDURE),
    SL.Source(code="ap", name="Apreciação parlamentar requests on decree-laws (mirrored)",
              url="https://www.parlamento.pt/", read=read_ap, procedure=PROCEDURE_AP),
)
