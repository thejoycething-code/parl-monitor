"""tools/vercel_bundle.py: the website and the connector as one deployment
(15 December 2026)."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import vercel_bundle  # noqa: E402


class BundleTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.site = os.path.join(self.tmp, "site")
        os.makedirs(os.path.join(self.site, "api"))
        os.makedirs(os.path.join(self.site, "debate-packs"))
        for rel, text in (("index.html", "home"), ("debate-packs/a.html", "pack"),
                          ("api/packs.js", "export default () => {}\n"),
                          ("middleware.js", "export default () => {}\n"),
                          ("vercel.json", "{}"),
                          ("package.json", json.dumps({"type": "module", "dependencies": {"@vercel/blob": "2.8.0"}}))):
            with open(os.path.join(self.site, rel), "w") as handle:
                handle.write(text)
        self.out = os.path.join(self.tmp, "out")

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def test_both_sides_land_in_one_tree(self):
        vercel_bundle.bundle(self.site, self.out)
        has = lambda rel: os.path.exists(os.path.join(self.out, rel))
        for rel in ("index.html", "debate-packs/a.html", "middleware.js", "vercel.json",
                    "api/packs.mjs", "api/mcp.js", "api/allies.js", "api/oauth/token.js",
                    "api/oauth/google/callback.js", "api/staff/login.js", "api/staff/session.js",
                    "lib/oauth.js", "lib/staff.js", "mcp/tools.js", "connector.html"):
            self.assertTrue(has(rel), rel)
        # The website's functions are ESM by extension; the package has no type,
        # so the connector's .js stay CommonJS.
        self.assertFalse(has("api/packs.js"))
        with open(os.path.join(self.out, "package.json")) as handle:
            pkg = json.load(handle)
        self.assertNotIn("type", pkg)
        self.assertEqual(pkg["dependencies"], {"@vercel/blob": "2.8.0"})
        # Operator tools are never served.
        self.assertFalse(has("scripts") or has("sql"))

    def test_a_path_both_claim_fails(self):
        os.makedirs(os.path.join(self.site, "lib"))
        with open(os.path.join(self.site, "lib", "oauth.js"), "w") as handle:
            handle.write("x")
        with self.assertRaises(SystemExit):
            vercel_bundle.bundle(self.site, self.out)

    @unittest.skipUnless(shutil.which("node"), "node is not installed")
    def test_connector_modules_load_in_the_bundle(self):
        vercel_bundle.bundle(self.site, self.out)
        script = ("for (const f of ['api/mcp.js','api/allies.js','api/staff/login.js','api/staff/session.js',"
                  "'api/oauth/google/callback.js']) require('./' + f); console.log('ok')")
        out = subprocess.run(["node", "-e", script], cwd=self.out, capture_output=True, text=True)
        self.assertEqual(out.stdout.strip(), "ok", out.stderr)


if __name__ == "__main__":
    unittest.main()
