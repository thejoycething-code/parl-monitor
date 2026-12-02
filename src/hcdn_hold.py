"""The HCDN hold (25 November 2026): while the Cámara de Diputados' sites
answer with a bot challenge, the monitor stops asking them.

Since 24 November 2026 every hcdn.gob.ar host (www, datos, votaciones)
answers the Mac Mini and GitHub's runners with HTTP 403 and Cloudflare's
"Just a moment..." page (probe-hosts run 45350023233). The project never
works around a challenge, and access has been asked for (Gmail thread
"TE 516", 25 November 2026). So the Argentina weekly asks one URL a week,
the Chamber's home page (www.hcdn.gob.ar/), and records what it got in
data/ar-hcdn-hold.json:

  * a challenge, or a refusal (403, 429, 503): the hold is on. The weekly skips every hcdn step (the
    datos.hcdn.gob.ar turn, the votaciones knock, the actas probe, the Jefe
    de Gabinete informes) and asks GitHub for no HCDN half; the day sweep
    skips its daily datos.hcdn.gob.ar request.
  * any other answer: the hold is off and everything runs as before.

robots.txt is not asked for the hold (2 December 2026): on 28 November it
answered 200 while every page behind it still answered 403 (the actas probe,
the informes index), so the hold lifted and the weekly asked again for
nothing. The home page answers as the pages do.

The hold lapses by itself HOLD_DAYS after the last check, so a weekly that
does not run cannot leave the readers switched off.
"""

import datetime
import json
import os
import sys
import urllib.error
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PATH = os.path.join(ROOT, "data", "ar-hcdn-hold.json")
CHECK_URL = "https://www.hcdn.gob.ar/"
REFUSED = (403, 429, 503)
UA = "CitizenGO-ParlMonitor/1.0"
HOLD_DAYS = 9
CHALLENGE = ("Just a moment", "cf-chl", "challenge-platform", "cf-mitigated")


def is_challenge(status, body="", headers=None):
    """A Cloudflare challenge: a 403 or 503 whose page or headers say so."""
    if status not in (403, 503):
        return False
    text = (body or "") + " " + " ".join("{0}: {1}".format(k, v) for k, v in (headers or {}).items())
    return any(m in text for m in CHALLENGE)


def read(path=PATH):
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return {}


def held(today, path=PATH):
    """True while the last check (within HOLD_DAYS of today) found a challenge."""
    state = read(path)
    if not state.get("challenge") or not state.get("checked"):
        return False
    try:
        age = (datetime.date.fromisoformat(today) - datetime.date.fromisoformat(state["checked"])).days
    except ValueError:
        return False
    return 0 <= age <= HOLD_DAYS


def record(status, challenge, today, path=PATH):
    state = {"checked": today, "status": status, "challenge": bool(challenge), "url": CHECK_URL}
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(state, fh, indent=1, sort_keys=True)
        fh.write("\n")
    return state


def check(today, opener=None, path=PATH):
    """One request to CHECK_URL. Returns (status or 0 for no answer, challenge)."""
    opener = opener or urllib.request.build_opener()
    req = urllib.request.Request(CHECK_URL, headers={"User-Agent": UA})
    try:
        with opener.open(req, timeout=30) as resp:
            status, body, headers = resp.status, resp.read(4096).decode("utf-8", "replace"), dict(resp.headers)
    except urllib.error.HTTPError as exc:
        status, headers = exc.code, dict(exc.headers or {})
        try:
            body = exc.read(4096).decode("utf-8", "replace")
        except Exception:  # noqa: BLE001 -- a body we cannot read is no challenge marker
            body = ""
    except Exception:  # noqa: BLE001 -- silence: no answer at all
        return 0, False
    challenge = is_challenge(status, body, headers) or status in REFUSED
    record(status, challenge, today, path)
    return status, challenge


def main(argv=None):
    """Exit 0 when the hold is on, 1 when it is off, 2 when the host is silent
    (no answer: the hold file is left as it was, the weekly's GitHub half
    decides as before)."""
    today = datetime.date.today().isoformat()
    status, challenge = check(today)
    if status == 0:
        print("hcdn-hold: www.hcdn.gob.ar does not answer this machine")
        return 2
    if challenge:
        print("hcdn-hold: www.hcdn.gob.ar answers with a bot challenge or a refusal (HTTP {0}); every HCDN step "
              "is held this week (access requested, TE 516, 25 November 2026)".format(status))
        return 0
    print("hcdn-hold: www.hcdn.gob.ar answered HTTP {0}, no challenge; the HCDN steps run".format(status))
    return 1


if __name__ == "__main__":
    sys.exit(main())
