"""Hungary: government and ministerial decrees from the Magyar Közlöny, and
draft decrees in social consultation (19 October 2026).

Nothing is fetched here.

MADE DECREES (source 'mk'). tools/hu_gazette.py (jobs/hu-weekly.sh) reads
every Magyar Közlöny issue's contents into hu_gazette_entries, classified on
the title; a government decree (Korm. rendelet) or a ministerial or
regulator's decree (miniszteri, NMHH ... rendelet) is 'registered' on its
issue date, keyed on its official designation ('101/2026. (VI. 29.) Korm.
rendelet'). The gov docs reader's own 'mk' rows (the same gazette) are not
read again, so nothing prints twice.

DRAFTS (source 'gd'). Draft decrees in társadalmi egyeztetés on kormany.hu
(gov_docs 'te') are 'proposed', the consultation's close a
'comment_closes' DEADLINE. A draft is joined to its made decree only on an
exact title match (src/secondary_leg.norm_title) within gov docs; never
across the two sources, where a title match alone would be a guess.

SCRUTINY. Hungarian decrees go before no parliamentary procedure (the
Constitutional Court reviews them on petition).
"""

from __future__ import annotations

from src import secondary_leg as SL

CC = "hu"
PROCEDURE = None
DECREES = ("gov_decree", "ministerial_decree")
MK = "https://magyarkozlony.hu/"


def read_mk(conn, client, today, log):
    try:
        cur = conn.execute("SELECT * FROM hu_gazette_entries WHERE type IN (?, ?)", DECREES)
        cols = [c[0] for c in cur.description]
        rows = [dict(zip(cols, r)) for r in cur.fetchall()]
    except Exception as exc:                                # noqa: BLE001
        return SL.got([], gaps=["hu_gazette_entries unreadable: {0}".format(str(exc)[:160])])
    out = [SL.instrument("mk", r["entry_key"], r["title"],
                         "Korm. rendelet" if r["type"] == "gov_decree" else "rendelet",
                         [SL.step("registered", r["date"], detail="Magyar Közlöny {0}, p. {1}".format(
                             r["issue_key"], r["page"]))],
                         body=r["issuer"], url=MK, areas=r["areas"], terms=r["matched_terms"],
                         tier=r["tier"], watch_keys=[r["entry_key"]] if r["watched"] else [],
                         refs=[r["entry_key"]]) for r in rows]
    return SL.got(out, note="mirrored from hu_gazette_entries: {0} decree(s)".format(len(rows)))


SOURCES = (
    SL.Source(code="mk", name="Magyar Közlöny decrees (mirrored from the gazette collector)", url=MK,
              read=read_mk),
    SL.gov_docs_source(CC, "Draft decrees in social consultation (mirrored from gov docs)",
                       sources=("te",)),
)
