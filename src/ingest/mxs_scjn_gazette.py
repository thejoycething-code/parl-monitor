"""The states with no congress reader: the decrees each Congress ADOPTED, as
published in the state's Periódico Oficial, read from the Supreme Court's
compilation of state legislation (29 October 2026).

SAME ROUTE AS PUEBLA (src/ingest/mxs_pue_gazette.py, 13 October 2026): the
Suprema Corte de Justicia de la Nación's "Sistema de Consulta de
Ordenamientos" (legislacion.scjn.gob.mx), page "Búsqueda de las 50 reformas
más recientes" (wfReformasResultados.aspx, opened with the q token the
Court's home page links), posted back once with Ámbito = ESTATAL, the
state's Entidad and 50 a page. Exactly the Puebla reader's two requests (the
page, then its own form with the page's hidden fields; no cookie), its
parser and its rule for what is the Legislature's (DECRETO and DECLARATORIA
rows, less reglamentos, municipal acts and the Executive's own decrees).
Only the Entidad value differs: the form's own option list (1 AGUASCALIENTES
to 31 ZACATECAS, measured in tests/fixtures/mxs/pue_scjn_form.html).

WHY. Five congresses do not answer UK addresses (Veracruz, Guanajuato, Nuevo
León, Michoacán, Zacatecas) and nine have no reader yet (Jalisco, Coahuila,
Sonora, Hidalgo, Morelos, Guerrero, Tlaxcala, Colima, Baja California Sur;
docs/mexico-regions-scope.md). The Court's compilation gives their ADOPTED
reforms, never bills in passage: the edition marks every row "(from the
official gazette)" and the scope doc counts them as adopted acts.

robots.txt: none (an IIS 404, re-measured from the Mini 29 October 2026).
Pacing: at least 2.5 s between requests to the Court (set on the run's
client here), two requests a state, so the 14 states add about 28 requests
and one to two minutes to the step, inside its own clock.

KEY 'po/scjn/<12 hex>' as for Puebla (the Court numbers no reform). The
legislature is left empty: the Court does not print it.
"""

from __future__ import annotations

from src.ingest import mxs_pue_gazette as scjn
from src.ingest.mxs_common import since_ok

READER = ("Periódico Oficial del Estado, decrees of the Congress, as compiled by the SCJN "
          "(legislacion.scjn.gob.mx, 50 most recent reforms)")
HOST = "legislacion.scjn.gob.mx"
MIN_INTERVAL_S = 2.5

# state -> the form's Entidad value (its own <option> list). The five
# unreachable congresses first, then the nine with no reader.
ENTIDAD = {
    "ver": "29",    # VERACRUZ
    "gto": "11",    # GUANAJUATO
    "nl": "18",     # NUEVO LEON
    "mich": "15",   # MICHOACAN
    "zac": "31",    # ZACATECAS
    "jal": "14",    # JALISCO
    "coah": "7",    # COAHUILA
    "son": "25",    # SONORA
    "hgo": "13",    # HIDALGO
    "mor": "16",    # MORELOS
    "gro": "12",    # GUERRERO
    "tlax": "28",   # TLAXCALA
    "col": "8",     # COLIMA
    "bcs": "3",     # BAJA CALIFORNIA SUR
}


def collect(ctx, since, today=None):
    state = ctx.prov
    entidad = ENTIDAD.get(state)
    if entidad is None:
        ctx.gap("{0} (SCJN): no Entidad value for this state".format(state))
        return []
    pace = getattr(ctx.client, "set_host_throttle", None)
    if pace:
        pace(HOST, MIN_INTERVAL_S)
    page = ctx.text(scjn.PAGE, "{0}-scjn-form".format(state))
    if page is None:
        return []                                       # the gap is recorded by ctx
    fields = scjn.form_fields(page, entidad)
    if fields is None:
        ctx.gap("{0} (SCJN): the reforms page came without its form; nothing posted".format(state))
        return []
    reply = ctx.post_form(scjn.PAGE, fields, "{0}-scjn-search".format(state))
    if reply is None:
        return []
    if "gridReformasRecientes" not in reply:
        why = ("a fault on the Court's side (\"Object reference not set\")"
               if "Object reference not set" in reply else "no results grid")
        ctx.gap("{0} (SCJN): the state search answered {1}".format(state, why))
        return []
    return [it for it in scjn.parse(reply, state=state, legislature=None)
            if since_ok(it["presented"], since)]
