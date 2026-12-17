"""jobs/clip-requests.sh starts `serve` again when it is stopped before its time (17 December 2026)."""

import os
import shutil
import subprocess
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class Restarts(unittest.TestCase):
    def run_job(self, behaviour, restarts="12"):
        tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, tmp)
        os.makedirs(os.path.join(tmp, "jobs"))
        os.makedirs(os.path.join(tmp, "tools"))
        os.makedirs(os.path.join(tmp, "bin"))
        shutil.copy(os.path.join(ROOT, "jobs", "clip-requests.sh"), os.path.join(tmp, "jobs"))
        with open(os.path.join(tmp, "tools", "live_blob_env.sh"), "w") as fh:
            fh.write("LIVE_PUBLISH=x\n")
        fake = os.path.join(tmp, "bin", "python3")
        with open(fake, "w") as fh:     # counts its runs; behaves as told on each
            fh.write("#!/bin/bash\nn=$(( $(cat %s/runs 2>/dev/null || echo 0) + 1 ))\necho $n > %s/runs\n%s\n" % (tmp, tmp, behaviour))
        os.chmod(fake, 0o755)
        env = dict(os.environ, PATH=os.path.join(tmp, "bin") + os.pathsep + os.environ["PATH"], CLIP_SERVE_PAUSE="0",
                   CLIP_SERVE_RESTARTS=restarts)
        got = subprocess.run(["bash", os.path.join(tmp, "jobs", "clip-requests.sh")], env=env, capture_output=True, text=True,
                             timeout=60)
        with open(os.path.join(tmp, "runs")) as fh:
            return got.returncode, int(fh.read()), got.stdout

    def test_killed_serve_is_started_again(self):
        code, runs, out = self.run_job('[ "$n" -lt 2 ] && kill -TERM $$\nexit 0')
        self.assertEqual((0, 2), (code, runs))
        self.assertIn("starting again", out)

    def test_a_serve_that_always_fails_is_given_up(self):
        code, runs, out = self.run_job("exit 3", restarts="2")
        self.assertEqual((3, 3), (code, runs))
        self.assertIn("giving up", out)


if __name__ == "__main__":
    unittest.main()
