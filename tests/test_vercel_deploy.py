"""tools/vercel_deploy.py: only the files Vercel lacks go up (13 Nov 2026)."""

import importlib.util
import os
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
spec = importlib.util.spec_from_file_location("vercel_deploy", os.path.join(ROOT, "tools", "vercel_deploy.py"))
vd = importlib.util.module_from_spec(spec)
spec.loader.exec_module(vd)


def site():
    d = tempfile.mkdtemp()
    os.makedirs(os.path.join(d, "a"))
    os.makedirs(os.path.join(d, ".vercel"))
    for rel, body in (("index.html", "home"), ("a/p.html", "page"), (".vercel/project.json", "{}"),
                      (".DS_Store", "x"), (".env.local", "SECRET=1")):
        with open(os.path.join(d, rel), "w") as h:
            h.write(body)
    return d


class FakeApi:
    def __init__(self, known=(), refuse=None, states=("BUILDING", "READY")):
        self.known, self.refuse, self.states = set(known), refuse, list(states)
        self.uploaded, self.created = [], None

    def __call__(self, method, path, token, team, body=None, data=None, headers=None, tries=6):
        assert token == "tok" and team == "team"
        if path.startswith("/v9/projects/"):
            return {"name": "site"}
        if path == "/v2/files":
            self.uploaded.append(headers["x-vercel-digest"])
            self.known.add(headers["x-vercel-digest"])
            return {}
        if path.startswith("/v13/deployments?"):
            if self.refuse:
                raise vd.ApiError(400, {"error": {"code": self.refuse}})
            missing = [f["sha"] for f in body["files"] if f["sha"] not in self.known]
            if missing:
                raise vd.ApiError(400, {"error": {"code": "missing_files", "missing": missing}})
            self.created = body
            return {"id": "dpl_1", "url": "site-x.vercel.app", "readyState": "QUEUED"}
        if path.startswith("/v13/deployments/"):
            return {"readyState": self.states.pop(0)}
        raise AssertionError(path)


class DeployTests(unittest.TestCase):
    def run_deploy(self, api, prod=True):
        old = vd.call
        vd.call = api
        try:
            lines = []
            rc = vd.deploy(site(), prod, "tok", "team", "prj", log=lines.append, poll=0)
            return rc, "\n".join(lines)
        finally:
            vd.call = old

    def test_only_missing_files_are_uploaded(self):
        files = vd.collect(site())
        self.assertEqual([f[0] for f in files], ["index.html", "a/p.html"])
        home = [f[2] for f in files if f[0] == "index.html"]
        api = FakeApi(known=home)
        rc, out = self.run_deploy(api)
        self.assertEqual(rc, 0)
        self.assertEqual(len(api.uploaded), 1)
        self.assertEqual(api.created["target"], "production")
        self.assertIn("Production: https://site-x.vercel.app", out)
        self.assertNotIn("tok", out)

    def test_preview_has_no_target(self):
        api = FakeApi()
        rc, out = self.run_deploy(api, prod=False)
        self.assertEqual(rc, 0)
        self.assertNotIn("target", api.created)
        self.assertIn("Preview:", out)

    def test_a_refusal_lets_the_archive_go_up(self):
        rc, out = self.run_deploy(FakeApi(refuse="too_many_files"))
        self.assertEqual(rc, vd.REFUSED)
        self.assertIn("REFUSED", out)

    def test_a_failed_build_fails(self):
        rc, _ = self.run_deploy(FakeApi(states=("ERROR",)))
        self.assertEqual(rc, 1)


if __name__ == "__main__":
    unittest.main()
