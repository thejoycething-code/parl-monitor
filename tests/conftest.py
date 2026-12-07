"""Shared test setup.

TODAY_PAGE (src/today_feed.py) is exported as 1 by tools/mini_run.sh for every
Mini job, and the deploy job's test gate inherits it. With it set, a
non-urgent DM goes to the Today page instead of Slack, so every test that
counts DMs failed on the Mini (deploy-tracker gate, 22 November 2026, 11
failures) while passing on a laptop. Tests run as if off the Mini; the Today
page's own tests set TODAY_PAGE themselves.
"""
import os

import pytest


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
