"""tools/mini_secrets.sh and its hook in tools/mini_run.sh (22 November 2026:
the Mac Mini's secrets move to Proton Pass). Run for real under /bin/bash in a
temp ~/runner with a fake pass-cli and a fake `security` on PATH: no network,
no Keychain, no Proton account. The fake vault holds every item the real
templates name, so a template naming an item nobody made fails here first.
"""

import datetime
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import time
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
BASH = "/bin/bash" if os.path.exists("/bin/bash") else shutil.which("bash")
TEMPLATES = ("secrets.yaml.tpl", "runner-env.tpl", "google-service-account.json.tpl")
REF = re.compile(r"\{\{ pass://CitizenGO/(.+?)/secret \}\}")
PAT = "pst_FAKEPAT::fakekey"

# env, not the interpreter's own path: a shebang cannot hold a space, and the
# Mini's venv is on "/Volumes/M6 Mini SSD" (22 November 2026). The python3 on
# the fake bin's PATH is a link to sys.executable (setUp).
FAKE_PASS = r'''#!/usr/bin/env python3
import json, os, re, sys
fake = os.environ["FAKE"]
with open(os.path.join(fake, "argv.log"), "a") as h:
    h.write(" ".join(sys.argv[1:]) + "\n")
session = os.path.join(os.environ["PROTON_PASS_SESSION_DIR"], "live")
cmd = sys.argv[1]
if cmd == "info":
    sys.exit(0 if os.path.exists(session) else 1)
if cmd == "login":
    if os.environ.get("PROTON_PASS_PERSONAL_ACCESS_TOKEN") == open(os.path.join(fake, "good_pat")).read():
        open(session, "w").close(); sys.exit(0)
    sys.exit(1)
if cmd == "inject":
    vault = json.load(open(os.path.join(fake, "vault.json")))
    text = open(sys.argv[sys.argv.index("--in-file") + 1]).read()
    missing = []
    def sub(m):
        if m.group(1) not in vault:
            missing.append(m.group(1)); return m.group(0)
        return vault[m.group(1)]
    out = re.sub(r"\{{\{{ pass://CitizenGO/(.+?)/secret \}}\}}", sub, text)
    if missing:
        sys.stderr.write("item not found\n"); sys.exit(1)
    sys.stdout.write(out); sys.exit(0)
sys.exit(2)
'''

FAKE_SECURITY = '''#!/bin/bash
[ -f "$FAKE/keychain_pat" ] || exit 44
cat "$FAKE/keychain_pat"
'''


def template_titles():
    titles = set()
    for name in TEMPLATES:
        with open(os.path.join(ROOT, "config", name), encoding="utf-8") as h:
            titles.update(REF.findall(h.read()))
    return titles


class MiniSecretsTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.runner = os.path.join(self.tmp, "runner")
        self.clone = os.path.join(self.runner, "parl-monitor")
        os.makedirs(os.path.join(self.clone, "config"))
        self.fake = os.path.join(self.tmp, "fake")
        self.bin = os.path.join(self.tmp, "bin")
        os.makedirs(self.fake)
        os.makedirs(self.bin)
        for name, body in (("pass-cli", FAKE_PASS.format()),
                           ("security", FAKE_SECURITY)):
            path = os.path.join(self.bin, name)
            with open(path, "w") as h:
                h.write(body)
            os.chmod(path, 0o755)
        os.symlink(sys.executable, os.path.join(self.bin, "python3"))
        self.vault = {}
        for i, title in enumerate(sorted(template_titles())):
            self.vault[title] = "SECRETVALUE{0:02d}xyz".format(i)
        self.vault["Google service account – Parl Monitor Drive"] = json.dumps(
            {"type": "service_account", "client_email": "x@y.iam", "private_key": "SECRETKEYPEM"},
            separators=(",", ":"))
        self.save_vault()
        with open(os.path.join(self.fake, "good_pat"), "w") as h:
            h.write(PAT)
        with open(os.path.join(self.runner, "settings"), "w") as h:
            h.write("HC_HEALTH=https://hc-ping.com/abc\nRUNNER_REF=main\n")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def save_vault(self):
        with open(os.path.join(self.fake, "vault.json"), "w") as h:
            json.dump(self.vault, h)

    def live_session(self):
        os.makedirs(os.path.join(self.runner, "pass-session"), exist_ok=True)
        open(os.path.join(self.runner, "pass-session", "live"), "w").close()

    def run_it(self, *args, **env):
        e = {"PATH": self.bin + ":/usr/bin:/bin", "HOME": self.tmp, "USER": "runner",
             "RUNNER_HOME": self.runner, "FAKE": self.fake, "TMPDIR": self.tmp,
             # HOME is a temp folder, which hides a user-site yaml: point at it.
             "PYTHONPATH": os.path.dirname(os.path.dirname(__import__("yaml").__file__))}
        e.update(env)
        p = subprocess.run([BASH, os.path.join(ROOT, "tools", "mini_secrets.sh")] + list(args),
                           env=e, capture_output=True, text=True, timeout=60)
        return p.returncode, p.stdout + p.stderr

    def assert_no_values(self, output):
        for value in self.vault.values():
            self.assertNotIn(value, output)
        self.assertNotIn("SECRETKEYPEM", output)
        self.assertNotIn(PAT, output)

    def read(self, *parts):
        with open(os.path.join(*parts), encoding="utf-8") as h:
            return h.read()

    def test_rebuild_writes_the_three_files_private_and_quiet(self):
        self.live_session()
        with open(os.path.join(self.runner, "env"), "w") as h:
            h.write("OLD=1\n")
        rc, out = self.run_it()
        self.assertEqual(rc, 0, out)
        self.assertIn("rebuilt from Proton Pass (3 files)", out)
        self.assert_no_values(out)
        for path in (os.path.join(self.clone, "config", "secrets.yaml"), os.path.join(self.runner, "env"),
                     os.path.join(self.clone, "config", "google-service-account.json")):
            self.assertEqual(stat.S_IMODE(os.stat(path).st_mode), 0o600, path)
        env = self.read(self.runner, "env")
        self.assertIn("HC_HEALTH=https://hc-ping.com/abc", env)
        self.assertIn("VERCEL_TOKEN='{0}'".format(self.vault["Vercel token – Parl Monitor"]), env)
        got = subprocess.run([BASH, "-c", '. "$1"; printf %s "$PM_SYNC_DSN"', "x",
                              os.path.join(self.runner, "env")], capture_output=True, text=True).stdout
        self.assertEqual(got, self.vault["Sync database DSN – Parl Monitor"])
        self.assertEqual(self.read(self.runner, "pre-pass-backup", "env"), "OLD=1\n")
        self.assertTrue(os.path.exists(os.path.join(self.runner, "secrets-state", "last-good")))

    def test_fresh_files_are_not_rebuilt_unless_forced(self):
        self.live_session()
        self.assertEqual(self.run_it()[0], 0)
        os.remove(os.path.join(self.fake, "argv.log"))
        rc, out = self.run_it()
        self.assertEqual(rc, 0)
        self.assertIn("fresh", out)
        self.assertFalse(os.path.exists(os.path.join(self.fake, "argv.log")))
        rc, out = self.run_it("--force")
        self.assertIn("rebuilt from Proton Pass", out)

    def test_a_missing_item_leaves_the_last_good_copy(self):
        self.live_session()
        self.assertEqual(self.run_it()[0], 0)
        before = self.read(self.runner, "env")
        del self.vault["Hungary W-API token – Parl Monitor"]
        self.save_vault()
        rc, out = self.run_it("--force")
        self.assertEqual(rc, 1)
        self.assert_no_values(out)
        self.assertEqual(self.read(self.runner, "env"), before)
        self.assertIn("inject failed for runner-env.tpl",
                      self.read(self.runner, "secrets-state", "last-error"))

    def test_optional_lines_resolve_or_are_left_out_without_failing(self):
        self.live_session()
        opt = os.path.join(self.tmp, "optional.tpl")
        with open(opt, "w") as h:
            h.write("# optional\nGOOD_TOKEN='{{ pass://CitizenGO/Optional good/secret }}'\n"
                    "MISSING_TOKEN='{{ pass://CitizenGO/Not in the vault/secret }}'\n")
        self.vault["Optional good"] = "OPTVALUE123"
        self.save_vault()
        rc, out = self.run_it("--force", MINI_SECRETS_OPTIONAL_TPL=opt)
        self.assertEqual(rc, 0, out)
        env = self.read(self.runner, "env")
        self.assertIn("GOOD_TOKEN='OPTVALUE123'", env)
        self.assertNotIn("MISSING_TOKEN", env)
        self.assertIn("optional MISSING_TOKEN did not resolve", out)
        self.assertNotIn("OPTVALUE123", out)

    def test_the_real_optional_template_never_fails_the_rebuild(self):
        self.live_session()
        rc, out = self.run_it("--force")
        self.assertEqual(rc, 0, out)
        self.assert_no_values(out)

    def test_a_value_with_a_quote_is_refused(self):
        self.live_session()
        self.vault["Vercel token – Parl Monitor"] = "abc'def"
        self.save_vault()
        rc, out = self.run_it()
        self.assertEqual(rc, 1)
        self.assertIn("not NAME='value'", out)
        self.assertFalse(os.path.exists(os.path.join(self.runner, "env")))

    def test_an_empty_yaml_value_is_refused(self):
        self.live_session()
        self.vault["Asana token – Parliamentary Monitor"] = ""
        self.save_vault()
        rc, out = self.run_it()
        self.assertEqual(rc, 1)
        self.assertIn("empty value", out)

    def test_login_with_the_keychain_pat_never_in_argv(self):
        with open(os.path.join(self.fake, "keychain_pat"), "w") as h:
            h.write(PAT)
        rc, out = self.run_it()
        self.assertEqual(rc, 0, out)
        self.assertIn("logged in to Proton Pass", out)
        self.assert_no_values(out)
        self.assertNotIn(PAT, self.read(self.fake, "argv.log"))

    def test_no_pat_in_the_keychain_says_so(self):
        rc, out = self.run_it(SSH_CONNECTION="1 2 3 4")
        self.assertEqual(rc, 1)
        self.assertIn("no Proton Pass PAT in the login Keychain", out)
        self.assertIn("SSH login", out)

    def test_over_ssh_a_recent_good_copy_is_kept_quietly(self):
        state = os.path.join(self.runner, "secrets-state")
        os.makedirs(state, exist_ok=True)
        with open(os.path.join(state, "last-good"), "w") as h:
            h.write("2026-11-22T10:00:00Z\n")
        rc, out = self.run_it(SSH_CONNECTION="1 2 3 4")
        self.assertEqual(rc, 3, out)
        self.assertIn("keeping the copy rebuilt 2026-11-22T10:00:00Z", out)
        self.assertFalse(os.path.exists(os.path.join(state, "last-error")))
        # Older than the grace: a real failure again.
        old = time.time() - 8 * 86400
        os.utime(os.path.join(state, "last-good"), (old, old))
        rc, out = self.run_it(SSH_CONNECTION="1 2 3 4")
        self.assertEqual(rc, 1, out)
        self.assertIn("SSH login", out)

    def test_a_revoked_pat_fails_cleanly(self):
        with open(os.path.join(self.fake, "keychain_pat"), "w") as h:
            h.write("pst_OTHER::x")
        rc, out = self.run_it()
        self.assertEqual(rc, 1)
        self.assertIn("login with the Keychain PAT failed", out)
        self.assertNotIn("pst_OTHER", out)

    def test_check_compares_by_meaning_and_prints_names_only(self):
        self.live_session()
        # A hand-made env in another order and style is identical in meaning.
        env = ["HC_HEALTH=https://hc-ping.com/abc", "RUNNER_REF=main"]
        for line in open(os.path.join(ROOT, "config", "runner-env.tpl"), encoding="utf-8"):
            m = re.match(r"([A-Z_0-9]+)='\{\{ pass://CitizenGO/(.+?)/secret \}\}'", line)
            if m:
                env.insert(0, 'export {0}="{1}"'.format(m.group(1), self.vault[m.group(2)]))
        with open(os.path.join(self.runner, "env"), "w") as h:
            h.write("\n".join(env) + "\n")
        self.assertEqual(self.run_it("--force")[0], 0)
        shutil.copy(os.path.join(self.runner, "pre-pass-backup", "env"), os.path.join(self.runner, "env"))
        rc, out = self.run_it("--check")
        self.assertEqual(rc, 0, out)
        self.assertIn("env identical in meaning", out)
        with open(os.path.join(self.runner, "env"), "a") as h:
            h.write("EXTRA_KEY=zzzsecret\n")
        rc, out = self.run_it("--check")
        self.assertEqual(rc, 2)
        self.assertIn("EXTRA_KEY", out)
        self.assertNotIn("zzzsecret", out)
        self.assert_no_values(out)


class HookTests(unittest.TestCase):
    def setUp(self):
        with open(os.path.join(ROOT, "tools", "mini_run.sh"), encoding="utf-8") as h:
            self.src = h.read()

    def test_pass_runs_before_the_env_is_read_and_only_with_the_marker(self):
        hook = self.src.index('bash "$RUNNER/parl-monitor/tools/mini_secrets.sh"')
        self.assertLess(hook, self.src.index('if [ -f "$RUNNER/env" ]; then set -a; . "$RUNNER/env"; set +a; fi'))
        self.assertIn('if [ -e "$RUNNER/secrets-from-pass" ]', self.src[hook - 400:hook])

    def test_a_failure_alerts_once_a_day_and_carries_on(self):
        start = self.src.index("# THE SECRETS FROM PROTON PASS")
        block = self.src[start:self.src.index('if [ -f "$RUNNER/env" ]; then set -a; . "$RUNNER/env"; set +a; fi')]
        self.assertIn("secrets-state/alerted", block)
        self.assertIn("alert_failure.py ) || true", block)
        self.assertIn('[ "$secrets_rc" -ne 3 ]', block)       # skipped over SSH: no DM
        self.assertNotIn("fail ", block)
        self.assertNotIn("exit", block)

    def test_the_env_is_exported_to_child_programs(self):
        # mini_secrets.sh writes NAME='value' with no "export" (24 November 2026:
        # mcp-sync could not see PM_SYNC_DSN). The loading line must export it.
        line = 'if [ -f "$RUNNER/env" ]; then set -a; . "$RUNNER/env"; set +a; fi'
        self.assertIn(line, self.src)
        with tempfile.TemporaryDirectory() as d:
            with open(os.path.join(d, "env"), "w") as h:
                h.write("PLAIN_ONE='plain'\nexport OLD_ONE='old'\n")
            got = subprocess.run(
                [BASH, "-c", 'RUNNER="$1"; ' + line + '; printf %s "$(set -o | grep -c "allexport.*on")"; '
                 'python3 -c "import os; print(os.environ.get(\'PLAIN_ONE\'), os.environ.get(\'OLD_ONE\'))"',
                 "x", d], capture_output=True, text=True, check=True).stdout
        self.assertEqual(got, "0plain old\n")


class TemplateTests(unittest.TestCase):
    def test_every_runner_env_name_is_one_the_code_reads(self):
        names = re.findall(r"^([A-Z][A-Z0-9_]*)=", open(os.path.join(ROOT, "config", "runner-env.tpl"),
                                                         encoding="utf-8").read(), re.M)
        self.assertTrue(names)
        code = ""
        for folder in ("jobs", "src", "tools"):
            for base, _dirs, files in os.walk(os.path.join(ROOT, folder)):
                for f in files:
                    if f.endswith((".py", ".sh")):
                        code += open(os.path.join(base, f), encoding="utf-8", errors="ignore").read()
        for name in names:
            self.assertIn(name, code, name)

    def test_the_runner_env_never_carries_an_api_key_or_drops_the_sync_dsn(self):
        names = re.findall(r"^([A-Z][A-Z0-9_]*)=", open(os.path.join(ROOT, "config", "runner-env.tpl"),
                                                         encoding="utf-8").read(), re.M)
        self.assertNotIn("ANTHROPIC_API_KEY", names)
        self.assertNotIn("ANTHROPIC_AUTH_TOKEN", names)
        self.assertIn("PM_SYNC_DSN", names)

    def test_no_comment_holds_a_reference(self):
        # pass-cli inject parses comment lines too: a placeholder reference there
        # fails the whole template on the Mini (22 November 2026).
        for name in TEMPLATES:
            for line in open(os.path.join(ROOT, "config", name), encoding="utf-8"):
                if line.lstrip().startswith("#"):
                    self.assertNotIn("{{", line, name)
                    self.assertNotIn("pass://", line, name)

    def test_no_template_holds_a_value(self):
        for name in TEMPLATES:
            text = open(os.path.join(ROOT, "config", name), encoding="utf-8").read()
            for line in text.splitlines():
                if line.startswith("#") or not line.strip():
                    continue
                if name == "runner-env.tpl" or name.endswith(".json.tpl"):
                    self.assertRegex(line, REF, line)


class HealthLineTests(unittest.TestCase):
    def setUp(self):
        import health_summary
        self.h = health_summary
        self.runner = tempfile.mkdtemp()
        os.makedirs(os.path.join(self.runner, "secrets-state"))
        self.now = datetime.datetime(2026, 11, 23, 7, 30, tzinfo=datetime.timezone.utc)

    def tearDown(self):
        shutil.rmtree(self.runner, ignore_errors=True)

    def write(self, name, text):
        with open(os.path.join(self.runner, name), "w") as h:
            h.write(text)

    def test_silent_without_the_marker(self):
        self.write("secrets-state/last-error", "boom")
        self.assertEqual(self.h.pass_lines(self.runner, self.now), [])

    def test_failure_stale_and_expiry(self):
        self.write("secrets-from-pass", "")
        self.write("secrets-state/last-good", "2026-11-23T07:00:00Z")
        self.assertEqual(self.h.pass_lines(self.runner, self.now), [])
        self.write("secrets-state/last-good", "2026-11-21T07:00:00Z")
        self.assertIn("last rebuilt", self.h.pass_lines(self.runner, self.now)[0])
        self.write("secrets-state/last-error", "2026-11-23T06:00:00Z pass-cli login failed")
        self.assertIn("last rebuild failed", self.h.pass_lines(self.runner, self.now)[0])
        os.remove(os.path.join(self.runner, "secrets-state", "last-error"))
        self.write("secrets-state/last-good", "2026-11-23T07:00:00Z")
        self.write("settings", "PASS_PAT_EXPIRES=2026-12-01\n")
        self.assertIn("expires 2026-12-01 (8 days)", self.h.pass_lines(self.runner, self.now)[0])


class ItemHelperTests(unittest.TestCase):
    def setUp(self):
        import pass_item_from_value
        self.m = pass_item_from_value
        self.tmp = tempfile.mkdtemp()
        self.env = os.path.join(self.tmp, "env")
        with open(self.env, "w") as h:
            h.write("HU_WAPI_TOKEN=tok123secret\n")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_shape_matches_the_laptop_items(self):
        t = self.m.template("T", "v", "n")
        field = t["sections"][0]["fields"][0]
        self.assertEqual((t["sections"][0]["section_name"], field["field_name"], field["field_type"]),
                         ("Details", "secret", "hidden"))

    def test_value_goes_by_stdin_and_is_never_printed(self):
        calls = []

        class R:
            def __init__(self, rc=0, out=b"[]"):
                self.returncode, self.stdout = rc, out

        def run(argv, input=None, capture_output=True):
            calls.append((argv, input))
            return R()
        import io
        from contextlib import redirect_stdout, redirect_stderr
        buf = io.StringIO()
        with redirect_stdout(buf), redirect_stderr(buf):
            rc = self.m.main(["--title", "Hungary", "--env-file", self.env, "--name", "HU_WAPI_TOKEN"], run=run)
        self.assertEqual(rc, 0)
        argv, body = calls[-1]
        self.assertNotIn("tok123secret", " ".join(argv))
        self.assertEqual(json.loads(body)["sections"][0]["fields"][0]["value"], "tok123secret")
        self.assertNotIn("tok123secret", buf.getvalue())

    def test_dry_run_reports_length_only(self):
        import io
        from contextlib import redirect_stdout
        buf = io.StringIO()
        with redirect_stdout(buf):
            self.m.main(["--title", "X", "--env-file", self.env, "--name", "HU_WAPI_TOKEN", "--dry-run"])
        self.assertIn("12 characters", buf.getvalue())
        self.assertNotIn("tok123secret", buf.getvalue())

    def test_an_existing_title_is_not_made_twice(self):
        class R:
            returncode = 0
            stdout = json.dumps([{"content": {"title": "X"}}]).encode()
        rc = self.m.main(["--title", "X", "--env-file", self.env, "--name", "HU_WAPI_TOKEN"],
                         run=lambda *a, **k: R())
        self.assertEqual(rc, 1)


if __name__ == "__main__":
    unittest.main()
