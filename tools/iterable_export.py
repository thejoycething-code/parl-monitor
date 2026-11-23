#!/usr/bin/env python3
"""The weekly pressure map from Iterable, on the Mac Mini, with no clicks from Chris.

    python3 tools/iterable_export.py --sign-in     # once, at the Mini's screen: Chris signs in
    python3 tools/iterable_export.py --check       # is the saved sign-in still good?
    python3 tools/iterable_export.py               # the weekly run (jobs/pressure-map.sh)

Chris, 22 November 2026: "Yes, build it" (with approval to automate the
Iterable website from the Mini). No API key is available to him, so the job
drives Iterable's own export in Chrome, the way he does by hand.

SIGN-IN: a Chrome profile of its own (PROFILE, ~/runner/iterable-profile), used
for nothing else. Chris signs in there himself with --sign-in (his password,
or Proton Pass filling it, and any second factor); this code never sees,
stores or types a password. Iterable's app session is a browser-session
cookie, which Chrome drops when the window closes (measured 22 November 2026:
only auth.eu.iterable.com cookies survived), so --sign-in waits until Chris
is inside Iterable and saves the session itself to STATE (readable by this
user only); each run loads it before opening the list. When
Iterable signs it out, the run changes nothing, DMs Chris to sign in again,
and exits 3 (a gap).

THE EXPORT: the saved UK dynamic list (ITERABLE_LIST_ID, in ~/runner/settings:
444090, "[INTERNAL] UK supporters, pressure map": geolocations.country is GB
or one of its spellings, or eligible for message type EN_GB), so supporters
we may no longer email are counted too. Save as, CSV file, only email
and geolocations ticked, Export. Then the UK marketable list
(ITERABLE_MARKETABLE_LIST_ID: 444095, "[INTERNAL] UK marketable, pressure
map": EN_GB eligible, in Master AA (active members), and in neither "Master
No Marketable General" nor "Cluster 3 Restrictions": the audience a UK send
reaches, 93,537 on 22 November 2026), emails only, which marks who is
marketable on the map (Chris, 22 November 2026: "some of those will be non
marketable so it'd be good if that is distinguishable"; the EN_GB flag alone
gave 377,000, and without Master AA 244,605, both more than a UK send reaches). Both files share the temporary folder and its deletion. The file goes to
a temporary folder outside the repo, is read by tools/pressure_map.py (only
the postcode, and the email as an in-memory keyed hash), and is deleted in a
finally block whatever happens. It is never archived: data/raw is for
Parliament's open data, not supporters' personal data.

THE GUARD: the new total must be within GUARD (20%) of the last file's and at
least FLOOR supporters, or nothing is written and Chris gets a DM. A half
export or a changed list never wipes out the map. --force accepts a big move
once, by hand.

Writes data/seat-supporters.csv (committed by tools/mini_run.sh's
`git add -A data`); the Monday tracker deploy picks it up.
"""

from __future__ import annotations

import argparse
import csv
import datetime
import json
import os
import shutil
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import pressure_map as pm  # noqa: E402

APP = "https://app.eu.iterable.com"
PROFILE = os.path.expanduser(os.environ.get("ITERABLE_PROFILE", "~/runner/iterable-profile"))
STATE = os.path.join(PROFILE, "session.json")          # the signed-in session, owner-only (0600)
FIELDS = ("email", "geolocations")       # ticked in the export dialog for the UK list
MARK_FIELDS = ("email",)                  # and for the marketable list: emails only
GUARD = 0.20
FLOOR = 100000
SOURCE = "Iterable UK supporters (weekly, Mac Mini)"
TIMEOUT_MS = 120000
EXPORT_TIMEOUT_MS = 900000


class SignedOut(Exception):
    pass


def signed_out(url):
    """True when Iterable has sent the browser to its sign-in page."""
    u = (url or "").lower()
    return not u.startswith(APP) or any(w in u for w in ("/login", "/signin", "/sign-in", "/sso", "/auth"))


def check_header(path):
    """The export's columns, refused unless email and geolocations are there."""
    with open(path, newline="", encoding="utf-8-sig") as fh:
        head = [h.strip().lower() for h in next(csv.reader(fh), [])]
    missing = [f for f in FIELDS if f not in head]
    if missing:
        raise ValueError("the export has no {0} column (it has: {1})".format(", ".join(missing), ", ".join(head)))
    return head


def guard(new_total, old_total, force=False):
    """None when the new map may replace the old, else the reason it may not."""
    if new_total < FLOOR:
        return "only {0:,} supporters placed (under {1:,}): the export looks incomplete".format(new_total, FLOOR)
    if force or not old_total:
        return None
    move = (new_total - old_total) / float(old_total)
    if abs(move) > GUARD:
        return "the total moved {0:+.0%} in a week ({1:,} to {2:,}); run with --force if that is real".format(
            move, old_total, new_total)
    return None


def _browser(p, headless):
    os.makedirs(PROFILE, exist_ok=True)
    return p.chromium.launch_persistent_context(PROFILE, channel="chrome", headless=headless,
                                                accept_downloads=True, viewport={"width": 1400, "height": 1000})


def save_state(ctx, path=STATE):
    """The session's cookies and storage, readable by this user only."""
    fd = os.open(path + ".tmp", os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    os.close(fd)
    ctx.storage_state(path=path + ".tmp")
    os.chmod(path + ".tmp", 0o600)
    os.replace(path + ".tmp", path)


def load_state(ctx, path=STATE):
    """Put the saved session's cookies back (a session cookie does not survive Chrome closing)."""
    if not os.path.exists(path):
        return False
    with open(path, encoding="utf-8") as fh:
        cookies = (json.load(fh) or {}).get("cookies") or []
    if cookies:
        ctx.add_cookies(cookies)
    return bool(cookies)


def inside(ctx):
    """The first open page that is inside the Iterable app, or None (Iterable may open a new tab)."""
    for pg in ctx.pages:
        try:
            if not signed_out(pg.url):
                return pg
        except Exception:                                    # noqa: BLE001 (a tab closing as we look)
            continue
    return None


def sign_in(ask=input):
    """Open Iterable in the job's own profile for Chris to sign in; save the session when he says he is in."""
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        ctx = _browser(p, headless=False)
        try:
            page = ctx.pages[0] if ctx.pages else ctx.new_page()
            page.goto(APP + "/segmentation", timeout=TIMEOUT_MS)
            for _ in range(3):
                ask("Sign in to Iterable in the Chrome window (CitizenGO Production). When you can see Iterable, "
                    "press Enter here (leave the window open). ")
                pg = inside(ctx)
                if pg:
                    pg.wait_for_timeout(2000)                # let the app finish setting its cookies
                    save_state(ctx)
                    print("Signed in: session saved. The weekly export can run. The window closes now.")
                    return 0
                print("Not inside Iterable yet (the window shows {0}). Finish signing in, then press Enter.".format(
                    ", ".join(pg.url.split("?")[0] for pg in ctx.pages) or "no page"))
            print("Nothing saved. Run --sign-in again.")
            return 3
        finally:
            ctx.close()


def _list_id(var="ITERABLE_LIST_ID", needed=True):
    got = (os.environ.get(var) or "").strip()
    if not got.isdigit():
        if not needed:
            return None
        raise SystemExit("{0} is not set (the saved Iterable list's ID, in ~/runner/settings)".format(var))
    return got


def _tick_only(page, wanted):
    """In the Export to CSV dialog: tick the wanted fields, untick the rest where Iterable allows."""
    dialog = page.get_by_role("dialog").filter(has_text="Export to CSV")
    dialog.wait_for(timeout=TIMEOUT_MS)
    for box in dialog.get_by_role("checkbox").all():
        name = (box.evaluate("b => (b.parentElement.textContent || '').trim()") or "")
        on = box.get_attribute("aria-checked") == "true"
        if (name in wanted) != on and name:
            box.click()
            page.wait_for_timeout(300)
    ticked = {(b.evaluate("b => (b.parentElement.textContent || '').trim()") or "")
              for b in dialog.get_by_role("checkbox").all() if b.get_attribute("aria-checked") == "true"}
    lacking = [w for w in wanted if w not in ticked]
    if lacking:
        raise RuntimeError("could not tick {0} in Iterable's export dialog".format(", ".join(lacking)))
    return dialog


def export(folder, list_id, headless=True, check_only=False, fields=FIELDS, name="export.csv"):
    """The list's CSV saved into folder; its path. Raises SignedOut."""
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        ctx = _browser(p, headless)
        try:
            load_state(ctx)
            page = ctx.pages[0] if ctx.pages else ctx.new_page()
            page.goto("{0}/segmentation?emailListId={1}".format(APP, list_id), timeout=TIMEOUT_MS)
            page.wait_for_load_state("load", timeout=TIMEOUT_MS)   # never "networkidle": the app keeps polling
            page.wait_for_timeout(5000)                      # a signed-out session redirects to auth here
            if signed_out(page.url):
                raise SignedOut(page.url.split("?")[0])
            save_state(ctx)                                  # in: keep the session as Iterable renews it
            save_as = page.get_by_role("button", name="Save as")
            save_as.wait_for(timeout=TIMEOUT_MS)
            if check_only:
                return None
            save_as.click()
            page.locator('[data-id="option-segmentation-sam-act-btn-csv"]').click(timeout=TIMEOUT_MS)
            dialog = _tick_only(page, fields)
            with page.expect_download(timeout=EXPORT_TIMEOUT_MS) as dl:
                dialog.get_by_role("button", name="Export").click()
            path = os.path.join(folder, name)
            dl.value.save_as(path)
            save_state(ctx)                                  # keep the session as Iterable last renewed it
            return path
        finally:
            ctx.close()


def dm(text, send=None):
    if send is None:
        from src import publish
        return publish.slack_dm(publish.load_secrets(), text)
    return send(text)


def run(today=None, force=False, headless=True, send=None, exporter=None, counter=None, out=pm.PATH, log=print):
    """0 written, 3 signed out (a gap), 1 refused or failed. Nothing is written unless all is well."""
    today = today or datetime.date.today().isoformat()
    folder = tempfile.mkdtemp(prefix="iterable-")
    try:
        try:
            path = (exporter or export)(folder, _list_id(), headless)
        except SignedOut:
            log("  [gap] Iterable has signed the Mini out: nothing changed")
            dm("Pressure map: Iterable has signed the Mac Mini out, so this week's map was not refreshed. "
               "At the Mini, run: python3 tools/iterable_export.py --sign-in (in ~/runner/parl-monitor).", send)
            return 3
        check_header(path)
        mark_id = _list_id("ITERABLE_MARKETABLE_LIST_ID", needed=False)
        marks = [(exporter or export)(folder, mark_id, headless, fields=MARK_FIELDS, name="marketable.csv")] \
            if mark_id else None
        got = (counter or pm.count_seats)([path], None, log, mark_paths=marks)
        per_seat, missed, marketable, people = (tuple(got) + (None, None))[:4]
    finally:
        shutil.rmtree(folder, ignore_errors=True)           # the export never outlives the run
    total = sum(per_seat.values())
    old = sum(pm.supporters(out).values())
    why = guard(total, old, force)
    if why:
        log("  refused: " + why)
        dm("Pressure map not refreshed: {0}. Last week's map stays.".format(why), send)
        return 1
    pm.store(per_seat, SOURCE, today, out, marketable, people)
    line = "Pressure map refreshed from Iterable: {0:,} supporters in {1} seats ({2:+,} on last time){3}{4}.".format(
        total, len(per_seat), total - old,
        ", {0:,} of them marketable".format(sum(marketable.values())) if marketable else "",
        ", {0:,} not placed".format(missed) if missed else "")
    if people and people.get("all"):
        line += " Projected with those who have no usable postcode shared out in proportion: {0:,} in all{1}.".format(
            people["all"], ", {0:,} marketable".format(people["marketable"]) if people.get("marketable") is not None else "")
    log(line)
    dm(line, send)
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--sign-in", action="store_true", help="open Iterable in the job's profile for Chris to sign in")
    g.add_argument("--check", action="store_true", help="is the saved sign-in still good?")
    ap.add_argument("--force", action="store_true", help="accept a move bigger than the weekly guard, once")
    ap.add_argument("--show", action="store_true", help="run the browser in a window (to watch or debug)")
    args = ap.parse_args(argv)
    if args.sign_in:
        return sign_in()
    if args.check:
        try:
            export(None, _list_id(), not args.show, check_only=True)
        except SignedOut:
            print("signed out: run --sign-in")
            return 3
        print("signed in: the export page opens")
        return 0
    return run(force=args.force, headless=not args.show)


if __name__ == "__main__":
    sys.exit(main())
