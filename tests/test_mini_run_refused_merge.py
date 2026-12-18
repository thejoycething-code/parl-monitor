"""A save the merge refused fails the run (18 December 2026: three saves
refused at 07:00Z exited 0 and no failure DM went out)."""
import os
import re
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class RefusedMergeFails(unittest.TestCase):
    def test_section_3d_sets_job_failed(self):
        with open(os.path.join(ROOT, "tools", "mini_run.sh"), encoding="utf-8") as f:
            text = f.read()
        m = re.search(r'if \[ "\$\{COLLECT_PHASE:-\}" = save \] && \[ "\$rc" -eq 5 \]; then\n(.*?)\nfi\n',
                      text, re.S)
        self.assertIsNotNone(m)
        body = m.group(1)
        self.assertIn('job_failed="the merge refused a stage', body)
        self.assertNotRegex(body, r"(?m)^\s*job_failed=\s*$")
        # ...and a set job_failed ends the run in fail(), after the commit.
        self.assertIn('[ -n "$job_failed" ] && fail "$job_failed"', text[m.end():])


if __name__ == "__main__":
    unittest.main()
