"""The MP vote page and the 5CA in the staff site's shared sidebar
(Christopher, 19 October 2026: "Proceed with these changes" to
docs/cgo-tools-mockups.html)."""

import csv
import importlib.util
import json
import os
import re
import shutil
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import home_page  # noqa: E402


def _tool(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(ROOT, "tools", name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


HEAD = ["Decision-Maker", "++", "+", "0", "-", "--", "Target (Y/N)", "Based on", "Confidence",
        "Evidence items", "Profile", "Comments", "Actual vote", "Evaluate"]
NAMES = {2: "Assisted dying", 6: "Parental rights education", 3: "Gender medicine children"}


def _sheet(path, rows):
    with open(path, "w", encoding="utf-8", newline="") as handle:
        w = csv.writer(handle)
        w.writerow(HEAD)
        for name, col, conf, n, mid in rows:
            w.writerow([name] + ["1" if c == col else "" for c in ("++", "+", "0", "-", "--")] +
                       ["", "", conf, n, "mp-votes.html#mp-{0}".format(mid) if mid else "", "", "", ""])


class SharedSidebar(unittest.TestCase):
    def test_a_tool_link_is_marked_active(self):
        side = home_page.sidebar("/mp-votes.html")
        self.assertEqual(side.count('class="on"'), 1)
        self.assertIn('<a href="/mp-votes.html" class="on">', side)

    def test_css_is_scoped_to_the_sidebar(self):
        css = home_page.sidebar_css()
        self.assertNotIn(":root", css)                  # a host page's own --line is left alone
        self.assertIn(".side, .cgo-burger {", css)
        self.assertIn(".side .logo", css)               # guards against the MP page's .logo rule

    def test_icons_do_not_reuse_the_mp_pages_class(self):
        self.assertIn('class="nic"', home_page.sidebar())
        self.assertNotIn('class="ic"', home_page.sidebar())

    def test_shell_wraps_a_page(self):
        top, bottom = home_page.shell("/5ca.html")
        self.assertIn('<div class="cgo-app">', top)
        self.assertIn("United Kingdom", top)
        self.assertTrue(bottom.startswith("</div></div>"))


class MpVotePage(unittest.TestCase):
    def setUp(self):
        self.mvt = _tool("make_vote_tracker")
        self.dir = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.dir)

    def test_placements_from_the_newest_sheet_per_issue(self):
        _sheet(os.path.join(self.dir, "5ca-assisted-dying-2026-10-12.csv"),
               [("Rachael Maskell (Labour, York Central)", "--", "thin", "3", 4471)])
        _sheet(os.path.join(self.dir, "5ca-assisted-dying-2026-10-19.csv"),
               [("Rachael Maskell (Labour, York Central)", "++", "strong (decided by a free vote)", "30", 4471),
                ("Totals - 650 decision-makers", "-", "", "", None)])
        _sheet(os.path.join(self.dir, "5ca-parental-rights-education-2026-10-19.csv"),
               [("Rachael Maskell (Labour, York Central)", "--", "strong", "12", 4471),
                ("Nobody (Labour, Nowhere)", "0", "", "0", 1)])
        _sheet(os.path.join(self.dir, "5ca-gender-medicine-children-2026-10-19.csv"),
               [("Rachael Maskell (Labour, York Central)", "0", "thin", "2", 4471)])
        _sheet(os.path.join(self.dir, "5ca-assisted-dying-peers-2026-10-19.csv"),
               [("A Peer (Crossbench, Life peer)", "++", "strong", "5", 9)])
        _sheet(os.path.join(self.dir, "5ca-prostitution-2026-08-04.csv"),        # an issue no longer in the taxonomy
               [("Rachael Maskell (Labour, York Central)", "++", "thin", "1", 4471)])
        got = self.mvt.fca_placements(self.dir, NAMES)
        self.assertEqual(got["4471"], [["Assisted dying", "++", "strong"],
                                        ["Gender medicine children", "0", "thin"],
                                        ["Parental rights education", "--", "strong"]])
        self.assertNotIn("1", got)            # no evidence, no chip
        self.assertNotIn("9", got)            # peers' sheets are not the Commons

    def test_the_page_carries_the_sidebar_and_the_5ca_row(self):
        with open(os.path.join(ROOT, "templates", "vote-tracker.html"), encoding="utf-8") as handle:
            template = handle.read()
        page = self.mvt.render_page(template, {"divisions": [], "generated": "2026-10-19 13:00 local",
                                               "fca": {"4471": [["Assisted dying", "++", "strong"]]}})
        for marker in ("/*__SHELL_CSS__*/", "<!--__SHELL_OPEN__-->", "<!--__SHELL_CLOSE__-->", "__DATASET__"):
            self.assertNotIn(marker, page)
        self.assertIn('<a href="/mp-votes.html" class="on">', page)
        self.assertIn("function fcaRow(m)", page)
        self.assertIn("${fcaRow(m)}", page)
        self.assertIn(".cgo-main .topbar{display:none}", page)
        self.assertIn("Members API", page)                          # the portrait credit stays


class FcaToolbar(unittest.TestCase):
    """Christopher, 19 October 2026: one 5CA sidebar link; the page's sticky
    toolbar switches By issue / Matrix and MPs / Peers."""

    PAGE = ('<!doctype html><html><head></head><body><div class="banner">x</div><h1>Cross-issue matrix</h1></body></html>')

    def test_one_5ca_link_in_the_sidebar(self):
        side = home_page.sidebar("/5ca.html")
        self.assertIn('<span class="nic">◐</span>5CA</a>', side)
        self.assertNotIn("5ca-sheets.html", side)
        self.assertNotIn("5CA sheets and matrix", side)

    def test_each_view_gets_the_toolbar_with_its_own_tab_on(self):
        page = home_page.wrap(self.PAGE, "5ca-peers-matrix.html")
        self.assertEqual(page.count('class="fca-bar"'), 1)
        self.assertIn('<a href="/5ca-peers.html" class="">▥ By issue</a>', page)
        self.assertIn('<a href="/5ca-peers-matrix.html" class="on">▦ Matrix</a>', page)
        self.assertIn('<a href="/5ca-matrix.html" class="">MPs</a>', page)          # same view, other House
        self.assertIn('<a href="/5ca-peers-matrix.html" class="on">Peers</a>', page)
        self.assertIn('<a href="/5ca.html" class="on">', page)                      # the sidebar link is lit
        self.assertLess(page.index('<div class="cgo-main">'), page.index('class="fca-bar"'))
        self.assertEqual(home_page.wrap(page, "5ca-peers-matrix.html"), page)

    def test_the_tracker_built_with_its_shell_gets_it_too_and_other_pages_do_not(self):
        top, bottom = home_page.shell("/5ca.html")
        built = "<html><body>" + top + "<h1>Where MPs stand</h1>" + bottom + "</body></html>"
        page = home_page.wrap(built, "5ca.html")
        self.assertIn('<a href="/5ca.html" class="on">▥ By issue</a>', page)
        self.assertIn('<a href="/5ca-peers.html" class="">Peers</a>', page)
        self.assertNotIn("fca-bar", home_page.wrap(self.PAGE, "5ca-sheets.html"))
        self.assertNotIn("fca-bar", home_page.wrap(self.PAGE, "issues.html"))


class FcaChamber(unittest.TestCase):
    """Christopher, 19 October 2026: a Chamber tab with party tiles, one
    control bar and a Share menu (docs/cgo-5ca-chamber-controls.html, 1)."""

    def test_the_toolbar_has_three_views_and_the_chamber_is_lit_on_its_page(self):
        page = home_page.wrap('<html><head></head><body><p>x</p></body></html>', "5ca-peers-chamber.html")
        self.assertIn('<a href="/5ca-peers.html" class="">▥ By issue</a>', page)
        self.assertIn('<a href="/5ca-peers-matrix.html" class="">▦ Matrix</a>', page)
        self.assertIn('<a href="/5ca-peers-chamber.html" class="on">◠ Chamber</a>', page)
        self.assertIn('<a href="/5ca-chamber.html" class="">MPs</a>', page)
        self.assertEqual(home_page.active_for("5ca-chamber.html"), "/5ca.html")

    def test_the_chamber_page(self):
        tool = _tool("make_5ca_web")
        tmp = tempfile.mkdtemp()
        tool.CHAMBER_OUTPUTS = {"Commons": os.path.join(tmp, "c.html"), "Lords": os.path.join(tmp, "l.html")}
        data = json.dumps({"members": [{"i": 1, "n": "A <b>Peer</b></script>", "p": "Crossbench", "s": "Life peer"}],
                           "placements": {"2": {"1": [0, 3, -1, -1]}}})
        page = open(tool.write_chamber("Lords", '<option value="2">Assisted dying</option>', "2026-10-19", data),
                    encoding="utf-8").read()
        self.assertNotRegex(page, r"__[A-Z_]+__")
        self.assertIn('const HOUSE = "Lords";', page)
        self.assertIn("5CA, week of 19 October 2026", page)
        self.assertNotIn("b-note", page)                         # no yellow staff note
        for act in ('data-act="present"', 'data-act="png"', 'data-act="svg"', 'data-act="copy"', 'data-act="link"'):
            self.assertIn(act, page)
        self.assertIn('data-arr="party">Party</button>', page)
        self.assertNotIn("</script>\",", page)                     # the dataset cannot close the script
        self.assertNotIn("House of Lords · 5CA", page)              # the subtitle line was dropped
        shutil.rmtree(tmp)


class FcaMatrix(unittest.TestCase):
    """Christopher, 20 October 2026: question tabs over member cards
    (Everyone first), a focus issue in alphabetical order, Cards / Table;
    strong and leaning distinct, 0 yellow, no evidence grey."""

    def setUp(self):
        with open(os.path.join(ROOT, "templates", "fca_matrix.html"), encoding="utf-8") as handle:
            self.t = handle.read()

    def test_tab_order_and_default(self):
        order = re.findall(r'^  \["(\w+)", "([^"]+)"', self.t, re.M)
        self.assertEqual([k for k, _ in order], ["all", "allies", "opp", "mixed", "none"])
        self.assertEqual(order[0][1], "Everyone")
        self.assertIn('let group = "all"', self.t)

    def test_issues_alphabetical_and_both_views(self):
        self.assertIn("localeCompare(DATA.areas[y])", self.t)
        self.assertIn('data-v="cards">▦ Cards', self.t)
        self.assertIn('data-v="table">☰ Table', self.t)

    def test_colours_tell_strength_and_mixed_apart(self):
        self.assertIn('const FILL = ["#1B7F3B","#DDF1DE","#FBD85D","#FBE1DF","#B80000"];', self.t)
        self.assertIn("inset 0 0 0 2px", self.t)          # leaning: outlined, so it differs from strong when faded
        self.assertIn('const NONE = "#C9CED6";', self.t)

    def test_labour_co_op_names_split_at_the_first_parenthesis(self):
        """'Alex Norris (Labour (Co-op), Nottingham North)' read as name
        'Alex Norris (Labour' and party 'Co-op)' (20 October 2026)."""
        src = open(os.path.join(ROOT, "tools", "make_5ca_matrix.py"), encoding="utf-8").read()
        self.assertIn('name[:name.index(" (")]', src)
        page = os.path.join(ROOT, "partner_site", "5ca-matrix.html")
        if os.path.exists(page):
            data = json.loads(re.search(r"const DATA = (\{.*?\});\n", open(page, encoding="utf-8").read(), re.S).group(1))
            self.assertFalse([m["n"] for m in data["members"] if " (" in m["n"]])

    def test_the_builder_uses_the_template(self):
        src = open(os.path.join(ROOT, "tools", "make_5ca_matrix.py"), encoding="utf-8").read()
        self.assertIn('TEMPLATE = os.path.join(ROOT, "templates", "fca_matrix.html")', src)
        self.assertNotIn('PAGE = """', src)
        page = open(os.path.join(ROOT, "partner_site", "5ca-matrix.html"), encoding="utf-8").read()
        self.assertNotRegex(page, r"__[A-Z_]+__")
        self.assertIn('class="fca-bar"', page)


class FcaGroups(unittest.TestCase):
    """Christopher, 20 October 2026: key groups on the 5CA (Everyone first,
    the Cabinet the default), counts that follow the filters, the Cabinet in
    order of rank and everyone else by surname."""

    def test_groups_from_the_store(self):
        import sqlite3
        tool = _tool("make_5ca_tracker")
        conn = sqlite3.connect(":memory:")
        conn.executescript("""
            CREATE TABLE member_post (member_id, kind, name, started, ended);
            CREATE TABLE members (id, name, list_as, current_mp);
            CREATE TABLE member_seat (member_id, majority);
        """)
        conn.executemany("INSERT INTO member_post VALUES (?,?,?,?,?)", [
            (3, "government", "Secretary of State for Defence", "2025-01-01", None),
            (1, "government", "Prime Minister and First Lord of the Treasury", "2025-01-01", None),
            (2, "government", "Chancellor of the Exchequer", "2025-01-01", None),
            (4, "government", "Minister of State (Home Office)", "2025-01-01", None),
            (5, "opposition", "Shadow Chancellor of the Exchequer", "2025-01-01", None),
            (6, "government", "Secretary of State for Wales", "2020-01-01", "2024-07-01")])     # ended: not now
        conn.executemany("INSERT INTO members VALUES (?,?,?,1)", [
            (1, "Andy Burnham", "Burnham, Andy"), (2, "John Healey", "Healey, John"), (3, "Wes Streeting", "Streeting, Wes"),
            (4, "Dame Angela Eagle", "Eagle, Dame Angela"), (5, "Mr Mel Stride", "Stride, Mr Mel")])
        conn.executemany("INSERT INTO member_seat VALUES (?,?)", [(4, 1200), (3, 9000), (2, 4999)])
        got = tool.key_groups(conn)
        self.assertEqual(got["groups"]["cabinet"], ["1", "2", "3"])          # rank, not alphabet
        self.assertEqual(got["groups"]["shadow"], ["5"])
        self.assertEqual(got["groups"]["ministers"], ["1", "4", "2", "3"])   # surname: Burnham, Eagle, Healey, Streeting
        self.assertEqual(got["groups"]["marginal"], ["4", "2"])              # under 5,000, by surname
        self.assertEqual(got["posts"]["2"], "Chancellor of the Exchequer")

    def test_the_page_leads_with_everyone_and_opens_on_the_cabinet(self):
        with open(os.path.join(ROOT, "templates", "fca_page.html"), encoding="utf-8") as handle:
            t = handle.read()
        order = re.findall(r'\["(\w+)", "([^"]+)", "[^"]+"\]', t)
        self.assertEqual([k for k, _ in order], ["all", "cabinet", "shadow", "ministers", "marginal"])
        self.assertEqual(order[0][1], "Everyone")
        self.assertIn('group = "cabinet"', t)
        self.assertIn("const n = k => filtered ? sel[k].length", t)            # counts follow the filters
        self.assertIn('<small>of ${a.counts[k] || 0} MPs in all</small>', t)


class FcaBrandAndFocus(unittest.TestCase):
    """Christopher, 20 October 2026: consistent branding across the 5CA
    pages; several focus issues at once on the matrix; no numbered key."""

    def test_every_5ca_page_takes_the_shared_header(self):
        from src import brand
        for name in ("fca_page.html", "fca_matrix.html", "fca_chamber.html"):
            with open(os.path.join(ROOT, "templates", name), encoding="utf-8") as handle:
                t = handle.read()
            self.assertIn("/*__BRAND_CSS__*/", t, name)
            self.assertIn('class="b-ey"', t, name)
            self.assertIn('class="b-h1"', t, name)
            self.assertNotIn('b-note', t, name)              # no yellow staff note (20 October 2026)
        web = open(os.path.join(ROOT, "tools", "make_5ca_web.py"), encoding="utf-8").read()
        self.assertIn('<h1 class="b-h1">Where __WHO__ stand, issue by issue</h1>', web)
        page = brand.inject("<html><head><style>/*__BRAND_CSS__*/</style></head><body><p>x</p></body></html>")
        self.assertIn('<body class="brand">', page)
        self.assertIn(".b-head .b-h1 { font:900 34px/1.1", page)

    def test_focus_issues_are_multi_select(self):
        with open(os.path.join(ROOT, "templates", "fca_matrix.html"), encoding="utf-8") as handle:
            t = handle.read()
        self.assertIn("const focus = new Set();", t)
        self.assertIn("focus.has(i) ? focus.delete(i) : focus.add(i)", t)
        self.assertNotIn('id="key"', t)                          # the numbered issue key is gone

    def test_each_picked_issue_has_its_own_colour(self):
        """Option C3 (Christopher, 20 October 2026): a colour per pick on the
        selector, the card's chip and a bar under its square; none of the
        stance colours (green, yellow, grey, red) among them."""
        with open(os.path.join(ROOT, "templates", "fca_matrix.html"), encoding="utf-8") as handle:
            t = handle.read()
        colours = re.search(r"const FOCUS_COLOURS = \[([^\]]+)\]", t).group(1)
        self.assertEqual(len(colours.split(",")), 12)
        for stance in ("#1B7F3B", "#FBD85D", "#C9CED6", "#B80000"):
            self.assertNotIn(stance, colours)
        self.assertIn(".strip i.fo::after", t)
        self.assertIn('.fz::after', t)
        self.assertNotIn("outline:2px solid #2B2F33", t)          # the black outline is gone


class GlobalBar(unittest.TestCase):
    """Christopher, 20 October 2026 ("a slim U5"): the site search and a way
    back to This week at the top of every page; the logo goes home too."""

    PAGE = '<!doctype html><html><head></head><body><h1>Issues</h1></body></html>'

    def test_every_wrapped_page_gets_the_bar_once(self):
        page = home_page.wrap(self.PAGE, "issues.html")
        self.assertEqual(page.count('class="gbar"'), 1)
        self.assertIn('data-index="/search.json"', page)
        self.assertNotIn('class="home"', page)                   # no home link in the bar (21 October 2026)
        self.assertLess(page.index('<div class="cgo-main">'), page.index('class="gbar"'))
        self.assertEqual(home_page.wrap(page, "issues.html"), page)       # idempotent

    def test_it_sits_above_the_5ca_toolbar(self):
        page = home_page.wrap(self.PAGE, "5ca-matrix.html")
        self.assertLess(page.index('class="gbar"'), page.index('class="fca-bar"'))

    def test_a_country_page_searches_its_own_edition(self):
        self.assertEqual(home_page.site_base("ca/tracker/index.html"), "/ca/")
        page = home_page.global_bar('<div class="main"></div>', "ca/tracker/index.html", marker='<div class="main">')
        self.assertIn('data-index="/ca/search.json"', page)
        self.assertNotIn('class="home"', page)

    def test_the_logo_goes_home(self):
        self.assertIn('<a class="logo" href="/" title="This week">', home_page.side_head())


class FcaPage(unittest.TestCase):
    def setUp(self):
        self.tool = _tool("make_5ca_tracker")

    def test_member_rows(self):
        self.assertEqual(self.tool.split_member("Danny Kruger (Reform UK, East Wiltshire)"),
                         ("Danny Kruger", "Reform UK", "East Wiltshire"))
        self.assertEqual(self.tool.split_member("Rachael Maskell (Labour (Co-op), York Central)"),
                         ("Rachael Maskell", "Labour (Co-op)", "York Central"))
        self.assertEqual(self.tool.member({"decision_maker": "Kim Leadbeater (Labour, Spen Valley)",
                                           "member_id": 4923, "confidence": "strong"}),
                         ["4923", "Kim Leadbeater", "Labour", "Spen Valley", "strong"])

    def _data(self):
        return {"week": "2026-10-19", "areas": [{
            "key": 2, "name": "Assisted dying", "slug": "assisted-dying", "total": 3, "with_evidence": 2,
            "conflicts": 0, "counts": {"++": 1, "--": 1, "0": 1}, "delta": "No change since last week.",
            "confidence": {"strong": 2},
            "columns": {"++": [["4858", "Danny Kruger", "Reform UK", "East Wiltshire", "strong"]], "+": [], "-": [],
                        "--": [["4923", "Kim <b>Leadbeater</b></script>", "Labour", "Spen Valley", "strong"]],
                        "0": [["1", "Someone", "Labour", "Somewhere", ""]]},
            "targets": [["1", "Someone", "Labour", "Somewhere", ""]], "set_aside": 0}]}

    def test_staff_page_has_the_sidebar_and_the_internal_copy_does_not(self):
        staff = self.tool.render(self._data(), self.tool.BANNER_STAFF, "2026-10-19", "<span>x</span>", "2026-10-19", True)
        internal = self.tool.render(self._data(), self.tool.BANNER_INTERNAL, "2026-10-19", "", "2026-10-19", False)
        for page in (staff, internal):
            self.assertNotRegex(page, r"__[A-Z_]+__")
            self.assertNotIn("</script><", page.split("const DATA = ")[1].split(";\nconst COLS")[0])
            data = json.loads(page.split("const DATA = ")[1].split(";\nconst COLS")[0].replace("<\\/", "</"))
            self.assertEqual(data["areas"][0]["counts"]["++"], 1)
        self.assertIn('<a href="/5ca.html" class="on">', staff)
        self.assertNotIn("cgo-app", internal)
        self.assertNotIn("b-note", staff)                         # the yellow staff note is gone (20 October 2026)
        self.assertNotIn("—", staff)


class WrapSite(unittest.TestCase):
    """Christopher, 19 October 2026: "I need each page linked to load with the
    same persistent sidebar with icons." """

    PAGE = ('<!doctype html><html><head><style>body{max-width:62rem;margin:0 auto}</style></head>'
            '<body class="x"><div class="masthead">old</div><h1>Issues</h1></body></html>')

    def test_a_page_gets_the_sidebar_once(self):
        once = home_page.wrap(self.PAGE, "issue-abortion.html")
        self.assertEqual(once.count('id="side"'), 1)
        self.assertIn('<a href="/issues.html" class="on">', once)
        self.assertIn('<body class="x" data-cgo>', once)
        self.assertIn('<div class="cgo-page"><div class="masthead">', once)
        self.assertIn("body[data-cgo] .masthead { display:none; }", once)
        self.assertEqual(home_page.wrap(once, "issue-abortion.html"), once)

    def test_an_old_sidebar_is_brought_up_to_date(self):
        once = home_page.wrap(self.PAGE, "issue-abortion.html")
        old = once.replace('<div class="foot">', '<a href="/edition.html">This week\'s edition (as in Slack)</a>'
                           '<div class="foot">Built Mon 12 Oct 2026 · ', 1)
        fresh = home_page.wrap(old, "issue-abortion.html")
        self.assertNotIn("/edition.html", fresh)
        self.assertNotIn("Slack", fresh)
        self.assertIn("Built Mon 12 Oct 2026 · ", fresh)
        self.assertIn('<a href="/issues.html" class="on">', fresh)
        self.assertEqual(fresh.count('id="side"'), 1)
        self.assertEqual(home_page.wrap(fresh, "issue-abortion.html"), fresh)

    def test_pages_with_their_own_sidebar_are_left_alone(self):
        tracker = '<html><body><nav class="side" id="side"></nav></body></html>'
        self.assertEqual(home_page.wrap(tracker, "tracker/index.html"), tracker)

    def test_active_links(self):
        for path, href in (("5ca-peers.html", "/5ca.html"), ("5ca.html", "/5ca.html"), ("5ca-matrix.html", "/5ca.html"),
                           ("issue-abortion.html", "/issues.html"), ("petitions.html", "/petitions.html")):
            self.assertEqual(home_page.active_for(path), href, path)
        # No sidebar link for these since 19 October 2026 (UK focus, no editions).
        for path in ("pl-votes.html", "archive/2026-10-12.html", "edition.html", "something-else.html"):
            self.assertIsNone(home_page.active_for(path), path)

    def test_the_whole_site(self):
        site = tempfile.mkdtemp()
        os.makedirs(os.path.join(site, "archive"))
        for rel in ("issues.html", "archive/2026-10-12.html"):
            with open(os.path.join(site, rel), "w", encoding="utf-8") as handle:
                handle.write(self.PAGE)
        tool = _tool("wrap_site")
        self.assertEqual(tool.wrap_site(site), (2, 0))
        self.assertEqual(tool.wrap_site(site), (0, 2))
        shutil.rmtree(site)

    def test_the_deploy_and_the_monday_publish_wrap(self):
        # The deploy runs jobs/deploy-tracker.sh, on the Mini and in the fallback
        # workflow alike (22 October 2026).
        with open(os.path.join(ROOT, "jobs", "deploy-tracker.sh"), encoding="utf-8") as handle:
            wf = handle.read()
        self.assertLess(wf.index("tools/wrap_site.py partner_site"), wf.index("vercel@latest deploy partner_site"))
        with open(os.path.join(ROOT, "run_monday.py"), encoding="utf-8") as handle:
            run = handle.read()
        self.assertLess(run.index("make_5ca_tracker.py"), run.index('"wrap_site.py"'))


if __name__ == "__main__":
    unittest.main()
