"""Germany: the federal ministries' draft and made Verordnungen, and
Rechtsverordnungen before the Bundesrat (19 October 2026).

Mirrored from gov_docs (src/secondary_leg.from_gov_docs): nothing is fetched
here, and the gov docs step runs first in the weekly job. A draft and its
made regulation are one instrument only when their titles match exactly
(src/secondary_leg.norm_title).

DECREES. The ministries' Verordnungen from gov_docs (BMJV, BMBFSFJ, BMG:
src/gov_doc_sources/de.py): a Referentenentwurf of a Verordnung out to the
Länder and associations is 'proposed', the statement deadline its press
release prints a 'comment_closes' DEADLINE; a Verordnung in force on the
ministry's page is 'registered'.

SCRUTINY. A Rechtsverordnung needs the Bundesrat's consent where Art. 80(2)
of the Basic Law or its enabling Act says so, and some enabling Acts give
the Bundestag a say (Zustimmungs- or Aufhebungsvorbehalt). DIP records each
such procedure as a Vorgang of type 'Rechtsverordnung', and the German
document layer (tools/de_documents.py, the DIP API) stores those on our
ground in de_vorgaenge. Source 'dip' mirrors them: 'laid' (Bundesrat) on
the Vorgang's date (the Verordnung's submission), and the Vorgang's
Beratungsstand once it is recorded with the date a run saw it change
(moved_date): consent given ('Zustimmung') is 'approved', consent refused
('versagt') 'disallowed', promulgated ('Verkündet') 'registered', any other
stand a 'committee' step, verbatim. No deadline: the Bundesrat sets none
that DIP prints. Only what the DIP collector found on our ground is here;
it searches by our terms, not every Verordnung.
"""

from __future__ import annotations

import re

from src import secondary_leg as SL


def dip_steps(r):
    url = "https://dip.bundestag.de/vorgang/{0}".format(r["vorgang_id"])
    steps = [SL.step("laid", r["datum"], house="Bundesrat", detail=r["initiative"], url=url)]
    stand = (r["stand"] or "").strip()
    if stand and r["moved_date"]:
        low = stand.lower()
        kind = "disallowed" if "versagt" in low or "abgelehnt" in low else \
            "approved" if "zustimmung" in low else "registered" if "verkündet" in low else "committee"
        steps.append(SL.step(kind, r["moved_date"], house="Bundesrat" if kind != "registered" else "",
                             detail=stand, url=url))
    return steps


def read_dip(conn, client, today, log):
    try:
        cur = conn.execute("SELECT * FROM de_vorgaenge WHERE vorgangstyp = 'Rechtsverordnung'")
        cols = [c[0] for c in cur.description]
        rows = [dict(zip(cols, r)) for r in cur.fetchall()]
    except Exception as exc:                                # noqa: BLE001
        return SL.got([], gaps=["de_vorgaenge unreadable: {0}".format(str(exc)[:160])])
    out = [SL.instrument("dip", r["vorgang_id"], r["titel"], "Rechtsverordnung", dip_steps(r),
                         body=r["initiative"], url="https://dip.bundestag.de/vorgang/{0}".format(r["vorgang_id"]),
                         areas=r["areas"], terms=r["matched_terms"], tier=r["tier"],
                         refs=[r["vorgang_id"]], procedure=PROCEDURE_DIP) for r in rows]
    return SL.got(out, note="mirrored from de_vorgaenge: {0} Rechtsverordnung procedure(s)".format(len(rows)))



CC = "de"
PROCEDURE = None
PROCEDURE_DIP = "Bundesrat consent where Art. 80(2) GG or the enabling Act requires it"

SOURCES = (
    SL.gov_docs_source(CC, "The federal ministries' draft and made Verordnungen (mirrored from gov "
                           "docs)", procedure=PROCEDURE),
    SL.Source(code="dip", name="Rechtsverordnungen before the Bundesrat (DIP, mirrored)",
              url="https://search.dip.bundestag.de/api/v1", read=read_dip, procedure=PROCEDURE_DIP),
)
