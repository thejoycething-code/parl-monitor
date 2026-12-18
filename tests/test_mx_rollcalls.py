"""Mexico's Chamber of Deputies: deputies, iniciativas, votes and positions
(tools/mx_rollcalls.py). No network.

The fixtures in tests/fixtures/mx/ are real pages saved by the scoping probe
of 9 October 2026 (tools/mx_probe.py, run from a GitHub runner), trimmed:
the deputies list keeps two deputies per group, the two group lists keep
four and three deputies, and sitl_est_2_trimmed.html is the real totals page
of vote 2 with its rows cut to those two groups so that the totals and the
lists agree. sitl_est_2.html is the same page untouched.
"""

import importlib.util
import json
import os
import re
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db, filter as filt, mx_store  # noqa: E402
from src.http import FetchError  # noqa: E402

FIX = os.path.join(ROOT, "tests", "fixtures", "mx")


def _load():
    spec = importlib.util.spec_from_file_location(
        "mx_rollcalls", os.path.join(ROOT, "tools", "mx_rollcalls.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


mxr = _load()


def raw(name):
    with open(os.path.join(FIX, name), "rb") as fh:
        return fh.read()


def page(name):
    return mxr.decode(raw(name))


TAX = filt.load_taxonomy(os.path.join(FIX, "taxonomy-es-test.yaml"))

# One period, one vote: the row markup is SITL's own (sitl_periodos.html,
# votacionesxperiodonplxvi.php?pert=1), cut to vote 2.
PERIODS = (b'<a href="votacionesxperiodonplxvi.php?pert=1" > Primer Per\xc3\xadodo de Sesiones '
           b'Ordinarias del Primer A\xc3\xb1o</a>')
PERT1 = ('<span class="Estilo61enex"> Primer Período de Sesiones Ordinarias del Primer Año </span>'
         '<TR><TD bgcolor="#cccccc" colspan=2 valign="middle" align="center" class="textoNegro1" '
         'height="25">3 Septiembre 2024</TD></TR><tr valign="top" ><td class="estilolinks" '
         'valign="middle" align="center"><a href="estadistico_votacionnplxvi.php?votaciont=2" '
         'class="estilolinks">1</a></td><td class="Estiloparrafoc">DECRETO POR EL QUE SE REFORMAN '
         'DIVERSAS DISPOSICIONES, EN MATERIA DE INTERRUPCION LEGAL DEL EMBARAZO </td></tr>'
         ).encode("utf-8")


class FakeClient:
    """Serves fixtures by URL fragment; records what was asked."""

    def __init__(self, routes, fail=()):
        self.routes, self.fail, self.asked = routes, fail, []

    def get_bytes(self, url, feed, slug, **kw):
        self.asked.append(url)
        for frag in self.fail:
            if frag in url:
                raise FetchError(url, feed, slug, 1, "timed out")
        for frag, body in self.routes:
            if frag in url:
                return body
        raise FetchError(url, feed, slug, 1, "HTTP Error 404: Not Found")


def vote_routes(est="sitl_est_2_trimmed.html"):
    return [("votaciones_por_periodo", PERIODS), ("votacionesxperiodonplxvi.php?pert=1", PERT1),
            ("estadistico_votacionnplxvi.php?votaciont=2", raw(est)),
            ("partidot=14&votaciont=2", raw("sitl_list_2_14.html")),
            ("partidot=1&votaciont=2", raw("sitl_list_2_1.html"))]


def store():
    return db.init_db(db.connect(":memory:"))


def watch_file(text):
    fh = tempfile.NamedTemporaryFile("w", suffix=".yaml", delete=False, encoding="utf-8")
    fh.write(text)
    fh.close()
    return fh.name


EMPTY_WATCH = watch_file("iniciativas: {}\n")


class Helpers(unittest.TestCase):
    def test_dates_in_all_three_shapes(self):
        self.assertEqual(mxr.iso_date("3 Septiembre 2024"), "2024-09-03")
        self.assertEqual(mxr.iso_date("3-Septiembre-2024"), "2024-09-03")
        self.assertEqual(mxr.iso_date("martes 1 de septiembre de 2026"), "2026-09-01")
        self.assertIsNone(mxr.iso_date("número 7116-II"))

    def test_a_mixed_encoding_page_keeps_its_names(self):
        """SITL's vote lists are UTF-8 with one Latin-1 byte in a CSS comment."""
        body = raw("sitl_list_2_14.html")
        with self.assertRaises(UnicodeDecodeError):
            body.decode("utf-8")
        names = [n for _d, n, _p in mxr.parse_listado(mxr.decode(body))]
        self.assertIn("Gómez Urrutia Napoleón", names)

    def test_fold_strips_accents_only(self):
        self.assertEqual(mxr.fold("INTERRUPCIÓN Niñas"), "INTERRUPCION Ninas")


class SitlParsers(unittest.TestCase):
    def test_members_carry_their_group_from_the_logo(self):
        rows = mxr.parse_members(page("sitl_diputados.html"))
        self.assertEqual(len(rows), 13)
        first = rows[0]
        self.assertEqual((first["dipt"], first["name"], first["party"], first["entidad"],
                          first["distrito"]),
                         (391, "Abreu Artiñano Rocío Adriana", "MORENA", "Campeche", "Circ. 3"))
        self.assertEqual({r["party"] for r in rows},
                         {"MORENA", "PAN", "PVEM", "PT", "PRI", "MC", "IND"})

    def test_periods(self):
        periods = mxr.parse_periods(page("sitl_periodos.html"))
        self.assertEqual([p for p, _l in periods], [1, 3, 5, 6, 8, 10, 11])
        self.assertEqual(periods[-1][1], "Primer Período de Sesiones Ordinarias del Tercer Año")

    def test_a_period_lists_votes_under_their_dates(self):
        label, votes = mxr.parse_period_votes(page("sitl_pert11.html"))
        self.assertEqual(label, "Primer Período de Sesiones Ordinarias del Tercer Año")
        self.assertEqual(len(votes), 11)
        self.assertEqual(votes[0][:2], (297, "2026-09-14"))
        self.assertEqual(votes[-1][:2], (307, "2026-10-07"))
        self.assertIn("LEY FEDERAL DEL DERECHO DE AUTOR", votes[-1][2])

    def test_totals_groups_and_lists(self):
        est = mxr.parse_estadistico(page("sitl_est_2.html"))
        self.assertEqual(est["date"], "2024-09-03")
        self.assertIn("REFORMA DEL PODER JUDICIAL", est["title"])
        self.assertEqual(est["total"], [359, 135, 0, 0, 6, 500])
        self.assertEqual(est["groups"]["MORENA"], [250, 0, 0, 0, 5, 255])
        self.assertEqual(est["lists"][:2], [(14, "MORENA"), (3, "PAN")])
        self.assertEqual(len(est["lists"]), 8)

    def test_a_group_list(self):
        rows = mxr.parse_listado(page("sitl_list_2_1.html"))
        self.assertEqual(rows[0], (64, "Abramo Masso Yerico", "En contra"))
        self.assertEqual(len(rows), 3)


class GacetaParsers(unittest.TestCase):
    def setUp(self):
        self.inis = {i["ini_key"]: i for i in mxr.parse_iniciativas(
            page("gaceta_inis_mix.html"), 66, "mix")}

    def test_every_entry_is_keyed_by_its_number_or_its_anchor(self):
        self.assertIn("66/7223", self.inis)
        prov = [i for i in self.inis.values() if i["provisional"]]
        self.assertEqual(len(prov), 2)
        self.assertTrue(all(i["ini_key"].startswith("66/p/") and i["number"] is None
                            for i in prov))
        self.assertTrue(prov[0]["ini_key"].endswith("20260902-II-1-1.html#Iniciativa4"))

    def test_presenter_origin_party_turno_and_date(self):
        i = self.inis["66/7223"]
        self.assertEqual(i["origin"], "senado")
        self.assertEqual(i["party"], "PVEM")
        self.assertEqual(i["turno"], "Comisión de Hacienda y Crédito Público")
        self.assertEqual(i["presented"], "2026-09-01")
        self.assertEqual(i["gaceta_ref"], "/Gaceta/66/2026/sep/20260901-II.html#Iniciativa3")

    def test_a_minuta_from_the_senate(self):
        minutas = [i for i in self.inis.values() if i["kind"] == "minuta"]
        self.assertEqual(len(minutas), 1)
        self.assertEqual(minutas[0]["origin"], "senado")
        self.assertTrue(minutas[0]["vote_tables"])

    def test_the_furthest_step_not_the_last_line(self):
        self.assertEqual(mxr.furthest_step([
            "Turnada a la Comisión de Turismo.",
            "Dictaminada y aprobada en la Cámara de Diputados con 457 votos en pro.",
            "Turnada a la Cámara de Senadores."]), "aprobada")
        self.assertEqual(self.inis["66/1"]["status"], "publicada")
        self.assertEqual(self.inis["66/1"]["vote_tables"],
                         ["/Gaceta/Votaciones/66/tabla1or1-39.php3"])

    def test_the_turno_loses_its_article(self):
        self.assertEqual(mxr.parse_iniciativas(
            "<ul><li>Que reforma algo.<br>Presentada por la diputada X, PT.<br>Turnada a las "
            "Comisiones Unidas de Salud y de Justicia.<br>Gaceta Parlamentaria, número 1, martes "
            "1 de septiembre de 2026. (9)</li></ul>")[0]["turno"],
            "Comisiones Unidas de Salud y de Justicia")

    def test_index_pages_name_this_legislatures_lists_only(self):
        inis = mxr.gaceta_lists(page("gaceta_gp_iniciativas.html"), "Iniciativas")
        self.assertIn("/Gaceta/Iniciativas/66/gp66_a3primero.html", inis)
        self.assertTrue(all("/66/" in h for h in inis))
        votes = mxr.gaceta_lists(page("gaceta_gp_votaciones.html"), "Votaciones")
        self.assertEqual(len(votes), 7)

    def test_gaceta_votes_take_the_session_date_and_leave_particulars_open(self):
        g = mxr.parse_gaceta_votes(page("gaceta_vot66_a1primero.html"))
        # Printed as "el jueves 29 de agosto de 2021" in the sentence.
        self.assertEqual(g["/Gaceta/Votaciones/66/tabla1or1-1.php3"]["date"], "2024-08-29")
        judicial = g["/Gaceta/Votaciones/66/tabla1or1-2.php3"]
        self.assertEqual((judicial["favor"], judicial["contra"]), (359, 135))
        self.assertIsNone(g["/Gaceta/Votaciones/66/tabla1or1-16.php3"]["favor"])

    def test_gaceta_votes_read_yearless_and_in_block_headings(self):
        # The LXI's third year (18 December 2026): headings without the year,
        # nested in a <font size>, some inside one debate's block.
        page_ = ('<font color="#CC0000">Martes 25 de octubre de 2011</font>\n'
                 '<ul><li>Reforma pol&iacute;tica<br>En lo particular, art. 35. '
                 '<a href="/Gaceta/Votaciones/61/tabla3or1-66.php3">Votaci&oacute;n</a>.\n'
                 '<br><font color="#CC0000"><font size="-1">Viernes 4 de noviembre</font></font>\n'
                 '<br>En lo particular, art. 35 fr. II. <a href="/Gaceta/Votaciones/61/tabla3or1-79.php3">Votaci&oacute;n</a>.'
                 '</li></ul>\n<ul><li>Otro dictamen<br>En lo general. '
                 '<a href="/Gaceta/Votaciones/61/tabla3or1-90.php3">Votaci&oacute;n</a>.</li></ul>\n'
                 '<font color="#CC0000"><font size="-1">Jueves 15 de diciembre</font></font>\n'
                 '<ul><li>Uno<br>X. <a href="/Gaceta/Votaciones/61/tabla3or1-217.php3">Votaci&oacute;n</a>.</li></ul>\n'
                 '<font color="#CC0000"><font size="-1">Martes 3 de enero</font></font>\n'
                 '<ul><li>Dos<br>Y. <a href="/Gaceta/Votaciones/61/tabla3or1-218.php3">Votaci&oacute;n</a>.</li></ul>')
        g = mxr.parse_gaceta_votes(page_)
        dates = {k.rsplit("-", 1)[-1]: v["date"] for k, v in g.items()}
        self.assertEqual(dates, {"66.php3": "2011-10-25", "79.php3": "2011-11-04", "90.php3": "2011-11-04",
                                 "217.php3": "2011-12-15", "218.php3": "2012-01-03"})

    def test_a_vote_table_gives_its_totals(self):
        self.assertEqual(mxr.parse_tabla(page("gaceta_tabla2or2-1.php3")), (452, 1, 0))

    def test_a_sitl_vote_finds_its_gaceta_table_by_date_and_counts(self):
        g = mxr.parse_gaceta_votes(page("gaceta_vot66_a1primero.html"))
        est = mxr.parse_estadistico(page("sitl_est_2.html"))
        self.assertEqual(mxr.match_tabla(g, est), "/Gaceta/Votaciones/66/tabla1or1-2.php3")
        self.assertIsNone(mxr.match_tabla(g, dict(est, date="2024-09-04")))


class Classification(unittest.TestCase):
    def test_no_taxonomy_means_no_term_areas(self):
        res = mxr.classify(None, "EN MATERIA DE INTERRUPCION LEGAL DEL EMBARAZO")
        self.assertEqual(res.issue_areas, [])

    def test_an_unaccented_upper_case_title_matches_an_accented_term(self):
        res = mxr.classify(TAX, "EN MATERIA DE INTERRUPCION LEGAL DEL EMBARAZO")
        self.assertEqual(res.issue_areas, [1])

    def test_the_watchlist_gives_areas_by_key_alone(self):
        path = watch_file('iniciativas:\n  "66/1130": {areas: [1], why: "test"}\n')
        res = mxr.classify(None, "Que reforma los artículos 329 y 332", "66/1130", path)
        self.assertEqual(res.issue_areas, [1])
        self.assertIn("watch:66/1130", res.watchlist_hits)
        self.assertEqual(mxr.classify(None, "Que reforma", "66/1131", path).issue_areas, [])

    def test_the_shipped_watchlist_uses_real_numbers_only(self):
        keys = mx_store.watchlist(os.path.join(ROOT, "config", "watchlist-mx.yaml"))
        self.assertTrue(keys)
        for key, spec in keys.items():
            self.assertRegex(key, r"^\d{2}/\d+$")
            self.assertTrue(spec["areas"] and spec["why"])


class LxvTitles(unittest.TestCase):
    """10 December 2026: the LXV's totals pages print the letterhead in the
    title's class and the title in a <td>; all 689 LXV votes were stored with
    the letterhead as title."""

    PAGE = ('<td><span class="Estilo61encdx">SECRETAR\u00cdA GENERAL <BR> SECRETAR\u00cdA DE SERVICIOS '
            'PARLAMENTARIOS <BR> <b><i>Direcci\u00f3n General de Apoyo Parlamentario</i></b></span></TD>'
            '<td class="Estilo61enex1" align="center">&nbsp;</td>'
            '<td colspan=7 class="Estilo61enex1" align="center">DECRETO POR EL QUE SE REFORMA LA LEY '
            'GENERAL DE SALUD, EN MATERIA DE INTERRUPCION LEGAL DEL EMBARAZO</td>'
            '<td class="textoNegro titulos">GRUPO PARLAMENTARIO</td>')

    def test_letterhead_is_not_the_title(self):
        est = mxr.parse_estadistico(self.PAGE)
        self.assertTrue(est["title"].startswith("DECRETO POR EL QUE SE REFORMA LA LEY GENERAL DE SALUD"))

    def test_shipped_titles_cover_the_lxv(self):
        with open(mxr.RETITLE_PATH, encoding="utf-8") as handle:
            titles = json.load(handle)["titles"]
        self.assertEqual(len(titles), 689)
        self.assertFalse(any(mxr.HEADER.match(t["title"]) for t in titles.values()))

    def test_retitle_fixes_and_classifies_once(self):
        conn = store()
        conn.execute("INSERT INTO mx_divisions (division_key, chamber, legislature, votaciont, title, "
                     "positions, first_seen, last_seen) VALUES ('dip-65-9','diputados',65,9,"
                     "'SECRETAR\u00cdA GENERAL SECRETAR\u00cdA DE SERVICIOS PARLAMENTARIOS',3,'d','d')")
        path = watch_file("")
        with open(path, "w", encoding="utf-8") as fh:
            json.dump({"titles": {"dip-65-9": {"title": "EN MATERIA DE INTERRUPCION LEGAL DEL EMBARAZO",
                                               "date": "2022-01-01"}}}, fh)
        self.assertEqual(mxr.retitle(conn, TAX, log=lambda *a: None, watch_path=EMPTY_WATCH, path=path), 1)
        title, areas = conn.execute("SELECT title, areas FROM mx_divisions").fetchone()
        self.assertEqual(title, "EN MATERIA DE INTERRUPCION LEGAL DEL EMBARAZO")
        self.assertEqual(json.loads(areas), [1])
        self.assertEqual(mxr.retitle(conn, TAX, log=lambda *a: None, watch_path=EMPTY_WATCH, path=path), 0)


class ExtraTables(unittest.TestCase):
    def test_lxii_extra_tables_have_their_own_numbers(self):
        self.assertEqual(mxr.gaceta_votaciont("/Gaceta/Votaciones/62/tabla1extra2-4.php3"), 132004)
        self.assertEqual(mxr.gaceta_votaciont("/Gaceta/Votaciones/62/tabla1ex2-4.php3"), 122004)
        self.assertEqual(mxr.gaceta_votaciont("/Gaceta/Votaciones/62/tabla2or1-14.php3"), 211014)


class Doubled(unittest.TestCase):
    """10 December 2026: SITL lists dip-65-194..201 twice over."""

    EST = {"total": [4, 0, 0, 0, 2, 6], "groups": {"A": [4, 0, 0, 0, 2, 6]}}
    POS = [(1, "a", "A favor", "A"), (2, "b", "A favor", "A"), (3, "c", "Ausente", "A")] * 2

    def test_doubled_lists_are_made_single(self):
        pos, est = mxr.undouble(self.POS, self.EST)
        self.assertEqual(len(pos), 3)
        self.assertEqual(est["total"], [2, 0, 0, 0, 1, 3])
        self.assertEqual(est["groups"]["A"], [2, 0, 0, 0, 1, 3])

    def test_a_true_vote_is_untouched(self):
        pos = [(1, "a", "A favor", "A"), (2, "b", "Ausente", "A")]
        est = {"total": [1, 0, 0, 0, 1, 2], "groups": {}}
        self.assertEqual(mxr.undouble(pos, est), (pos, est))

    def test_stored_doubled_vote_is_halved_once(self):
        conn = store()
        conn.execute("INSERT INTO mx_divisions (division_key, chamber, legislature, votaciont, favor, contra, "
                     "abstencion, solo_asistencia, ausente, total, positions, groups, first_seen, last_seen) "
                     "VALUES ('dip-65-194','diputados',65,194,4,0,0,0,2,6,6,'{\"A\": [4,0,0,0,2,6]}','d','d')")
        for m, p in ((1, "A favor"), (2, "A favor"), (3, "Ausente")):
            conn.execute("INSERT INTO mx_votes (division_key, member_key, position, party) VALUES (?,?,?,?)",
                         ("dip-65-194", "m%d" % m, p, "A"))
        self.assertEqual(mxr.undouble_stored(conn, log=lambda *a: None), 1)
        self.assertEqual(tuple(conn.execute("SELECT favor, ausente, total, positions FROM mx_divisions").fetchone()),
                         (2, 1, 3, 3))
        self.assertEqual(mxr.undouble_stored(conn, log=lambda *a: None), 0)


class Store(unittest.TestCase):
    def test_db_declares_and_creates_the_tables(self):
        conn = store()
        have = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        for t in mx_store.TABLES:
            self.assertIn(t, db.TABLES)
            self.assertIn(t, have)

    def test_a_provisional_entry_is_rekeyed_when_its_number_arrives(self):
        conn = store()
        prov = mxr.parse_iniciativas(page("gaceta_inis_mix.html"), 66, "mix")
        prov = [i for i in prov if i["provisional"]][0]
        mxr.store_iniciativa(conn, prov, filt.FilterResult(), "2026-10-03")
        numbered = dict(prov, ini_key="66/7840", number=7840, provisional=0)
        mxr.store_iniciativa(conn, numbered, filt.FilterResult(), "2026-10-10")
        rows = conn.execute("SELECT ini_key, number, provisional, first_seen FROM "
                            "mx_iniciativas").fetchall()
        self.assertEqual([tuple(r) for r in rows], [("66/7840", 7840, 0, "2026-10-03")])

    def test_iniciativas_pull_reads_every_list_of_the_legislature(self):
        conn = store()
        index = (b'<A HREF="/Gaceta/Iniciativas/66/gp66_a3primero.html">x</A>'
                 b'<A HREF="/Gaceta/Iniciativas/65/gp65_a3primero.html">old</A>')
        client = FakeClient([("gp_iniciativas.html", index),
                             ("gp66_a3primero.html", raw("gaceta_inis_mix.html"))])
        read, ours, gaps = mxr.pull_iniciativas(conn, client, "2026-10-10", tax=None,
                                                log=lambda *a: None, watch_path=EMPTY_WATCH)
        self.assertEqual((read, ours, gaps), (9, 0, 0))
        self.assertFalse(any("gp65" in u for u in client.asked))
        self.assertEqual(conn.execute("SELECT period FROM mx_iniciativas LIMIT 1").fetchone()[0],
                         "a3primero")


class Votes(unittest.TestCase):
    def test_a_vote_end_to_end_with_every_position(self):
        conn = store()
        path = watch_file('iniciativas:\n  "66/1130": {areas: [1], why: "t", votaciones: [2]}\n')
        new, read, ours, gaps = mxr.pull_votes(conn, FakeClient(vote_routes()), "2026-10-10",
                                               tax=None, gaceta={}, log=lambda *a: None,
                                               watch_path=path)
        self.assertEqual((new, read, ours, gaps), (1, 1, 1, 0))
        d = conn.execute("SELECT * FROM mx_divisions").fetchone()
        self.assertEqual(d["division_key"], "dip-66-2")
        self.assertEqual((d["date"], d["favor"], d["contra"], d["ausente"], d["total"],
                          d["positions"]), ("2024-09-03", 0, 3, 4, 7, 7))
        self.assertEqual(json.loads(d["areas"]), [1])
        self.assertEqual(json.loads(d["own_areas"]), [])
        votes = conn.execute("SELECT member_key, position, party FROM mx_votes ORDER BY "
                             "member_key").fetchall()
        self.assertEqual(len(votes), 7)
        self.assertIn(("66/64", "En contra", "PRI"), [tuple(v) for v in votes])
        self.assertIn(("66/345", "Ausente", "MORENA"), [tuple(v) for v in votes])
        name = conn.execute("SELECT name FROM mx_members WHERE member_key='66/345'").fetchone()[0]
        self.assertEqual(name, "Gómez Urrutia Napoleón")

    def test_the_vote_classifies_on_its_own_title_once_there_is_a_taxonomy(self):
        conn = store()
        mxr.pull_votes(conn, FakeClient(vote_routes()), "2026-10-10", tax=TAX, gaceta={},
                       log=lambda *a: None, watch_path=EMPTY_WATCH)
        # The trimmed totals page carries the judicial-reform title, so the
        # vote's own text has no term: the PERIOD page's title is only the
        # fallback. Area comes only when the title says so.
        own = conn.execute("SELECT own_areas FROM mx_divisions").fetchone()[0]
        self.assertEqual(json.loads(own), [])

    def test_lists_that_do_not_add_up_are_a_gap_and_retried(self):
        conn = store()
        routes = vote_routes("sitl_est_2.html") + [("listados_votaciones", raw("sitl_list_2_1.html"))]
        new, read, ours, gaps = mxr.pull_votes(conn, FakeClient(routes),
                                               "2026-10-10", gaceta={}, log=lambda *a: None,
                                               watch_path=EMPTY_WATCH)
        self.assertEqual((read, gaps), (0, 1))
        self.assertIsNone(conn.execute("SELECT positions FROM mx_divisions").fetchone()[0])
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM mx_votes").fetchone()[0], 0)
        self.assertIn("totals say 500", conn.execute("SELECT detail FROM gaps").fetchone()[0])

    def test_a_host_that_times_out_is_a_gap_not_a_crash(self):
        conn = store()
        client = FakeClient(vote_routes(), fail=("partidot=1&",))
        new, read, ours, gaps = mxr.pull_votes(conn, client, "2026-10-10", gaceta={},
                                               log=lambda *a: None, watch_path=EMPTY_WATCH)
        self.assertEqual((new, read, gaps), (1, 0, 1))
        # Next run: only the unread vote is asked for again, not re-indexed.
        client2 = FakeClient(vote_routes())
        new, read, ours, gaps = mxr.pull_votes(conn, client2, "2026-10-17", gaceta={},
                                               log=lambda *a: None, watch_path=EMPTY_WATCH)
        self.assertEqual((new, read, gaps), (0, 1, 0))

    def test_a_matched_table_ties_the_vote_to_its_iniciativas(self):
        conn = store()
        tabla = "/Gaceta/Votaciones/66/tabla1or1-2.php3"
        path = watch_file('iniciativas:\n  "66/77": {areas: [9], why: "t"}\n')
        ini = dict(mxr.parse_iniciativas(page("gaceta_inis_mix.html"), 66, "m")[0],
                   ini_key="66/77", number=77, vote_tables=[tabla])
        mxr.store_iniciativa(conn, ini, mxr.classify(None, ini["title"], "66/77", path),
                             "2026-10-10")
        gaceta = {tabla: {"date": "2024-09-03", "title": "x", "favor": 0, "contra": 3,
                          "abstencion": 0}}
        mxr.pull_votes(conn, FakeClient(vote_routes()), "2026-10-10", gaceta=gaceta,
                       log=lambda *a: None, watch_path=path)
        d = conn.execute("SELECT gaceta_tabla, ini_keys, areas FROM mx_divisions").fetchone()
        self.assertEqual(d["gaceta_tabla"], tabla)
        self.assertEqual(json.loads(d["ini_keys"]), ["66/77"])
        self.assertEqual(json.loads(d["areas"]), [9])

    def test_reclassify_fills_areas_once_the_taxonomy_lands(self):
        conn = store()
        conn.execute("INSERT INTO mx_iniciativas (ini_key, legislature, title, areas) VALUES "
                     "('66/1130', 66, 'Que reforma el Código Penal Federal, en materia de "
                     "interrupción legal del embarazo.', '[]')")
        changed = mxr.reclassify(conn, TAX, log=lambda *a: None, watch_path=EMPTY_WATCH)
        self.assertEqual(changed, (1, 0))
        self.assertEqual(json.loads(conn.execute("SELECT areas FROM mx_iniciativas")
                                    .fetchone()[0]), [1])


class LxivPeriods(unittest.TestCase):
    def test_links_with_a_class_after_the_href(self):
        # The LXIV's page of periods (raw archive, 15 November 2026).
        page = ('<TD valign="bottom"><a href="votacionesxperiodonplxiv.php?pert=1" '
                'class="linkVerde">Primer Per\u00edodo de Sesiones Ordinarias del Primer A\u00f1o</a> </TD>'
                '<TD><a href="votacionesxperiodonplxiv.php?pert=3" class="linkVerde">'
                'Periodo Extraordinario del Primer Receso del Primer A\u00f1o</a></TD>')
        got = mxr.parse_periods(page)
        self.assertEqual([p for p, _ in got], [1, 3])
        self.assertTrue(got[0][1].startswith("Primer Per"))


class LxivTotals(unittest.TestCase):
    PAGE = ('<td colspan=7 class="Estilo51">DECRETO ... <br> 2-Abril-2019</td></tr><tr>'
            '<td width="100" class="Estilo51">Grupo Parlamentario</td>'
            '<td>A FAVOR</td><td>EN CONTRA</td><td>ABSTENCI\u00d3N</td><td>SOLO ASISTENCIA</td>'
            '<td>AUSENTE</td><td>TOTAL</td></tr>'
            '<tr bgcolor="#E3DAC1"><td width="100" class="textoNegro" align="center">'
            '<a href="listados_votacionesnplxiv.php?partidot=14&amp;votaciont=102" '
            'class="linkNegro">MORENA</a></td><td>228</td><td>2</td><td>1</td><td>1</td>'
            '<td>26</td><td>258</td></tr>'
            '<tr><td>TOTAL</td><td>228</td><td>2</td><td>1</td><td>1</td><td>26</td>'
            '<td>258</td></tr>')

    def test_mixed_case_header(self):
        # The LXIV's totals page (raw archive, 15 November 2026): "Grupo
        # Parlamentario", so every LXIV vote parsed to no lists.
        est = mxr.parse_estadistico(self.PAGE)
        self.assertEqual(est["lists"], [(14, "MORENA")])
        self.assertEqual(est["total"], [228, 2, 1, 1, 26, 258])

    def test_a_page_without_lists_is_a_gap_not_a_read(self):
        conn = store()
        routes = [(k, v) for k, v in vote_routes() if "estadistico" not in k]
        routes.append(("estadistico_votacionnplxvi.php?votaciont=2", b"<html>no table</html>"))
        new, read, _ours, gaps = mxr.pull_votes(conn, FakeClient(routes), "2026-10-10",
                                                gaceta={}, log=lambda *a: None)
        self.assertEqual((new, read, gaps), (1, 0, 1))
        self.assertIsNone(conn.execute("SELECT positions FROM mx_divisions").fetchone()[0])

    def test_a_vote_stored_with_zero_positions_is_read_again(self):
        conn = store()
        mxr.pull_votes(conn, FakeClient(vote_routes()), "2026-10-10", gaceta={},
                       log=lambda *a: None)
        conn.execute("DELETE FROM mx_votes")
        conn.execute("UPDATE mx_divisions SET positions=0")
        _new, read, _ours, _gaps = mxr.pull_votes(conn, FakeClient(vote_routes()), "2026-10-17",
                                                  gaceta={}, log=lambda *a: None)
        self.assertEqual(read, 1)
        self.assertEqual(conn.execute("SELECT count(*) FROM mx_votes").fetchone()[0], 7)


class LxivLists(unittest.TestCase):
    # mx-rollcalls_sitl-64-list-162-1 (raw archive, 15 November 2026).
    PAGE = ('<td width="20" valign="top" class="textoNegro"><span class="textoNegro"><b>1</B>'
            '</span> </td>\n<td width="400" valign="top" align="left" class="textoNegro">'
            '<span class="textoNegro"><a href="votaciones_por_pernplxiv.php?iddipt=476&pert=4" '
            'class="linkVerde" >Acosta Pe\u00f1a Brasil Alberto</a></span></td>\n'
            '<td width="280" valign="top" class="textoNegro"><span class="textoNegro"> Ausente'
            '</span></td>\n'
            '<td width="20" class="textoNegro"><span class="textoNegro"><b>2</B></span> </td>\n'
            '<td class="textoNegro"><span class="textoNegro"><a href="votaciones_por_pernplxiv.php'
            '?iddipt=477&pert=4" class="linkVerde" >Otra Persona</a></span></td>\n'
            '<td class="textoNegro"><span class="textoNegro">A favor</span></td>')

    def test_lxiv_list(self):
        self.assertEqual(mxr.parse_listado(self.PAGE),
                         [(476, "Acosta Pe\u00f1a Brasil Alberto", "Ausente"),
                          (477, "Otra Persona", "A favor")])

    def test_lxvi_list_still_reads(self):
        rows = mxr.parse_listado(raw("sitl_list_2_14.html").decode("utf-8", "replace"))
        self.assertTrue(rows)
        self.assertEqual(rows[0][0], 274)
        self.assertEqual(rows[0][2], "Ausente")

    def test_lists_without_deputies_are_a_gap(self):
        conn = store()
        routes = [(k, (b"<html></html>" if "listados" in k or "partidot" in k else v))
                  for k, v in vote_routes()]
        _new, read, _ours, gaps = mxr.pull_votes(conn, FakeClient(routes), "2026-10-10",
                                                 gaceta={}, log=lambda *a: None)
        self.assertEqual((read, gaps), (0, 1))
        self.assertIsNone(conn.execute("SELECT positions FROM mx_divisions").fetchone()[0])


class Shards(unittest.TestCase):
    """Side by side (15 November 2026): shard K/N reads only the votes whose
    number is K mod N; every shard indexes them all."""

    def test_a_shard_reads_only_its_share(self):
        for shard, want in (((1, 2), 0), ((0, 2), 1)):
            conn = store()
            new, read, _ours, _gaps = mxr.pull_votes(conn, FakeClient(vote_routes()),
                                                     "2026-10-10", gaceta={},
                                                     log=lambda *a: None, shard=shard)
            self.assertEqual((new, read), (want, want), shard)
            # Another shard's vote is not even indexed: its row would be
            # merged over the shard that read it.
            self.assertEqual(conn.execute("SELECT count(*) FROM mx_divisions").fetchone()[0],
                             want)

    def test_parse_shard(self):
        self.assertEqual(mxr.parse_shard("1/3"), (1, 3))
        self.assertIsNone(mxr.parse_shard(""))
        for bad in ("3/3", "x", "1/0"):
            with self.assertRaises(Exception):
                mxr.parse_shard(bad)

    def test_wired_from_the_mini_to_the_runner(self):
        def read(*parts):
            with open(os.path.join(ROOT, *parts), encoding="utf-8") as fh:
                return fh.read()
        self.assertIn('-f shard="${MX_HISTORY_SHARD:-}"', read("jobs", "mx-history-backfill.sh"))
        flow = read(".github", "workflows", "mx-history.yml")
        self.assertIn("MX_HISTORY_SHARD: ${{ inputs.shard }}", flow)
        # Only a stage_only run leaves the writers' group.
        self.assertIn("inputs.stage_only == true && format('mx-history-stage-{0}-{1}', inputs.what, inputs.shard)"
                      " || 'parl-monitor-state'", flow)
        self.assertIn('--shard "$MX_HISTORY_SHARD"', read("jobs", "mx-history-collect.sh"))


def hist(name):
    return raw("gaceta_hist_{0}.html".format(name))


# The LXIII's first table cut to two party cells (PRI favor 188, MORENA contra
# 35), its Total column to match: the markup is the Gaceta's own
# (gaceta_hist_tabla-63.html), the replies the probe's (run 44309836611).
def two_cell_tabla():
    page = hist("tabla-63").decode("latin-1")
    keep = {"lola[11]": "188", "lola[12]": "35", "lola[21]": "188", "lola[62]": "35"}
    page = re.sub(r'<input type="submit" name="(lola\[\d+\])" value="(\d+)">',
                  lambda m: ('<input type="submit" name="{0}" value="{1}">'.format(
                      m.group(1), keep[m.group(1)]) if m.group(1) in keep
                      else '<INPUT TYPE=BUTTON BORDER="5" VALUE=" 0 ">'), page)
    return page.encode("latin-1")


class FakePostClient(FakeClient):
    def __init__(self, routes, posts, fail=()):
        super().__init__(routes, fail)
        self.posts, self.sent = posts, []

    def post_form(self, url, fields, feed, slug, **kw):
        button = [k for k in fields if k.startswith("lola[")][0]
        self.sent.append((url, button, fields))
        if button not in self.posts:
            raise FetchError(url, feed, slug, 1, "HTTP Error 500")
        return self.posts[button].decode(kw.get("encoding") or "utf-8")


def history_client(posts=None):
    routes = [("gp_votaciones.html", hist("gaceta-votaciones")),
              ("vot63_a1primero.html", hist("list-63")),
              ("tabla1or1-1.php3", two_cell_tabla()),
              ("/Votaciones/63/vot63_", b"")]  # the LXIII's seven other lists: empty
    if posts is None:
        posts = {"lola[21]": hist("post-63-21"), "lola[62]": hist("post-63-62")}
    return FakePostClient(routes, posts)


class GacetaHistory(unittest.TestCase):
    """2009-18 (18 November 2026: Chris, "Fetch me 2009-18"): SITL has no
    LXI-LXIII pages, so the votes come from the Gaceta's tables and the
    deputies' names from the buttons of their form."""

    def test_the_form_maps_buttons_to_party_and_position(self):
        f = mxr.parse_gaceta_form(page("gaceta_hist_tabla-63.html"))
        self.assertEqual(f["action"], "/voto63/ordi11/lanordi11.php3")
        self.assertEqual(sorted(f["hidden"]), ["evento", "nomtit"])
        self.assertEqual(f["date"], "2015-10-15")
        self.assertTrue(f["title"].startswith("De la Comisión de Hacienda"))
        self.assertEqual(f["total"], [419, 36, 0, 0, 43, 498])
        self.assertEqual(f["groups"]["MORENA"], [0, 35, 0, 0, 0, 35])  # printed MRN
        cells = {c[0]: c[1:] for c in f["cells"]}
        self.assertEqual(cells["lola[21]"], (188, "PRI", "A favor"))
        self.assertEqual(cells["lola[62]"], (35, "MORENA", "En contra"))
        self.assertEqual(cells["lola[111]"], (1, "IND", "A favor"))  # column 11
        self.assertEqual(cells["lola[25]"], (14, "PRI", "Ausente"))
        self.assertNotIn("lola[11]", cells)  # the Total column is not asked

    def test_every_legislature_prints_the_same_form(self):
        for leg, total, parties in ((61, [380, 77, 9, 3, 31, 500], "CONV"),
                                    (62, [409, 22, 0, 0, 68, 499], "SP")):
            f = mxr.parse_gaceta_form(page("gaceta_hist_tabla-{0}.html".format(leg)))
            self.assertEqual(f["total"], total)
            self.assertIn(parties, f["parties"])
            self.assertEqual(sum(c[1] for c in f["cells"]), total[5])

    def test_the_reply_lists_every_name(self):
        for cell, count, first in (("61-22", 4, "Ahued Bardahuil Ricardo"),
                                   ("62-42", 7, "Bojórquez Javier Claudia Elizabeth"),
                                   ("63-21", 188, "Abdala Carmona Yahleel")):
            printed, names = mxr.parse_gaceta_lista(hist("post-" + cell).decode("latin-1"))
            self.assertEqual((printed, len(names), names[0]), (count, count, first))

    def test_vote_numbers_and_name_keys(self):
        self.assertEqual(mxr.gaceta_votaciont("/Gaceta/Votaciones/63/tabla1or1-1.php3"), 111001)
        self.assertEqual(mxr.gaceta_votaciont("/Gaceta/Votaciones/62/tabla2ex4-12.php3"), 224012)
        self.assertIsNone(mxr.gaceta_votaciont("/Gaceta/Votaciones/62/votos.php3"))
        self.assertEqual(mxr.name_key(63, "Álvarez López Jesús Emiliano"),
                         "63/n:alvarez-lopez-jesus-emiliano")

    def test_a_vote_is_stored_with_every_deputy(self):
        conn, client = store(), history_client()
        new, read, _ours, gaps = mxr.pull_gaceta_history(conn, client, "2026-11-18", 63,
                                                         log=lambda *a: None, limit=1)
        self.assertEqual((new, read, gaps), (53, 1, 0))
        row = conn.execute("SELECT favor, contra, total, positions, date, gaceta_tabla, period "
                           "FROM mx_divisions WHERE division_key='dip-63-111001'").fetchone()
        row = tuple(row)
        self.assertEqual(row, (188, 35, 223, 223, "2015-10-15",
                               "/Gaceta/Votaciones/63/tabla1or1-1.php3", "a1primero"))
        self.assertEqual(tuple(conn.execute(
            "SELECT position, party FROM mx_votes WHERE member_key='63/n:abdala-dartigues-rodrigo'"
        ).fetchone()), ("En contra", "MORENA"))
        self.assertEqual(conn.execute("SELECT count(*) FROM mx_members WHERE legislature=63"
                                      ).fetchone()[0], 223)
        # Asked of the form's own action, with its hidden fields, as Latin-1.
        url, _button, fields = client.sent[0]
        self.assertEqual(url, "https://gaceta.diputados.gob.mx/voto63/ordi11/lanordi11.php3")
        self.assertIsInstance(fields["nomtit"], bytes)
        self.assertEqual(fields["evento"], b"1")

    def test_a_list_short_of_its_count_is_a_gap(self):
        conn = store()
        client = history_client({"lola[21]": hist("post-63-21"), "lola[62]": hist("post-61-22")})
        _new, read, _ours, gaps = mxr.pull_gaceta_history(conn, client, "2026-11-18", 63,
                                                          log=lambda *a: None, limit=1)
        self.assertEqual((read, gaps), (0, 1))
        self.assertIsNone(conn.execute("SELECT positions FROM mx_divisions WHERE "
                                       "division_key='dip-63-111001'").fetchone()[0])
        self.assertEqual(conn.execute("SELECT count(*) FROM mx_votes").fetchone()[0], 0)

    def test_an_unnamed_absentee_keeps_the_vote(self):
        # The LXI's SP absentee cell answers with no names (20 November 2026).
        page = two_cell_tabla().decode("latin-1").replace(
            '<INPUT TYPE=BUTTON BORDER="5" VALUE=" 0 ">',
            '<input type="submit" name="lola[25]" value="1">', 1)
        empty = hist("post-63-62").decode("latin-1")
        empty = re.sub(r"\d+:[^<]+<br>", "", empty).replace("en contra: 35", "ausentes: 1")
        client = history_client({"lola[21]": hist("post-63-21"), "lola[62]": hist("post-63-62"),
                                 "lola[25]": empty.encode("latin-1")})
        client.routes[2] = ("tabla1or1-1.php3", page.encode("latin-1"))
        conn = store()
        _new, read, _ours, gaps = mxr.pull_gaceta_history(conn, client, "2026-11-18", 63,
                                                          log=lambda *a: None, limit=1)
        self.assertEqual((read, gaps), (1, 0))
        self.assertEqual(conn.execute("SELECT positions FROM mx_divisions WHERE "
                                      "division_key='dip-63-111001'").fetchone()[0], 223)
        self.assertIn("1 absent deputy(ies) counted but not named", conn.execute(
            "SELECT detail FROM gaps").fetchone()[0])

    def test_a_failed_button_is_a_gap_and_read_again(self):
        conn = store()
        client = history_client({"lola[21]": hist("post-63-21")})
        self.assertEqual(mxr.pull_gaceta_history(conn, client, "2026-11-18", 63,
                                                 log=lambda *a: None, limit=1)[1:4:2], (0, 1))
        client = history_client()
        self.assertEqual(mxr.pull_gaceta_history(conn, client, "2026-11-18", 63,
                                                 log=lambda *a: None, limit=1)[1], 1)

    def test_shards_split_the_tables(self):
        conn = store()
        new, _read, _ours, _gaps = mxr.pull_gaceta_history(
            conn, history_client(), "2026-11-18", 63, log=lambda *a: None, limit=0, shard=(1, 2))
        vts = [v for (v,) in conn.execute("SELECT votaciont FROM mx_divisions")]
        self.assertEqual(new, len(vts))
        self.assertTrue(vts and all(v % 2 == 1 for v in vts))


class Jobs(unittest.TestCase):
    def test_the_mini_job_is_a_clock_that_needs_no_store(self):
        with open(os.path.join(ROOT, "jobs", "mx-weekly.sh"), encoding="utf-8") as fh:
            src = fh.read()
        self.assertIn("\n# mini_run: no-store", src)
        self.assertIn("github_half mx-weekly.yml", src)
        self.assertIn("\n# mini_run: collect-outside-lock\n", src)

    def test_the_workflow_is_gated_and_runs_the_collect_job(self):
        with open(os.path.join(ROOT, ".github", "workflows", "mx-weekly.yml"),
                  encoding="utf-8") as fh:
            src = fh.read()
        self.assertIn("job: MX_WEEKLY", src)
        self.assertIn("bash jobs/mx-collect.sh", src)
        self.assertTrue(src.startswith("name: Mexico weekly"))


class FortnightlyTests(unittest.TestCase):
    """X9 (Chris, 10 October 2026): Mexico runs every second week, in odd ISO
    weeks; Guatemala takes the even ones."""

    def test_gate_and_clock_skip_even_weeks(self):
        with open(os.path.join(ROOT, ".github", "workflows", "mx-weekly.yml"), encoding="utf-8") as fh:
            yml = fh.read()
        with open(os.path.join(ROOT, "jobs", "mx-weekly.sh"), encoding="utf-8") as fh:
            sh = fh.read()
        self.assertIn("$((10#$WEEK % 2)) -eq 0", yml)
        self.assertIn("$((10#$week % 2)) -eq 0", sh)
        self.assertIn("MX_FORCE", sh)
        with open(os.path.join(ROOT, ".github", "workflows", "gt-weekly.yml"), encoding="utf-8") as fh:
            self.assertIn("$((10#$WEEK % 2)) -ne 0", fh.read())


if __name__ == "__main__":
    unittest.main()
