#!/usr/bin/env python3
"""The SSD watch: says so when the Mac Mini's runner is not reachable
(14 November 2026, Chris: "Move all of ~/runner to it").

~/runner lives on the external SSD ("M6 Mini SSD", on the Satechi dock) and
~/runner on the internal disk is a symlink to it. If the dock is unplugged
or the SSD has not mounted after a restart, every launchd job fails before
mini_run.sh can say anything: the script, its logs and the Slack token are
all on the SSD. So this watch runs from the INTERNAL disk, from its own copy
(~/Library/Application Support/parl-monitor/, put there by
tools/move_runner_to_ssd.sh) with its own copy of the DM token, every ten
minutes (ops/launchd/net.citizengo.parlmonitor.ssd-watch.plist):

  runner reachable  -> nothing (and a recovery DM if it last said missing)
  runner missing    -> one DM, again at most every DISK_ALERT_EVERY_H (6) h

It never starts, stops or moves anything. Stdlib only.

  python3 ssd_watch.py [--runner ~/runner] [--state DIR] [--dry-run]
"""

import json
import os
import sys
import time
import urllib.request

HOME = os.path.expanduser("~")
STATE = os.path.join(HOME, "Library", "Application Support", "parl-monitor")
RUNNER = os.path.join(HOME, "runner")
EVERY_H = float(os.environ.get("DISK_ALERT_EVERY_H") or 6)


def reachable(runner):
    """True when the runner's wrapper can be read (the SSD is mounted)."""
    return os.path.isfile(os.path.join(runner, "parl-monitor", "tools", "mini_run.sh"))


def read_env(path):
    out = {}
    try:
        with open(path, encoding="utf-8") as handle:
            for line in handle:
                key, sep, value = line.strip().partition("=")
                if sep and key and not key.startswith("#"):
                    out[key.strip()] = value.strip().strip('"')
    except OSError:
        pass
    return out


JAMES_BOT_SENDER = os.environ.get(
    "COS_ALERT_SENDER",
    os.path.expanduser("~/Claude/os/automation/cos-agent/slack-app/slack_bot.py"))


def dm_james_bot(text):
    """One place for alerts (24 November 2026): send as Chris's assistant, "Bot, James Bot",
    via slack_bot.py (token in the Keychain). True when sent; False falls back to this app."""
    import subprocess
    # Never from a test run unless the test points COS_ALERT_SENDER at a fake sender.
    if ("pytest" in sys.modules or "unittest" in sys.modules) and "COS_ALERT_SENDER" not in os.environ:
        return False
    sender = os.environ.get("COS_ALERT_SENDER", JAMES_BOT_SENDER)
    if not sender or not os.path.isfile(sender):
        return False
    try:
        r = subprocess.run([sys.executable, sender, "alert", "monitor:ssd_watch"],
                           input="\U0001F3DB\ufe0f *Parliamentary Monitor* \u00b7 ssd_watch\n" + text,
                           capture_output=True, text=True, timeout=30)
        return r.returncode == 0 and '"ok": true' in (r.stdout or "")
    except Exception:                                           # noqa: BLE001
        return False


def dm(text, env, post=None):
    if post is None and dm_james_bot(text):
        return "sent"
    token, user = env.get("SLACK_BOT_TOKEN"), env.get("SLACK_DM_USER_ID")
    if not token or not user:
        return "skipped: no token or user in ssd-watch.env"
    if post is None:
        def post(body):
            req = urllib.request.Request(
                "https://slack.com/api/chat.postMessage", data=json.dumps(body).encode(),
                headers={"Authorization": "Bearer " + token,
                         "Content-Type": "application/json; charset=utf-8"})
            with urllib.request.urlopen(req, timeout=20) as resp:
                return json.load(resp)
    try:
        result = post({"channel": user, "text": text})
    except Exception as exc:                                    # noqa: BLE001
        return "error: {0}".format(exc)
    return "sent" if result.get("ok") else "error: {0}".format(result.get("error"))


def check(runner=RUNNER, state=STATE, now=None, post=None, log=print):
    now = now or time.time()
    os.makedirs(state, exist_ok=True)
    stamp = os.path.join(state, "ssd-missing")
    env = read_env(os.path.join(state, "ssd-watch.env"))
    if reachable(runner):
        if os.path.exists(stamp):
            os.remove(stamp)
            log("runner reachable again: " + dm(
                ":white_check_mark: Mac Mini: the SSD is back and ~/runner is reachable; "
                "jobs run again at their next slots.", env, post))
        return 0
    try:
        due = now - os.path.getmtime(stamp) >= EVERY_H * 3600
    except OSError:
        due = True
    if not due:
        log("runner missing; said so already")
        return 1
    with open(stamp, "w") as handle:
        handle.write(time.strftime("%Y-%m-%dT%H:%M:%SZ\n", time.gmtime(now)))
    text = (":rotating_light: Mac Mini: ~/runner is not reachable, so EVERY scheduled job "
            "is failing. The external SSD (M6 Mini SSD, on the Satechi dock) is probably "
            "unplugged or not mounted. Plug the dock back in (or log in on the Mini so it "
            "mounts); jobs resume at their next slots. Nothing runs meanwhile.")
    log("runner missing: " + dm(text, env, post))
    return 1


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    runner, state = RUNNER, STATE
    if "--runner" in argv:
        runner = argv[argv.index("--runner") + 1]
    if "--state" in argv:
        state = argv[argv.index("--state") + 1]
    if "--dry-run" in argv:
        print("reachable" if reachable(runner) else "missing")
        return 0
    check(runner, state, log=lambda line: print(time.strftime("%Y-%m-%dT%H:%M:%SZ ", time.gmtime()) + line))
    return 0


if __name__ == "__main__":
    sys.exit(main())
