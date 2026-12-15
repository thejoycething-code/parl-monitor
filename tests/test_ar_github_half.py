"""The Argentina weekly's GitHub half (13 November 2026): the Boletín Oficial
and one datos.hcdn.gob.ar turn from GitHub's runner, asked for by the Mini
when the Boletín does not answer it or the Diputados register is stale."""

import os
import sqlite3
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, ROOT)

import ar_register_age  # noqa: E402


def _store(dates):
    conn = sqlite3.connect(":memory:")
    conn.execute("CREATE TABLE ar_bills (exp_key TEXT, chamber TEXT, published TEXT)")
    conn.executemany("INSERT INTO ar_bills VALUES (?, ?, ?)",
                     [("dip/{0}".format(i), "diputados", d) for i, d in enumerate(dates)])
    conn.execute("INSERT INTO ar_bills VALUES ('sen/1-S-2026', 'senado', '2026-11-12')")
    return conn


class RegisterAgeTests(unittest.TestCase):
    def test_stale_after_the_threshold(self):
        conn = _store(["2026-10-01", "2026-10-06"])
        self.assertEqual(ar_register_age.stale(conn, "2026-11-13", 14), (True, "2026-10-06"))
        self.assertEqual(ar_register_age.stale(conn, "2026-10-15", 14), (False, "2026-10-06"))

    def test_the_senate_does_not_count(self):
        self.assertEqual(ar_register_age.stale(_store([]), "2026-11-13", 14), (True, None))

    def test_exit_codes(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "s.db")
            self.assertEqual(ar_register_age.main(["--db", path]), 2)       # no store
            conn = sqlite3.connect(path)
            conn.execute("CREATE TABLE ar_bills (exp_key TEXT, chamber TEXT, published TEXT)")
            conn.execute("INSERT INTO ar_bills VALUES ('dip/1', 'diputados', '2026-11-10')")
            conn.commit()
            conn.close()
            self.assertEqual(ar_register_age.main(["--db", path, "--today", "2026-11-13"]), 1)
            self.assertEqual(ar_register_age.main(["--db", path, "--today", "2026-12-13"]), 0)


class WiringTests(unittest.TestCase):
    def read(self, *parts):
        with open(os.path.join(ROOT, *parts), encoding="utf-8") as fh:
            return fh.read()

    def test_the_job_asks_and_the_workflow_answers(self):
        job = self.read("jobs", "ar-weekly.sh")
        wf = self.read(".github", "workflows", "ar-weekly.yml")
        self.assertIn("github_half ar-weekly.yml -f github_half=true", job)
        self.assertIn('AR_GITHUB_HALF', job)
        self.assertIn("AR_GITHUB_HALF: ${{ inputs.github_half }}", wf)
        self.assertIn("from-mini: ${{ inputs.github_half == true", wf)
        half = job.split('if [ "${AR_GITHUB_HALF:-}" = "true" ]; then', 1)[1].split("\nfi\n", 1)[0]
        self.assertIn("--no-senate", half)
        self.assertIn("--sources bo", half)
        # www.hcdn.gob.ar from GitHub only when the Mini found it silent (AR4 as
        # changed by Chris, 22 November 2026): inside AR_HCDN_HALF, nowhere else.
        hcdn = half.split('if [ "${AR_HCDN_HALF:-}" = "true" ]; then', 1)
        self.assertEqual(len(hcdn), 2, "the half's HCDN steps sit behind AR_HCDN_HALF")
        self.assertNotIn("ar_hcdn_actas", hcdn[0])
        self.assertIn("ar_hcdn_actas.py", hcdn[1])
        # 15 December 2026: the JGM informes come from the Jefatura's own list
        # (argentina.gob.ar) on the Mini; the half no longer reads them.
        self.assertNotIn("ar_jgm_informes.py", hcdn[1])
        self.assertIn('-f hcdn_half="$NEED_HCDN"', job)
        self.assertIn("AR_HCDN_HALF: ${{ inputs.github_half == true && inputs.hcdn_half == true }}", wf)
        # the Mini skips its own HCDN steps when GitHub read the host
        # (the JGM step since 15 December 2026 reads the Jefatura's list instead,
        # with --no-hcdn when GitHub read the host)
        self.assertEqual(job.count('if [ "${HCDN_ON_GITHUB:-}" = "true" ]; then'), 1)

    def test_gov_docs_step_passes_options(self):
        step = self.read("tools", "gov_docs_step.sh")
        self.assertIn('country_gov_docs.py "$cc" "$@"', step)


class DictamenesOneRequestTests(unittest.TestCase):
    """The Bicameral's dictámenes: one request, never the client's retry ladder."""

    def test_no_retry(self):
        from src.secondary_leg_sources import ar as sl_ar

        seen = []

        class Client:
            max_retries = 3

            def set_host_throttle(self, *a):
                pass

            def get_json(self, *a, **k):
                seen.append(self.max_retries)
                raise RuntimeError("timed out")

        conn = sqlite3.connect(":memory:")
        client = Client()
        got = sl_ar.read_dnu(conn, client, "2026-11-13", print)
        self.assertEqual(seen, [0])
        self.assertEqual(client.max_retries, 3)
        self.assertTrue(got)


if __name__ == "__main__":
    unittest.main()
