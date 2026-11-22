"""Member profile pages for every country with profiles (src/country_pages.py,
21 October 2026, branch profile-pages-all): every edition whose countries
have profiles/<cc>/ gets pages, the sidebar links them only where they are,
profile pages are lean (one shared stylesheet, the edition's shell script),
Latin America's countries each get their own folder, and a family section
never reaches a page."""

import glob
import os
import shutil
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import country_pages, country_site, home_page  # noqa: E402


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(text)


def real_profile_countries(directory=country_pages.PROFILES_DIR):
    out = set()
    for index in glob.glob(os.path.join(directory, "*", "index.md")):
        with open(index, encoding="utf-8") as handle:
            if "SAMPLE PROFILE" in handle.read(3000):
                continue
        out.add(os.path.basename(os.path.dirname(index)))
    # Canada's provincial profiles (tools/prov_profiles.py) are served by
    # country_pages.provincial_profile_pages, not as a country of their own.
    out.discard(country_pages.PROV_PROFILES)
    return out


PROFILE = """# Ana Ruiz

- **Party:** Partido Uno; since 2022
- **Chamber:** Senado

## Votes on our ground (1)

| Date | Vote |
|---|---|
| 1 Jan 2026 | Sí |

## Family members' interests (1)

- A cousin's company: SHOULD NEVER SHOW

## Notes

Back to [the index](index.md#notes) and [Ben](ben-diaz.md).
"""


class EveryCountryWithProfiles(unittest.TestCase):
    def test_every_edition_with_profiles_in_the_repo_gets_them(self):
        have = real_profile_countries()
        self.assertTrue(have, "profiles/ has real profiles")
        self.assertEqual(country_pages.PROFILE_PAGES, "all")
        covered = set()
        for code in country_site.codes():
            ccs = {cc for cc, _i, _f in country_pages.profile_files(code)}
            expected = {cc for cc in country_site.members(code) if cc in have}
            self.assertEqual(ccs, expected, code)
            covered |= ccs
        # Every country's profiles belong to an edition: none is left out.
        self.assertEqual(covered, have)


class Pages(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.prof = os.path.join(self.tmp, "profiles")
        for cc in ("ca", "co", "cl"):
            write(os.path.join(self.prof, cc, "index.md"),
                  "# {0}: member profiles\n\n| Member |\n|---|\n| [Ana Ruiz](ana-ruiz.md) |\n".format(cc))
            write(os.path.join(self.prof, cc, "ana-ruiz.md"), PROFILE)
        write(os.path.join(self.prof, "pl", "index.md"), "# SAMPLE PROFILE\n")
        self.site = os.path.join(self.tmp, "site")
        os.makedirs(self.site)
        self.old = country_site.SITE_DIR
        country_site.use_site(self.site)

    def tearDown(self):
        country_site.use_site(self.old)
        shutil.rmtree(self.tmp, ignore_errors=True)

    def build(self, code):
        pages, search = country_pages.profile_pages(code, self.prof)
        for rel, page in pages.items():
            write(os.path.join(self.site, rel), page)
        return pages, search

    def test_single_country_edition_lean_pages(self):
        pages, search = self.build("ca")
        self.assertEqual(sorted(pages), ["ca/members/ana-ruiz.html", "ca/members/index.html"])
        page = pages["ca/members/ana-ruiz.html"]
        self.assertIn(country_pages.LEAN_MARK, page)
        self.assertIn('href="/profile-pages.css"', page)
        self.assertIn('src="/ca/members/shell.js"', page)
        self.assertNotIn("<style>", page)                     # no inline copy of the styles
        self.assertNotIn('id="side"', page)                    # the sidebar comes from the shell
        self.assertIn('href="/ca/members/index.html#notes"', page)
        self.assertIn('href="/ca/members/ben-diaz.html"', page)
        self.assertNotIn("SHOULD NEVER SHOW", page)            # family entries are never shown
        self.assertNotIn("Family members", page)
        self.assertIn("Votes on our ground", page)
        self.assertIn("Notes", page)
        self.assertEqual(search, [{"k": "Member", "t": "Ana Ruiz", "s": "Profile · Partido Uno",
                                   "u": "/ca/members/ana-ruiz.html"}])
        # The wrap (tools/wrap_site.py at every deploy) leaves a lean page alone.
        self.assertEqual(home_page.wrap(page, "ca/members/ana-ruiz.html"), page)

    def test_latin_america_one_folder_per_country(self):
        pages, search = self.build("latam")
        self.assertIn("latam/members/index.html", pages)
        self.assertIn("latam/members/co/ana-ruiz.html", pages)
        self.assertIn("latam/members/cl/ana-ruiz.html", pages)
        self.assertIn("latam/members/co/index.html", pages)
        self.assertIn('href="/latam/members/co/index.html"', pages["latam/members/index.html"])
        self.assertIn('href="/latam/members/cl/ben-diaz.html"', pages["latam/members/cl/ana-ruiz.html"])
        self.assertIn('src="/latam/members/shell.js"', pages["latam/members/co/ana-ruiz.html"])
        self.assertEqual(len(search), 2)
        self.assertTrue(all(r["s"].startswith("Profile · Partido Uno · ") for r in search))

    def test_sidebar_link_only_where_pages_exist(self):
        self.build("ca")
        self.build("latam")
        self.assertEqual(self.build("pl"), ({}, []))           # a sample folder is no profiles
        self.assertEqual(self.build("us"), ({}, []))           # no folder at all
        tools = lambda code: [t for t in country_site.edition(code)["tools"] if t[1] == "Member profiles"]
        self.assertEqual(tools("ca")[0][2], "/ca/members/index.html")
        self.assertEqual(tools("latam")[0][2], "/latam/members/index.html")
        self.assertEqual(tools("pl"), [])
        self.assertEqual(tools("us"), [])
        ed = country_site.edition("latam")
        self.assertEqual(country_site.country_active(ed, "members/co/ana-ruiz.html"),
                         "/latam/members/index.html")

    def test_shell_script_draws_the_editions_sidebar(self):
        self.build("ca")
        old = os.environ.get(country_site.SWITCH)
        os.environ[country_site.SWITCH] = "all"          # the editions on, as both deploys run
        try:
            assets = country_pages.lean_assets(self.site, "ca")
        finally:
            if old is None:
                os.environ.pop(country_site.SWITCH, None)
            else:
                os.environ[country_site.SWITCH] = old
        css = assets[os.path.join(self.site, "profile-pages.css")]
        js = assets[os.path.join(self.site, "ca", "members", "shell.js")]
        self.assertIn(".cgo-app", css)
        self.assertIn("body[data-cgo]", css)
        self.assertTrue(js.splitlines()[-1].startswith("document.write("))
        self.assertIn('id=\\"side\\"', js)
        self.assertIn("/ca/members/index.html", js)            # the Member profiles link, on
        self.assertIn('class=\\"cgo-main\\"', js)
        self.assertIn("/ca/search.json", js)                   # the edition's own search

    def test_switching_off_in_batches(self):
        old = country_pages.PROFILE_PAGES
        try:
            country_pages.PROFILE_PAGES = ("ca",)
            self.assertTrue(self.build("ca")[0])
            self.assertEqual(self.build("latam"), ({}, []))
        finally:
            country_pages.PROFILE_PAGES = old


class DeploySize(unittest.TestCase):
    def test_wrap_reports_the_deploy_size_and_warns_near_the_limit(self):
        import importlib.util
        spec = importlib.util.spec_from_file_location("wrap_site", os.path.join(ROOT, "tools", "wrap_site.py"))
        tool = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(tool)
        tmp = tempfile.mkdtemp()
        try:
            write(os.path.join(tmp, "a.html"), "x" * 10)
            write(os.path.join(tmp, ".vercel", "project.json"), "{}")     # never uploaded
            self.assertEqual(tool.site_size(tmp), (1, 10))
            self.assertTrue(tool.size_line(tmp).startswith("deploy size: 1 file(s)"))
            # The file count never warns: the deploy uploads one archive.
            self.assertFalse(hasattr(tool, "WARN_FILES"))
            old = tool.WARN_BYTES
            tool.WARN_BYTES = 10
            try:
                self.assertTrue(tool.size_line(tmp).startswith("[gap] deploy size"))
            finally:
                tool.WARN_BYTES = old
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
