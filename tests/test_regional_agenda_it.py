"""Italy's regional forward agendas (src/regional_agendas/it.py): parsers on
trimmed live captures of 16 October 2026, an end-to-end collect with
FakeClient, and a dead host. Abruzzo's (abr_*) are replies of 10 December
2026 through the Italian in-country route (config/geo_routes.yaml): the
'Calendario sedute' view and the convocation PDF as the text pypdf
extracts. Sardegna's (sar_*) are panels of its convocation pages of 10
December 2026. No network; no pypdf needed."""
import json
import os
import sys
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import regional_agenda as ra  # noqa: E402
from src.regional_agendas import it  # noqa: E402
from tests.test_regional_agenda import FakeClient, load_fixture, store  # noqa: E402


def fx(name):
    return load_fixture("it", name)


class LazioTest(unittest.TestCase):
    def test_home_agenda(self):
        es = it.parse_laz_home(fx("laz_home.html"), "2026-10-16")
        self.assertEqual(len(es), 9)
        self.assertEqual((es[0]["date"], es[0]["time"], es[0]["cid"]), ("2026-10-19", "10:00", "4"))
        self.assertTrue(es[0]["body"].startswith("IV Commissione - Bilancio"))
        self.assertIn("Sanità", [e for e in es if e["cid"] == "7"][0]["body"])

    def test_committee_sittings(self):
        s = it.parse_laz_committee(fx("laz_comm_7.html"), "VII Commissione", "2026-10-16", "7")
        items = s[("2026-10-20", "14:00")]
        self.assertEqual(len(items), 2)
        self.assertTrue(items[1]["business"].startswith("proposta di legge regionale n. 287"))
        self.assertEqual(items[1]["item_order"], 2)
        self.assertEqual(items[0]["meeting_id"], "laz-7-2026-10-20-63")


class CampaniaSiciliaTest(unittest.TestCase):
    def test_campania(self):
        ss = it.parse_cam_list(fx("cam_odg.html"))
        self.assertEqual(len(ss), 1)
        self.assertEqual((ss[0]["date"], ss[0]["title"], ss[0]["id"]),
                         ("2026-11-11", "Seduta Monotematica", "36095"))
        items = it.parse_cam_convocation(fx("cam_conv_36095.txt"), ss[0])
        self.assertEqual(len(items), 2)
        self.assertIn("Aree interne della Campania", items[0]["business"])
        self.assertEqual(items[0]["item_time"], "12:30")

    def test_sicilia(self):
        dates = it.parse_ars_dates(fx("sic_commissione.html"))
        self.assertIn("2026-10-20", dates)
        self.assertIn("2026-10-21", dates)
        frag = json.loads(fx("sic_commissione_20261020.json"))["html"]
        got = it.parse_ars_day(frag, "2026-10-20", "commissione")
        # 'I - Affari Istituzionali' is cancelled ('disdetta'): dropped
        self.assertEqual(len(got), 1)
        self.assertTrue(got[0]["body"].startswith("Commissione d'inchiesta e vigilanza"))
        self.assertEqual((got[0]["item_time"], got[0]["business"]), ("12:00", ""))
        frag = json.loads(fx("sic_commissione_20261021.json"))["html"]
        self.assertEqual(it.parse_ars_day(frag, "2026-10-21", "commissione"), [])


class EmrToscanaTest(unittest.TestCase):
    def test_ics(self):
        evs = it.parse_ics(fx("emr_agenda.ics"))
        aula = [e for e in evs if e["start"].startswith("20261020")][0]
        self.assertTrue(aula["summary"].startswith("Due giorni di Aula: progetti di legge su cultura"))
        self.assertEqual(it.emr_body(aula["summary"]), "Aula")
        self.assertEqual(it.emr_body("Progetti di legge su celiachia e interrogazioni in "
                                     "Commissione Salute"), "Commissione Salute")
        self.assertEqual(it.emr_body("In Commissione cultura discussione"), "Commissione Cultura")

    def test_toscana(self):
        cal = it.parse_tos_calendar(fx("tos_prox.html"))
        self.assertEqual(cal[0], ("2026-10-20", "seduta pomeridiana del consiglio regionale"))
        self.assertIn("2027-01-12", [d for d, _ in cal])
        date, time, items = it.parse_tos_odg(fx("tos_odg.html.gz"))
        self.assertEqual((date, time), ("2026-10-20", "14:30"))
        self.assertTrue(items[0]["business"].startswith("Interrogazione n. 131: In merito alle azioni"))
        self.assertTrue(any("niqab" in i["business"] for i in items))
        pdl = [i for i in items if i["reference"] == "Pdl 54"][0]
        self.assertIn("ARPAT", pdl["business"])
        self.assertTrue(pdl["detail"].startswith("PRIMA"))


class MarcheTrentoCalabriaTest(unittest.TestCase):
    def test_marche(self):
        idx = it.parse_mar_index(fx("mar_index.html.gz"))
        self.assertEqual(idx[0], ("951", "2026-10-20"))
        date, time, items = it.parse_mar_odg(fx("mar_odg_951.html.gz"), "951")
        self.assertEqual((date, time), ("2026-10-20", "10:00"))
        self.assertGreater(len(items), 30)
        self.assertEqual(items[0]["reference"], "n. 472")
        self.assertEqual(items[0]["detail"], "Interrogazioni a risposta immediata")
        self.assertFalse(any(i["business"].startswith("IL PRESIDENTE") for i in items))

    def test_trento(self):
        cs = it.parse_tn(fx("tn_conv.html.gz"))
        council = [c for c in cs if c["body"] == "Consiglio provinciale"]
        self.assertEqual([(c["date"], c["time"]) for c in council],
                         [("2026-10-23", "09:30"), ("2026-10-23", "14:30")])
        self.assertTrue(all(c["url"].startswith(it.TN + "/_layouts/") for c in cs))

    def test_calabria(self):
        urls = it.parse_cal_home(fx("cal_home.html"))
        self.assertEqual(len(urls), 4)
        u = [x for x in urls if "Comm=Sesta" in x][0]
        items = it.parse_cal_odg(fx("cal_odg_sesta.html"), u)
        self.assertEqual(len(items), 3)
        self.assertEqual((items[0]["dated"], items[0]["item_time"]), ("2026-10-20", "11:00"))
        self.assertTrue(items[0]["body"].startswith("Sesta Commissione"))
        self.assertEqual(items[0]["reference"], "Proposta di Legge n.81/13^")
        self.assertNotIn("Relatore", items[0]["business"])


class AbruzzoTest(unittest.TestCase):
    def test_list_and_convocation(self):
        ss = it.parse_abr_list(fx("abr_agenda.html"))
        self.assertEqual(len(ss), 1)
        self.assertEqual((ss[0]["date"], ss[0]["time"], ss[0]["id"]), ("2026-12-16", "15:00", "20261216"))
        self.assertTrue(ss[0]["url"].endswith("/documenti/20261216-prot0011768-2026.pdf"))
        items = it.parse_abr_convocation(fx("abr_conv_20261216.txt"), ss[0])
        self.assertEqual(len(items), 7)
        self.assertEqual(items[1]["reference"], "Progetto di legge n. 18/2024")   # 'n .' mended
        self.assertIn("elezione del Consiglio regionale", items[1]["business"])
        self.assertEqual(items[0]["item_time"], "15:00")
        self.assertEqual(items[6]["reference"], "Risoluzione n. 58/V")
        self.assertTrue(items[6]["detail"].startswith("Risoluzioni iscritte"))
        self.assertFalse(any("Cordiali" in i["business"] or "Sospiri" in i["business"] for i in items))

    def test_read_abr(self):
        ss = it.parse_abr_list(fx("abr_agenda.html"))
        pages = {it.ABR_AGENDA: fx("abr_agenda.html"), ss[0]["url"]: b"%PDF"}
        with mock.patch.object(it, "pdf_text", return_value=fx("abr_conv_20261216.txt")):
            read = it.read_abr(FakeClient(pages), ra.Ctx("2026-12-10", "2027-02-04"))
        self.assertEqual(len(read.items), 7)
        self.assertEqual(read.units, [ra.window("2026-12-10", "2027-02-04")])
        self.assertEqual({i["meeting_id"] for i in read.items}, {"abr-20261216"})

    def test_a_failed_convocation_is_a_gap(self):
        read = it.read_abr(FakeClient({it.ABR_AGENDA: fx("abr_agenda.html")}),
                           ra.Ctx("2026-12-10", "2027-02-04"))
        self.assertEqual((read.items, read.units, len(read.gaps)), ([], [], 1))


class SardegnaTest(unittest.TestCase):
    def ctx(self, today="2026-12-01"):
        return ra.Ctx(today, "2027-02-04")

    def sittings(self, name, today="2026-12-01"):
        out = {}
        for i in it.parse_sar_week(fx(name), it.SAR + "/convocazione/x-2026/", self.ctx(today)):
            out.setdefault((i["body"], i["dated"], i["item_time"]), []).append(i)
        return out

    def test_the_assembly(self):
        items = it.parse_sar_aula(fx("sar_aula.html"), self.ctx("2026-11-20"))
        first = [i for i in items if i["dated"] == "2026-11-24"]
        self.assertEqual(len(first), 13)
        self.assertEqual((first[0]["item_time"], first[1]["reference"]), ("10:00", "MOZIONE N. 127"))
        self.assertEqual(first[1]["url"], "https://www.consregsardegna.it/xviilegislatura/mozioni/127/")
        last = [i for i in items if i["dated"] == "2026-12-01"]
        self.assertEqual([i["business"] for i in last], ["Prosecuzione dell'ordine del giorno"])
        self.assertEqual(last[0]["meeting_id"], "sar-consiglio-regionale-2026-12-01-1130")

    def test_an_order_of_business_reprinted_replaces_the_first(self):
        # 23 July 2026, 'A integrazione e modifica dell'ordine del giorno
        # ... già convocata ... per martedì 28 luglio': the whole list again
        items = [i for i in it.parse_sar_aula(fx("sar_aula.html"), self.ctx("2026-07-20"))
                 if i["dated"] == "2026-07-28"]
        self.assertEqual(len(items), 5)
        self.assertEqual({i["item_time"] for i in items}, {"15:30"})

    def test_a_postponed_sitting_moves(self):
        # 'già prevista per giovedì 22 gennaio 2026 ... è posticipata ... a'
        items = it.parse_sar_aula(fx("sar_aula.html"), ra.Ctx("2026-01-20", "2026-02-01"))
        self.assertEqual([i["dated"] for i in items if i["item_time"] == "10:00" and
                          i["dated"] == "2026-01-22"], [])
        self.assertEqual(len(items), 1)

    def test_a_committee_week(self):
        s = self.sittings("sar_settimana_1212.html")
        # III: 9 December, put off to the 10th at 10, then to 14:30, same order of business
        self.assertEqual([k for k in s if k[0] == "III Commissione"],
                         [("III Commissione", "2026-12-10", "14:30")])
        self.assertTrue(s[("III Commissione", "2026-12-10", "14:30")][0]["business"]
                        .startswith("Disegno di legge n. 241/P"))
        # V: a sitting, its afternoon, and a later notice adding a point
        self.assertEqual(len(s[("V Commissione", "2026-12-10", "11:00")]), 5)
        self.assertEqual(len(s[("V Commissione", "2026-12-10", "15:30")]), 4)

    def test_a_cancelled_committee_sitting_goes_and_joint_ones_stay(self):
        s = self.sittings("sar_settimana_1205.html")
        # I: 3 December 10:30 'rinviata a data da destinarsi'; 12:30 stands
        self.assertEqual([k for k in s if k[0] == "I Commissione"],
                         [("I Commissione", "2026-12-03", "12:30")])
        got = s[("II Commissione", "2026-12-03", "10:30")]
        self.assertEqual((got[0]["reference"], len(got)), ("P.L. 223", 2))
        self.assertIn("educazione affettiva", got[0]["business"])
        # VI: 'Ad integrazione della precedente convocazione': a sitting of its own
        self.assertEqual([i["reference"] for i in s[("VI Commissione", "2026-12-03", "12:30")]],
                         ["P.L. 246"])

    def test_a_postponement_with_a_misprinted_date(self):
        # 25 November 2026: 'convocata per giovedì 265 novembre 2026, sono rinviati ...'
        page = ('<div class="sow-accordion-panel "><div class="sow-accordion-title x">IV Commissione</div>'
                '<div class="siteorigin-widget-tinymce textwidget"><p>I lavori della Quarta Commissione, '
                'convocata per giovedì 265 novembre 2026, sono rinviati a data da destinarsi.</p><p>...</p>'
                '<p>La Quarta Commissione è convocata <strong>giovedì 26 novembre 2026, alle ore 15:30</strong>, '
                'con il seguente ordine del giorno:</p><ol><li>Audizione</li></ol></div></div>')
        self.assertEqual(it.parse_sar_week(page, "x-2026/", self.ctx("2026-11-20")), [])

    def test_the_weeks_still_ahead(self):
        weeks = it.parse_sar_weeks(fx("sar_commissioni.html"), "2026-12-05")
        self.assertEqual([d for _, d in weeks], ["2026-12-19", "2026-12-12", "2026-12-05"])

    def test_read_sar(self):
        weeks = it.parse_sar_weeks(fx("sar_commissioni.html"), "2026-12-10")
        pages = {it.SAR_AULA: fx("sar_aula.html"), it.SAR_COMM: fx("sar_commissioni.html"),
                 weeks[0][0]: fx("sar_settimana_1219.html"), weeks[1][0]: fx("sar_settimana_1212.html")}
        read = it.read_sar(FakeClient(pages), self.ctx("2026-12-10"))
        self.assertEqual(read.gaps, [])
        self.assertEqual(read.units, [ra.window("2026-12-10", "2027-02-04")])
        self.assertEqual({i["dated"] for i in read.items}, {"2026-12-10", "2026-12-17"})
        # a week that fails is a gap, and nothing unread is pruned
        del pages[weeks[1][0]]
        read = it.read_sar(FakeClient(pages), self.ctx("2026-12-10"))
        self.assertEqual(len(read.gaps), 1)
        self.assertNotIn(ra.window("2026-12-10", "2027-02-04"), read.units)

    def test_a_page_without_panels_is_a_gap(self):
        pages = {it.SAR_AULA: "<html></html>", it.SAR_COMM: fx("sar_commissioni.html")}
        self.assertTrue(it.read_sar(FakeClient(pages), self.ctx("2027-01-04")).gaps)


class CollectTest(unittest.TestCase):
    def test_collect_end_to_end_and_dead_host(self):
        pages = {
            it.LAZ: fx("laz_home.html"),
            it.LAZ_COMM.format("7"): fx("laz_comm_7.html"),
            it.LAZ_COMM.format("5"): fx("laz_comm_5.html"),
            it.TOS_PROX: fx("tos_prox.html"),
            it.TOS_ODG: fx("tos_odg.html.gz"),
            it.EMR_ICS: fx("emr_agenda.ics"),
            it.CAM_ODG: fx("cam_odg.html"),
            "https://www.cr.campania.it/crccmsintegrationservices/rest/services/documentale/"
            "prendiDocumento?id=292741": b"PDF",
        }
        client = FakeClient(pages)
        conn = store()
        with mock.patch.object(it, "pdf_text", return_value=fx("cam_conv_36095.txt")):
            s = ra.collect(conn, "it", client, "2026-10-16", days=56,
                           regions=["laz", "tos", "emr", "cam", "ven"], log=lambda *a: None)
        self.assertEqual(s["read"], ["laz", "tos", "emr", "cam"])
        self.assertEqual(s["blocked"], ["ven"])
        rows = {}
        for r in conn.execute("SELECT * FROM regional_agenda"):
            rows.setdefault(r["region"], []).append(r)
        # Lazio: the committees whose pages were not served are gaps; VII is read
        self.assertTrue(any(r["meeting_id"] == "laz-7-2026-10-20-63" and r["business"]
                            for r in rows["laz"]))
        tos = rows["tos"]
        self.assertTrue(any(json.loads(r["areas"]) for r in tos))       # the niqab motion
        self.assertTrue(any(r["item_type"] == ra.TBA and r["dated"] == "2026-11-03" for r in tos))
        self.assertEqual(len(rows["cam"]), 2)
        n_tos = len(tos)

        s2 = ra.collect(conn, "it", FakeClient({}), "2026-10-17", days=56, regions=["tos"],
                        log=lambda *a: None)
        self.assertEqual(s2["gap"], ["tos"])
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM regional_agenda WHERE region='tos'")
                         .fetchone()[0], n_tos)
        gaps = [r[0] for r in conn.execute("SELECT detail FROM gaps WHERE feed='it-regional-agenda'")]
        self.assertTrue(any("Toscana" in g and "stored rows kept" in g for g in gaps))

    def test_lombardia(self):
        agenda = fx("lom_agenda.html")
        url = it.lom_search(agenda, "2026-12-07", "2027-02-01")
        # seven weeks in Rome's time: midnight of the 7th to the end of 1 February
        self.assertTrue(url.startswith("https://www.consiglio.regione.lombardia.it/wps/portal/crl/home/attivita/"
                                       "lavori-dell-assemblea/agenda/!ut/p/z1/"))
        self.assertIn("/p0/IZ7_", url)
        self.assertIn("&data_inizio=1796598000000&data_fine=1801522799999&calendar=true", url)
        self.assertIsNone(it.lom_search("<html></html>", "2026-12-07", "2027-02-01"))
        found = json.loads(fx("lom_riunioni.json"))["risultati"]
        pdfs = [it.lom_meeting(r)["pdfs"] for r in found]
        client = FakeClient({it.LOM_AGENDA: agenda, url: fx("lom_riunioni.json"),
                             pdfs[1][0]: b"six", pdfs[2][0]: b"eight"})
        texts = {b"six": fx("lom_odg_vi.txt"), b"eight": fx("lom_odg_viii.txt")}
        with mock.patch.object(it, "pdf_text", texts.get):
            r = it.read_lom(client, ra.Ctx("2026-12-07", "2027-02-01"))
        self.assertEqual((r.gaps, r.units), ([], [ra.window("2026-12-07", "2027-02-01")]))
        self.assertEqual([(i["dated"], i["item_time"], i["body"], i["reference"]) for i in r.items], [
            ("2026-12-09", "13:00", "Commissione II Affari istituzionali", None),
            ("2026-12-09", "10:00", "Commissione VI Ambiente Energia Protezione civile", "PAR n. 100"),
            ("2026-12-09", "10:00", "Commissione VI Ambiente Energia Protezione civile", "PAR n. 101"),
            ("2026-12-09", "15:30", "Commissione VIII Agricoltura montagna foreste e parchi", None),
            ("2026-12-15", "10:00", "Consiglio regionale", None)])
        # a PDF that is listed and gone leaves the meeting, under its committee's page
        self.assertEqual(r.items[0]["business"], "")
        self.assertTrue(r.items[0]["url"].endswith("/II-commissione-affari-istituzionali"))
        self.assertTrue(r.items[1]["business"].startswith("Regolamento regionale di definizione"))
        self.assertTrue(r.items[3]["business"].startswith("Audizione in merito al Pdl n. 143"))
        self.assertEqual(r.items[4]["detail"], "Assemblea")

    def test_lombardia_a_part_answer_prunes_nothing(self):
        agenda = fx("lom_agenda.html")
        url = it.lom_search(agenda, "2026-12-14", "2027-02-01")
        reply = fx("lom_riunioni.json").replace('"availableResults": 4', '"availableResults": 40')
        r = it.read_lom(FakeClient({it.LOM_AGENDA: agenda, url: reply}), ra.Ctx("2026-12-14", "2027-02-01"))
        self.assertEqual((len(r.gaps), r.units), (1, [ra.meeting(r.items[0]["meeting_id"])]))

    def test_basilicata(self):
        page, opened = fx("bas_convocazioni.html"), fx("bas_convocazione_91.html")
        rows = it.parse_bas_list(page)
        self.assertEqual([(r[0], r[1], r[2]) for r in rows[:2]],
                         [("0", "91", "2026-12-01"), ("1", "90", "2026-11-24")])
        form = it.bas_form(page, "0")
        self.assertEqual((form["__VIEWSTATE"], form["__EVENTARGUMENT"]), ("abc=", "Select$0"))

        class Opens(FakeClient):
            def post_form(self, url, fields, feed, slug, **kw):
                return opened
        r = it.read_bas(Opens({it.BAS_CONV: page}), ra.Ctx("2026-11-25", "2027-01-20"))
        self.assertEqual((len(r.items), r.gaps), (1, []))
        i = r.items[0]
        self.assertEqual((i["dated"], i["item_time"], i["business"], i["meeting_id"]),
                         ("2026-12-01", "9:30", "", "bas-91"))
        self.assertIn("Aula Dinardo", i["detail"])
        # none to come is an answer, not a gap
        r = it.read_bas(Opens({it.BAS_CONV: page}), ra.Ctx("2026-12-11", "2027-01-20"))
        self.assertEqual((r.items, r.gaps, len(r.units)), ([], [], 1))
        r = it.read_bas(FakeClient({it.BAS_CONV: ""}), ra.Ctx("2026-12-11", "2027-01-20"))
        self.assertEqual((len(r.gaps), r.units), (1, []))

    def test_friuli(self):
        aula, organs = fx("fvg_aula.html"), fx("fvg_organi.html")
        rows = it.parse_fvg_rows(aula)
        self.assertEqual((rows[0][0], rows[0][1]), ("2026-12-10", ["Seduta 205 Ore 14:30", "CONSIGLIO REGIONALE"]))
        self.assertTrue(rows[0][2].endswith("agenda/%5B20261210_135200%5D_587902.pdf"))
        form = it.fvg_year(aula, 2026)
        self.assertEqual((form["__VIEWSTATE"], form[it.FVG_FIELD + "ddlLegislatura"],
                          form[it.FVG_FIELD + "ddlAnno"]), ("abc=", "786390", "2026"))
        self.assertIsNone(it.fvg_year(aula, 2027))          # not offered yet: asking answers an error
        pages = {it.FVG_AULA: aula, it.FVG_ORGANS: organs}
        for _, _, pdf in rows + it.parse_fvg_rows(organs):
            pages[pdf] = fx("fvg_odg_aula.txt" if (_, pdf) in [(r[1], r[2]) for r in rows] else "fvg_odg_comm.txt")
        with mock.patch.object(it, "pdf_text", lambda b: b.decode("utf-8")):
            r = it.read_fvg(FakeClient(pages), ra.Ctx("2026-12-11", "2027-02-05"))
        self.assertEqual((r.gaps, r.units), ([], [ra.window("2026-12-11", "2027-02-05")]))
        self.assertEqual([(i["dated"], i["item_time"], i["body"], i["business"]) for i in r.items],
                         [("2026-12-15", "10:00", "III Commissione permanente",
                           "Audizione delle prime firmatarie della petizione n. 24 (La Carnia e l’Alto Friuli "
                           "per la chirurgia senologica a Tolmezzo)"),
                          ("2026-12-15", "10:00", "III Commissione permanente", "Esame della petizione n. 24")])

    def test_friuli_assembly_orders_and_gaps(self):
        acts = it.parse_fvg_odg(fx("fvg_odg_aula.txt"))
        self.assertEqual(acts[-1], ("Bilancio di previsione per gli anni 2027-2029", "n. 105"))
        self.assertEqual(len(acts), 4)
        # no year given and no committees: this month's sittings stand, with gaps
        class Refuses(FakeClient):
            def post_form(self, *a, **k):
                return ""
        with mock.patch.object(it, "pdf_text", lambda b: None):
            r = it.read_fvg(Refuses({it.FVG_AULA: fx("fvg_aula.html")}), ra.Ctx("2026-12-10", "2026-12-31"))
        self.assertEqual(len(r.gaps), 4)                    # year, committees, two orders of the day
        self.assertEqual([i["item_time"] for i in r.items], ["14:30", "10:00"])
        self.assertTrue(all(u[0] == "meeting" for u in r.units))

    def test_puglia(self):
        base = it.PUG
        pages = {base + "odg": fx("pug_odg.html"), base + "comm/odg": fx("pug_comm.html"),
                 base + "comm/odg?page=2": "", base + "comm/odg/doc/1488": fx("pug_doc_1488.html"),
                 base + "comm/odg/doc/1489": fx("pug_doc_1488.html").partition("Atti iscritti")[0]}
        r = it.read_pug(FakeClient(pages), ra.Ctx("2026-12-11", "2027-02-05"))
        self.assertEqual(r.gaps, [])
        self.assertEqual(r.units, [ra.window("2026-12-11", "2027-02-05")])
        first = [i for i in r.items if i["meeting_id"] == "pug-comm-odg-1488"]
        self.assertEqual((len(first), first[0]["item_time"], first[0]["dated"]), (4, "15:00", "2026-12-14"))
        self.assertTrue(first[0]["body"].startswith("Commissione I - Programmazione"))
        self.assertTrue(first[2]["business"].startswith("Disegno di legge n. 188"))
        self.assertEqual((first[2]["reference"], first[2]["url"]),
                         ("DDL n. 316", "https://giac.consiglio.puglia.it/web/timeline/2846"))
        # no act down for it (a hearing): the sitting alone
        bare = [i for i in r.items if i["meeting_id"] == "pug-comm-odg-1489"]
        self.assertEqual([(i["business"], i["detail"]) for i in bare], [("", "Esame provv.")])

    def test_puglia_sitting_unread_or_postponed(self):
        page = fx("pug_comm.html").replace('<td class="pl-2">No</td>\n<td style', '<td class="pl-2">Si</td>\n<td style', 1)
        base = it.PUG
        r = it.read_pug(FakeClient({base + "odg": fx("pug_odg.html"), base + "comm/odg": page,
                                    base + "comm/odg?page=2": ""}), ra.Ctx("2026-12-11", "2027-02-05"))
        self.assertEqual((r.items, len(r.gaps), r.units), ([], 1, []))

    def test_valle_daosta(self):
        page = fx("vda_mese_202612.html")
        rows = it.parse_vda_month(page, "202612")
        self.assertEqual([(r[0], r[1], r[2]) for r in rows][:3],
                         [("2026-12-09", "9:00", "XVII-2026-0000028"), ("2026-12-10", "9:00", "XVII-2026-0000028"),
                          ("2026-12-14", "15:00", "XVII-2026-0000029")])
        empty = '<span class="xspTextLabel">1</span>'
        pages = {it.VDA_MONTH.format("202612"): page, it.VDA_MONTH.format("202701"): empty,
                 it.VDA_MONTH.format("202702"): empty, rows[2][3]: fx("vda_odg.html")}
        r = it.read_vda(FakeClient(pages), ra.Ctx("2026-12-11", "2027-02-05"))
        self.assertEqual((r.gaps, r.units), ([], [ra.window("2026-12-11", "2027-02-05")]))
        # the sitting's whole order of the day on its first day, its later days bare
        self.assertEqual([i["dated"][-2:] for i in r.items], ["14"] * 6 + ["15", "16", "17"])
        self.assertEqual([i["business"] for i in r.items[6:]], ["", "", ""])
        camper = r.items[4]
        self.assertEqual((camper["business"], camper["reference"], camper["item_time"]),
                         ("Camper prevenzione.", "Interrogazione con risposta scritta - 104/XVII: Manfrin Andrea", "15:00"))
        # an order of the day that does not open leaves the sitting, and a gap
        del pages[rows[2][3]]
        r = it.read_vda(FakeClient(pages), ra.Ctx("2026-12-11", "2027-02-05"))
        self.assertEqual((len(r.items), len(r.gaps)), (4, 1))

    def test_every_region_declared(self):
        self.assertEqual(len(it.REGIONS), 22)
        for code in ("ven", "bz"):
            self.assertEqual(it.REGIONS[code].status, "blocked")
        self.assertIsNotNone(it.REGIONS["sar"].reader)


if __name__ == "__main__":
    unittest.main()
