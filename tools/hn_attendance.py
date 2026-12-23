#!/usr/bin/env python3
"""Honduras: which deputies attended each sitting of 2012 to 2018, and how often
each spoke, from the Congreso's own conference reports.

    python3 tools/hn_attendance.py --only attendance --since 2012-01-01

Built 23 December 2026. The Congreso's former site published, beside the
voting board's reports (tools/hn_votes.py), an 'Informe conferencia' for each
sitting: the conference system's log of who logged in at their seat and when,
who spoke ('Habla:'), and each vote put ('Asunto:', totals only). The files are
gone from the site; the Internet Archive kept 425 of them, and
config/hn_attendance_files.txt lists them (fixed, so no index is asked).
congresonacional.hn itself is never asked.

THE FILE (text, Microsoft Reporting Services): a heading with the sitting
('SESION ORDINARIA MIERCOLES 18 DE FEBRERO 2015'), then one row an event:

    Inicio sesión:  RAFAEL TADEO        Diputado   4:32:52 PM  6:57:57 PM  02:25:05
                    NODARSE BANEGAS

the name wrapping under itself, the role verbatim, the log-in, and the
log-out and the time between when the deputy logged out before the close.
A report printed after the close ends with 'Participating delegates 143';
a sitting is complete when the names read equal that count. One printed
before the close has no count and is stored as incomplete.

The log shows who logged in, not who was absent: a deputy not in a report did
not log in at that sitting. The guests' seats ('Invitado1', 'Invitado2') count among the delegates but are
not stored. A deputy who logged in twice has one row, with
their first log-in, their last log-out and the durations added up.

Exit codes as every chamber collector: 0, 3 (stored with gaps), 1.
"""

from __future__ import annotations

import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import chamber_store as cs  # noqa: E402
from src.http import FetchError  # noqa: E402
from tools import hn_votes as hv  # noqa: E402

CC = "hn"
FEED = "hn-attendance"
READER = "hna-3"                 # hna-1 took a vote's wrapped title into a name; hna-2 counted guests' seats as one
FILES = os.path.join(ROOT, "config", "hn_attendance_files.txt")
NAME, ROLE = 140, 260            # the columns' left edges, in points; the times stand from 400
EVENTS = {"Inicio sesión:": "in", "Habla:": "spoke"}
MONTHS = {m: i + 1 for i, m in enumerate(
    "ENERO FEBRERO MARZO ABRIL MAYO JUNIO JULIO AGOSTO SEPTIEMBRE OCTUBRE NOVIEMBRE DICIEMBRE".split())}
_DATE = re.compile(r"\b(\d{1,2}) (?:DE )?([A-Z]{3,})(?: DE(?:L)?)? ?(\d{4})\b")   # 'SEPTIEMBRRE', '27 NOVIEMBRE' are printed
_CLOCK = re.compile(r"^(\d{1,2}):(\d{2}):(\d{2})$")
_SKIP = ("Informe conferencia", "Nombre Confer.", "Printed:", "Conference summary")


def configure(client):
    hv.configure(client)


def files(path=FILES):
    return hv.files(path)


def clock(time, half):
    """'4:32:52', 'PM' -> '16:32:52'."""
    h, m, s = _CLOCK.match(time).groups()
    return "{0:02d}:{1}:{2}".format(int(h) % 12 + (12 if half.upper() == "PM" else 0), m, s)


def seconds(span):
    h, m, s = (int(x) for x in span.split(":"))
    return h * 3600 + m * 60 + s


def times(words):
    """The times of a row: (start, end or None, duration in seconds or None)."""
    if len(words) >= 2 and _CLOCK.match(words[0]) and words[1].upper() in ("AM", "PM"):
        start = clock(words[0], words[1])
        if (len(words) >= 5 and _CLOCK.match(words[2]) and words[3].upper() in ("AM", "PM")
                and re.match(r"^\d+:\d{2}:\d{2}$", words[4])):
            return start, clock(words[2], words[3]), seconds(words[4])
        return start, None, None
    return None, None, None


def date_of(sitting):
    for m in _DATE.finditer((sitting or "").upper()):
        month = next((n for name, n in MONTHS.items() if m.group(2)[:4] == name[:4]), None)
        if month:
            return "{0}-{1:02d}-{2:02d}".format(m.group(3), month, int(m.group(1)))
    return None


def report(boxes):
    """The attendance of a conference report, or None when the file is not one:
    {'sitting', 'date', 'started', 'ended', 'delegates', 'rows': [(kind, name, role, in, out, seconds)]}"""
    out = {"sitting": None, "started": None, "ended": None, "delegates": None, "rows": []}
    current = None
    for line in hv.rows(boxes):
        text = " ".join(w for _x, w in line)
        kind = next((k for k in EVENTS if text.startswith(k)), None)
        if kind is None and line and line[0][0] < NAME and line[0][1].endswith(":") and not text.startswith(_SKIP):
            kind = "other"           # 'Asunto:' (a vote) and the like: its title wraps too, and is not a name
        if text.startswith(("Inicio Conferencia", "Parada Conferencia")):
            out["sitting"] = out["sitting"] or " ".join(w for x, w in line if NAME < x < 400)
            start, end, _ = times([w for x, w in line if x >= 400])
            out["started"] = out["started"] or start
            out["ended"] = end or out["ended"]
            current = None
        elif kind:
            current = [EVENTS.get(kind, kind), [w for x, w in line if NAME < x < ROLE], [w for x, w in line if ROLE <= x < 400],
                       [w for x, w in line if x >= 400]]
            out["rows"].append(current)
        elif (current and all(x < 400 for x, _w in line) and not any(re.search(r"\d", w) for _x, w in line)
              and not text.startswith(_SKIP)):
            current[1] += [w for x, w in line if x < ROLE]          # the name, wrapped under itself
            current[2] += [w for x, w in line if x >= ROLE]
        else:
            m = re.match(r"^Conference summary Participating delegates (\d+)$", text)
            if m:
                out["delegates"] = int(m.group(1))
            current = None
    if not out["sitting"] or not any(r[0] == "in" for r in out["rows"]):
        return None
    out["date"] = date_of(out["sitting"])
    out["rows"] = [(k, " ".join(n), " ".join(r)) + times(t) for k, n, r, t in out["rows"]]
    return out


def guest(name, role):
    """The guests' seats ('Invitado1', 'Invitado2'): counted among the delegates, not deputies."""
    return (role or "").startswith("Invitado") or re.match(r"^Invitado\d*$", name or "") is not None


def guests(rep):
    return {name for kind, name, role, *_ in rep["rows"] if kind == "in" and guest(name, role)}


def deputies(rep):
    """One row a deputy who logged in: {member_key: {...}}."""
    out = {}
    for kind, name, role, start, end, spent in rep["rows"]:
        if kind != "in" or not name or guest(name, role):
            continue
        d = out.setdefault(hv.member_key(name), {"name": name, "role": role, "first_in": start, "last_out": end,
                                                  "seconds": None, "logins": 0, "spoke": 0})
        d["logins"] += 1
        if start and (d["first_in"] is None or start < d["first_in"]):
            d["first_in"] = start
        if end and (d["last_out"] is None or end > d["last_out"]):
            d["last_out"] = end
        if spent is not None:
            d["seconds"] = (d["seconds"] or 0) + spent
    for kind, name, *_ in rep["rows"]:
        key = hv.member_key(name)
        if kind == "spoke" and key in out:
            out[key]["spoke"] += 1
    return out


def lacks(rep, present):
    """None, or why a report cannot be stored."""
    if not rep["date"]:
        return "no date in the sitting's name: " + (rep["sitting"] or "")[:60]
    if any(not r[3] for r in rep["rows"] if r[0] == "in"):
        return "a log-in without its time"
    seats = len(present) + len(guests(rep))
    if rep["delegates"] is not None and rep["delegates"] != seats:
        return "the report counts {0} delegates, the names {1}".format(rep["delegates"], seats)
    return None


def attendance(run):
    until = run.until or run.today
    state = {f: cs.read_state(run.conn, CC, "conference/" + f[1]) for f in files()}
    todo = [f for f, (version, status) in state.items() if status not in ("read", "refused") or version != READER]
    run.log("  [conference] {0} report(s) to read".format(len(todo)))
    for i, (capture, path) in enumerate(todo):
        if run.out_of_time("conference reports", len(todo) - i):
            return
        url, doc = hv.COPY.format(capture, path), "conference/" + path
        try:
            raw = run.client.get_bytes(url, FEED, "conf-" + cs.short_id(path), archive=False, timeout=120)
            boxes = hv.pdf_boxes(raw)
        except (FetchError, subprocess.CalledProcessError) as exc:
            run.gap("{0}: {1}".format(path, str(exc)[:100]))
            continue
        rep = report(boxes)
        if rep is None:
            # Not a conference report (or the archive's error page): nothing to read in it.
            run.read(doc, "attendance", run.today, READER, 0, 0, 0, "read" if hv._WORD.search(boxes) else "partial")
            if not hv._WORD.search(boxes):
                run.gap("{0}: no text".format(path))
            continue
        present = deputies(rep)
        wrong = lacks(rep, present)
        if wrong:
            run.gap("{0}: {1}".format(path, wrong), permanent=True)
            run.read(doc, "attendance", rep["date"] or run.today, READER, 0, 0, 0, "refused")
            continue
        if not run.since <= rep["date"] <= until:
            continue
        store(run, rep, present, url, path)
        run.read(doc, "attendance", rep["date"], READER, len(present), 0, 0)


def store(run, rep, present, url, path):
    key = "hn-att-{0}-{1}".format(rep["date"], cs.short_id(path)[:6])
    run.log("  [conference] {0} {1}: {2} deputies{3}".format(rep["date"], rep["sitting"][:60], len(present),
                                                             "" if rep["delegates"] else " (printed before the close)"))
    if run.dry_run:
        return
    run.conn.execute(
        "INSERT INTO hn_att_sittings (sitting_key, date, sitting, started, ended, delegates, complete, url, first_seen, "
        "last_seen) VALUES (?,?,?,?,?,?,?,?,?,?) ON CONFLICT(sitting_key) DO UPDATE SET last_seen=excluded.last_seen",
        (key, rep["date"], rep["sitting"], rep["started"], rep["ended"], rep["delegates"],
         int(rep["delegates"] is not None), url, run.today, run.today))
    # A re-read replaces the sitting's rows: hna-1 misread some names (a vote's title wrapped into them).
    run.conn.execute("DELETE FROM hn_attendance WHERE sitting_key=?", (key,))
    run.conn.executemany(
        "INSERT INTO hn_attendance (sitting_key, member_key, name, role, first_in, last_out, seconds, logins, spoke) "
        "VALUES (?,?,?,?,?,?,?,?,?) ON CONFLICT(sitting_key, member_key) DO NOTHING",
        [(key, k, d["name"], d["role"], d["first_in"], d["last_out"], d["seconds"], d["logins"], d["spoke"])
         for k, d in present.items()])


if __name__ == "__main__":
    sys.exit(cs.main(CC, {"attendance": attendance}, doc=__doc__, configure=configure))
