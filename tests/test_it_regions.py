"""Italy's regional councils (IT3): tools/it_regions.py and the "Regional
councils" section of the Italian edition (src/editions/it.py).

Fixtures under tests/fixtures/it_regions/ are trimmed copies of the live
sources read on 12 October 2026: four rows of Lombardia's "CRL - Elenco PDL"
(dati.lombardia.it), entries of Trento's open-data XML (DDL, MOZ, ODG),
rows of Campania's list of proposte di legge and of the Marche council's
PdL index (Latin-1 bytes, as served). The legislature-XI row in
campania_p1.html is a copy of the XII row above it with its legislature and
id changed, to test the stop. Lazio's (lazio_*.json, atticrl.regione.lazio.it)
and Toscana's (toscana_*.json, Iter legis) are rows read on 28 October 2026:
Lazio's as served (the repetitive proponent arrays emptied), Toscana's
slimmed by tos_slim, except toscana_pdl_raw.json, one record as served with
every contact value, tax code and staff account replaced by "[redacted]".
Abruzzo's (abruzzo_*.html, iter.crabruzzo.it) are pages read on 10 December
2026: the two pages of results for the second half of 2026 (the second cut
to its first four rows) and one bill's detail page, trimmed to the content.
No network.
"""

import json
import os
import re
import sqlite3
import sys
import tempfile
import unittest
from unittest import mock
import urllib.error

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import country_edition as ce  # noqa: E402
from src import db, filter as filt, it_store  # noqa: E402
from src.editions import it as it_ed  # noqa: E402
from tools import it_regions as R  # noqa: E402
from tests.robots_fakes import RobotsServing  # noqa: E402

FIX = os.path.join(ROOT, "tests", "fixtures", "it_regions")
TAX = os.path.join(ROOT, "config", "taxonomy-it.yaml")


def fixture(name, mode="r"):
    with open(os.path.join(FIX, name), mode) as fh:
        return fh.read()


class FakeClient:
    """get_json / get_bytes / get_text from fixtures, by URL."""

    user_agent = "citizengo-parlmonitor/1.0 (+test)"
    throttle = 1.0

    def __init__(self, pages):
        self.pages = pages
        self.urls = []
        self.archived = {}

    def archive(self, raw, feed, slug):
        self.archived[slug] = raw

    def _get(self, url):
        if url.endswith("/robots.txt"):
            # main() asks robots.txt first (src/robots_guard): none here.
            raise R.FetchError(url, "it-regions", "robots", 1,
                               urllib.error.HTTPError(url, 404, "Not Found", {}, None))
        self.urls.append(url)
        for prefix, body in self.pages:
            if url == prefix:
                return body
        raise R.FetchError(url, "it-regions", "test", 1, "no fixture")

    def get_json(self, url, feed, slug, **kw):
        return json.loads(self._get(url))

    def get_bytes(self, url, feed, slug, **kw):
        return self._get(url)

    def get_text(self, url, feed, slug, fallback_encoding=None, headers=None, **kw):
        body = self._get(url)
        if isinstance(body, bytes):
            try:
                return body.decode("utf-8")
            except UnicodeDecodeError:
                return body.decode(fallback_encoding or "latin-1")
        return body


def lombardia():
    return R.parse_lombardia(json.loads(fixture("lombardia.json")))


def by_key(acts):
    return {a["key"]: a for a in acts}


class LombardiaTests(unittest.TestCase):
    def test_keeps_bills_and_drops_reports(self):
        acts = by_key(lombardia())
        self.assertEqual(sorted(acts), ["lom/XII/pdl-127", "lom/XII/pdl-212", "lom/XII/plp-2"])

    def test_a_new_bill(self):
        a = by_key(lombardia())["lom/XII/pdl-212"]
        self.assertEqual(a["title"], "Disposizioni regionali per la preservazione della fertilità "
                                     "e per l’accesso alla crioconservazione delle cellule "
                                     "riproduttive")
        self.assertEqual(a["presented"], "2026-10-02")
        self.assertEqual(a["label"], "Progetto di legge n. 212/XII")
        self.assertEqual(a["initiative"], "Nicola DI MARCO and 2 other(s)")
        self.assertEqual(a["committee"], "III Commissione permanente - Sanità")
        # The latest dated stage: assigned to committee on 6 October.
        self.assertEqual(a["status_date"], "2026-10-06")
        self.assertEqual(a["status"], "Preso in carico da Commissioni")
        self.assertIsNone(a["law"])

    def test_an_enacted_bill_carries_its_law_and_vote(self):
        a = by_key(lombardia())["lom/XII/pdl-127"]
        self.assertEqual(a["law"], "l.r. 23/2026")
        self.assertEqual(a["status_date"], "2026-10-01")
        self.assertIn("Aula: approvato", a["status"])

    def test_the_query_names_the_legislature_and_the_kinds(self):
        url = R.lom_url()
        self.assertIn("legislatura%3D%27XII%27", url)
        for kind in ("Pdl", "Plp", "Pda", "Inp"):
            self.assertIn("%27{0}%27".format(kind), url)


class TrentoTests(unittest.TestCase):
    def test_bills_keyed_on_the_document_id(self):
        acts = R.parse_trento(fixture("trento_ddl.xml", "rb"), "DDL")
        self.assertEqual(len(acts), 3)
        a = acts[0]
        self.assertEqual(a["key"], "tn/XVII/at3009929")
        self.assertEqual(a["label"], "Disegno di legge n. 94/XVII di iniziativa consiliare")
        self.assertEqual(a["presented"], "2026-10-01")
        self.assertEqual(a["status"], "Presso la commissione competente")
        self.assertEqual(a["initiative"], "Biada Daniele")
        self.assertEqual(a["subject"], "Commercio")
        self.assertIn("attività commerciali", a["title"])

    def test_an_unnumbered_motion_is_kept(self):
        acts = R.parse_trento(fixture("trento_moz.xml", "rb"), "MOZ")
        first = acts[0]
        self.assertIsNone(first["number"])
        self.assertEqual(first["title"], "")
        self.assertTrue(first["key"].startswith("tn/XVII/at"))
        self.assertTrue(any("culle per la vita" in a["title"] for a in acts))

    def test_an_order_of_the_day_names_its_bill(self):
        acts = R.parse_trento(fixture("trento_odg.xml", "rb"), "ODG")
        self.assertTrue(acts)
        self.assertTrue(all("; on ddl n." in (a["subject"] or "") for a in acts))


class CampaniaTests(unittest.TestCase):
    def test_rows(self):
        acts = R.parse_campania(fixture("campania_p0.html"))
        self.assertEqual(len(acts), 3)
        a = acts[1]
        self.assertEqual(a["key"], "cam/XII/36028")
        self.assertEqual(a["presented"], "2026-09-30")
        self.assertEqual(a["number"], "76")
        self.assertEqual(a["title"], "Misure di prevenzione e contrasto al sovraindebitamento")
        self.assertEqual(a["initiative"], "LUCIA FORTINI, LUCA CASCONE, GENNARO OLIVIERO, "
                                          "GIOVANNI PORCELLI")
        self.assertEqual(a["url"], "https://www.cr.campania.it/leggi-progetti/proposte/"
                                   "dettaglio-documento?id=36028")

    def test_reading_stops_at_the_previous_legislature(self):
        client = FakeClient([(R.CAM_LIST, fixture("campania_p0.html")),
                             (R.CAM_LIST + "?page=1", fixture("campania_p1.html"))])
        acts, gaps = R.fetch_campania(client)
        self.assertEqual(gaps, 0)
        self.assertEqual(len(acts), 4)
        self.assertTrue(all(a["legislature"] == "XII" for a in acts))
        self.assertEqual(len(client.urls), 2)


def marche_page():
    """The fixture decoded as the collector's client decodes it (Latin-1 bytes)."""
    return FakeClient([("x", fixture("marche_p0.html", "rb"))]).get_text(
        "x", "f", "s", fallback_encoding="cp1252")


class MarcheTests(unittest.TestCase):
    def page(self):
        return marche_page()

    def test_rows(self):
        acts = by_key(R.parse_marche(self.page()))
        self.assertEqual(sorted(acts), ["mar/XII/pdl-30", "mar/XII/pdl-65", "mar/XII/pdl-72"])
        a = acts["mar/XII/pdl-72"]
        self.assertEqual(a["presented"], "2026-10-08")
        self.assertIn("sensibilità chimica", a["title"])
        self.assertIsNone(a["status"])

    def test_a_statutory_bill(self):
        a = by_key(R.parse_marche(self.page()))["mar/XII/pdl-65"]
        self.assertEqual(a["kind"], "PDLS")
        self.assertEqual(a["label"], "Proposta di legge statutaria n. 65/XII")
        self.assertEqual(a["presented"], "2026-07-01")

    def test_an_enacted_bill(self):
        a = by_key(R.parse_marche(self.page()))["mar/XII/pdl-30"]
        self.assertEqual(a["status"], "Legge n. 6 del 22/06/2026")
        self.assertEqual(a["law"], "l.r. 6/2026")

    def test_a_short_page_is_the_last(self):
        client = FakeClient([(R.MAR_LIST, fixture("marche_p0.html", "rb"))])
        acts, gaps = R.fetch_marche(client)
        self.assertEqual((len(acts), gaps), (3, 0))
        self.assertEqual(client.urls, [R.MAR_LIST])


def lazio(name, endpoint):
    return R.parse_lazio(json.loads(fixture(name)), endpoint, 5, "XII")


class LazioTests(unittest.TestCase):
    def test_two_kinds_in_the_proposte_list(self):
        acts = by_key(lazio("lazio_proposte.json", "propostedilegge"))
        self.assertEqual(sorted(acts), ["laz/XII/pdc-66", "laz/XII/pl-296", "laz/XII/pl-303",
                                        "laz/XII/pl-304"])
        a = acts["laz/XII/pl-304"]
        self.assertEqual(a["label"], "Proposta di legge regionale n. 304/XII")
        self.assertEqual(a["presented"], "2026-10-02")
        self.assertEqual(a["status"], "In corso")
        self.assertIsNone(a["status_date"])
        self.assertEqual(a["initiative"], "GIUNTA REGIONALE")
        # The act's own PDF, its spaces encoded.
        self.assertEqual(a["url"], "https://atticrl.regione.lazio.it/uploads/atticrl/12/"
                                   "proposta_di_legge/testoproposto/14202_14205_PL%20304.pdf")
        self.assertEqual(acts["laz/XII/pdc-66"]["label"],
                         "Proposta di deliberazione consiliare n. 66/XII")

    def test_a_concluded_bill_is_dated_by_its_outcome(self):
        a = by_key(lazio("lazio_proposte.json", "propostedilegge"))["laz/XII/pl-303"]
        self.assertEqual(a["status"], "Concluso; approvata")
        self.assertEqual(a["status_date"], "2026-10-21")

    def test_an_enacted_bill_carries_its_law(self):
        a = by_key(lazio("lazio_proposte.json", "propostedilegge"))["laz/XII/pl-296"]
        self.assertEqual(a["law"], "l.r. 18/2026")
        self.assertEqual(a["status"], "Concluso; approvata; l.r. 18/2026")
        self.assertEqual(a["status_date"], "2026-07-29")

    def test_motions_name_the_first_signatory(self):
        acts = by_key(lazio("lazio_mozioni.json", "mozionis"))
        a = acts["laz/XII/moz-407"]
        self.assertEqual(a["label"], "Mozione n. 407/XII")
        self.assertEqual(a["initiative"], "SABATINI DANIELE and 5 other(s)")
        self.assertEqual(a["url"], "https://atticrl.regione.lazio.it/legislatura/5/mozioni")
        self.assertIn("laz/XII/moz-402", acts)

    def test_a_linked_order_of_the_day_names_its_bill(self):
        a = lazio("lazio_odggr.json", "odg-grs")[0]
        self.assertEqual(a["key"], "laz/XII/odggr-367")
        self.assertTrue(a["subject"].startswith("on proposta n. 245: DISCIPLINA DEI SERVIZI"))
        self.assertEqual(a["status_date"], "2026-06-24")

    def test_orders_of_the_day(self):
        acts = by_key(lazio("lazio_odgs.json", "odgs"))
        self.assertEqual(acts["laz/XII/odg-11"]["status"], "Concluso; approvata")
        self.assertEqual(acts["laz/XII/odg-10"]["initiative"], "IANNARELLI MARIA CHIARA")

    def test_an_unpublished_record_is_dropped(self):
        rows = json.loads(fixture("lazio_mozioni.json"))
        rows[0]["statoAtto"] = {"id": 2, "stato": "BOZZA"}
        self.assertEqual(len(R.parse_lazio(rows, "mozionis", 5, "XII")), 1)

    def test_each_list_is_read_to_its_count(self):
        leg = R.LAZ_CURRENT
        pages = [(leg, fixture("lazio_legislatura.json"))]
        bodies = {"propostedilegge": fixture("lazio_proposte.json"),
                  "mozionis": fixture("lazio_mozioni.json"), "risoluzionis": "[]",
                  "odgs": fixture("lazio_odgs.json"), "odg-grs": fixture("lazio_odggr.json")}
        for endpoint, body in bodies.items():
            n = len(json.loads(body))
            pages.append((R.laz_list_url(endpoint, 5), str(n)))
            pages.append((R.laz_list_url(endpoint, 5, 0), body))
        client = FakeClient(pages)
        acts, gaps = R.fetch_lazio(client)
        self.assertEqual((len(acts), gaps), (9, 0))
        # risoluzioni counted 0: its list is never asked for.
        self.assertNotIn(R.laz_list_url("risoluzionis", 5, 0), client.urls)
        self.assertEqual(len(client.urls), 1 + 5 + 4)

    def test_a_count_larger_than_a_page_reads_the_next(self):
        pages = [(R.LAZ_CURRENT, fixture("lazio_legislatura.json"))]
        for endpoint, _, _, _ in R.LAZ_LISTS:
            pages.append((R.laz_list_url(endpoint, 5), "0"))
        pages[1] = (R.laz_list_url("propostedilegge", 5), "5")
        pages += [(R.laz_list_url("propostedilegge", 5, 0), fixture("lazio_proposte.json")),
                  (R.laz_list_url("propostedilegge", 5, 1), "[]")]
        client = FakeClient(pages)
        acts, _ = R.fetch_lazio(client)
        self.assertEqual(len(acts), 4)
        self.assertIn(R.laz_list_url("propostedilegge", 5, 1), client.urls)

    def test_the_urls(self):
        self.assertEqual(R.laz_list_url("mozionis", 5, 0),
                         "https://atticrl.regione.lazio.it/api/public/mozionis?"
                         "legislaturaId.in=5&page=0&size=100&sort=id,desc")
        self.assertEqual(R.laz_list_url("mozionis", 5),
                         "https://atticrl.regione.lazio.it/api/public/mozionis/count?"
                         "legislaturaId.in=5")


def toscana(name):
    return by_key(R.parse_toscana(json.loads(fixture(name))))


class ToscanaTests(unittest.TestCase):
    def test_a_bill(self):
        a = toscana("toscana_pdl.json")["tos/XII/pdl-55"]
        self.assertEqual(a["label"], "Proposta di legge n. 55/XII")
        self.assertTrue(a["title"].startswith("Disposizioni organizzative sulle procedure di gara"))
        self.assertEqual(a["presented"], "2026-10-21")
        self.assertEqual((a["status"], a["status_date"]), ("Commissione", "2026-10-22"))
        self.assertEqual(a["initiative"], "Giunta regionale")
        self.assertEqual(a["url"], "https://iterlegis.consiglio.regione.toscana.it/#/atto/"
                                   "6ad89fe1089b3fcd7cbdafb2")

    def test_an_enacted_bill(self):
        a = toscana("toscana_pdl.json")["tos/XII/pdl-48"]
        self.assertEqual(a["law"], "l.r. 23/2026")
        self.assertEqual(a["status"], "Approvato; l.r. 23/2026")

    def test_councillors_with_their_group(self):
        a = toscana("toscana_pdl.json")["tos/XII/pdl-45"]
        self.assertIn("educazione sessuo-affettiva", a["title"])
        self.assertRegex(a["initiative"], r"^\S.* \([A-Z0-9]+\)( and \d+ other\(s\))?$")

    def test_a_motion_and_its_label(self):
        acts = toscana("toscana_mozione.json")
        a = acts["tos/XII/mozione-243"]
        self.assertEqual(a["label"], "Mozione n. 243/XII")
        self.assertTrue(a["title"].startswith('Istituzione della "Culla per la Vita"'))
        self.assertEqual(a["status"], "Presentato")

    def test_orders_of_the_day_and_resolutions(self):
        self.assertIn("tos/XII/odg-770", toscana("toscana_odg.json"))
        a = toscana("toscana_pdris.json")["tos/XII/pdris-23"]
        self.assertEqual(a["label"], "Proposta di risoluzione n. 23/XII")
        self.assertEqual((a["status"], a["status_date"]), ("Respinto", "2026-10-08"))

    def test_the_slim_copy_keeps_no_contact_data(self):
        raw = json.loads(fixture("toscana_pdl_raw.json"))
        slim = R.tos_slim(raw[0])
        flat = json.dumps(slim)
        for field in ("email", "codiceFiscale", "telefono", "cellulare", "utenteStato",
                      "utenteModifica", "recapiti", "redacted"):
            self.assertNotIn(field, flat)
        self.assertEqual(slim["proponenti"][0], {"name": "GIANI Eugenio",
                                                 "role": "Presidente Giunta Regionale Toscana XII",
                                                 "group": "PD", "person": True})
        # Slimming twice changes nothing (the client may serve the archive back).
        self.assertEqual(R.tos_slim(slim), slim)
        # The served record and its slim copy parse alike.
        self.assertEqual(R.parse_toscana(raw), R.parse_toscana([slim]))

    def test_each_type_is_paged_and_only_the_slim_copy_archived(self):
        raw = fixture("toscana_pdl_raw.json")
        pages = [(R.tos_url(kind, 0), raw if kind == "PDL" else "[]") for kind in R.TOS_KINDS]
        client = FakeClient(pages)
        acts, gaps = R.fetch_toscana(client)
        self.assertEqual((len(acts), gaps), (1, 0))
        self.assertEqual(len(client.urls), len(R.TOS_KINDS))
        archived = client.archived["toscana-pdl-p0"].decode("utf-8")
        self.assertNotIn("redacted", archived)
        self.assertIn("GIANI Eugenio", archived)

    def test_a_full_page_reads_the_next(self):
        rows = json.loads(fixture("toscana_pdl.json"))
        full = json.dumps((rows * R.TOS_PAGE)[:R.TOS_PAGE])
        pages = [(R.tos_url(kind, 0), "[]") for kind in R.TOS_KINDS]
        pages[0] = (R.tos_url("PDL", 0), full)
        pages.append((R.tos_url("PDL", 1), json.dumps(rows[:1])))
        client = FakeClient(pages)
        acts, _ = R.fetch_toscana(client)
        self.assertEqual(len(acts), R.TOS_PAGE + 1)
        self.assertIn(R.tos_url("PDL", 1), client.urls)

    def test_the_url_names_the_legislature(self):
        self.assertEqual(R.tos_url("PDL", 0),
                         "https://iterlegis.consiglio.regione.toscana.it/api/public/attos?"
                         "page=0&size=100&sort=id,desc&type=PDL&legislaturaSearch=12")


def store():
    conn = sqlite3.connect(":memory:")
    it_store.ensure_schema(conn)
    conn.execute("CREATE TABLE IF NOT EXISTS gaps (edition TEXT, feed TEXT, detail TEXT, "
                 "UNIQUE (edition, feed, detail))")
    return conn


@unittest.skipUnless(os.path.exists(TAX), "config/taxonomy-it.yaml is missing")
class AbruzzoTests(unittest.TestCase):
    def test_rows(self):
        acts = R.parse_abruzzo(fixture("abruzzo_2026_2_p1.html"), 2026)
        self.assertEqual(len(acts), 25)
        a = acts[0]
        self.assertEqual((a["key"], a["label"], a["initiative"]),
                         ("abr/XII/pdl-144", "Progetto di legge n. 144/2026", "Taglieri"))
        self.assertTrue(a["title"].startswith("Istituzione e valorizzazione dei percorsi formativi"))
        self.assertEqual(a["url"], R.ABR_DETAIL.format(6106))
        self.assertIsNone(a["status"])
        self.assertEqual(by_key(acts)["abr/XII/pdl-151"]["initiative"], "Giunta Regionale")

    def test_the_next_page(self):
        self.assertEqual(R.abr_next_page(fixture("abruzzo_2026_2_p1.html")), 2)
        self.assertIsNone(R.abr_next_page(fixture("abruzzo_2026_2_p2.html")))

    def test_the_detail_dates_and_names_the_committee(self):
        self.assertEqual(R.parse_abruzzo_detail(fixture("abruzzo_detail_6106.html")),
                         ("2026-07-09", "Quinta Commissione"))

    def test_the_half_years_of_the_legislature(self):
        self.assertEqual(R.abr_halves("2024-05-01"), [(2024, 1)])
        self.assertEqual(R.abr_halves("2025-07-01")[-2:], [(2025, 1), (2025, 2)])

    def test_pages_then_the_newest_details(self):
        pages = [(R.ABR_SEARCH.format(12, 2024, 1), fixture("abruzzo_2026_2_p1.html")),
                 (R.ABR_NEXT.format(2), fixture("abruzzo_2026_2_p2.html"))]
        listed = (R.parse_abruzzo(fixture("abruzzo_2026_2_p1.html"), 2024)
                  + R.parse_abruzzo(fixture("abruzzo_2026_2_p2.html"), 2024))
        pages += [(a["url"], fixture("abruzzo_detail_6106.html")) for a in listed]
        client = FakeClient(pages)
        acts, gaps = R.fetch_abruzzo(client, today="2024-05-01")
        self.assertEqual((len(acts), gaps), (29, 0))
        dated = [a for a in acts if a["presented"]]
        self.assertEqual(len(dated), R.ABR_DETAILS)
        newest = sorted((int(a["number"]) for a in acts), reverse=True)[:R.ABR_DETAILS]
        self.assertEqual(sorted(int(a["number"]) for a in dated), sorted(newest))
        self.assertEqual(sum(1 for u in client.urls if "mostraDettaglio" in u), R.ABR_DETAILS)

    def test_the_previous_legislatures_rows_are_dropped(self):
        # The first half-year's search also lists XI's last bills (live, 10
        # December 2026: 1 to 13 and 15, then 389 to 398).
        rows = [{"number": str(n)} for n in list(range(1, 14)) + [15] + list(range(389, 399))]
        self.assertEqual([a["number"] for a in R.abr_this_legislature(rows)],
                         [str(n) for n in list(range(1, 14)) + [15]])

    def test_an_older_bill_keeps_its_stored_date(self):
        tax, wl = filt.load_taxonomy(TAX, country="it"), R.empty_watchlist()
        conn = store()
        a = R.parse_abruzzo(fixture("abruzzo_2026_2_p1.html"), 2026)[0]
        a["presented"], a["committee"] = "2026-07-09", "Quinta Commissione"
        R.store_all(conn, [a], tax, wl, "2026-07-12")
        a = dict(a, presented=None, committee=None)
        self.assertEqual(R.store_all(conn, [a], tax, wl, "2026-12-10")[3], 0)
        self.assertEqual(conn.execute("SELECT presented, committee FROM it_reg_acts").fetchone(),
                         ("2026-07-09", "Quinta Commissione"))


class PiemonteTests(unittest.TestCase):
    def test_the_index_lists_pages_newest_first(self):
        pages = R.pie_pages(fixture("piemonte_index.html"))
        self.assertEqual(len(pages), 6)
        self.assertEqual(pages[0], R.PIE_HOST + "/iterlegfo/elencoProgetti.do?numLegislatura=12&"
                         "progettoIniziale=171&progettoFinale=220&anno=2026&pagina=2")
        self.assertIn("progettoIniziale=1&", pages[-1])

    def test_a_bill_list(self):
        acts = by_key(R.parse_piemonte(fixture("piemonte_list.html")))
        self.assertEqual(len(acts), 6)
        law = acts["pie/XII/pdl-174"]
        self.assertEqual((law["kind"], law["label"], law["initiative"]),
                         ("DDL", "Disegno di legge n. 174", "Giunta regionale"))
        self.assertEqual((law["presented"], law["status"], law["law"]),
                         ("2026-10-14", "Approvata: diventata legge regionale n. 19/2026", "l.r. 19/2026"))
        live = acts["pie/XII/pdl-176"]
        self.assertEqual((live["kind"], live["status"], live["law"], live["initiative"]),
                         ("PDL", "Presentato", None, None))
        self.assertTrue(live["title"].endswith("n. 242 del 2019 e n. 135 del 2024"))
        self.assertEqual(live["url"], "https://arianna.cr.piemonte.it/iterlegfo/datiiter.do"
                                      "?numProgettoDiLegge=176&numLegislatura=12")

    def test_a_withdrawn_bill_is_closed(self):
        from src import country_home as ch
        acts = by_key(R.parse_piemonte(fixture("piemonte_list.html")))
        for n, closed in ((113, True), (174, True), (176, False)):
            self.assertEqual(bool(ch._CLOSED.search(acts["pie/XII/pdl-%d" % n]["status"])), closed)

    def test_a_page_that_never_answers_keeps_the_newer_ones(self):
        index, page = fixture("piemonte_index.html"), fixture("piemonte_list.html")
        pages = R.pie_pages(index)
        acts, gaps = R.fetch_piemonte(FakeClient([(R.PIE_INDEX, index), (pages[0], page)]))
        self.assertEqual((len(acts), gaps), (6, 1))
        with self.assertRaises(R.FetchError):
            R.fetch_piemonte(FakeClient([(R.PIE_INDEX, index)]))
        acts, gaps = R.fetch_piemonte(FakeClient([(R.PIE_INDEX, index)] + [(u, page) for u in pages]))
        self.assertEqual((len(acts), gaps), (36, 0))


class PugliaTests(unittest.TestCase):
    def test_a_bill_list(self):
        page = fixture("puglia_pdl.html")
        self.assertEqual(R.pug_pages(page), 22)
        acts = by_key(R.parse_puglia(page, "pdl", 1))
        self.assertEqual(sorted(acts), ["pug/XII/pdl-317", "pug/XII/pdl-318", "pug/XII/pdl-319"])
        a = acts["pug/XII/pdl-319"]
        self.assertEqual((a["kind"], a["label"], a["status"], a["initiative"], a["committee"], a["url"]),
                         ("PDL", "Proposta di Legge n. 319", "In itinere", "Lanotte", "Commissione III",
                          "https://giac.consiglio.puglia.it/web/timeline/2851"))
        self.assertTrue(a["title"].startswith("Puglia DonnaTech"))
        self.assertEqual((acts["pug/XII/pdl-317"]["kind"], acts["pug/XII/pdl-317"]["initiative"]),
                         ("DDL", "Giunta regionale"))

    def test_a_concluded_motion(self):
        from src import country_home as ch
        a = R.parse_puglia(fixture("puglia_moz.html"), "moz", 3)[0]
        self.assertEqual((a["key"], a["kind"], a["initiative"]), ("pug/XII/moz-109", "MOZ", "Scatigna"))
        self.assertTrue(ch._CLOSED.search(a["status"]))

    def test_every_stage_is_walked_and_the_newest_bills_dated(self):
        bills = re.sub(r"page=\d+", "page=1", fixture("puglia_pdl.html"))
        detail = fixture("puglia_detail.html")
        pages = [(R.pug_url(path, st, 1), bills if (prefix, st) == ("pdl", 1) else "")
                 for path, prefix, states in R.PUG_LISTS for st in states]
        pages += [(a["url"], detail) for a in R.parse_puglia(bills, "pdl", 1)]
        acts, gaps = R.fetch_puglia(FakeClient(pages))
        self.assertEqual((len(acts), gaps), (3, 0))
        self.assertEqual({a["presented"] for a in acts}, {"2026-11-11"})


class BasilicataTests(unittest.TestCase):
    class Client(FakeClient):
        def post_form(self, url, fields, feed, slug, **kw):
            self.posts = getattr(self, "posts", []) + [(fields["__EVENTTARGET"], fields["__EVENTARGUMENT"])]
            return fixture("basilicata_detail.html" if "GVElenco" in fields["__EVENTTARGET"]
                           else "basilicata_pdl.html")

    def test_the_bills_and_their_whole_titles(self):
        client = self.Client([(R.BAS_URL, fixture("basilicata_index.html"))])
        acts, gaps = R.fetch_basilicata(client)
        self.assertEqual(gaps, 0)
        self.assertEqual(client.posts[0], ("ctl00$MainContent$LnkTipoAtto12", ""))
        acts = by_key(acts)
        self.assertEqual(sorted(acts), ["bas/XII/pdl-%d" % n for n in (181, 182, 183)])
        a = acts["bas/XII/pdl-182"]
        self.assertEqual(a["title"], "Nuovo sistema della mobilità della Basilicata per l’accessibilità, "
                                     "la sostenibilità e la coesione territoriale")
        self.assertEqual((a["label"], a["presented"], a["status"], a["committee"]),
                         ("Proposta di legge n. 182", "2026-12-02", "Trasmesso alla commissione",
                          "Commissione II, Commissione III"))
        self.assertTrue(a["initiative"].startswith("CIFARELLI R.; LACORAZZA P."))
        # the opened page is another act's: its words are not borrowed
        self.assertTrue(acts["bas/XII/pdl-183"]["title"].startswith("Istituzione del Servizio di Psicologo"))

    def test_a_short_list_is_an_error_not_a_reading(self):
        index = fixture("basilicata_index.html").replace("[3]", "[182]")
        with self.assertRaises(ValueError):
            R.fetch_basilicata(self.Client([(R.BAS_URL, index)]))

    def test_an_ended_act_is_closed(self):
        from src import country_home as ch
        self.assertTrue(ch._CLOSED.search(R.BAS_STATES["FINE ATTO"]))

    def test_a_cut_title_never_replaces_the_whole_one(self):
        conn = db.init_db(db.connect(":memory:"))
        tax = R.filt.load_taxonomy(R.TAXONOMY_IT, country="it")
        act = dict(R.parse_puglia(fixture("puglia_pdl.html"), "pdl", 1)[0], title="Nuovo sistema della mobilità")
        for title, kept in (("Nuovo sistema della mobilità", "Nuovo sistema della mobilità"),
                            ("“Nuovo sistema della mob ...", "Nuovo sistema della mobilità"),
                            ("Un altro titolo ...", "Un altro titolo ...")):
            R.store_all(conn, [dict(act, title=title)], tax, R.empty_watchlist(), "2026-12-11")
            self.assertEqual(conn.execute("SELECT title FROM it_reg_acts").fetchone()[0], kept)


class EmiliaTests(unittest.TestCase):
    class Client(FakeClient):
        last_set_cookies = ["demetra=abc; path=/; HttpOnly"]

        def get_text(self, url, feed, slug, **kw):
            self.sent = getattr(self, "sent", []) + [(kw.get("headers") or {}).get("Cookie")]
            return super().get_text(url, feed, slug)

    def client(self, second=None):
        return self.Client([(R.EMR_BASE + "home", ""), (R.EMR_START, ""), (R.EMR_FIRST, fixture("emilia_p1.html")),
                            (R.EMR_NEXT, fixture("emilia_p2.html") if second is None else second),
                            (R.EMR_ACT.format(2663), '<li><a href="x">Legge regionale: n. 10 del 28/07/2026</a></li>'),
                            (R.EMR_ACT.format(1406), "<li>Votazione elettronica: Approvato.</li>")])

    def fetch(self, client):
        with mock.patch.object(R, "EMR_PAGE", 3):
            acts, gaps = R.fetch_emilia(client, log=lambda m: None)
        return by_key(acts), gaps

    def test_bills_and_resolutions(self):
        from src import country_home as ch
        client = self.client()
        acts, gaps = self.fetch(client)
        self.assertEqual(gaps, 0)
        self.assertEqual(client.sent, [None] + ["demetra=abc"] * 5)
        self.assertEqual(sorted(acts), ["emr/XII/pdl-138", "emr/XII/pdl-1406",
                                        "emr/XII/pdl-2663", "emr/XII/pdl-3743", "emr/XII/ris-3838"])
        a = acts["emr/XII/pdl-3743"]
        self.assertEqual((a["kind"], a["title"], a["presented"], a["initiative"], a["committee"], a["status"]),
                         ("DDL", "Sostegno alla natalità e alla genitorialità", "2026-11-25", "Giunta regionale",
                          "Commissione V", "In esame in Commissione"))
        a = acts["emr/XII/pdl-2663"]
        self.assertTrue(a["title"].endswith("in materia di suicidio medicalmente assistito"))
        self.assertEqual((a["presented"], a["status"]), ("2026-06-05", "Concluso con esito positivo"))
        self.assertEqual((a["law"], a["status_date"]), ("l.r. 10/2026", "2026-07-28"))
        self.assertEqual((acts["emr/XII/pdl-1406"]["law"], acts["emr/XII/pdl-1406"]["status_date"]), (None, None))
        self.assertTrue(ch._CLOSED.search(a["status"]))
        a = acts["emr/XII/ris-3838"]
        self.assertEqual((a["kind"], a["presented"], a["initiative"], a["status"]),
                         ("RIS", "2026-12-09", "Pulitanò, Marcello, Arletti", "Presentato"))
        self.assertEqual(acts["emr/XII/pdl-1406"]["kind"], "PLN")
        self.assertEqual(acts["emr/XII/pdl-138"]["status"], "In discussione in Assemblea")

    def test_the_law_stays_once_read(self):
        conn = db.init_db(db.connect(":memory:"))
        tax = R.filt.load_taxonomy(R.TAXONOMY_IT, country=R.TAXONOMY_COUNTRY)
        act = self.fetch(self.client())[0]["emr/XII/pdl-2663"]
        R.store_all(conn, [act], tax, R.empty_watchlist(), "2026-12-11")
        R.store_all(conn, [dict(act, law=None, status_date=None)], tax, R.empty_watchlist(), "2026-12-18")
        law, when, areas = conn.execute("SELECT law, status_date, areas FROM it_reg_acts").fetchone()
        self.assertEqual((law, when), ("l.r. 10/2026", "2026-07-28"))
        self.assertIn("2", areas)

    def test_a_lost_session_is_a_gap(self):
        acts, gaps = self.fetch(self.client(second=fixture("emilia_p1.html")))
        self.assertEqual((len(acts), gaps), (3, 1))

    def test_an_unnarrowed_search_is_an_error(self):
        client = self.client()
        client.pages[2] = (R.EMR_FIRST, fixture("emilia_p1.html").replace("<b>5<", "<b>103095<"))
        with self.assertRaises(ValueError):
            R.fetch_emilia(client)


class FriuliTests(unittest.TestCase):
    class Client(FakeClient):
        def post_form(self, url, fields, feed, slug, **kw):
            self.posts = getattr(self, "posts", []) + [fields]
            stage = fields.get(R.FVG_FIELD + "LB_stato_iter") or "0"
            if url == R.FVG_MOTIONS:
                return fixture("friuli_moz.html") if fields[R.FVG_FIELD + "DD_stato_atto"] == "C" else ""
            if url == R.FVG_LIST:
                return fixture("friuli_detail.html")
            return {"0": fixture("friuli_pdl.html"), "18": fixture("friuli_stato18.html")}.get(stage, "")

    def client(self):
        return self.Client([(R.FVG_BILLS, fixture("friuli_ricerca.html")), (R.FVG_MOTIONS, "")])

    def test_bills_stages_and_motions(self):
        from src import country_home as ch
        client = self.client()
        acts, gaps = R.fetch_friuli(client)
        self.assertEqual(gaps, 0)
        self.assertEqual((client.posts[0]["__VIEWSTATE"], client.posts[0][R.FVG_FIELD + "btnIterCerca"]),
                         ("abc=", "Ricerca"))
        acts = by_key(acts)
        self.assertEqual(sorted(acts), ["fvg/XIII/moz-101", "fvg/XIII/moz-6", "fvg/XIII/pdl-108", "fvg/XIII/pdl-7",
                                        "fvg/XIII/pdl-82", "fvg/XIII/pln-13", "fvg/XIII/pln-7"])
        a = acts["fvg/XIII/pdl-82"]
        self.assertEqual(a["status"], "Concluso: legge promulgata e pubblicata")
        self.assertEqual(a["law"], "l.r. 13/2026")
        self.assertTrue(ch._CLOSED.search(a["status"]))
        self.assertIn("suicidio medicalmente assistito", acts["fvg/XIII/pdl-7"]["title"])
        self.assertIsNone(acts["fvg/XIII/pdl-7"]["law"])      # the law is the row's own
        m = acts["fvg/XIII/moz-6"]
        self.assertEqual((m["kind"], m["label"], m["status"]), ("MOZ", "Mozione n. 6", "Conclusa: non approvata"))
        self.assertTrue(m["title"].startswith("Fine vita"))
        self.assertTrue(m["presented"])

    def test_the_newest_are_opened(self):
        a = by_key(R.fetch_friuli(self.client())[0])
        n = a["fvg/XIII/pdl-108"]
        self.assertEqual((n["presented"], n["committee"], n["initiative"], n["url"], n["url_is_list"]),
                         ("2026-12-03", "Commissione III", "Giunta regionale", R.FVG_ACT.format(2085), False))
        # the page that came back was another bill's: not borrowed
        self.assertIsNone(a["fvg/XIII/pdl-82"]["presented"])

    def test_a_short_list_is_an_error_not_a_reading(self):
        client = self.client()
        real = client.post_form
        client.post_form = lambda *a, **k: real(*a, **k).replace("trovati 5", "trovati 123")
        with self.assertRaises(ValueError):
            R.fetch_friuli(client)

    def test_an_opened_address_is_kept(self):
        conn = db.init_db(db.connect(":memory:"))
        tax = R.filt.load_taxonomy(R.TAXONOMY_IT, country="it")
        act = by_key(R.fetch_friuli(self.client())[0])["fvg/XIII/pdl-108"]
        R.store_all(conn, [dict(act)], tax, R.empty_watchlist(), "2026-12-11")
        R.store_all(conn, [dict(act, url=R.FVG_BILLS, url_is_list=True, presented=None, committee=None)],
                    tax, R.empty_watchlist(), "2026-12-12")
        row = conn.execute("SELECT url, presented, committee FROM it_reg_acts").fetchone()
        self.assertEqual(tuple(row), (R.FVG_ACT.format(2085), "2026-12-03", "Commissione III"))


class ValleDAostaTests(unittest.TestCase):
    class Client(FakeClient):
        last_set_cookies = ["SessionID=xyz; Path=/"]

        def post_form(self, url, fields, feed, slug, headers=None, **kw):
            self.posts = getattr(self, "posts", []) + [(url, fields, headers)]
            if fields["$$xspsubmitid"] == R.VDA_ROW:
                return fixture("aosta_act.html")
            return fixture("aosta_an.html")

    def client(self, first=None):
        where = R.VDA_SITE + "/consiglio/ilaweb20.nsf/Atti.xsp/v:P/l:XVII/c:"
        return self.Client([(where + "AN/s:T", first or fixture("aosta_an.html")),
                            (where + "AP/t:MZ/s:T", fixture("aosta_mz.html")),
                            (where + "AP/t:RS/s:T", fixture("aosta_rs.html"))])

    def test_bills_motions_and_resolutions(self):
        from src import country_home as ch
        client = self.client()
        acts, gaps = R.fetch_valledaosta(client)
        self.assertEqual((gaps, len(acts)), (0, 6))
        acts = by_key(acts)
        law = acts["vda/XVII/dl-22"]            # opened: its own address and law
        self.assertEqual((law["kind"], law["label"], law["presented"], law["status"], law["law"], law["url_is_list"]),
                         ("DDL", "Disegno di legge n. 22", "2026-07-16", "Approvato", "l.r. 15/2026", False))
        self.assertTrue(law["url"].endswith("/Atto.xsp/pub/XVII/2026/21083?lang=it"))
        # the page that came back was another bill's: not borrowed
        bill = acts["vda/XVII/pl-28"]
        self.assertEqual((bill["kind"], bill["law"], bill["url_is_list"], bill["status"], bill["status_date"]),
                         ("PDL", None, True, "Approvato con reiezione ordini del giorno", "2026-11-26"))
        self.assertEqual(acts["vda/XVII/pl-21"]["status"], "Respinto")
        for a in (law, bill, acts["vda/XVII/pl-21"]):
            self.assertTrue(ch._CLOSED.search(a["status"]))
        kinds = sorted(a["kind"] for a in acts.values())
        self.assertEqual(kinds, ["DDL", "MOZ", "MOZ", "PDL", "PDL", "RIS"])
        m = [a for a in acts.values() if "obesit" in a["title"]][0]
        self.assertRegex(m["key"], r"^vda/XVII/moz-20261016-[0-9a-f]{6}$")
        self.assertEqual((m["label"], m["number"]), ("Mozione del 16/10/2026", None))
        url, fields, headers = client.posts[0]
        self.assertTrue(url.startswith(R.VDA_SITE))
        self.assertEqual((fields["$$viewid"], headers), ("!abc!", {"Cookie": "SessionID=xyz"}))

    def test_a_page_of_the_list_asks_for_all_of_it(self):
        short = fixture("aosta_an.html")
        short = short[:short.rindex("<tr>")] + "</table>"
        client = self.client(short)
        self.assertEqual(len(R.fetch_valledaosta(client)[0]), 6)
        self.assertEqual(client.posts[0][1]["$$xspsubmitid"], R.VDA_ALL)

    def test_a_short_list_is_an_error_not_a_reading(self):
        with self.assertRaises(ValueError):
            R.fetch_valledaosta(self.client(fixture("aosta_an.html").replace("Trovati 3", "Trovati 36")))


class SardegnaTests(unittest.TestCase):
    def acts(self):
        return by_key(R.parse_sardegna(json.loads(fixture("sardegna_posts.json"))))

    def test_a_bill_that_became_law(self):
        a = self.acts()["sar/XVII/pdl-248"]
        self.assertEqual((a["label"], a["presented"], a["initiative"]),
                         ("Proposta di legge n. 248", "2026-11-27", "DERIU and 9 other(s)"))
        self.assertEqual((a["status"], a["status_date"], a["law"], a["committee"]),
                         ("Approvata: diventata legge regionale n. 25/2026", "2026-11-27",
                          "l.r. 25/2026", "III Commissione"))
        self.assertTrue(a["title"].startswith("Modifiche e integrazioni alla legge regionale 21 settembre"))

    def test_a_bill_in_two_committees(self):
        a = self.acts()["sar/XVII/pdl-223"]
        self.assertEqual(a["status"], "Assegnata alla II Commissione e VI Commissione")
        self.assertIn("educazione affettiva", a["title"])
        self.assertIsNone(a["law"])

    def test_the_other_kinds(self):
        acts = self.acts()
        self.assertEqual(acts["sar/XVII/pdl-208-i"]["label"], "Disegno di legge n. 208, parte I")
        self.assertEqual(acts["sar/XVII/pdl-208-i"]["initiative"], "Giunta regionale")
        self.assertEqual(acts["sar/XVII/pln-6"]["status"], "Approvata in Aula")
        self.assertEqual(acts["sar/XVII/plip-1"]["number"], "1")
        self.assertEqual(acts["sar/XVII/plip-1"]["initiative"], "Comitato giovani dell’UDS")
        self.assertEqual((acts["sar/XVII/odg-113"]["status"], acts["sar/XVII/odg-113"]["status_date"]),
                         ("Approvato dal Consiglio regionale", "2026-11-24"))
        self.assertEqual(acts["sar/XVII/ris-12"]["status"], "Approvata dalla VI Commissione permanente")
        self.assertEqual(acts["sar/XVII/pdl-57"]["status"], "Ritirata")

    def test_a_motions_outcome(self):
        acts = self.acts()
        self.assertEqual((acts["sar/XVII/moz-132"]["status"], acts["sar/XVII/moz-132"]["status_date"]),
                         ("Approvata in Aula", "2026-12-01"))
        # '(Discussa in Aula il 17/12/2024 - Respinta in Aula il 17/12/2024)'
        self.assertEqual(acts["sar/XVII/moz-28"]["status"], "Respinta in Aula")
        self.assertEqual(R.sar_status("<p>Mozione n. 9</p><p>SORU, sulla mozione approvata in Aula il "
                                      "1/1/2025</p>", "MOZ")[0], None)

    def test_an_injected_script_is_never_read(self):
        # Posts of late 2024 carry a third-party loader the council did not write.
        self.assertIn("<script>", fixture("sardegna_posts.json"))
        a = self.acts()["sar/XVII/pdl-65"]
        self.assertEqual(a["law"], "l.r. 21/2024")
        self.assertNotIn("function", json.dumps(a))

    def test_pages_until_a_short_one_or_the_400_after_the_last(self):
        rows = fixture("sardegna_posts.json")
        n = len(json.loads(rows))
        client = FakeClient([(R.sar_url(1), rows)])
        acts, gaps = R.fetch_sardegna(client)
        self.assertEqual((len(acts), gaps, len(client.urls)), (n, 0, 1))
        full = json.dumps(json.loads(rows)[:1] * R.SAR_PAGE)

        class Last(FakeClient):
            def get_json(self, url, feed, slug, **kw):
                if url == R.sar_url(2):
                    raise R.FetchError(url, feed, slug, 1, "HTTP Error 400: Bad Request")
                return FakeClient.get_json(self, url, feed, slug, **kw)
        acts, gaps = R.fetch_sardegna(Last([(R.sar_url(1), full)]))
        self.assertEqual((len(acts), gaps), (R.SAR_PAGE, 0))

    @unittest.skipUnless(os.path.exists(TAX), "config/taxonomy-it.yaml is missing")
    def test_classified(self):
        tax = filt.load_taxonomy(TAX, country="it")
        acts = self.acts()
        self.assertIn(2, R.classify(tax, R.empty_watchlist(), acts["sar/XVII/pdl-59"]).issue_areas)
        self.assertIn(6, R.classify(tax, R.empty_watchlist(), acts["sar/XVII/pdl-223"]).issue_areas)


class StoreTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tax = filt.load_taxonomy(TAX, country="it")
        cls.wl = R.empty_watchlist()

    def test_classified_by_the_italian_taxonomy(self):
        conn = store()
        R.store_all(conn, lombardia(), self.tax, self.wl, "2026-10-12")
        areas = json.loads(conn.execute("SELECT areas FROM it_reg_acts WHERE "
                                        "act_key='lom/XII/pdl-212'").fetchone()[0])
        self.assertIn(10, areas)
        acts = R.parse_trento(fixture("trento_ddl.xml", "rb"), "DDL")
        R.store_all(conn, acts, self.tax, self.wl, "2026-10-12")
        row = conn.execute("SELECT areas FROM it_reg_acts WHERE title LIKE "
                           "'%suicidio medicalmente assistito%'").fetchone()
        self.assertIn(2, json.loads(row[0]))

    def test_lazio_and_toscana_on_our_ground(self):
        conn = store()
        R.store_all(conn, lazio("lazio_odgs.json", "odgs"), self.tax, self.wl, "2026-10-28")
        R.store_all(conn, R.parse_toscana(json.loads(fixture("toscana_pdl.json"))), self.tax,
                    self.wl, "2026-10-28")
        areas = dict(conn.execute("SELECT act_key, areas FROM it_reg_acts").fetchall())
        self.assertIn(12, json.loads(areas["laz/XII/odg-10"]))      # pedopornografia
        self.assertIn(6, json.loads(areas["tos/XII/pdl-45"]))       # educazione sessuo-affettiva
        self.assertNotIn(6, json.loads(areas["tos/XII/pdl-55"]))

    def test_a_dated_outcome_is_a_stage_move(self):
        conn = store()
        acts = lazio("lazio_proposte.json", "propostedilegge")
        R.store_all(conn, acts, self.tax, self.wl, "2026-10-05")
        a = by_key(acts)["laz/XII/pl-304"]
        a["status"], a["status_date"] = "Concluso; approvata", "2026-10-27"
        self.assertEqual(R.store_all(conn, acts, self.tax, self.wl, "2026-10-28")[3], 1)
        self.assertEqual(conn.execute("SELECT status_date, status_seen FROM it_reg_acts WHERE "
                                      "act_key='laz/XII/pl-304'").fetchone(), ("2026-10-27", 0))

    def test_the_first_sighting_is_never_a_change(self):
        conn = store()
        acts = R.parse_trento(fixture("trento_ddl.xml", "rb"), "DDL")
        n, ours, new, moved = R.store_all(conn, acts, self.tax, self.wl, "2026-10-05")
        self.assertEqual((new, moved), (3, 0))
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM it_reg_acts WHERE status_date IS "
                                      "NOT NULL").fetchone()[0], 0)
        # Unchanged a week later: nothing moved.
        self.assertEqual(R.store_all(conn, acts, self.tax, self.wl, "2026-10-12")[3], 0)

    def test_a_changed_status_is_stamped_with_the_run_that_saw_it(self):
        conn = store()
        acts = R.parse_trento(fixture("trento_ddl.xml", "rb"), "DDL")
        R.store_all(conn, acts, self.tax, self.wl, "2026-10-05")
        acts[0]["status"] = "Approvato"
        self.assertEqual(R.store_all(conn, acts, self.tax, self.wl, "2026-10-12")[3], 1)
        row = conn.execute("SELECT status, status_date, status_seen, first_seen, last_seen FROM "
                           "it_reg_acts WHERE act_key=?", (acts[0]["key"],)).fetchone()
        self.assertEqual(row, ("Approvato", "2026-10-12", 1, "2026-10-05", "2026-10-12"))
        # The week after, unchanged: the stamp stays.
        R.store_all(conn, acts, self.tax, self.wl, "2026-10-19")
        self.assertEqual(conn.execute("SELECT status_date, status_seen FROM it_reg_acts WHERE "
                                      "act_key=?", (acts[0]["key"],)).fetchone(),
                         ("2026-10-12", 1))

    def test_a_dated_source_keeps_its_own_dates(self):
        conn = store()
        acts = lombardia()
        R.store_all(conn, acts, self.tax, self.wl, "2026-10-05")
        a = by_key(acts)["lom/XII/pdl-212"]
        a["status_date"], a["status"] = "2026-10-09", "Nominato Relatore"
        self.assertEqual(R.store_all(conn, acts, self.tax, self.wl, "2026-10-12")[3], 1)
        self.assertEqual(conn.execute("SELECT status_date, status_seen FROM it_reg_acts WHERE "
                                      "act_key='lom/XII/pdl-212'").fetchone(), ("2026-10-09", 0))

    def test_watched_by_key_in_the_regional_section(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "watchlist-it.yaml")
            with open(path, "w") as fh:
                fh.write('bills: {}\nregional:\n  "mar/XII/pdl-72": {areas: [9], why: "test"}\n')
            a = by_key(R.parse_marche(marche_page()))["mar/XII/pdl-72"]
            res = R.classify(self.tax, self.wl, a, watch_path=path)
        self.assertIn(9, res.issue_areas)
        self.assertIn("watch:mar/XII/pdl-72", res.watchlist_hits)

    def test_reclassify_is_offline(self):
        conn = store()
        R.store_all(conn, lombardia(), self.tax, self.wl, "2026-10-12")
        conn.execute("UPDATE it_reg_acts SET areas='[]', tier=NULL")
        R.reclassify(conn, self.tax)
        self.assertIn(10, json.loads(conn.execute(
            "SELECT areas FROM it_reg_acts WHERE act_key='lom/XII/pdl-212'").fetchone()[0]))


@unittest.skipUnless(os.path.exists(TAX), "config/taxonomy-it.yaml is missing")
class MainTests(unittest.TestCase):
    def test_a_council_that_fails_is_a_gap_not_the_run(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "s.db")
            client = FakeClient([(R.lom_url(), fixture("lombardia.json"))])
            orig = R.HttpClient
            R.HttpClient = lambda **kw: client
            try:
                rc = R.main(["--db", path, "--region", "lom", "mar"])
            finally:
                R.HttpClient = orig
            conn = sqlite3.connect(path)
            self.assertEqual(rc, 3)
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM it_reg_acts").fetchone()[0], 3)
            gaps = [r[0] for r in conn.execute("SELECT detail FROM gaps WHERE feed='it-regions'")]
            self.assertEqual(len(gaps), 1)
            self.assertIn("Marche: not read", gaps[0])
            conn.close()


@unittest.skipUnless(os.path.exists(TAX), "config/taxonomy-it.yaml is missing")
class RobotsAtRunTime(unittest.TestCase):
    """robots.txt is asked on every run, before any request (src/robots_guard)."""

    def run_main(self, robots, regions=("lom", "cam")):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "s.db")
            inner = FakeClient([(R.lom_url(), fixture("lombardia.json")),
                                (R.CAM_LIST, fixture("campania_p0.html")),
                                (R.CAM_LIST + "?page=1", fixture("campania_p1.html"))])
            serving = RobotsServing(inner, robots)
            orig = R.HttpClient
            R.HttpClient = lambda **kw: serving
            try:
                rc = R.main(["--db", path, "--region"] + list(regions))
            finally:
                R.HttpClient = orig
            conn = sqlite3.connect(path)
            gaps = [r[0] for r in conn.execute("SELECT detail FROM gaps WHERE feed='it-regions'")]
            regions_stored = {r[0] for r in conn.execute("SELECT DISTINCT region FROM it_reg_acts")}
            conn.close()
            return rc, gaps, regions_stored, inner, serving

    def test_a_disallowed_path_is_skipped_with_a_gap(self):
        rc, gaps, stored, inner, _ = self.run_main(
            {"www.cr.campania.it": fixture("../robots/campania-disallow-leggi.txt")})
        self.assertEqual(rc, 3)
        self.assertEqual(stored, {"lom"})
        self.assertFalse(any("campania" in u for u in inner.urls))
        self.assertEqual(len(gaps), 1)
        self.assertIn("Campania: not read", gaps[0])
        self.assertIn("robots.txt disallows", gaps[0])

    def test_a_503_robots_txt_skips_the_host(self):
        rc, gaps, stored, inner, _ = self.run_main({"www.dati.lombardia.it": 503})
        self.assertEqual(rc, 3)
        self.assertEqual(stored, {"cam"})
        self.assertFalse(any("lombardia" in u for u in inner.urls))
        self.assertEqual(len(gaps), 1)
        self.assertIn("Lombardia: not read", gaps[0])
        self.assertIn("unreachable", gaps[0])

    def test_a_404_robots_txt_allows(self):
        rc, gaps, stored, inner, serving = self.run_main({})
        self.assertEqual((rc, gaps), (0, []))
        self.assertEqual(stored, {"lom", "cam"})
        self.assertEqual(sorted(set(serving.robots_asked)),
                         ["www.cr.campania.it", "www.dati.lombardia.it"])

    def test_robots_is_read_once_per_host_per_run(self):
        _, _, _, _, serving = self.run_main({"www.cr.campania.it": fixture("../robots/allow-us.txt")},
                                            regions=("cam",))
        self.assertEqual(serving.robots_asked, ["www.cr.campania.it"])


class HomePageClosedTests(unittest.TestCase):
    """src/country_home's regional table drops finished acts, never live ones."""

    def test_finished_italian_statuses(self):
        from src import country_home as ch
        for st in ("Concluso; approvata", "Approvato; l.r. 23/2026", "Respinto", "Ritirato",
                   "Decaduto", "Approvato; Aula: approvato"):
            self.assertTrue(ch._CLOSED.search(st), st)
        # Lombardia: approved in committee only, still in passage.
        for st in ("Preso in carico da Commissioni; commissione: approvato", "In corso",
                   "Commissione", "Aula"):
            self.assertFalse(ch._CLOSED.search(st), st)


class SchemaTests(unittest.TestCase):
    def test_declared_and_created(self):
        self.assertIn("it_reg_acts", db.TABLES)
        self.assertIn("it_reg_acts", it_store.TABLES)
        conn = db.init_db(sqlite3.connect(":memory:"))
        cols = {r[1] for r in conn.execute("PRAGMA table_info(it_reg_acts)")}
        self.assertTrue({"act_key", "region", "status_seen", "last_seen", "areas"} <= cols)
        it_store.ensure_schema(conn)   # idempotent


ACT = ("INSERT INTO it_reg_acts (act_key, region, kind, legislature, number, label, title, "
       "presented, status, status_date, status_seen, initiative, committee, law, url, areas, "
       "matched_terms, tier) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)")


class EditionTests(unittest.TestCase):
    def setUp(self):
        self.conn = store()
        self.conn.execute(ACT, ("lom/XII/pdl-212", "lom", "Pdl", "XII", "212",
                                "Progetto di legge n. 212/XII",
                                "Disposizioni regionali per la preservazione della fertilità e "
                                "per l'accesso alla crioconservazione delle cellule riproduttive",
                                "2026-10-02", "Preso in carico da Commissioni", "2026-10-06", 0,
                                "Nicola DI MARCO and 2 other(s)",
                                "III Commissione permanente - Sanità", None,
                                "https://example.org/212", "[10]", '["crioconservazione"]', 1))
        self.conn.execute(ACT, ("mar/XII/pdl-8", "mar", "PDL", "XII", "8",
                                "Proposta di legge n. 8/XII",
                                "Procedure e tempi per l'assistenza sanitaria regionale al "
                                "suicidio medicalmente assistito", "2025-11-21", "Respinta",
                                "2026-10-12", 1, "Mangialardi", None, None, None, "[2]",
                                '["suicidio medicalmente assistito"]', 1))
        self.conn.execute(ACT, ("cam/XII/1", "cam", "PDL", "XII", "1",
                                "Proposta di legge n. 1/XII", "Norme sul commercio",
                                "2026-10-08", None, None, 0, None, None, None, None, "[]", "[]",
                                None))
        self.conn.execute(ACT, ("tn/XVII/at1", "tn", "MOZ", "XVII", None, "Mozione n. /XVII",
                                "Culle per la vita", "2024-06-06", "Approvata", None, 0, None,
                                None, None, None, "[1]", '["culle per la vita"]', 2))
        self.dir = tempfile.mkdtemp()

    def render(self, since="2026-10-05"):
        return ce.render(self.conn, it_ed.COUNTRY, "2026-10-12", since=since, directory=self.dir)

    def test_the_section_shows_new_and_moved_acts_on_our_ground(self):
        text = self.render()
        self.assertIn("## Regional councils", text)
        section = text.split("## Regional councils", 1)[1]
        self.assertIn("### Lombardia", section)
        self.assertIn("lom/XII/pdl-212", section)
        self.assertIn("Progetto di legge n. 212/XII, Consiglio regionale, Lombardia", section)
        self.assertIn("### Marche", section)
        self.assertIn("**Stage move** · mar/XII/pdl-8", section)
        self.assertIn("status change seen by the weekly run of 12 October 2026", section)
        self.assertIn("Status: “Respinta”", section)
        # Off our ground, and outside the window.
        self.assertNotIn("cam/XII/1", section)
        self.assertNotIn("tn/XVII/at1", section)
        self.assertIn("2 regional item(s) on our ground", section)

    def test_quiet_national_week_still_gets_the_section_at_the_end(self):
        text = self.render()
        self.assertIn("A quiet week", text)
        self.assertNotIn("## Watchlist", text)
        self.assertGreater(text.index("## Regional councils"), text.index("A quiet week"))

    def test_the_window_is_the_editions_own(self):
        text = self.render(since="2026-10-10")
        section = text.split("## Regional councils", 1)[1]
        self.assertNotIn("lom/XII/pdl-212", section)   # presented 2 Oct, moved 6 Oct
        self.assertIn("mar/XII/pdl-8", section)

    def test_nothing_in_the_window(self):
        self.conn.execute("DELETE FROM it_reg_acts WHERE act_key IN ('lom/XII/pdl-212', "
                          "'mar/XII/pdl-8')")
        section = self.render().split("## Regional councils", 1)[1]
        self.assertIn("Nothing on our ground in the councils read", section)

    def test_before_the_watchlist_when_there_is_one(self):
        text = it_ed.post_render(self.conn, it_ed.COUNTRY, "2026-10-12",
                                 "_x. Edition 2, covering 6 October 2026 to 12 October 2026. "
                                 "Weekly._\n\n## Watchlist\n\nNone.\n", {})
        self.assertLess(text.index("## Regional councils"), text.index("## Watchlist"))

    def test_no_section_without_regional_acts(self):
        conn = sqlite3.connect(":memory:")
        it_store.ensure_schema(conn)
        self.assertEqual(it_ed.post_render(conn, it_ed.COUNTRY, "2026-10-12", "text", {}), "text")
        bare = sqlite3.connect(":memory:")
        self.assertEqual(it_ed.post_render(bare, it_ed.COUNTRY, "2026-10-12", "text", {}), "text")

    def test_coverage_names_the_councils(self):
        line = next(c for c in it_ed.COUNTRY.coverage if "IT3" in c)
        for name in ("Lombardia", "Lazio", "Campania", "Toscana", "Marche", "Trento"):
            self.assertIn(name, line)


class Sicilia(unittest.TestCase):
    """One page a bill (eDemocracy), read on 13 December 2026: the texts cut to their first lines."""

    class Client(FakeClient):
        def get_text(self, url, feed, slug, **kw):
            n = int(url.rsplit("=", 1)[-1])
            self.urls.append(n)
            if n in self.pages:
                return self.pages[n]
            raise R.FetchError(url, feed, slug, 1, urllib.error.HTTPError(url, self.code, "Error", {}, None))
        code = 500

    def pages(self):
        return {n: fixture("sicilia_{0}.html".format(n)) for n in (8400, 8939, 9300, 9550)}

    def test_a_bill(self):
        a = {n: R.parse_sicilia(p, n) for n, p in self.pages().items()}
        self.assertEqual(("sic/XVIII/8400", "110", "2022-12-01", "Assegnato per esame", "2022-12-05", "I"),
                         tuple(a[8400][k] for k in ("key", "number", "presented", "status", "status_date", "committee")))
        self.assertIn("LGBT", a[8400]["title"])
        self.assertTrue(a[9550]["initiative"].startswith("Campo, Adorno"))
        self.assertEqual("III", a[9550]["committee"])
        self.assertEqual("Approvato dall'Assemblea", a[8939]["status"])
        # its heading says "n. 0 del": the number and day come from its texts
        self.assertEqual(("Disegno di legge n. 976 stralcio", "2025-07-30", "Concluso: legge approvata il 7 agosto 2025"),
                         (a[9300]["label"], a[9300]["presented"], a[9300]["status"]))
        self.assertIsNone(R.parse_sicilia("<html><title>Error report</title></html>", 1))

    def test_the_walk(self):
        client = self.Client(self.pages())
        with mock.patch.object(R, "SIC_MISSES", 5), mock.patch.object(R, "SIC_LATE", 3):
            acts, gaps = R.fetch_sicilia(client, known=[(8400, False), (9298, True), (8939, False)])
        self.assertEqual(0, gaps)
        self.assertEqual([9295, 9296, 9297, 9299, 9300, 9301, 9302, 9303, 9304, 9305, 8400, 8939], client.urls)
        self.assertEqual([9300, 8400, 8939], [int(a["key"].rsplit("/")[-1]) for a in acts])

    def test_a_host_that_refuses_is_not_a_missing_page(self):
        client = self.Client({})
        client.code = 503
        with self.assertRaises(R.FetchError):
            R.fetch_sicilia(client, known=[(9300, False)])
        client.code = 500
        with self.assertRaises(ValueError):
            R.fetch_sicilia(client)

    def test_ours_are_read_again_first(self):
        conn = db.init_db(db.connect(":memory:"))
        tax = filt.load_taxonomy(R.TAXONOMY_IT, country="it")
        acts = [R.parse_sicilia(p, n) for n, p in self.pages().items()]
        R.store_all(conn, acts, tax, R.empty_watchlist(), "2026-12-13")
        known = R.sicilia_known(conn)
        self.assertEqual(8400, known[0][0])
        self.assertEqual({8400: False, 8939: False, 9300: True, 9550: False}, dict(known))


if __name__ == "__main__":
    unittest.main()
