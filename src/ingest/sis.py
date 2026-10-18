"""Statutory Instruments ingester (handoff 4.5).

No reliable server-side date ordering: the laid date is the first non-null of
commonsLayingDate / lordsLayingDate / paperMadeDate, filtered client-side.
Sweep terms must include Act short titles to catch commencement and
consequential regulations (that is how implementation gets tracked).
"""

from __future__ import annotations

import datetime
import re
from dataclasses import dataclass
from urllib.parse import quote

from src.ingest.bills import parse_api_date

SI_API = "https://statutoryinstruments-api.parliament.uk/api/v2/StatutoryInstrument"


@dataclass
class StatutoryInstrument:
    id: str
    name: str
    procedure: str
    commons_laying_date: datetime.date
    lords_laying_date: datetime.date
    paper_made_date: datetime.date
    text_link: str = None        # legislation.gov.uk instrument text (detail only)
    enabling_acts: list = None   # parent Act names (detail only)

    @property
    def tracker_url(self):
        """Public status page: timeline, procedure, dates (not the JSON API)."""
        return "https://statutoryinstruments.parliament.uk/instrument/{0}".format(self.id)

    @property
    def laid_date(self):
        """First non-null of the three date fields (handoff 4.5)."""
        for d in (self.commons_laying_date, self.lords_laying_date, self.paper_made_date):
            if d is not None:
                return d
        return None


def parse_si(value):
    return StatutoryInstrument(
        id=value.get("id"),
        name=value.get("name"),
        procedure=(value.get("procedure") or {}).get("name"),
        commons_laying_date=parse_api_date(value.get("commonsLayingDate")),
        lords_laying_date=parse_api_date(value.get("lordsLayingDate")),
        paper_made_date=parse_api_date(value.get("paperMadeDate")),
    )


def parse_response(payload):
    return [parse_si(item.get("value") or {}) for item in (payload.get("items") or [])]


def parse_si_detail(payload):
    """Detail adds the legislation.gov.uk text link and the enabling Act(s)."""
    v = payload.get("value") or payload
    si = parse_si(v)
    si.text_link = v.get("link")
    si.enabling_acts = [a.get("name") for a in (v.get("enablingActs") or [])]
    return si


def fetch_si_detail(client, si_id):
    url = "{0}/{1}".format(SI_API, si_id)
    return parse_si_detail(client.get_json(url, "si", "detail-{0}".format(si_id)))


def fetch_sis(client, name, take=25):
    url = "{0}?Name={1}&Take={2}".format(SI_API, quote(name), take)
    return parse_response(client.get_json(url, "si", "search-{0}".format(name)))


def fetch_business_items(client, si_id):
    """Every recorded step of the instrument's journey, Parliament's own.

    The detail record can lag by months (the CWSA regulations' paperMadeDate
    was still null in September although they were made on 16 July 2026);
    the business items are the procedure record itself, and they carry the
    scrutiny deadline as a dated step ("Objection period ends"), so nothing
    has to be counted in sitting days here.
    """
    url = "{0}/{1}/BusinessItems".format(SI_API, si_id)
    return client.get_json(url, "si", "steps-{0}".format(si_id)) or []


_PERIOD_END = re.compile(r"^(Objection|Approval|Scrutiny) period ends$")


def summarise_steps(business_items):
    """Business items -> the facts the tracker shows, in date order.

    {steps: [{date, houses, steps, link}], deadline: {date, kind} | None,
     made, in_force, approved: {house: date}, concluded, committees: [..]}
    """
    rows = []
    for b in business_items or []:
        when = (b.get("itemDate") or "")[:10] or None
        rows.append({"date": when, "houses": b.get("houses") or [],
                     "steps": [s for s in (b.get("steps") or []) if s], "link": b.get("link")})
    rows.sort(key=lambda r: r["date"] or "9999")
    out = {"steps": rows, "deadline": None, "made": None, "in_force": None,
           "approved": {}, "concluded": None, "committees": []}
    for r in rows:
        for s in r["steps"]:
            m = _PERIOD_END.match(s)
            if m:
                out["deadline"] = {"date": r["date"], "kind": m.group(1).lower()}
            elif s == "Instrument made (signed into law)":
                out["made"] = r["date"]
            elif s == "Instrument comes into force as law":
                out["in_force"] = r["date"]
            elif s == "Instrument approved":
                for h in r["houses"] or ["Commons"]:
                    out["approved"][h] = r["date"]
            elif s.startswith("Procedure concluded"):
                out["concluded"] = r["date"]
            elif "special attention" in s or s.startswith("No comment by"):
                out["committees"].append({"date": r["date"], "text": s, "link": r["link"],
                                          "flagged": not s.startswith(("Not drawn", "No comment"))})
    return out


def status_from_steps(procedure, summary, today):
    """Where the instrument is, read from its recorded steps only. today: ISO date."""
    proc = (procedure or "").lower()
    approved = summary.get("approved") or {}
    if summary.get("concluded"):
        if approved and summary.get("made"):
            return "Approved by both Houses; made {0}".format(summary["made"])
        return "Procedure concluded {0}".format(summary["concluded"])
    dl = summary.get("deadline")
    if dl and dl["date"] and dl["date"] >= today:
        return "{0} period ends {1}".format(dl["kind"].capitalize(), dl["date"])
    if "affirmative" in proc:
        if approved.get("Commons") and not approved.get("Lords"):
            return "Commons approved {0}; awaiting the Lords".format(approved["Commons"])
        if approved.get("Lords") and not approved.get("Commons"):
            return "Lords approved {0}; awaiting the Commons".format(approved["Lords"])
        if not approved:
            return "Awaiting approval by both Houses"
    if dl and dl["date"]:
        return "{0} period ended {1}".format(dl["kind"].capitalize(), dl["date"])
    if summary.get("made"):
        return "Made {0}".format(summary["made"])
    return "status not yet recorded"


def apply_steps(extra, procedure, business_items, today):
    """Fold the procedure record into an SI item's stored extra: its steps,
    deadline, approvals, committee reports and a status read from them.
    Returns (extra, deadline date or None) for the item's deadline column."""
    summary = summarise_steps(business_items)
    extra = dict(extra or {})
    extra.update({"steps": summary["steps"], "deadline": summary["deadline"],
                  "in_force": summary["in_force"], "approved": summary["approved"],
                  "concluded": summary["concluded"], "committees": summary["committees"],
                  "made": summary["made"] or extra.get("made"),
                  "status": status_from_steps(procedure, summary, today)})
    return extra, (summary["deadline"] or {}).get("date")


def status_line(procedure, laid_date=None, commons_approved=None, made_date=None):
    """Where the instrument is in its journey, from recorded events only.

    Draft affirmative is fully modelled (laid -> approved by each House ->
    made); other procedures fall back to the facts we hold rather than
    guessing stages we cannot verify.
    """
    parts = []
    if laid_date:
        parts.append("laid {0}".format(laid_date))
    proc = (procedure or "").lower()
    if made_date:
        parts.append("made {0}".format(made_date))
        joined = "; ".join(parts)
        return joined[0].upper() + joined[1:]
    if proc == "draft affirmative":
        if commons_approved:
            parts.append("Commons approved {0}".format(commons_approved))
            parts.append("awaiting the Lords")
        else:
            parts.append("awaiting approval by both Houses")
    if not parts:
        return "status not yet recorded"
    joined = "; ".join(parts)
    return joined[0].upper() + joined[1:]
