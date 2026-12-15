"""Dominican Senate votes worked out from the plenary actas (19 November
2026; Chris: "try all routes", then "proven ones score, flagged").

    python3 tools/do_senate_actas.py                       # unread actas, 2022 on
    python3 tools/do_senate_actas.py --budget-seconds 600
    python3 tools/do_senate_actas.py --reresolve           # offline, re-derive from the stored parse

SOURCE. The Senate's DSpace archive, memoriahistorica.senadord.gob.do
(robots.txt disallows /search and admin paths only; /server/api is open).
Community "Actas Sesiones del Senado" holds one collection per legislatura;
each item is one acta, its ORIGINAL bundle the PDF. Actas go up two to eight
months after the sitting, so this is a slow source: each run reads the
actas it has not read yet, oldest first, within its budget.
www.senadord.gob.do itself is never asked (it blocks AI crawlers).

WHAT IS STORED. Every electronic vote's header into do_divisions under
'sen/<sitting date>/<acta>/<nnn>' (acta numbers restart each
legislative period, so the date is part of the key; yes = "votos a favor", present = "senadores presentes
para esta votación"; no/abstain stay NULL, the acta does not give them).
Per-senator rows into do_votes ONLY for votes whose voters are PROVEN
(src/do_senate_actas.py: present equals everyone who was in the chamber
that day) and whose positions are known: unanimous of those present, or
the dissenters named by config/do-senate-named-dissent.yaml. Each such row
carries the label "Sí (deducido del acta)" / "No (deducido del acta y
prensa)", which is the flag the profiles print. A `named_only` row in that
file stores just the senators the source names ("No (según la prensa)"),
on any vote, proven or not, and deduces nothing about the others. 'Probable' votes keep their
header only and are never scored (Chris, 19 November 2026).

Senators are keyed 'sen/<folded name>' in do_members (role 'Senador');
the actas give no party, so party stays NULL until a roster fills it.

Exit codes: 0 clean; 3 stored what it could and recorded gaps.
"""

from __future__ import annotations

import argparse
import datetime
import json
import os
import re
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import db, do_store, do_senate_actas as sa  # noqa: E402
from src.http import FetchError, HttpClient  # noqa: E402
from src.robots_guard import guard  # noqa: E402

FEED = "do-senate-actas"
HOST = "memoriahistorica.senadord.gob.do"
API = "https://memoriahistorica.senadord.gob.do/server/api/"
COMMUNITY = "3107e7f1-581e-4c21-b667-62458fa3d03a"   # Actas Sesiones del Senado
FIRST_YEAR = 2020            # the 2020-2024 Senate sat from 16 August 2020 (13 December 2026; was 2022)
FIRST_DATE = "2020-08-16"
HOST_THROTTLE_S = 2.0
DISSENT = os.path.join(ROOT, "config", "do-senate-named-dissent.yaml")
# the broadcast vote board read senator by senator (5 December 2026): one
# JSON file per sitting date, keyed by division key (tools: see the file's
# "method"). Ranks below the clerks' sheet and above deduced and press rows.
BOARDS = os.path.join(ROOT, "data", "do", "senate-boards")
SENATE_SEATS = 32
LABEL_YES = "Sí (deducido del acta)"
LABEL_NO = "No (deducido del acta y prensa)"
LABEL_NOT_YES = "No o abstención (deducido del acta y prensa)"
LABEL_PRESS_NO = "No (según la prensa)"
LABEL_PRESS_NOT_YES = "No o abstención (según la prensa)"
LABEL_PRESS_YES = "Sí (según la prensa)"
LABEL_SHEET = {"SI": "Sí (hoja de votación)", "NO": "No (hoja de votación)",
               "ABST": "Abstención (hoja de votación)", "NO_VOTO": "No votó (hoja de votación)"}
LABEL_BOARD = {"SI": "Sí (tablero de votación)", "NO": "No (tablero de votación)"}
# A board that could be the next vote's as well (do_senate_boards.doubtful_match,
# 15 December 2026): what it showed is kept in the label, and the position is one
# no reader counts as a yes or a no.
UNCONFIRMED = "SIN_CONFIRMAR"
LABEL_UNCONFIRMED = {"SI": "Sí (tablero de votación, sin confirmar)", "NO": "No (tablero de votación, sin confirmar)"}


def make_client():
    client = guard(HttpClient(raw_dir=os.path.join(ROOT, "data", "raw")), FEED)
    client.set_host_throttle(HOST, HOST_THROTTLE_S)
    return client


def _gap(conn, today, detail):
    conn.execute("INSERT OR IGNORE INTO gaps (edition, feed, detail) VALUES (?,?,?)", (today, FEED, detail))
    print("[gap] " + detail)


def collections(client):
    """The legislatura collections from FIRST_YEAR on: [(uuid, name)]."""
    data = client.get_json(API + "core/communities/{0}/collections?size=100".format(COMMUNITY), FEED, "collections")
    out = []
    for c in (data.get("_embedded") or {}).get("collections", []):
        year = re.match(r"\s*(\d{4})", c.get("name") or "")
        if year and int(year.group(1)) >= FIRST_YEAR:
            out.append((c["uuid"], c["name"]))
    return out


def items(client, coll):
    out, page = [], 0
    while True:
        data = client.get_json(API + "discover/search/objects?scope={0}&dsoType=ITEM&size=100&page={1}"
                               .format(coll, page), FEED, "items-{0}-{1}".format(coll[:8], page))
        res = (data.get("_embedded") or {}).get("searchResult") or {}
        for o in (res.get("_embedded") or {}).get("objects", []):
            it = ((o.get("_embedded") or {}).get("indexableObject")) or {}
            meta = it.get("metadata") or {}
            date = ((meta.get("dc.date") or [{}])[0]).get("value")
            out.append({"uuid": it.get("uuid"), "name": it.get("name"), "date": date,
                        "last_modified": it.get("lastModified")})
        pg = res.get("page") or {}
        page += 1
        if page >= (pg.get("totalPages") or 0):
            return out


def pdf_info(client, item_uuid):
    """(the PDF's content URL, a checksum of the ORIGINAL bundle) or (None,
    checksum). The checksum covers every file in the bundle (name, size, MD5),
    so a sheet uploaded as a second file changes it as surely as a
    re-uploaded PDF does."""
    bundles = client.get_json(API + "core/items/{0}/bundles".format(item_uuid), FEED, "bundles-" + item_uuid[:8])
    url, parts = None, []
    for b in (bundles.get("_embedded") or {}).get("bundles", []):
        if b.get("name") == "ORIGINAL":
            bs = client.get_json(b["_links"]["bitstreams"]["href"], FEED, "bitstreams-" + item_uuid[:8])
            for s in (bs.get("_embedded") or {}).get("bitstreams", []):
                parts.append("{0}:{1}:{2}".format(s.get("name"), s.get("sizeBytes"),
                                                  (s.get("checkSum") or {}).get("value")))
                if url is None and (s.get("name") or "").lower().endswith(".pdf"):
                    url = s["_links"]["content"]["href"]
    return url, "|".join(sorted(parts)) or None


def pdf_url(client, item_uuid):
    return pdf_info(client, item_uuid)[0]


def pdftotext(raw):
    """`pdftotext -q -layout` (poppler; the Mini's Homebrew copy when launchd's
    PATH lacks it). -layout keeps the roll-call columns the parser reads."""
    import shutil
    import subprocess
    exe = shutil.which("pdftotext") or next(
        (p for p in ("/opt/homebrew/bin/pdftotext", "/usr/local/bin/pdftotext") if os.path.exists(p)), None)
    if not exe:
        raise RuntimeError("pdftotext (poppler) not installed")
    out = subprocess.run([exe, "-q", "-layout", "-enc", "UTF-8", "-", "-"], input=raw, capture_output=True,
                         timeout=180, check=True)
    return out.stdout.decode("utf-8", "replace")


def load_dissent(path=DISSENT):
    """{(acta, vote number): {"names": [...], "position": "NO"|"NOT_YES", "source": url}}."""
    if not os.path.exists(path):
        return {}
    import yaml
    with open(path, encoding="utf-8") as fh:
        rows = yaml.safe_load(fh) or []
    return {(str(int(r["acta"])), "%03d" % int(r["vote"])): r for r in rows}


def load_boards(path=None):
    """{division key: board entry} from every data/do/senate-boards/*.json,
    leaving out a board marked "excluded" (the board and the acta disagree)."""
    path = path or BOARDS
    out = {}
    if not os.path.isdir(path):
        return out
    for fn in sorted(os.listdir(path)):
        if fn.endswith(".json"):
            with open(os.path.join(path, fn), encoding="utf-8") as fh:
                for key, b in (json.load(fh).get("boards") or {}).items():
                    if not b.get("excluded"):
                        out[key] = b
    return out


def division_key(date, num, n):
    """'sen/2026-07-22/127/002'. Acta numbers restart with each legislative
    period (acta 0110 is 4 May 2022 and 6 May 2026), so the sitting's date
    is part of the key. Two DSpace items carrying the same acta (a re-upload
    under another title) share one key, as they should."""
    return "sen/{0}/{1}/{2}".format(date or "undated", num, n)


OLD_KEY = re.compile(r"^sen/(\d+)/(\d{3})$")


def migrate_keys(conn, log=print):
    """Rename PR #781's 'sen/<acta>/<nnn>' keys to the dated form, in place
    (vote rows are moved, never deleted). The header's own date says which
    sitting it is; where two periods' actas shared a key, the header carries
    the last writer's date and the other sitting is rebuilt from its stored
    parse by reresolve(). Returns how many headers were renamed."""
    n = 0
    for key, date in conn.execute("SELECT division_key, date FROM do_divisions "
                                  "WHERE division_key LIKE 'sen/%'").fetchall():
        m = OLD_KEY.match(key)
        if not m:
            continue
        new = division_key(date, m.group(1), m.group(2))
        if conn.execute("SELECT 1 FROM do_divisions WHERE division_key=?", (new,)).fetchone():
            continue
        conn.execute("UPDATE do_divisions SET division_key=? WHERE division_key=?", (new, key))
        conn.execute("UPDATE do_votes SET division_key=? WHERE division_key=?", (new, key))
        n += 1
    if n:
        conn.commit()
        log("do-senate-actas: renamed {0} vote keys to the dated form".format(n))
    # Rows stored under another spelling of a senator (sa.ALIASES), moved to
    # the one key; a vote that already has the senator there is left alone.
    moved = 0
    for old, new in sa.ALIASES.items():
        moved += conn.execute("UPDATE OR IGNORE do_votes SET member_key=? WHERE member_key=?",
                              ("sen/" + new.replace(" ", "-"), "sen/" + old.replace(" ", "-"))).rowcount
    if moved:
        conn.commit()
        log("do-senate-actas: moved {0} row(s) to the senator's one key".format(moved))
    return n


def senator_key(name):
    return "sen/" + sa.member_key(name).replace(" ", "-")


def store_acta(conn, acta, item, today, dissent, tax=None, wl=None, boards=None):
    """One parsed acta into do_sessions/do_divisions/do_votes. Returns
    (votes, proven, rows)."""
    boards = load_boards() if boards is None else boards
    from tools import do_rollcalls as dr
    tax = tax if tax is not None else dr.load_taxonomy()
    wl = wl if wl is not None else dr.empty_watchlist()
    num = str(int(acta["acta"])) if acta["acta"] else None
    if not num:
        _gap(conn, today, "acta number unreadable: " + (item.get("name") or item["uuid"]))
        return 0, 0, 0
    date = acta["date"] or item.get("date")
    proven = rows = 0
    resolved = sa.resolve(acta)
    for v in resolved:
        key = division_key(date, num, v["n"])
        ref = [v["iniciativa"] + "-SEN"] if v["iniciativa"] else []
        d = {"division_key": key, "session_id": None, "session_number": "Senado acta %04d" % int(num),
             "number": v["n"], "date": date,
             "title": "Senado, acta %04d del %s, votación %s" % (int(num), date, v["n"]),
             "motion": (v["motion"] + " " + v["result"]).strip(), "yes": v["yes"], "no": None, "abstain": None,
             "total_votes": v["yes"], "present": v["present"], "members": SENATE_SEATS}
        own, areas = dr.classify_division(tax, wl, d, [])
        dr.store_division(conn, d, ref, own, areas, today)
        sheet = (acta.get("sheets") or {}).get(v["n"])
        if sheet:                   # the clerks' own sheet: every senator named, nothing deduced
            proven += v["tier"] == "proven"
            rows += store_sheet(conn, acta, v, key, date, sheet, today)
            continue
        named = dissent.get((num, v["n"]))
        if named and str(named.get("date") or date) != str(date):
            named = None        # the same acta number in another period
        if named and named.get("named_only"):
            proven += v["tier"] == "proven"
            rows += store_named_only(conn, acta, num, v, key, date, named, today)
            continue
        if v["tier"] != "proven":
            continue
        proven += 1
        positions = v["positions"]
        if not positions and named:
            positions = sa.apply_named_dissent(v, named["names"])
            if not positions:
                _gap(conn, today, "named dissent does not fit acta {0} vote {1}".format(num, v["n"]))
        if not positions:
            continue
        names = {sa.member_key(n): n for n in v["voters"]}
        for mk, pos in positions.items():
            name = names[mk]
            if pos == "SI":
                label = LABEL_YES
            else:
                pos, label = ("NO", LABEL_NO) if (named or {}).get("position") == "NO" else ("NOT_YES", LABEL_NOT_YES)
            conn.execute("INSERT OR REPLACE INTO do_votes (division_key, member_key, name, party, position, label) "
                         "VALUES (?,?,?,?,?,?)", (key, senator_key(name), name, None, pos, label))
            conn.execute("INSERT INTO do_members (member_key, legislador_id, name, role, party, province, "
                         "constituency, period, first_seen, last_seen) VALUES (?,?,?,?,?,?,?,?,?,?) "
                         "ON CONFLICT(member_key) DO UPDATE SET last_seen=excluded.last_seen",
                         (senator_key(name), 0, name, "Senador", None, None, None,
                          "2024-2028" if (date or "") >= "2024-08-16" else "2020-2024", today, today))
            rows += 1
        conn.execute("UPDATE do_divisions SET positions_read=1, positions=? WHERE division_key=?",
                     (len(positions), key))
    for v in resolved:              # the vote board, over what was deduced or reported
        key = division_key(date, num, v["n"])
        if key in boards and not (acta.get("sheets") or {}).get(v["n"]):
            rows += store_board(conn, acta, key, date, boards[key], today)
    # an upsert, so the watch's columns (last_modified, pdf_checksum,
    # sheet_found, sheet_votes) survive a re-store
    conn.execute("INSERT INTO do_senate_actas (item_uuid, acta, date, name, read_on, votes, proven, "
                 "complete, parsed) VALUES (?,?,?,?,?,?,?,?,?) ON CONFLICT(item_uuid) DO UPDATE SET "
                 "acta=excluded.acta, date=excluded.date, name=excluded.name, read_on=excluded.read_on, "
                 "votes=excluded.votes, proven=excluded.proven, complete=excluded.complete, parsed=excluded.parsed",
                 (item["uuid"], num, date, item.get("name"), today, len(resolved), proven,
                  1 if sa.complete(acta) else 0, json.dumps(acta, ensure_ascii=False)))
    if not sa.complete(acta):
        _gap(conn, today, "acta {0}: a roll call did not parse to its printed count; no votes named".format(num))
    return len(resolved), proven, rows


def store_named_only(conn, acta, num, v, key, date, named, today):
    """A `named_only` row: the source names how these senators voted, and
    nothing is deduced about anyone else. position "NO", "NOT_YES" or "SI".
    Used where the acta cannot prove
    who was present for the vote (tier not 'proven'), so the yes voters stay
    unnamed. The names must be on that day's roll calls and must not
    outnumber the vote's not-yes count; otherwise nothing is stored and the
    row is a gap. Returns the rows written."""
    rolled = {sa.member_key(n) for n in acta["opening"] + acta["late"] + acta["final"]}
    keys = [sa.member_key(n) for n in named["names"]]
    # position "SI" (25 November 2026): the source names the few who voted
    # FOR a minority motion (an amendment adding the abortion causales, 7 of
    # 28); they must not outnumber the yes count.
    yes_row = named.get("position") == "SI"
    room = v["yes"] if yes_row else v["not_yes"]
    if len(set(keys)) > room or not set(keys) <= rolled:
        _gap(conn, today, "named dissent does not fit acta {0} vote {1}".format(num, v["n"]))
        return 0
    if yes_row:
        pos, label = "SI", LABEL_PRESS_YES
    else:
        pos, label = ("NO", LABEL_PRESS_NO) if named.get("position") == "NO" else ("NOT_YES", LABEL_PRESS_NOT_YES)
    for name in named["names"]:
        conn.execute("INSERT OR REPLACE INTO do_votes (division_key, member_key, name, party, position, label) "
                     "VALUES (?,?,?,?,?,?)", (key, senator_key(name), name, None, pos, label))
        conn.execute("INSERT INTO do_members (member_key, legislador_id, name, role, party, province, "
                     "constituency, period, first_seen, last_seen) VALUES (?,?,?,?,?,?,?,?,?,?) "
                     "ON CONFLICT(member_key) DO UPDATE SET last_seen=excluded.last_seen",
                     (senator_key(name), 0, name, "Senador", None, None, None,
                      "2024-2028" if (date or "") >= "2024-08-16" else "2020-2024", today, today))
    # positions_read stays 0: only the named senators' positions are known
    conn.execute("UPDATE do_divisions SET positions=? WHERE division_key=?", (len(named["names"]), key))
    return len(named["names"])


def store_board(conn, acta, key, date, board, today):
    """One vote's named positions read off the broadcast vote board. Each
    overwrites that senator's deduced or press row in place (nothing is
    deleted) and never a vote-sheet row. A name not on the day's roll calls
    is a gap. A senator the board shows as not voting gets no row; a row
    that says otherwise (a deduced Sí, or a position the board contradicts)
    is reported as a gap and left for a person to look at. Returns the rows
    written."""
    rolled = {sa.member_key(n): n for n in acta["opening"] + acta["late"] + acta["final"]}
    sheet_labels = set(LABEL_SHEET.values())
    from_board = set(LABEL_BOARD.values()) | set(LABEL_UNCONFIRMED.values())
    unsure = bool(board.get("unconfirmed"))
    n = 0
    for p in board.get("positions") or []:
        mk = sa.member_key(p["name"])
        if mk not in rolled:
            _gap(conn, today, "vote board {0}: {1} is not on the day's roll calls".format(key, p["name"]))
            continue
        name, pos = rolled[mk], p["position"]
        old = conn.execute("SELECT position, label FROM do_votes WHERE division_key=? AND member_key=?",
                           (key, senator_key(name))).fetchone()
        if old and old[1] in sheet_labels:
            continue
        if unsure:              # what the acta or the press says by itself stands
            if not old or old[1] in from_board:
                conn.execute("INSERT OR REPLACE INTO do_votes (division_key, member_key, name, party, position, "
                             "label) VALUES (?,?,?,?,?,?)",
                             (key, senator_key(name), name, None, UNCONFIRMED, LABEL_UNCONFIRMED[pos]))
                _member(conn, name, date, today)
                n += 1
            continue
        if old and old[0] != UNCONFIRMED and (old[0] == "SI") != (pos == "SI"):
            _gap(conn, today, "vote board {0}: {1} shows {2}, overwriting {3}".format(key, name, pos, old[1]))
        conn.execute("INSERT OR REPLACE INTO do_votes (division_key, member_key, name, party, position, label) "
                     "VALUES (?,?,?,?,?,?)", (key, senator_key(name), name, None, pos, LABEL_BOARD[pos]))
        _member(conn, name, date, today)
        n += 1
    for name in [] if unsure else board.get("no_vote") or []:
        mk = sa.member_key(name)
        old = conn.execute("SELECT position, label FROM do_votes WHERE division_key=? AND member_key=?",
                           (key, senator_key(rolled.get(mk, name)))).fetchone()
        if old and old[0] == "SI" and old[1] not in sheet_labels:
            _gap(conn, today, "vote board {0}: {1} had not voted when the board closed, but the store "
                              "says {2}".format(key, name, old[1]))
    # A board first matched to the wrong vote leaves rows for senators this
    # vote's own board does not show: reported, never deleted.
    shown = {senator_key(rolled[k]) for k in (sa.member_key(p["name"]) for p in board.get("positions") or [])
             if k in rolled}
    stray = [m for m, lab in conn.execute("SELECT name, label FROM do_votes WHERE division_key=? "
                                          "AND member_key NOT IN (%s)" % ",".join("?" * len(shown)),
                                          [key] + sorted(shown)) if lab in from_board]
    if stray:
        _gap(conn, today, "vote board {0}: {1} row(s) from an earlier reading are not on this vote's board: {2}".format(
            key, len(stray), ", ".join(sorted(stray))))
    count = conn.execute("SELECT COUNT(*) FROM do_votes WHERE division_key=? AND position<>?",
                         (key, UNCONFIRMED)).fetchone()[0]
    conn.execute("UPDATE do_divisions SET positions=? WHERE division_key=?", (count, key))
    return n


def _member(conn, name, date, today):
    conn.execute("INSERT INTO do_members (member_key, legislador_id, name, role, party, province, "
                 "constituency, period, first_seen, last_seen) VALUES (?,?,?,?,?,?,?,?,?,?) "
                 "ON CONFLICT(member_key) DO UPDATE SET last_seen=excluded.last_seen",
                 (senator_key(name), 0, name, "Senador", None, None, None,
                  "2024-2028" if (date or "") >= "2024-08-16" else "2020-2024", today, today))


def store_sheet(conn, acta, v, key, date, sheet, today):
    """One vote's rows from its electronic-vote sheet (sa.match_sheets has
    checked its yes count and voters against the box). A name on the sheet
    is stored as the acta's roll calls spell it when they hold it. Absent
    senators get no row. Returns the rows written."""
    rolled = {sa.member_key(n): n for n in acta["opening"] + acta["late"] + acta["final"]}
    n = 0
    for name, pos in sheet:
        if pos == "AUSENTE":
            continue
        mk = sa.member_key(name)
        if mk not in rolled:
            # a column run into the name ('... de Jiménez Santo Domingo'):
            # the one roll-call name it starts with
            starts = [k for k in rolled if mk.startswith(k + " ")]
            mk = starts[0] if len(starts) == 1 else mk
        name = rolled.get(mk, name)
        conn.execute("INSERT OR REPLACE INTO do_votes (division_key, member_key, name, party, position, label) "
                     "VALUES (?,?,?,?,?,?)", (key, senator_key(name), name, None, pos, LABEL_SHEET[pos]))
        _member(conn, name, date, today)
        n += 1
    conn.execute("UPDATE do_divisions SET positions_read=1, positions=? WHERE division_key=?", (n, key))
    return n


# --- the vote-sheet watch (27 November 2026) ----------------------------------

IMAGE_MIN_PX = 300           # the crest is 147 px and the logo 250: anything bigger is content
OCR_MAX_PAGES = 40


def _exe(name):
    import shutil
    return shutil.which(name) or next(
        (p for p in ("/opt/homebrew/bin/" + name, "/usr/local/bin/" + name) if os.path.exists(p)), None)


def sheet_ocr(raw, first_page):
    """OCR text of the pages after the signatures (0-based first_page on)
    that carry an image bigger than the crest or logo: a sheet pasted as a
    picture. '' when there is none. None when there is one but poppler or
    tesseract is missing, so the watch can say it saw a picture it could not
    read."""
    import subprocess
    import tempfile
    pdfimages, pdftoppm, tess = _exe("pdfimages"), _exe("pdftoppm"), _exe("tesseract")
    if not pdfimages:
        return ""
    with tempfile.TemporaryDirectory() as tmp:
        pdf = os.path.join(tmp, "acta.pdf")
        with open(pdf, "wb") as fh:
            fh.write(raw)
        listing = subprocess.run([pdfimages, "-list", pdf], capture_output=True, timeout=120).stdout.decode(
            "utf-8", "replace")
        pages = set()
        for line in listing.splitlines()[2:]:
            f = line.split()
            if len(f) > 4 and f[2] == "image" and f[0].isdigit() and int(f[0]) - 1 >= first_page \
                    and max(int(f[3]), int(f[4])) > IMAGE_MIN_PX:
                pages.add(int(f[0]))
        if not pages:
            return ""
        if not (pdftoppm and tess):
            return None
        langs = subprocess.run([tess, "--list-langs"], capture_output=True, timeout=60).stdout.decode()
        lang = ["-l", "spa"] if "\nspa" in langs else []
        out = []
        for p in sorted(pages)[:OCR_MAX_PAGES]:
            png = os.path.join(tmp, "p{0}".format(p))
            subprocess.run([pdftoppm, "-q", "-f", str(p), "-l", str(p), "-r", "200", "-gray", "-png",
                            "-singlefile", pdf, png], timeout=180, check=True)
            res = subprocess.run([tess, png + ".png", "-", "--psm", "6", "-c", "preserve_interword_spaces=1"]
                                 + lang, capture_output=True, timeout=300)
            out.append(res.stdout.decode("utf-8", "replace"))
        return "\f".join(out)


def watch_sheets(acta, text, raw):
    """Search one acta for its vote sheets, as text and as pictures; put the
    matched sheets into acta['sheets'] (stored with the parse, so
    --reresolve keeps them) and the search's summary into
    acta['sheet_watch']."""
    first, _region = sa.sheet_region(text)
    ocr = sheet_ocr(raw, first) if raw else ""
    found = sa.read_sheets(text, ocr or "", acta["votes"])
    acta["sheets"] = found.pop("sheets")
    found["image_unread"] = ocr is None
    found["ocr"] = bool(ocr)
    acta["sheet_watch"] = found
    return acta


def default_notify(text):
    """A DM to Chris (src/country_edition.send_dm). DO_SENATE_SHEET_DM=0 turns
    it off; a failure to send is logged, never fatal."""
    if os.environ.get("DO_SENATE_SHEET_DM") == "0":
        return False
    try:
        from src import country_edition
        return country_edition.send_dm(text)
    except Exception as exc:                # noqa: BLE001 -- the watch must not cost the run
        print("[gap] do-senate-actas: the vote-sheet DM failed: {0}".format(exc))
        return False


def report_sheets(conn, it, acta, today, notify, log=print):
    """After an acta is stored: when its watch found something, record the
    day and say so. Chris gets a DM the first time a sheet is ever seen,
    and for any sheet that could not be matched to its vote box or a
    picture that could not be read (the reader needs work); later sheets
    that read cleanly are a log line only."""
    w = acta.get("sheet_watch") or {}
    if not (w.get("found") or w.get("image_unread")):
        return False
    n = len(acta.get("sheets") or {})
    label = "acta {0} del {1}".format(acta.get("acta") or "?", acta.get("date") or "?")
    before = conn.execute("SELECT sheet_found FROM do_senate_actas WHERE item_uuid=?", (it["uuid"],)).fetchone()
    first_ever = not conn.execute("SELECT 1 FROM do_senate_actas WHERE sheet_found IS NOT NULL "
                                  "AND item_uuid != ? LIMIT 1", (it["uuid"],)).fetchone()
    conn.execute("UPDATE do_senate_actas SET sheet_found=COALESCE(sheet_found, ?), sheet_votes=? WHERE item_uuid=?",
                 (today, n, it["uuid"]))
    conn.commit()
    trouble = w.get("unmatched") or w.get("image_unread") or (w.get("found") and not n)
    line = ("do-senate-actas: vote sheet in {0}: {1} of {2} votes named senator by senator "
            "({3} sheet lines{4}{5})").format(
        label, n, len(acta.get("votes") or []), w.get("lines", 0), ", by OCR" if w.get("ocr") else "",
        ", {0} sheet(s) fit no vote box".format(w["unmatched"]) if w.get("unmatched") else "")
    log(line)
    if trouble:
        _gap(conn, today, "vote sheet in {0} not fully read: {1}".format(
            label, "a picture and no OCR" if w.get("image_unread") else
            "{0} sheet(s) fit no vote box, {1} chars of text after the signatures".format(
                w.get("unmatched", 0), w.get("residual", 0))))
    if (before and before[0]) and not trouble:
        return True                           # seen before, read cleanly: nothing new to say
    if first_ever or trouble:
        url = "https://memoriahistorica.senadord.gob.do/items/" + it["uuid"]
        head = ("First Dominican Senate vote sheet found" if first_ever
                else "Dominican Senate vote sheet needs a look")
        notify("{0}: {1} ({2}).\n{3} of {4} votes now named senator by senator, from the sheet itself."
               "{5}\n{6}".format(head, label, it.get("name") or "", n, len(acta.get("votes") or []),
                                  "\nNot read: " + ("a picture, and no OCR on this machine." if w.get("image_unread")
                                                     else "{0} sheet(s) did not fit any vote box's numbers."
                                                     .format(w.get("unmatched", 0)) if w.get("unmatched")
                                                     else "text after the signatures that is not a sheet I know.")
                                  if trouble else "", url))
    return True


def misfiled(it, acta):
    """'0026 del 2021-01-07' when the file parsed is another acta than its
    item says: both the number and the date differ. One alone is a slip in
    the archive's label (acta 0042 is dated 27 March for 27 April 2021)."""
    m = re.search(r"Acta\s+n[úu]m\.\s*0*(\d+)", it.get("name") or "")
    if not (m and acta.get("acta") and acta.get("date") and it.get("date")):
        return None
    if int(m.group(1)) == int(acta["acta"]) or it["date"][:10] == acta["date"]:
        return None
    return "{0:04d} del {1}".format(int(acta["acta"]), acta["date"])


def read_item(conn, client, it, today, dissent, notify, log=print):
    """Fetch, parse, watch and store one acta. Returns (votes, proven, rows)
    or None on a fetch failure (already a gap)."""
    try:
        url, checksum = pdf_info(client, it["uuid"])
        if not url:
            _gap(conn, today, "no PDF for " + (it.get("name") or it["uuid"]))
            return None
        raw = client.get_bytes(url, FEED, "acta-" + it["uuid"][:8], archive=False)
        text = pdftotext(raw)
    except (FetchError, RuntimeError, OSError) as exc:
        _gap(conn, today, "acta {0}: {1}".format(it.get("name") or it["uuid"], exc))
        return None
    acta = sa.parse(text)
    other = misfiled(it, acta)
    if other:
        # The file is another sitting's acta (item 0096 of 18 December 2025
        # holds acta 0026 of 7 January 2021): its votes belong to that item.
        _gap(conn, today, "{0}: the archive's file is acta {1}; nothing stored from it".format(
            it.get("name") or it["uuid"], other))
        acta = {"acta": None, "date": None, "opening": [], "late": [], "final": [], "votes": [],
                "misfiled": other, "parser": sa.PARSER_VERSION}
    try:
        if not acta.get("old_form") and not other:      # the 2020-21 actas promise no sheets
            watch_sheets(acta, text, raw)
    except Exception as exc:                # noqa: BLE001 -- the watch never costs the acta
        _gap(conn, today, "vote-sheet watch failed on {0}: {1}".format(it.get("name") or it["uuid"], exc))
    got = (0, 0, 0) if other else store_acta(conn, acta, it, today, dissent)
    if other:
        conn.execute("UPDATE do_senate_actas SET parsed=?, read_on=? WHERE item_uuid=?",
                     (json.dumps(acta, ensure_ascii=False), today, it["uuid"]))
    if not acta.get("acta"):
        # no acta number (a sheet uploaded on its own?): keep a row so the
        # watch can record it and the next run does not read it again
        conn.execute("INSERT OR IGNORE INTO do_senate_actas (item_uuid, name, read_on, votes, proven, complete, "
                     "parsed) VALUES (?,?,?,0,0,0,?)", (it["uuid"], it.get("name"), today,
                                                        json.dumps(acta, ensure_ascii=False)))
    conn.execute("UPDATE do_senate_actas SET last_modified=?, pdf_checksum=? WHERE item_uuid=?",
                 (it.get("last_modified"), checksum, it["uuid"]))
    conn.commit()
    report_sheets(conn, it, acta, today, notify, log=log)
    return got


def run(conn, client, today, budget_s, log=print, notify=None):
    notify = notify or default_notify
    if migrate_keys(conn, log=log):
        reresolve(conn, today, log=log)
    start, gaps = time.monotonic(), False
    dissent = load_dissent()
    apply_config_rows(conn, today, dissent, log=log)
    apply_boards(conn, today, dissent, log=log)
    split_repeats(conn, today, dissent, log=log)
    # Read already: everything parsed by the present parser. An acta parsed by
    # an older one (src/do_senate_actas.PARSER_VERSION) is read again: parser 3
    # (11 December 2026) finds votes the older ones missed, in complete actas
    # as well as incomplete ones.
    seen, known = set(), {}
    for uuid, complete, parsed, lm, ck in conn.execute(
            "SELECT item_uuid, complete, parsed, last_modified, pdf_checksum FROM do_senate_actas").fetchall():
        by = json.loads(parsed or "{}").get("parser") or 1
        # parser 4 changes nothing for a complete acta parser 3 read: it adds
        # the 2020-21 form and mends incomplete rolls (13 December 2026)
        old = by < (3 if complete else sa.PARSER_VERSION)
        if not old:
            seen.add(uuid)
        known[uuid] = (lm, ck)
    todo, changed = [], []
    for coll, name in collections(client):
        for it in items(client, coll):
            if not it["uuid"] or (it.get("date") or FIRST_DATE) < FIRST_DATE:
                continue
            if it["uuid"] not in seen:
                todo.append(it)
                continue
            # The vote-sheet watch (27 November 2026): an acta the archive has
            # changed since it was read may have gained its sheets. The first
            # sighting only records the date; a later change is checked.
            lm, _ck = known.get(it["uuid"], (None, None))
            if it.get("last_modified") and lm is None:
                conn.execute("UPDATE do_senate_actas SET last_modified=? WHERE item_uuid=?",
                             (it["last_modified"], it["uuid"]))
            elif it.get("last_modified") and lm != it["last_modified"]:
                changed.append(it)
    conn.commit()
    todo.sort(key=lambda it: it.get("date") or "")
    log("do-senate-actas: {0} unread actas, {1} changed in the archive since read".format(len(todo), len(changed)))
    totals, reread = [0, 0, 0, 0], 0
    for it in changed:
        if time.monotonic() - start > budget_s:
            break
        try:
            _url, checksum = pdf_info(client, it["uuid"])
        except (FetchError, RuntimeError, OSError) as exc:
            _gap(conn, today, "acta {0}: {1}".format(it.get("name") or it["uuid"], exc))
            gaps = True
            continue
        if checksum == known[it["uuid"]][1]:
            conn.execute("UPDATE do_senate_actas SET last_modified=? WHERE item_uuid=?",
                         (it["last_modified"], it["uuid"]))     # metadata only
            conn.commit()
            continue
        got = read_item(conn, client, it, today, dissent, notify, log=log)
        if got is None:
            gaps = True
            continue
        reread += 1
        totals = [totals[0] + 1, totals[1] + got[0], totals[2] + got[1], totals[3] + got[2]]
    if reread:
        log("do-senate-actas: read {0} changed actas again".format(reread))
    for i, it in enumerate(todo):
        if time.monotonic() - start > budget_s:
            _gap(conn, today, "budget spent; {0} actas left for the next run".format(len(todo) - i))
            log("do-senate-actas: {0} actas, {1} votes, {2} proven, {3} senator positions".format(*totals))
            return 3
        got = read_item(conn, client, it, today, dissent, notify, log=log)
        if got is None:
            gaps = True
            continue
        totals = [totals[0] + 1, totals[1] + got[0], totals[2] + got[1], totals[3] + got[2]]
    log("do-senate-actas: {0} actas, {1} votes, {2} proven, {3} senator positions".format(*totals))
    return 3 if gaps else 0


def apply_config_rows(conn, today, dissent, log=print):
    """Re-store each already-read acta that a named-dissent row points at, so
    a row added to config/do-senate-named-dissent.yaml takes effect on the
    next weekly, not only on a full --reresolve (25 November 2026: the
    press rows of #893 and #896 named actas the store had read before)."""
    n = 0
    for (num, _vote), row in dissent.items():
        for uuid, name, date, parsed in conn.execute(
                "SELECT item_uuid, name, date, parsed FROM do_senate_actas WHERE acta=? AND date=? "
                "AND parsed IS NOT NULL", (num, str(row.get("date") or ""))).fetchall():
            store_acta(conn, json.loads(parsed), {"uuid": uuid, "name": name, "date": date}, today, dissent)
            n += 1
    conn.commit()
    if n:
        log("do-senate-actas: applied named-dissent rows to {0} stored actas".format(n))
    return n


def apply_boards(conn, today, dissent, boards=None, log=print):
    """Re-store each already-read acta a vote board points at, so a board
    file added under data/do/senate-boards takes effect on the next weekly."""
    boards = load_boards() if boards is None else boards
    want = {(k.split("/")[1], k.split("/")[2]) for k in boards}
    n = 0
    for date, num in sorted(want):
        for uuid, name, d, parsed in conn.execute(
                "SELECT item_uuid, name, date, parsed FROM do_senate_actas WHERE acta=? AND date=? "
                "AND parsed IS NOT NULL", (num, date)).fetchall():
            store_acta(conn, json.loads(parsed), {"uuid": uuid, "name": name, "date": d}, today, dissent,
                       boards=boards)
            n += 1
    conn.commit()
    if n:
        log("do-senate-actas: applied vote-board rows to {0} stored actas".format(n))
    return n


def split_repeats(conn, today, dissent, log=print):
    """Store the votes an already-read acta holds under a number it used
    twice (sa.numbered): only the last of them was stored before 13 December
    2026. Nothing is downloaded."""
    n = 0
    for uuid, num, name, d, parsed in conn.execute(
            "SELECT item_uuid, acta, name, date, parsed FROM do_senate_actas WHERE parsed IS NOT NULL "
            "AND acta IS NOT NULL").fetchall():
        acta = json.loads(parsed)
        extra = [v["n"] for v in sa.numbered(acta.get("votes") or []) if not v["n"].isdigit()]
        date = acta.get("date") or d
        if not extra or all(conn.execute("SELECT 1 FROM do_divisions WHERE division_key=?",
                                         (division_key(date, str(int(num)), x),)).fetchone() for x in extra):
            continue
        store_acta(conn, acta, {"uuid": uuid, "name": name, "date": d}, today, dissent)
        n += 1
    conn.commit()
    if n:
        log("do-senate-actas: {0} stored actas gave one number to two votes; both stored now".format(n))
    return n


def reresolve(conn, today, log=print):
    """Offline: re-resolve every stored acta from its parsed JSON (after a
    resolver or named-dissent change). Rows for votes no longer proven are
    left alone: vote records are never deleted."""
    dissent, n = load_dissent(), 0
    for uuid, name, date, parsed in conn.execute(
            "SELECT item_uuid, name, date, parsed FROM do_senate_actas WHERE parsed IS NOT NULL").fetchall():
        store_acta(conn, json.loads(parsed), {"uuid": uuid, "name": name, "date": date}, today, dissent)
        n += 1
    conn.commit()
    log("do-senate-actas: re-resolved {0} stored actas".format(n))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--budget-seconds", type=float, default=600.0)
    ap.add_argument("--reresolve", action="store_true")
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    args = ap.parse_args(argv)
    today = datetime.date.today().isoformat()
    conn = db.init_db(db.connect(args.db))
    do_store.ensure_schema(conn)
    if args.reresolve:
        migrate_keys(conn)
        reresolve(conn, today)
        return 0
    return run(conn, make_client(), today, args.budget_seconds)


if __name__ == "__main__":
    sys.exit(main())
