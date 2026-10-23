"""Chile: the Cámara de Diputados' plenary sittings ahead in the shared
agenda table (src/agenda.py). Added 23 October 2026 (Chris, 'source the data
where we are short'): Chile had no forward agenda in the store; the Latam
monitor's countdown (src/latam_countdown.py) reads the shared agenda for any
Latam country with a module here.

THE SOURCE. The Cámara's open-data web services (opendata.camara.cl, the
host tools/cl_rollcalls.py reads; documented SOAP/GET services):
WSSala.asmx/retornarSesionesXAnno?prmAnno=<year> lists every plenary sitting
of the year with its number, start and end, kind (Ordinaria, Especial) and
state: 'Celebrada' once held, 'Citada' when convened ahead (on 23 October
2026: sittings 81 to 84, 26 to 28 October). One request a run (two in
December, for the next year's first sittings).

WHAT A POINT IS. One plenary point per convened sitting, dated and timed as
the service gives it, titled in the service's own words ('Sesión Ordinaria
N° 81') with its state ('Citada'). The service carries NO business: the
sitting's tabla (order of the day) is on www.camara.cl, which answers a
Cloudflare challenge (403) and is never worked around, so a point names no
bill and is on our ground only if a watched key is added by hand. The
Coverage line says so.

NOT READ, and why (23 October 2026):
  * the Senate: www.senado.cl answers 403 to every request, robots.txt
    included (the listing page tools/cl_rollcalls.py reads for senators
    refused too on that day); tramitacion.senado.cl/wspublico has no sittings
    or tabla service that is listed anywhere public;
  * the Cámara's committees: WSComision lists two committees as current and
    their sessions stop in January 2026 (the service is stale).
"""

from __future__ import annotations

import datetime
import re
import xml.etree.ElementTree as ET

from src import agenda
from src.http import FetchError

CC = "cl"
SOURCE = "the Cámara de Diputados' open data (WSSala, sittings convened ahead)"
BILLS = ("cl_bills", "boletin", "title", "tier")
FEED = "cl-agenda"
SESSIONS = ("https://opendata.camara.cl/camaradiputados/WServices/WSSala.asmx/"
            "retornarSesionesXAnno?prmAnno={0}")
NS = "{http://opendata.camara.cl/camaradiputados/v1}"
BODY = "Sala de la Cámara de Diputados"
URL = "https://www.camara.cl/legislacion/sala_sesiones/sala_sesiones.aspx"
AHEAD = ("Citada",)


def parse_sessions(xml_text):
    """[{'id', 'number', 'start', 'kind', 'state'}] from retornarSesionesXAnno."""
    root = ET.fromstring(xml_text.encode("utf-8") if isinstance(xml_text, str) else xml_text)
    if root.tag != NS + "SesionesSalaColeccion":
        raise ValueError("not a sittings list: {0}".format(root.tag[:80]))
    out = []
    for s in root.findall(NS + "Sesion"):
        def val(tag):
            el = s.find(NS + tag)
            return (el.text or "").strip() if el is not None and el.text else ""
        out.append({"id": val("Id"), "number": val("Numero"), "start": val("FechaInicio"),
                    "kind": val("Tipo"), "state": val("Estado")})
    return out


def points_for(sessions, today, end):
    out = []
    for s in sessions:
        dated = s["start"][:10]
        if s["state"] not in AHEAD or not dated or not (today <= dated <= end):
            continue
        clock = s["start"][11:16] if re.match(r"\d{2}:\d{2}", s["start"][11:16]) else None
        title = "Sesión {0} N° {1}".format(s["kind"] or "", s["number"]).replace("  ", " ")
        out.append(agenda.point("cl-sala-{0}".format(s["id"]), dated, title, body=BODY,
                                kind="plenary", time=clock, url=URL, status=s["state"],
                                detail="Tabla not published as open data"))
    return out


def fetch(client, today, days, log=print):
    end = (datetime.date.fromisoformat(today) + datetime.timedelta(days=days)).isoformat()
    years = sorted({today[:4], end[:4]})
    points, gaps = [], []
    for year in years:
        try:
            text = client.get_text(SESSIONS.format(year), FEED, "sesiones-{0}".format(year))
            points += points_for(parse_sessions(text), today, end)
        except (FetchError, ValueError, ET.ParseError) as exc:
            gaps.append("the Cámara's sittings for {0} unreadable: {1}".format(year, str(exc)[:120]))
            log("  [gap] cl-agenda: sittings {0} unreadable: {1}".format(year, str(exc)[:120]))
    dates = sorted(p["date"] for p in points)
    log("cl-agenda: {0} sitting(s) convened ahead".format(len(points)))
    return agenda.fetched(points, next_sitting=dates[0] if dates else None,
                          note=("the Cámara's sittings convened ahead; their tabla is on "
                                "www.camara.cl (Cloudflare, not read) and the Senate refuses us"),
                          gaps=gaps)
