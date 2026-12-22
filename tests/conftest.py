"""Shared test setup.

TODAY_PAGE (src/today_feed.py) is exported as 1 by tools/mini_run.sh for every
Mini job, and the deploy job's test gate inherits it. With it set, a
non-urgent DM goes to the Today page instead of Slack, so every test that
counts DMs failed on the Mini (deploy-tracker gate, 22 November 2026, 11
failures) while passing on a laptop. Tests run as if off the Mini; the Today
page's own tests set TODAY_PAGE themselves.
"""
import os
import shutil

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FROZEN = os.path.join(ROOT, "tests", "fixtures", "raw")


def seed_frozen_fixtures(src=FROZEN, raw=os.path.join(ROOT, "data", "raw")):
    """Put the frozen raw fixtures where the tests read them, if missing.

    data/raw is not in git (it lives on the raw-archive release), so a fresh
    clone in the cloud had none of it and ~85 UK, Holyrood and Senedd tests
    failed. tests/fixtures/raw keeps the few files they read: the whole
    2026-08-01 acceptance folder (its digest matches data/raw.json) and the
    holyrood_/senedd_*-fixture payloads (16 December 2026). A file already in
    data/raw is never touched, so the Mini's archive is left as it is.
    Returns the number of files copied."""
    copied = 0
    for folder, _dirs, files in os.walk(src):
        rel = os.path.relpath(folder, src)
        for name in files:
            dest = os.path.join(raw, rel, name)
            if os.path.exists(dest):
                continue
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            tmp = "{0}.{1}.tmp".format(dest, os.getpid())
            shutil.copyfile(os.path.join(folder, name), tmp)
            os.replace(tmp, dest)   # safe when xdist workers race
            copied += 1
    return copied


def pytest_configure(config):
    seed_frozen_fixtures()


@pytest.fixture(autouse=True)
def _off_the_mini(monkeypatch):
    monkeypatch.delenv("TODAY_PAGE", raising=False)


@pytest.fixture(autouse=True)
def _no_face_finder(monkeypatch):
    """No test compiles or runs the Mac's face finder (src/speakercrop.py) unless it asks to:
    a render under test keeps the centre crop."""
    monkeypatch.setenv("SPEAKERCROP", "off")


@pytest.fixture(autouse=True)
def _robots_obeyed(monkeypatch):
    # The project ignores robots.txt (Chris, 7 December 2026; config/robots.yaml
    # obey: false). The robots tests were written for obeying it and still test
    # that path, which comes back with one switch; tests/test_robots_switch.py
    # tests the default.
    monkeypatch.setenv("PARL_OBEY_ROBOTS", "1")


# init_db copies a schema built once per process into each empty test store
# (src/db.py, "THE SCHEMA TEMPLATE"): 0.4 s saved per store, 16 December 2026.
os.environ.setdefault("PM_SCHEMA_TEMPLATE", "1")
# No shared French question-dump copy between tests (src/pq_answers_fr.DUMP_CACHE).
os.environ.setdefault("PM_DUMP_CACHE", "0")
os.environ.setdefault("RAW_MAX_PARTS", "0")   # no release lookup in tests (raw_state.part_cap)
