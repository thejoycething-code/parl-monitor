"""Spain: BOE reales decretos and órdenes; draft reales decretos and órdenes in
audiencia pública (19 October 2026).

Mirrored from gov_docs (src/secondary_leg.from_gov_docs): nothing is fetched
here, and the gov docs step runs first in the weekly job. A draft and its
made regulation are one instrument only when their titles match exactly
(src/secondary_leg.norm_title).

DECREES. Reales decretos, órdenes and resoluciones of section I of the BOE
(gov_docs 'boe', the BOE's open-data API) are 'registered' on their BOE
date; draft reales decretos and órdenes in audiencia e información pública
on the ministries' participation pages (gov_docs 'igualdad', 'sanidad',
'mpr', 'justicia', 'educacion', ...) are 'proposed', the end of the
participation period a 'comment_closes' DEADLINE.

SCRUTINY. A real decreto has none. A REAL DECRETO-LEY must be put to the
Congreso for convalidación or derogación within thirty days of its
promulgation (art. 86 of the Constitution). Source 'rdl' mirrors the
Congreso's own recorded votes (es_divisions, tools/es_rollcalls.py; section
"Convalidación o derogación de Reales Decretos-leyes"): each decree-law is
one instrument keyed on its number ('RDL 23/2026'), 'made' on the date its
title gives ("de 8 de septiembre"), 'approved' (convalidado: more yes than
no) or 'disallowed' (derogado) on the vote's date, House 'Congreso', the
tally in the detail; the vote on processing it as a bill ("Tramitación como
Proyecto de Ley") is a 'committee' step, agreed or not. Its areas are the
vote's own classification. The thirty days are counted by the Congreso in
working days, so NO deadline is computed: a decree-law awaiting its vote
shows no step until the vote.

WHY NOT COUNTED, CHECKED 20 OCTOBER 2026 (branch gaps-europe). Art. 151.1
of the Reglamento del Congreso ("antes de transcurrir los treinta días
siguientes a su promulgación") with art. 90 (days "por días" are días
hábiles; periods without sessions are left out unless the item is on an
extraordinary session's order paper). The Congreso's practice, as its own
staff described it to the press (Maldita.es, 25 January 2022; EFE, 16
October 2026): day one is the day after the BOE, Monday to Saturday count,
Sundays, holidays and 24 and 31 December do not, August does not; the
method rests on a Mesa agreement that is NOT published, and the Mesa of the
Diputación Permanente fixes each decree's last day case by case, printed
nowhere (not on the initiative pages, not in the Congreso's open data).
That rule fits all 52 convalidation votes of 2024 to 2026 (none after it;
a flat thirty natural days would put six late), but EFE's own count for
RDL 28 and 29/2026 differs from it by a day, Madrid's local holidays are
not in the BOE's list, and how January and July count depends on whether
extraordinary sessions are called. A date that can be a day out is not
printed by any source, so none is shown; the vote, when it comes, is.
"""

from __future__ import annotations

import re

from src import secondary_leg as SL

RDL = re.compile(r"Real Decreto-ley (\d+)/(\d{4}), de (\d{1,2}) de ([a-zé]+)", re.I)
CONGRESO = "https://www.congreso.es/es/busqueda-de-votaciones"


def build_rdl(rows):
    """{inst_id: instrument} from the convalidation section's divisions (dicts)."""
    from src import gov_docs as G
    out = {}
    for r in sorted(rows, key=lambda r: (r["date"] or "", r["division_key"])):
        m = RDL.search(r["title"] or "")
        if not m:
            continue
        number, year = m.group(1), m.group(2)
        key = "RDL {0}/{1}".format(number, year)
        made = G.long_date("{0} {1} {2}".format(m.group(3), m.group(4), year))
        tally = "{0} yes, {1} no, {2} abstaining".format(r["yes"], r["no"], r["abstain"])
        inst = out.get("rdl:" + key)
        if inst is None:
            title = re.sub(r"^Tramitación como Proyecto de Ley por el procedimiento de urgencia del ", "",
                           r["title"] or "")
            inst = SL.instrument("rdl", key, title, "Real decreto-ley", [SL.step("made", made)],
                                 body="Gobierno", url=r["json_url"] or CONGRESO, areas=r["areas"],
                                 terms=r["matched_terms"], tier=r["tier"],
                                 refs=[key] + ([r["expediente"]] if r["expediente"] else []),
                                 procedure=PROCEDURE_RDL)
            out[inst["inst_id"]] = inst
        else:
            inst["areas"] = sorted(set(inst["areas"]) | {int(a) for a in SL.loads(r["areas"])})
        if (r["title"] or "").startswith("Tramitación como Proyecto de Ley"):
            agreed = (r["yes"] or 0) > (r["no"] or 0)
            inst["steps"].append(SL.step("committee", r["date"], house="Congreso", detail="{0} as a bill: {1} "
                                         "({2})".format("To be processed" if agreed else "Not to be processed",
                                                        "agreed" if agreed else "rejected", tally)))
        else:
            ok = (r["yes"] or 0) > (r["no"] or 0)
            inst["steps"].append(SL.step("approved" if ok else "disallowed", r["date"], house="Congreso",
                                         detail="{0} ({1})".format("Convalidado" if ok else "Derogado", tally)))
    return out


def read_rdl(conn, client, today, log):
    try:
        cur = conn.execute("SELECT * FROM es_divisions WHERE section LIKE 'Convalidaci%'")
        cols = [c[0] for c in cur.description]
        rows = [dict(zip(cols, r)) for r in cur.fetchall()]
    except Exception as exc:                                # noqa: BLE001
        return SL.got([], gaps=["es_divisions unreadable: {0}".format(str(exc)[:160])])
    insts = build_rdl(rows)
    return SL.got(insts.values(), note="mirrored from es_divisions: {0} convalidation vote(s), {1} "
                                       "decree-law(s)".format(len(rows), len(insts)))


CC = "es"
PROCEDURE = None
PROCEDURE_RDL = "Convalidación or derogación by the Congreso within 30 days (art. 86 CE)"

SOURCES = (
    SL.gov_docs_source(CC, "BOE reales decretos and órdenes; draft reales decretos and órdenes in "
                           "audiencia pública (mirrored from gov docs)", procedure=PROCEDURE),
    SL.Source(code="rdl", name="Reales decretos-leyes: the Congreso's convalidation votes (mirrored)",
              url=CONGRESO, read=read_rdl, procedure=PROCEDURE_RDL),
)
