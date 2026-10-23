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

EVERY VERORDNUNG IN DIP, READ (23 October 2026: Chris, parity for the
leaders). The mirror above held only what the document layer's title search
found (one Rechtsverordnung in a year, outside the window on 21 October), so
the edition had no block and the coverage line said "0 in the window". Source
'dip' now also asks DIP itself (the guarded client; DIP is not in
DOCUMENTED_APIS, so its robots.txt is asked) for every Vorgang of type
'Rechtsverordnung' dated in the window (/vorgang?f.vorgangstyp=
Rechtsverordnung&f.datum.start=..., 100 a page, at most LIST_PAGES pages:
110 on 23 October 2026 for the year before), and classifies each on its
title, abstract and DIP's own descriptors (config/taxonomy-de.yaml and the
watchlist), under the made-regulation gate every gazette reader has
(src/gov_docs.on_ground): a tier-1 term, or a watched key; a Vorgang the
document layer already holds on our ground (de_vorgaenge) is kept as before.
For each kept Verordnung (at most POSITION_READS a run) its positions
(/vorgangsposition?f.vorgang=<id>) give the procedure step by step, in DIP's
own words:

    'Verordnung' (or 'Unterrichtung') laid (Bundesrat or Bundestag, by the
                                      position's zuordnung): the Drucksache,
                                      the ministry and the committees it was
                                      referred to (federführend first)
    'Empfehlungen der Ausschüsse',    committee (the Bundesrat committees'
    'Beschlussempfehlung und Bericht'           recommendations; a Bundestag
                                                committee's report)
    'Plenarantrag'                    motion (a Land's motion in the Bundesrat)
    a plenary position with a         approved where it gives consent
    Beschlusstenor                    ('Zustimmung', 'Zustimmung/Änderungen':
                                      consent subject to amendments, the
                                      Maßgabe procedure, verbatim in the
                                      detail), disallowed where it refuses
                                      it ('Versagung', 'keine Zustimmung',
                                      'Ablehnung', 'Aufhebung'), else motion
    'verkuendung' (the Vorgang)       made (ausgefertigt), registered and final
                                      (promulgated, "BGBl I 2026, 312", linked;
                                      final, because promulgation follows
                                      consent here)
    'inkrafttreten' (the Vorgang)     in_force, where DIP prints it

No scrutiny deadline: neither House's period is printed as a date (the
Bundestag's Änderungs- or Aufhebungsvorbehalt runs in sitting weeks), so
none is invented. A DIP refusal or failure is a gap and the mirror still
stands.
"""

from __future__ import annotations

import datetime
import json
import os
import re

from src import secondary_leg as SL

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
LIST_PAGES = 5               # 100 a page: 110 Verordnungen in the year to 23 October 2026
POSITION_READS = 40          # kept Verordnungen whose positions are read, a run
DIP_FEED = "de-secleg-dip"
VORGANG = "https://dip.bundestag.de/vorgang/{0}"
HOUSE = {"BR": "Bundesrat", "BT": "Bundestag"}
REFUSE = re.compile(r"versag|keine zustimmung|ablehn|aufheb", re.I)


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


def mirrored(conn):
    """The Rechtsverordnungen the document layer stored (de_vorgaenge), as
    instruments keyed on the Vorgang id."""
    cur = conn.execute("SELECT * FROM de_vorgaenge WHERE vorgangstyp = 'Rechtsverordnung'")
    cols = [c[0] for c in cur.description]
    rows = [dict(zip(cols, r)) for r in cur.fetchall()]
    return {str(r["vorgang_id"]): SL.instrument(
        "dip", r["vorgang_id"], r["titel"], "Rechtsverordnung", dip_steps(r), body=r["initiative"],
        url=VORGANG.format(r["vorgang_id"]), areas=r["areas"], terms=r["matched_terms"], tier=r["tier"],
        refs=[r["vorgang_id"]], procedure=PROCEDURE_DIP) for r in rows}


def taxonomy():
    from src import filter as filt
    return (filt.load_taxonomy(os.path.join(ROOT, "config", "taxonomy-de.yaml")),
            filt.load_watchlist(os.path.join(ROOT, "config", "watchlist-de.yaml")))


def classify(v, tax, wl):
    """(areas, matched terms, tier, watched keys) of one listed Vorgang, on its
    title, abstract and DIP's own descriptors."""
    from src import filter as filt
    words = " ".join(d.get("name") or "" for d in v.get("deskriptor") or [])
    res = filt.filter_item(tax, wl, v.get("titel") or "", v.get("abstract") or "", words)
    keys = [h if isinstance(h, str) else (getattr(h, "key", None) or str(h)) for h in res.watchlist_hits or []]
    return list(res.issue_areas or []), list(res.matched_terms or []), res.tier, keys


def kept(areas, tier, keys):
    """The made-regulation gate (src/gov_docs.on_ground): watched, or visible
    areas and a tier-1 term."""
    from src import latam
    return bool(keys) or (bool(latam.areas_of(areas)) and tier == 1)


def verkuendung_steps(v):
    out = []
    for b in v.get("verkuendung") or []:
        where = b.get("fundstelle") or b.get("verkuendungsblatt_bezeichnung")
        if b.get("ausfertigungsdatum"):
            out.append(SL.step("made", b["ausfertigungsdatum"], detail="ausgefertigt", url=b.get("pdf_url")))
        if b.get("verkuendungsdatum"):
            out.append(SL.step("registered", b["verkuendungsdatum"], detail="verkündet: {0}".format(where)
                               if where else "verkündet", url=b.get("pdf_url")))
            # Promulgation comes after the Houses' steps in Germany, so it is
            # also the 'final' step (the instrument as made), which outranks
            # consent in STAGE_ORDER: the status reads "Final instrument
            # published", not "Approved", once the BGBl has it.
            out.append(SL.step("final", b["verkuendungsdatum"], detail=where, url=b.get("pdf_url")))
    for k in v.get("inkrafttreten") or []:
        if isinstance(k, dict) and k.get("datum"):
            out.append(SL.step("in_force", k["datum"], detail=k.get("erlaeuterung")))
    return out


def position_steps(positions, vid):
    """Steps from a Vorgang's positions, in DIP's words (see the docstring)."""
    out = []
    url = VORGANG.format(vid)
    for p in positions:
        name = (p.get("vorgangsposition") or "").strip()
        house = HOUSE.get(p.get("zuordnung"), p.get("zuordnung") or "")
        date = p.get("datum")
        fund = p.get("fundstelle") or {}
        doc = fund.get("dokumentnummer")
        link = fund.get("pdf_url") or url
        tenors = [b.get("beschlusstenor") for b in p.get("beschlussfassung") or [] if b.get("beschlusstenor")]
        low = name.lower()
        if tenors:
            for t in tenors:
                kind = "disallowed" if REFUSE.search(t) else "approved" if "zustimmung" in t.lower() else "motion"
                out.append(SL.step(kind, date, house=house, detail="{0}: {1}".format(name, t), url=link))
        elif low.startswith("verordnung") or low == "unterrichtung":
            who = "; ".join(u.get("titel") or "" for u in p.get("urheber") or [] if u.get("titel"))
            cmtes = sorted(p.get("ueberweisung") or [], key=lambda u: not u.get("federfuehrung"))
            names = ", ".join("{0}{1}".format(u.get("ausschuss"), " (federführend)" if u.get("federfuehrung") else "")
                              for u in cmtes if u.get("ausschuss"))
            bits = ["{0}-Drucksache {1}".format(p.get("zuordnung") or "", doc) if doc else name,
                    who, "überwiesen an " + names if names else ""]
            out.append(SL.step("laid", date, house=house, detail="; ".join(b for b in bits if b), url=link))
        elif low.startswith("empfehlungen der ausschüsse") or low.startswith("beschlussempfehlung"):
            out.append(SL.step("committee", date, house=house,
                               detail="{0}{1}".format(name, " ({0})".format(doc) if doc else ""), url=link))
        elif low.startswith("plenarantrag"):
            who = "; ".join(u.get("titel") or "" for u in p.get("urheber") or [] if u.get("titel"))
            out.append(SL.step("motion", date, house=house,
                               detail="Plenarantrag{0}".format(" ({0})".format(who) if who else ""), url=link))
    return out


def read_dip(conn, client, today, log, window_days=SL.WINDOW_DAYS):
    from src import dip
    try:
        out = mirrored(conn)
    except Exception as exc:                                # noqa: BLE001
        return SL.got([], gaps=["de_vorgaenge unreadable: {0}".format(str(exc)[:160])])
    n_mirror = len(out)
    if client is None:
        return SL.got(out.values(), note="mirrored from de_vorgaenge: {0} Rechtsverordnung procedure(s); "
                                         "DIP not read (no client)".format(n_mirror))
    gaps = []
    key = dip.api_key(client, log=log)
    if not key:
        return SL.got(out.values(), gaps=["DIP key not found: every Verordnung not read"])
    start = (datetime.date.fromisoformat(today) - datetime.timedelta(days=window_days)).isoformat()
    listed = []
    try:
        for page in dip.pages(client, "vorgang", key, feed=DIP_FEED, slug="rvo-" + start,
                              limit_pages=LIST_PAGES, log=log,
                              **{"f.vorgangstyp": "Rechtsverordnung", "f.datum.start": start}):
            listed += [d for d in page.get("documents") or [] if d.get("vorgangstyp") == "Rechtsverordnung"]
    except Exception as exc:                                # noqa: BLE001 - the mirror still stands
        gaps.append("DIP Verordnungen list: {0}".format(str(exc)[:160]))
    tax, wl = taxonomy()
    want = []
    for v in listed:
        vid = str(v.get("id"))
        areas, terms, tier, keys = classify(v, tax, wl)
        if vid in out:
            want.append((vid, v))
            continue
        if not kept(areas, tier, keys):
            continue
        out[vid] = SL.instrument("dip", vid, v.get("titel"), "Rechtsverordnung", [],
                                 body="; ".join(v.get("initiative") or []) or None, url=VORGANG.format(vid),
                                 areas=areas, terms=terms, tier=tier, watch_keys=keys, refs=[vid],
                                 procedure=PROCEDURE_DIP)
        want.append((vid, v))
    read = 0
    for vid, v in want:
        inst = out[vid]
        inst["steps"] += verkuendung_steps(v)
        if read >= POSITION_READS:
            continue
        try:
            got = client.get_json(dip.url("vorgangsposition", key, **{"f.vorgang": vid}), DIP_FEED,
                                  "rvo-positions-{0}".format(vid), archive=False) or {}
        except Exception as exc:                            # noqa: BLE001
            gaps.append("DIP positions of Vorgang {0}: {1}".format(vid, str(exc)[:120]))
            continue
        read += 1
        inst["steps"] += position_steps([p for p in got.get("documents") or []
                                         if str(p.get("vorgang_id") or vid) == vid], vid)
    for inst in out.values():                       # one step per (kind, date, house)
        seen, uniq = set(), []
        for st in inst["steps"]:
            k = (st["step"], st["date"], st["house"])
            if k not in seen:
                seen.add(k)
                uniq.append(st)
        inst["steps"] = uniq
    note = ("DIP: {0} Rechtsverordnung(en) dated since {1}, {2} kept (a tier-1 term, watched, or held by the "
            "document layer), positions read for {3}; mirrored from de_vorgaenge: {4}".format(
                len(listed), start, len(want), read, n_mirror))
    return SL.got(out.values(), note=note, gaps=gaps, listed=len(listed) + n_mirror)



CC = "de"
PROCEDURE = None
PROCEDURE_DIP = "Bundesrat consent where Art. 80(2) GG or the enabling Act requires it"

SOURCES = (
    SL.gov_docs_source(CC, "The federal ministries' draft and made Verordnungen (mirrored from gov "
                           "docs)", procedure=PROCEDURE),
    SL.Source(code="dip", name="Rechtsverordnungen in DIP: Bundesrat and Bundestag procedure, promulgation",
              url="https://search.dip.bundestag.de/api/v1", read=read_dip, procedure=PROCEDURE_DIP),
)
