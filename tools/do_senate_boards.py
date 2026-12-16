#!/usr/bin/env python3
"""The Dominican Senate's electronic vote board, read from every sitting's
broadcast since the voting system came in (April 2022), for the per-senator
positions the actas do not print.

    python3 tools/do_senate_boards.py [--db PATH] [--budget-seconds S] [--max-days N]
    python3 tools/do_senate_boards.py --apply-only        # maps and board files only, no video

WHY (10 December 2026). Chris: "keep going across all threads to solve gaps";
the coordinator's brief scales the 22 July 2026 read (PR 956, PR 972) to every
sitting with electronic voting, to fill the per-senator vote gap of the ~260
DSpace actas.

THE BOARD. After each electronic vote the Senate's broadcast shows a grid of
32 photo tiles (4 rows of 8), each with a coloured bar: green Sí, red No,
yellow not voted when the board closed, none (greyed tile) absent. The board
prints no names. Its geometry is fixed (1920x1080 reference: tile column c at
x = 38 + 229.6c, bars sampled 95 px in, rows at y = 337, 547, 757, 967), so a
frame at any 16:9 size is read by scaling. A tile the sign-language
interpreter's box covers reads "?" and is never a position.

PER SITTING DAY (a date with an acta in the store and a sitting video on the
Senate's channel, matched by the title's date and session number):
  1. the video (video only, at most 480p: the read is exact at 480x270 on the
     22 July boards) is downloaded to the Mini's SSD (/Volumes/M6 Mini SSD/runner/do-senate-boards-video);
  2. its keyframes are scanned for the grid; each run of grid frames is read
     again at 2 frames a second, and the run's LAST grid frame is the board as
     it closed;
  3. the boards are matched, in order, to the day's acta votes: a board is that
     vote's only when its green count is the acta's yes count and its live
     tiles (green, red, yellow) are the acta's present count;
  4. the read is saved to data/do/senate-boards/reads/<date>.json, and the
     video deleted.
A board that matches no vote, or matches the yes count but not the present
count, is a gap.

SEATS MOVE (10 December 2026). On 29 April 2025 Taveras sat at tile 22 and the
nine after him one place on from 22 July 2026, so a tile number is no senator.
Each tile is recognised by its picture: its fingerprint (12 x 12 grey levels)
against the Senate's known portraits (data/do/senate-tile-maps.json, per
Senate), and `tiles` in a read is in PORTRAIT order. A tile that is not
clearly one portrait is left out.

NAMES (data/do/senate-tile-maps.json). Portraits are named from the 22 July
2026 read, and otherwise by attendance: a live portrait's senator must be on
one of that day's roll calls, and a vote the store already holds by name must
agree with its colour. One candidate left after three days read: named
("medium"). A portrait that breaks the rule on more than one day in ten is
doubtful and stores nothing; a map is verified by three clean days. Attendance
cannot see two always-present senators swapped, so each Senate's map stores
only once a person has checked a second sitting ("store" in the map file):
2024-2028 was (29 April 2025), and 2020-2024 was (5 July 2023); on both the
dark tiles are exactly the acta's absentees. The 2020-2024 names are in
data/do/senate-portrait-names.json, from the Senate's own captioned portraits.

STORE. For each clean day of a verified map the boards are written to
data/do/senate-boards/<date>.json in the PR 956 form, and the day's actas are
re-stored through tools/do_senate_actas.apply_boards: "Sí/No (tablero de
votación)", below a vote sheet, over deduced and press rows in place, never a
delete. A day with a hand-read board file (no "generated_by") is left to it.

Exit 3 when days remain or gaps. The Mac Mini only (jobs/do-senate-boards.sh).
"""

from __future__ import annotations

import argparse
import datetime
import json
import os
import re
import shutil
import subprocess
import sys
import unicodedata

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

FEED = "do-senate-boards"
CHANNEL = "UC5wG3-R0EpUwbbgqLERXQyQ"         # Senado de la República Dominicana
FIRST_DATE = "2022-04-01"                     # the electronic voting system
BOARDS = os.path.join(ROOT, "data", "do", "senate-boards")
READS = os.path.join(BOARDS, "reads")
MAPS = os.path.join(ROOT, "data", "do", "senate-tile-maps.json")
REFS = os.path.join(ROOT, "data", "do", "senate-portrait-names.json")
SSD = "/Volumes/M6 Mini SSD/runner"          # the Mini's SSD; ~/runner itself is on the internal disk
VIDEO_DIR = os.environ.get("DO_BOARDS_VIDEO_DIR") or (
    os.path.join(SSD, "do-senate-boards-video") if os.path.isdir(SSD)
    else os.path.expanduser("~/runner/do-senate-boards-video"))
GAPS_EXIT = 3
NEAR = 3                                      # a board's fit: one step short of its vote, placed by its neighbours
# a board's header lines (session, initiative, clock), white on blue, for OCR
HEADER = ("crop=iw*0.41:ih*0.168:iw*0.30:0,format=gbrp,extractplanes=r,negate,"
          "scale=iw*5:ih*5:flags=lanczos,eq=contrast=1.4")
BOT_CHECK = "not a bot"                       # YouTube: "Sign in to confirm you're not a bot"

W, H = 480, 270                               # frames are read at this size
REF_W = 1920
YS = [337, 547, 757, 967]
# The board's designs: the first tile's left edge, the distance between tiles
# and the bars' heights, on a 1920 x 1080 frame. The second replaced the first
# on 19 August 2026 (a "senadores presentes" counter, smaller tiles).
LAYOUTS = [{"x0": 38, "pitch": 229.6, "bar": 95, "ys": YS},
           {"x0": 31.5, "pitch": 238.4, "bar": 94, "ys": [376, 585, 794, 1003]},
           # the first design pushed 21 pixels up the frame: 23 and 29 April and 6 May 2026
           {"x0": 38, "pitch": 229.6, "bar": 95, "ys": [316, 525, 734, 945]}]
READER = 3                                    # 2 (11 December 2026): the second design; 3 (15 December): the third
# Sittings whose broadcast never cuts to the board (a frame every 15 seconds
# looked at, 15 December 2026): never downloaded again for a newer reader.
NO_BOARD = {d: "the hall is shown while they vote" for d in (
    "2022-04-06", "2022-04-20", "2022-04-26", "2022-05-04", "2022-05-10", "2022-05-17", "2022-05-25")}
NO_BOARD["2024-03-20"] = "held away from the chamber, by a show of hands"
LIVE = "GRY"
SEATED = 24                                   # tiles that must agree before another sitting's seating fills the rest
QUIET = 4                                      # senators in the room who never pressed: no bar on the board
FILLING_S = 30                                # a board this soon before a fuller one was still filling
PRESS_S = 10                                    # no vote is called and closed in less
PRESS = " (press)"                            # a conflict with a row that rests on the press alone
RUN_GAP_S = 60                                # grid frames further apart start a new board
MIN_CLEAN_DAYS = 3

MESES = {m: i + 1 for i, m in enumerate("enero febrero marzo abril mayo junio julio agosto septiembre "
                                         "octubre noviembre diciembre".split())}
MONTHS = {m: i + 1 for i, m in enumerate("january february march april may june july august september "
                                          "october november december".split())}


# ---------------------------------------------------------------- the frame

def points(w=W, h=H, layout=0):
    """The 32 bar sample points at frame size w x h, tile order (row by row)."""
    s, lay = w / REF_W, LAYOUTS[layout]
    return [(int(round((lay["x0"] + lay["pitch"] * c + lay["bar"]) * s)), int(round(y * s)))
            for y in lay["ys"] for c in range(8)]


def colour(r, g, b):
    if r > 200 and g > 200 and b > 200:
        return "."                            # no bar: absent
    if g > 150 and r < 140:
        return "G"
    if r > 200 and g > 180 and b < 140:
        return "Y"
    if r > 170 and g < 110:
        return "R"
    return "?"


def tiles(raw, w=W, h=H, layout=0):
    """The board's 32 bars from one rgb24 frame: a 32-character string of
    G, R, Y, "." (absent) and "?" (unreadable)."""
    out = []
    for x, y in points(w, h, layout):
        px = []
        for dy in (-1, 0, 1):
            for dx in (-6, -3, 0, 3, 6):
                xx, yy = min(max(x + dx, 0), w - 1), min(max(y + dy, 0), h - 1)
                i = (yy * w + xx) * 3
                px.append(raw[i:i + 3])
        med = [sorted(p[k] for p in px)[len(px) // 2] for k in range(3)]
        out.append(colour(*med))
    return "".join(out)


FP_N = 12                                     # a tile's portrait as 12 x 12 grey levels
FP_SAME, FP_MARGIN, FP_NEW = 0.96, 0.03, 0.96   # two senators' pictures score up to 0.945 (22 July 2026)


def fingerprints(raw, w=W, h=H, layout=0):
    """The 32 tiles' portraits as hex strings of FP_N x FP_N grey levels: too
    coarse to show a face, enough to tell the Senate's own pictures apart."""
    s, out, lay = w / REF_W, [], LAYOUTS[layout]
    for y in lay["ys"]:
        for c in range(8):
            left = lay["x0"] + lay["pitch"] * c
            x0, x1 = (left + 10) * s, (left + 180) * s
            y0, y1 = (y - 160) * s, (y - 14) * s
            v = bytearray()
            for a in range(FP_N):
                ya = int(y0 + (y1 - y0) * a / FP_N)
                yb = max(int(y0 + (y1 - y0) * (a + 1) / FP_N), ya + 1)
                for b in range(FP_N):
                    xa = int(x0 + (x1 - x0) * b / FP_N)
                    xb = max(int(x0 + (x1 - x0) * (b + 1) / FP_N), xa + 1)
                    px = [q for yy in range(ya, yb) for q in raw[(yy * w + xa) * 3:(yy * w + xb) * 3]]
                    v.append(round(sum(px) / len(px)))
            out.append(v.hex())
    return out


def likeness(a, b):
    """Correlation of two fingerprints, 1 the same picture. A greyed tile is
    the same picture faded towards white, which correlation ignores."""
    def unit(hx):
        v = bytes.fromhex(hx)
        m = sum(v) / len(v)
        n = sum((q - m) ** 2 for q in v) ** 0.5 or 1.0
        return [(q - m) / n for q in v]
    return sum(x * y for x, y in zip(unit(a), unit(b)))


def seating(prints, portraits):
    """{tile: portrait index} for one sitting, from the fingerprints of its
    boards (a list of 32 per board). A tile is identified only when one known
    portrait is clearly it on some board, and no two tiles claim the same one."""
    got = {}
    for i in range(32):
        best = None
        for fp in prints:
            sc = sorted(((likeness(fp[i], q), k) for k, q in enumerate(portraits)), reverse=True)
            if sc and sc[0][0] >= FP_SAME and (len(sc) == 1 or sc[0][0] - sc[1][0] >= FP_MARGIN):
                if best is None or sc[0] > best:
                    best = sc[0]
        if best:
            got[i] = best[1]
    claimed = list(got.values())
    return {i: k for i, k in got.items() if claimed.count(k) == 1}


def slid(hx, dx):
    """A fingerprint slid `dx` cells sideways: [(cell, grey)] where it still
    covers the tile."""
    v, out = bytes.fromhex(hx), []
    for c in range(FP_N):
        x = c + dx
        if not 0 <= x <= FP_N - 1:
            continue
        a = int(x)
        f, b = x - a, min(a + 1, FP_N - 1)
        out += [(r * FP_N + c, v[r * FP_N + a] * (1 - f) + v[r * FP_N + b] * f) for r in range(FP_N)]
    return out


def drift_seating(prints, portraits):
    """seating() for a broadcast that drew the board a little narrower or
    wider than usual (21 October 2025: every row's pictures slide further out
    of place towards the right, and 22 of 32 were taken for new ones). One
    drift must explain the WHOLE board, 32 tiles clearly 32 different
    portraits, or nothing is identified."""
    def corr(a, b):
        ma, mb = sum(a) / len(a), sum(b) / len(b)
        na = sum((q - ma) ** 2 for q in a) ** 0.5 or 1.0
        nb = sum((q - mb) ** 2 for q in b) ** 0.5 or 1.0
        return sum((x - ma) * (y - mb) for x, y in zip(a, b)) / (na * nb)
    best = ({}, 0)
    for step in range(-8, 9):
        if not step:
            continue
        columns = [[slid(q, c * step / 50) for q in portraits] for c in range(8)]
        for fp in prints:
            got, total = {}, 0
            for i in range(32):
                v = bytes.fromhex(fp[i])
                sc = sorted(((corr([v[k] for k, _ in q], [g for _, g in q]), k)
                             for k, q in enumerate(columns[i % 8])), reverse=True)
                if sc[0][0] < FP_SAME or (len(sc) > 1 and sc[0][0] - sc[1][0] < FP_MARGIN / 2):
                    break       # half the margin: all 32 must also differ
                got[i], total = sc[0][1], total + sc[0][0]
            if len(set(got.values())) == 32 and total > best[1]:
                best = (got, total)
    return best[0]


def learn(prints, portraits):
    """Append to `portraits` the pictures of one sitting that are like none
    known and the same on two boards (so never the interpreter's box)."""
    for i in range(32):
        seen = [fp[i] for fp in prints]
        if any(likeness(a, q) >= FP_NEW for a in seen for q in portraits):
            continue
        twice = [a for k, a in enumerate(seen) if any(likeness(a, b) >= FP_SAME for b in seen[k + 1:])]
        if twice:
            portraits.append(twice[-1])


def by_portrait(tl, seats, n):
    """A board's colours in portrait order (n portraits): "." for a portrait
    not on it. Tiles no portrait identifies are left out."""
    out = ["."] * n
    for i, k in seats.items():
        out[k] = tl[i]
    return "".join(out)


def is_grid(t):
    """A board frame: nearly every tile reads, and enough of them are live."""
    return sum(c in LIVE + "." for c in t) >= 28 and sum(c in LIVE for c in t) >= 10


def board_of(raw):
    """(tiles, layout): the frame read in the design that makes it a board, or
    in the first design when neither does."""
    first = tiles(raw)
    if is_grid(first):
        return first, 0
    for k in range(1, len(LAYOUTS)):
        tl = tiles(raw, layout=k)
        if is_grid(tl):
            return tl, k
    return first, 0


def counts(t):
    return {"yes": t.count("G"), "no": t.count("R"), "no_vote": t.count("Y"), "unread": t.count("?")}


# ---------------------------------------------------------------- the video

def _ffmpeg():
    for p in (shutil.which("ffmpeg"), "/opt/homebrew/bin/ffmpeg"):
        if p and os.path.exists(p):
            return p
    raise OSError("ffmpeg isn't installed")


def _ffprobe():
    for p in (shutil.which("ffprobe"), "/opt/homebrew/bin/ffprobe"):
        if p and os.path.exists(p):
            return p
    raise OSError("ffprobe isn't installed")


def frames(path, start=None, length=None, fps=None, keyframes=False):
    """(seconds, rgb24 frame at W x H) from the video. keyframes: every
    keyframe, timed by ffprobe; else `fps` frames a second from `start`."""
    vf = "scale=%d:%d" % (W, H)
    cmd = [_ffmpeg(), "-v", "error"]
    if keyframes:
        times = [float(x) for x in subprocess.run(
            [_ffprobe(), "-v", "error", "-skip_frame", "nokey", "-select_streams", "v:0", "-show_entries",
             "frame=pts_time", "-of", "csv=p=0", path], stdin=subprocess.DEVNULL, capture_output=True, text=True,
            check=True).stdout.split() if x.strip() not in ("", "N/A")]
        cmd += ["-skip_frame", "nokey", "-i", path, "-fps_mode", "passthrough"]
    else:
        times = None
        cmd += ["-ss", "%.2f" % max(start, 0), "-i", path, "-t", "%.2f" % length]
        vf = "fps=%g,%s" % (fps, vf)
    cmd += ["-vf", vf, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stdin=subprocess.DEVNULL)
    size, i = W * H * 3, 0
    try:
        while True:
            raw = proc.stdout.read(size)
            if len(raw) < size:
                break
            t = times[i] if times is not None and i < len(times) else (
                None if times is not None else max(start, 0) + i / fps)
            i += 1
            if t is not None:
                yield t, raw
    finally:
        proc.stdout.close()
        proc.wait()


def runs(times, gap=RUN_GAP_S):
    """Grid keyframe times -> [(first, last)] runs."""
    out = []
    for t in sorted(times):
        if out and t - out[-1][1] <= gap:
            out[-1][1] = t
        else:
            out.append([t, t])
    return [tuple(r) for r in out]


def closing_boards(seq):
    """From (t, tiles) frames in time order, the board as each run of grid
    frames closed: the last grid frame before a non-grid stretch."""
    out, last = [], None
    for item in seq:
        if is_grid(item[1]):
            last = item
        elif last is not None:
            out.append(last)
            last = None
    if last is not None:
        out.append(last)
    return out


def read_video(path, frame_source=frames):
    """[(seconds, tiles, fingerprints)]: every board as it closed, in order."""
    grid = [t for t, raw in frame_source(path, keyframes=True) if is_grid(board_of(raw)[0])]
    boards = []
    for a, b in runs(grid):
        seq = ((t,) + board_of(raw) + (raw,) for t, raw in frame_source(path, start=a - 4, length=b - a + 24, fps=2))
        boards += [(t, tl, fingerprints(raw, layout=k)) for t, tl, k, raw in closing_boards(seq)]
    out = []
    for t, tl, fp in boards:          # the same board seen again at once (overlapping windows) is one board
        if out and out[-1][1] == tl and t - out[-1][0] < 5:
            out[-1] = (t, tl, fp)
        else:
            out.append((t, tl, fp))
    return out


# ---------------------------------------------------------------- listing

def _norm(s):
    return unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode().lower()


def title_sitting(title):
    """(ISO date, session number) from a sitting video's title, or None.
    'Transmision en vivo de la sesión No. 0126, Miércoles 22 de julio del 2026';
    'Live stream of session No. 0150, Friday, December 4, 2026'."""
    t = _norm(title)
    n = re.search(r"(?:sesion|session)\D{0,12}?(\d{1,5})\b", t)
    m = re.search(r"(\d{1,2})\s+de\s+([a-z]+)\s+(?:de|del)?\s*(\d{4})", t)
    d = None
    if m and m.group(2) in MESES:
        d = "%s-%02d-%02d" % (m.group(3), MESES[m.group(2)], int(m.group(1)))
    else:
        m = re.search(r"([a-z]+)\s+(\d{1,2}),\s*(\d{4})", t)
        if m and m.group(1) in MONTHS:
            d = "%s-%02d-%02d" % (m.group(3), MONTHS[m.group(1)], int(m.group(2)))
    if not d or not n:
        return None
    return d, int(n.group(1))


def channel_videos(lister=None):
    """{date: [(session number, video id)]} for the Senate's sitting videos."""
    if lister is None:
        from src import es_youtube as yt

        def lister():
            out = []
            for tab in ("streams", "videos"):
                text = yt._run(["--flat-playlist", "--print", "%(id)s\t%(title)s",
                                "https://www.youtube.com/channel/%s/%s" % (CHANNEL, tab)], timeout=900, lang="es")
                out += [tuple(x.split("\t", 1)) for x in text.splitlines() if "\t" in x]
            return out
    out = {}
    for vid, title in lister():
        got = title_sitting(title)
        if got and got[0] >= FIRST_DATE:
            out.setdefault(got[0], [])
            if (got[1], vid) not in out[got[0]]:
                out[got[0]].append((got[1], vid))
    for d in out:
        out[d].sort()
    return out


def bill_text(text):
    """The "Iniciativa:" line of a board's header as OCR gives it, or ""."""
    m = re.search(r"niciativas?\s*[:;.]?\s*(.*)", text or "")
    return " ".join(m.group(1).split()) if m else ""


def bill_lines(path, times, run_=None):
    """What each board's header names as its initiative ("00835-2025-PLO-SE",
    "0836 Y 0835", "VARIAS"; "" on the 2022 to 2023 design, which prints
    none), read by tesseract at three moments of the board: the most frequent.
    [] when tesseract isn't installed."""
    tess = next((p for p in (shutil.which("tesseract"), "/opt/homebrew/bin/tesseract") if p and os.path.exists(p)),
                None)
    if not tess and run_ is None:
        return []
    run_ = run_ or (lambda cmd, data=None: subprocess.run(
        cmd, input=data, stdin=subprocess.DEVNULL if data is None else None, capture_output=True).stdout)
    out = []
    for t in times:
        seen = []
        for back in (0, 1, 2.5):
            png = run_([_ffmpeg(), "-v", "error", "-ss", "%.2f" % max(t - back, 0), "-i", path, "-frames:v", "1",
                        "-vf", HEADER, "-f", "image2pipe", "-c:v", "png", "-"])
            seen.append(bill_text(run_([tess, "-", "-", "--psm", "6", "-l", "eng"], png).decode("utf-8", "replace")))
        seen = [x for x in seen if x]
        out.append(max(seen, key=lambda x: sum(bill_numbers(x) == bill_numbers(y) for y in seen)) if seen else "")
    return out


def download(vid, dest_dir=None):
    from src import es_youtube as yt
    dest_dir = dest_dir or VIDEO_DIR
    os.makedirs(dest_dir, exist_ok=True)
    out = os.path.join(dest_dir, vid + ".%(ext)s")
    yt._run(["-f", "bv*[height<=480]/b[height<=480]", "-o", out, "--no-part",
             "https://www.youtube.com/watch?v=" + vid], timeout=3600)
    for fn in os.listdir(dest_dir):
        if fn.startswith(vid + "."):
            return os.path.join(dest_dir, fn)
    raise OSError("yt-dlp left no file for " + vid)


# ---------------------------------------------------------------- matching

def _digits(s):
    """One spelling for every way OCR gives a number: 01089, O1IO89."""
    return re.sub(r"[IiLl|\]!1]+", "1", re.sub(r"[Oo]", "0", s)).lstrip("0")


def bill_numbers(line):
    """The initiative numbers a board's header names, as a set."""
    body = re.sub(r"[\s\-.]*20[\dOo]{2}(?=\D|$)", " ", line or "")
    return {_digits(x) for x in re.findall(r"(?<![A-Za-z0-9])[0-9OoIlL|\]]{3,7}(?![A-Za-z0-9])", body)
            if re.search(r"\d", x)}


def vote_bills(conn, date):
    """{(acta, vote n): the initiative numbers its motion names}."""
    from src import do_senate_actas as sa
    out = {}
    for acta, parsed in conn.execute("SELECT acta, parsed FROM do_senate_actas WHERE date=? AND parsed IS NOT NULL",
                                     (date,)).fetchall():
        for v in sa.resolve(json.loads(parsed)):
            out.setdefault((acta, v["n"]), set()).update(
                _digits(x) for x in re.findall(r"(\d{3,5})\s?-\s*20\d\d", v.get("motion") or ""))
    return out


def told(read, votes, bills):
    """{(board index, vote index): True | False} where a board's header says
    which initiative it is: True when the vote's motion names every number the
    board does, False when it names others and none of the board's. A board
    naming the sitting's own number (the minutes, the order of the day), none
    or "VARIAS", and a motion naming none, say nothing. Nor does a number no
    motion of the day names: on 18 July 2025 eight boards in order read 00621
    for the Penal Code, which the minutes call 00437."""
    out, known = {}, set().union(*bills.values()) if bills else set()
    for i, b in enumerate(read["boards"]):
        said = bill_numbers(b.get("bill"))
        for j, v in enumerate(votes):
            has = bills.get((v[0], v[1].rstrip("?"))) or set()
            if not said or not said <= known or not has or said == {_digits(str(v[0]))}:
                continue
            if said <= has:
                out[(i, j)] = True
            elif not said & has:
                out[(i, j)] = False
    return out


def day_votes(conn, date):
    """[(acta, vote n, yes, present)] for the day's stored actas, in order,
    and the day's roll calls as {member key: name} (or None when a roll call
    did not parse to its printed count)."""
    from src import do_senate_actas as sa
    votes, rolled, complete = [], {}, True
    rows = conn.execute("SELECT acta, parsed FROM do_senate_actas WHERE date=? AND parsed IS NOT NULL",
                        (date,)).fetchall()
    seen = set()
    for acta, parsed in sorted(rows, key=lambda r: int(r[0])):
        if acta in seen:                   # a re-upload of the same acta
            continue
        seen.add(acta)
        a = json.loads(parsed)
        complete = complete and sa.complete(a)
        for n in (a.get("opening") or []) + (a.get("late") or []) + (a.get("final") or []):
            rolled.setdefault(sa.member_key(n), n)
        # One vote taken on nine contracts is printed nine times under one
        # number: one vote. Two counts under one number is the clerk's slip
        # (acta 0122 of 2022, vote 005): resolve() makes the first "005a".
        boxes = []
        for v in sa.resolve(a):
            box = (v["n"], v["yes"], v.get("present"))
            if box not in boxes:
                boxes.append(box)
        numbers = [b[0] for b in boxes]
        votes += [(acta, n + "?" if numbers.count(n) > 1 else n, yes, present) for n, yes, present in boxes]
    return votes, (rolled if complete else None)


def fits(board, vote):
    c = counts(board)
    live = c["yes"] + c["no"] + c["no_vote"]
    yes, present = vote[2], vote[3]
    if c["yes"] != yes:
        return 0
    if present is None or live <= present <= live + c["unread"]:
        return 2
    return 1                                  # the yes count only: a gap, never stored


def match(boards, votes, said=None):
    """Order-preserving best pairing of boards to votes, as a sequence
    alignment: a fitting pair scores, a board and a vote passed over together
    score a little (so where two votes in a row carry the same yes count, the
    board stays in step with its own vote rather than sliding onto the
    other), and a board or a vote passed over alone scores nothing. Returns
    {board index: (vote index, fit)} for fits of 1 or 2; a pairing that is not
    the only best one is given a fit of 1, so it is never stored."""
    nb, nv = len(boards), len(votes)
    said = said or {}
    fit = [[0 if said.get((i, j)) is False else fits(boards[i][1], votes[j]) for j in range(nv)] for i in range(nb)]
    score = [[(f * 10 + 1 if f else 0.1) for f in row] for row in fit]
    after = [[0.0] * (nv + 1) for _ in range(nb + 1)]    # best score from here to the end
    for i in range(nb - 1, -1, -1):
        for j in range(nv - 1, -1, -1):
            after[i][j] = max(after[i + 1][j], after[i][j + 1], score[i][j] + after[i + 1][j + 1])
    before = [[0.0] * (nv + 1) for _ in range(nb + 1)]   # best score up to here
    for i in range(nb):
        for j in range(nv):
            before[i + 1][j + 1] = max(before[i][j + 1], before[i + 1][j], score[i][j] + before[i][j])
    total = after[0][0]
    # every pair that some best alignment uses: a board or a vote in two of
    # them could be either, so it is not told apart and drops to a fit of 1
    pairs = [(i, j) for i in range(nb) for j in range(nv)
             if fit[i][j] and abs(before[i][j] + score[i][j] + after[i + 1][j + 1] - total) < 1e-9]
    out, i, j = {}, 0, 0
    while i < nb and j < nv:
        if abs(after[i][j] - (score[i][j] + after[i + 1][j + 1])) < 1e-9:
            if fit[i][j]:
                sure = sum(1 for a, b in pairs if a == i or b == j) == 1
                out[i] = (j, fit[i][j] if sure else 1)
            i, j = i + 1, j + 1
        elif abs(after[i][j] - after[i + 1][j]) < 1e-9:
            i += 1
        else:
            j += 1
    return out


def near(board, vote):
    """True when a board one step short of its vote's printed totals can still
    be that vote: the acta counts a senator or two who pressed as it closed
    (81/004: 20 Sí and two not voted on the board, 21 of 22 in the acta), or
    one more or fewer present. The acta counts everyone in the room, and a
    senator there who never pressed shows no bar (in 2022 and 2023, 70 boards
    with the acta's own Sí count were one to four tiles short of its present),
    so up to QUIET fewer. Never more Sí than the acta, nor more No than it
    leaves room for."""
    c = counts(board)
    yes, present = vote[2], vote[3]
    if not present or yes > present:
        return False
    apart = present - (c["yes"] + c["no"] + c["no_vote"] + c["unread"])
    more = yes - c["yes"]
    return (-1 <= apart <= QUIET and 0 <= more <= min(2, c["no_vote"] + c["unread"] + max(apart, 0))
            and c["no"] <= present - yes)


def filling(boards):
    """Indexes of the boards caught while the vote was still open: within
    FILLING_S another board follows on which every vote cast here still
    stands and fewer are left to vote (13 September 2023: 28 such boards
    between 35 votes, and nothing after them could be paired)."""
    out = set()
    for i, (a, b) in enumerate(zip(boards, boards[1:])):
        ca, cb = counts(a[1]), counts(b[1])
        if (b[0] - a[0] <= FILLING_S
                and (ca["no_vote"] + ca["unread"] > cb["no_vote"] + cb["unread"]
                     # in 2022 a senator still to press shows no bar at all
                     or (b[0] - a[0] <= PRESS_S and ca["yes"] + ca["no"] < cb["yes"] + cb["no"]))
                and ca["yes"] + ca["no"] <= cb["yes"] + cb["no"]
                and all(x not in "GR" or y in (x, "?") for x, y in zip(a[1], b[1]))):
            out.add(i)
    return out


def pair(boards, votes, said=None):
    """{board index: (vote index, fit)}: match(), then beside(), with the
    boards still filling set aside unless one is surely its vote as it is.
    `said` (told()) bars the pairs the board's own header rules out, and
    by_bill() then places the boards it names. One number out of step is the
    slip, not the match, when the totals are exact and the boards on both
    sides are the votes on both sides (five boards of 2024 to
    2026, such as 02829 shown for 02819, or 02266 where the minutes print 0266)."""
    said = said or {}
    if said:
        plain = pair(boards, votes)
        said = {(i, j): yes for (i, j), yes in said.items()
                if yes or not all(plain.get(i + k) == (j + k, 2) and (not k or said.get((i + k, j + k)) is not False)
                                  for k in (-1, 0, 1))}
    first = match(boards, votes, said)
    skip = {i for i in filling(boards) if first.get(i, (0, 0))[1] != 2}
    keep = [i for i in range(len(boards)) if i not in skip]
    kept = [boards[i] for i in keep]
    says = {(k, j): said[(i, j)] for k, i in enumerate(keep) for j in range(len(votes)) if (i, j) in said}
    out = beside(kept, votes, match(kept, votes, says) if skip else first, says)
    if says:
        for _ in range(3):                    # a board placed by its number may settle the ones beside it
            was = dict(out)
            # a match nothing confirms gives way to a board that names its vote
            firm = {i: (j, f) for i, (j, f) in out.items()
                    if says.get((i, j)) or (f == 2 and not doubtful_match(kept, votes, i, j))}
            named = by_bill(kept, votes, firm, says)
            for i, (j, f) in sorted(out.items()):
                if i not in named and all((a < i) == (b < j) and b != j for a, (b, _) in named.items()):
                    named[i] = (j, f)
            out = beside(kept, votes, named, says)
            if out == was:
                break
    return {keep[i]: v for i, v in out.items()}


def by_bill(boards, votes, pairs, said):
    """`pairs` with the boards their header's initiative number settles: in
    the stretch between two placed boards, every vote still open that the
    number allows takes the one board that names it. As many boards as votes
    under one number go in order. The totals must still be the vote's, exactly
    or near()."""
    out = dict(pairs)
    placed = [(-1, -1)] + sorted((i, j) for i, (j, f) in pairs.items() if f in (2, NEAR)) + [(len(boards), len(votes))]
    for (i0, j0), (i1, j1) in zip(placed, placed[1:]):
        free = [i for i in range(i0 + 1, i1) if any(said.get((i, j)) for j in range(len(votes)))]
        open_ = {i: tuple(j for j in range(j0 + 1, j1) if said.get((i, j))) for i in free}
        for js in set(open_.values()):
            mine = [i for i in free if open_[i] == js]
            # no other board there may name one of these votes
            if not js or len(mine) != len(js) or any(set(js) & set(open_[i]) for i in free if i not in mine):
                continue
            fit = [fits(boards[i][1], votes[j]) for i, j in zip(mine, js)]
            if all(f == 2 or near(boards[i][1], votes[j]) for f, i, j in zip(fit, mine, js)):
                for f, i, j in zip(fit, mine, js):
                    out[i] = (j, 2 if f == 2 else NEAR)
    return out


def numbered(votes):
    """[index into `votes`, or None] for a stretch of votes in order, with a
    None for each number the acta skips or the parser lost (118/010 of 2022:
    its board was shown, so it must be counted). None when the numbers don't
    run on."""
    out = []
    for k, v in enumerate(votes):
        if not v[1].isdigit():
            return None
        if k:
            a = votes[k - 1]
            lost = int(v[1]) - (int(a[1]) if a[0] == v[0] else 0) - 1
            if lost < 0 or lost > 3:
                return None
            out += [None] * lost
        out.append(k)
    return out


def beside(boards, votes, pairs, said=None):
    """`pairs` with the boards their neighbours settle. Between two sure pairs
    (or the day's start or end) every vote number is accounted for. Every vote
    must take a board in order, an exact or a near() one, and there must be
    only one way to do it: with as many boards as votes there is, and with a
    board too many (a vote taken twice) there sometimes is, but then only an
    exact board is stored: of two boards for 89/006 (22 of 23) the near one
    had 21 Sí and the last one 23. An exact one gets a fit of 2, a near one
    NEAR."""
    out = dict(pairs)
    sure = [(-1, -1)] + sorted((i, j) for i, (j, f) in pairs.items() if f == 2) + [(len(boards), len(votes))]
    for (i0, j0), (i1, j1) in zip(sure, sure[1:]):
        m = i1 - i0 - 1
        if j1 - j0 < 2 or not m or (j0 < 0 and votes[0][1] != "001"):
            continue
        first = max(j0, 0)
        chain = numbered(votes[first:j1 + 1])
        if chain is None:
            continue
        chain = [None if k is None else first + k for k in chain]
        chain = chain[1 if j0 >= 0 else 0:len(chain) - (1 if j1 < len(votes) else 0)]
        n = len(chain)
        if m < n:
            continue
        ok = [[v is None or ((said or {}).get((i0 + 1 + i, v)) is not False and
                             (fits(boards[i0 + 1 + i][1], votes[v]) == 2 or near(boards[i0 + 1 + i][1], votes[v])))
               for v in chain] for i in range(m)]
        # the earliest and the latest board each vote can take: where the two
        # agree there is no other way
        early, i = [], 0
        for k in range(n):
            while i < m and not ok[i][k]:
                i += 1
            early.append(i)
            i += 1
        if early[-1] >= m:
            continue
        late, i = [0] * n, m - 1
        for k in range(n - 1, -1, -1):
            while not ok[i][k]:
                i -= 1
            late[k] = i
            i -= 1
        for k, v in enumerate(chain):
            if v is not None and early[k] == late[k]:
                b = i0 + 1 + early[k]
                exact = fits(boards[b][1], votes[v]) == 2
                if exact or m == n:
                    out[b] = (v, 2 if exact else NEAR)
    return out


# ---------------------------------------------------------------- maps

def load_maps(path=None):
    with open(path or MAPS, encoding="utf-8") as fh:
        return json.load(fh)


def save_maps(maps, path=None):
    with open(path or MAPS, "w", encoding="utf-8") as fh:
        fh.write(json.dumps(maps, ensure_ascii=False, indent=1) + "\n")


def period_of(maps, date):
    for p in maps["periods"]:
        if p["from"] <= date <= p["to"]:
            return p
    return None


def add_names(maps, path=None):
    """Put the portraits named by hand (data/do/senate-portrait-names.json)
    into the maps: a name belongs to a picture, so it lands on whichever
    portrait index holds that picture. That file is only ever edited by hand
    and the map file is rewritten by every run, so the two never collide.
    Returns the names added."""
    path = path or REFS
    if not os.path.exists(path):
        return 0
    with open(path, encoding="utf-8") as fh:
        refs = json.load(fh)["periods"]
    n = 0
    for p in maps["periods"]:
        ref = refs.get(p["name"]) or {}
        if ref.get("checked"):
            p["store"] = True
        known, named = p.setdefault("portraits", []), p.setdefault("tiles", {})
        for r in ref.get("portraits") or []:
            sc = sorted(((likeness(r["fp"], q), k) for k, q in enumerate(known)), reverse=True)
            if sc and sc[0][0] >= FP_SAME:
                k = sc[0][1]
            else:
                known.append(r["fp"])
                k = len(known) - 1
            if (named.get(str(k)) or {}).get("name") != r["name"]:
                named[str(k)] = {"name": r["name"], "confidence": r["confidence"], "how": r["how"]}
                n += 1
    return n


def load_reads(path=None):
    path = path or READS
    out = {}
    if os.path.isdir(path):
        for fn in sorted(os.listdir(path)):
            if fn.endswith(".json"):
                with open(os.path.join(path, fn), encoding="utf-8") as fh:
                    r = json.load(fh)
                out[r["date"]] = r
    return out


def known_positions(conn):
    """{(division key, member key): 'SI'|'NO'} the store holds by name from
    anything but a board. A row that rests on the press alone is marked by a
    second key, ("press", division key, member key)."""
    out = {}
    for key, mk, pos, label in conn.execute(
            "SELECT division_key, member_key, position, label FROM do_votes WHERE division_key LIKE 'sen/%'"):
        if "tablero" in (label or "") or pos not in ("SI", "NO", "NOT_YES"):
            continue
        out[(key, mk)] = "SI" if pos == "SI" else "NO"
        if "según la prensa" in label:
            out[("press", key, mk)] = True
    return out


def _mk(name):
    from src import do_senate_actas as sa
    return sa.member_key(name)


def day_conflicts(read, tilemap, rolled, known):
    """The mapped tiles that break the rules on one day: a live tile whose
    senator was on no roll call, or a colour against a vote the store holds
    by name."""
    from tools.do_senate_actas import division_key, senator_key
    bad = []
    for b in read["boards"]:
        if not b.get("vote") or b.get("fit") != 2:
            continue
        key = division_key(read["date"], b["acta"], b["vote"])
        for i, c in enumerate(b["tiles"]):
            name = (tilemap.get(str(i)) or {}).get("name")
            if not name or c not in LIVE:
                continue
            if rolled is not None and _mk(name) not in rolled:
                bad.append("tile %d (%s) live, not on the roll calls" % (i, name))
            k = known.get((key, senator_key(name)))
            if c in "GR" and k and (k == "SI") != (c == "G"):
                bad.append("tile %d (%s) %s, the store has %s on %s%s" % (
                    i, name, c, k, key, PRESS if known.get(("press", key, senator_key(name))) else ""))
    return sorted(set(bad))


def solve(period, days, known):
    """Name the period's unnamed tiles by elimination over the days read:
    `days` is [(read, rolled)]. A tile keeps the senators who were roll-called
    on every day it was live and whose stored votes agree with its colours;
    one left and live on three days or more: named. Returns the tiles named."""
    from tools.do_senate_actas import division_key, senator_key
    tilemap = period.setdefault("tiles", {})
    names = {}
    for _, rolled in days:
        for mk, n in (rolled or {}).items():
            names.setdefault(mk, n)
    named_now = []
    while True:
        taken = {_mk(v["name"]) for v in tilemap.values()}
        progress = False
        for i in range(len(period.get("portraits") or ()) or 32):
            if str(i) in tilemap:
                continue
            cands = {mk for mk in names if mk not in taken}
            live_days = 0
            for read, rolled in days:
                live = any(b["tiles"][i:i + 1] in tuple(LIVE) for b in read["boards"] if b.get("fit") == 2)
                if not live:
                    continue
                live_days += 1
                if rolled is not None:
                    cands &= set(rolled)
                for b in read["boards"]:
                    if b.get("fit") != 2 or b["tiles"][i:i + 1] not in ("G", "R"):
                        continue
                    key = division_key(read["date"], b["acta"], b["vote"])
                    for mk in list(cands):
                        k = known.get((key, "sen/" + mk.replace(" ", "-")))
                        if k and (k == "SI") != (b["tiles"][i] == "G"):
                            cands.discard(mk)
            if len(cands) == 1 and live_days >= MIN_CLEAN_DAYS:
                mk = cands.pop()
                tilemap[str(i)] = {"name": names[mk], "confidence": "medium",
                                   "how": "attendance and stored votes over %d sittings" % live_days}
                named_now.append(i)
                progress = True
        if not progress:
            return named_now


def verify(period, days, known):
    """(verified, clean dates, broken {date: [reasons]}, doubtful tiles).
    A tile that breaks the rules on more than one day in ten of those it was
    live is DOUBTFUL: it stores nothing and is left out of the day checks (29
    April 2025: tile 13, read as Tineo on 22 July, live while he is on no roll
    call). A day where a tile that is not doubtful breaks them stores nothing.
    A map is verified by three clean days, with no more than one in ten broken."""
    per_day, live, seated = {}, {}, {}
    for read, rolled in days:
        bad = day_conflicts(read, period.get("tiles") or {}, rolled, known)
        per_day[read["date"]] = bad
        seated[read["date"]] = len([x for x in read.get("seats") or () if x is not None]) == 32
        for i in range(len(period.get("portraits") or ()) or 32):
            if any(b["tiles"][i:i + 1] in tuple(LIVE) for b in read["boards"] if b.get("fit") == 2):
                live[i] = live.get(i, 0) + 1
    hits = {}
    for d, bad in per_day.items():
        for i in {int(re.match(r"tile (\d+)", x).group(1)) for x in bad}:
            hits[i] = hits.get(i, 0) + 1
    doubtful = sorted(i for i, n in hits.items() if n * 10 > live.get(i, 0))
    clean, broken = [], {}
    for d, bad in per_day.items():
        bad = [x for x in bad if int(re.match(r"tile (\d+)", x).group(1)) not in doubtful]
        # One senator the acta lists absent but the board shows voting (18 May
        # 2026, Taveras, two votes): the tiles are told by their portraits, so
        # it says nothing of the other 31. store_board reports that one and
        # stores no row for them.
        # The same for one senator the press alone places on the other side (8
        # February 2023, the Penal Code's first reading: the board's four No
        # are not Dionis Sánchez): the Senate's own board is the better
        # source, and store_board says so when it overwrites the press row.
        if len(bad) == 1 and bad[0].endswith(("live, not on the roll calls", PRESS)) and seated.get(d):
            bad = []
        if bad:
            broken[d] = bad
        else:
            clean.append(d)
    ok = len(clean) >= MIN_CLEAN_DAYS and len(broken) * 10 <= len(clean) + len(broken)
    return ok, clean, broken, doubtful


# ---------------------------------------------------------------- store

def hand_read(date, path=None):
    p = os.path.join(path or BOARDS, date + ".json")
    if not os.path.exists(p):
        return False
    with open(p, encoding="utf-8") as fh:
        return not json.load(fh).get("generated_by")


def clock(s):
    s = int(s)
    return "%d:%02d:%02d" % (s // 3600, s % 3600 // 60, s % 60)


def board_file(read, tilemap, drop=()):
    """The day's board file in the PR 956 form, from the read and the map;
    the tiles in `drop` (doubtful) are counted as unnamed."""
    from tools.do_senate_actas import division_key
    boards = {}
    for b in read["boards"]:
        if b.get("fit") not in (2, NEAR):
            continue
        # A board short of the acta's Sí count: its Sí are Sí, but who turned
        # afterwards is not on it, so its No and its blanks are not stored.
        short = b["fit"] == NEAR and b["acta_yes"] != counts(b.get("board") or b["tiles"])["yes"]
        c = counts(b.get("board") or b["tiles"])
        positions, no_vote, unread, undecided, unnamed = [], [], [], [], 0
        for i, ch in enumerate(b["tiles"]):
            t = None if i in drop else tilemap.get(str(i))
            if ch in LIVE + "?" and not t:
                unnamed += ch in LIVE
                continue
            if not t:
                continue
            if short and ch in "RY":
                undecided.append(t["name"])
            elif ch in "GR":
                positions.append({"name": t["name"], "position": "SI" if ch == "G" else "NO",
                                  "confidence": t.get("confidence", "medium")})
            elif ch == "Y":
                no_vote.append(t["name"])
            elif ch == "?":
                unread.append(t["name"])
        boards[division_key(read["date"], b["acta"], b["vote"])] = {
            "video_time": clock(b["t"]), "board_yes": c["yes"], "board_no": c["no"], "board_no_vote": c["no_vote"],
            "positions": positions, "no_vote": no_vote, "unread": unread, "unnamed_tiles": unnamed}
        if b["fit"] == NEAR:
            boards[division_key(read["date"], b["acta"], b["vote"])].update(
                {"near": True, "acta_yes": b["acta_yes"], "undecided": undecided})
        if b.get("unconfirmed"):
            boards[division_key(read["date"], b["acta"], b["vote"])]["unconfirmed"] = True
    for x in read.get("ruled_out") or ():
        b = dict(read["boards"][x["board"]], acta=x["acta"], vote=x["vote"], fit=2, unconfirmed=True)
        boards.update(board_file(dict(read, boards=[b], ruled_out=None), tilemap, drop)["boards"])
    return {"source": "https://www.youtube.com/watch?v=" + ",".join(read["videos"]), "date": read["date"],
            "read_on": read["read_on"], "generated_by": "tools/do_senate_boards.py",
            "method": "The Senate's electronic vote board read from the broadcast (tools/do_senate_boards.py); "
                      "tiles named from data/do/senate-tile-maps.json.",
            "boards": boards}


def gap(conn, today, detail):
    conn.execute("INSERT OR IGNORE INTO gaps (edition, feed, detail) VALUES (?,?,?)", (today, FEED, detail))


def doubtful_match(boards, votes, i, j, said=None):
    """True when board `i`, matched to vote `j`, could as well be the vote
    before or after it and nothing on the page says otherwise: a near board
    that fits a neighbour too, or an exact one whose totals a neighbour
    shares while the board on that side shows other senators. If one vote's
    board was never shown and another's was shown twice, every board between
    is one vote out. With that done on purpose to the stored sittings (15
    December 2026), the near ones held the wrong votes 70% of the time and
    these exact ones 8%, against 1 to 3% for the rest. Where the board's own
    header names this vote's initiative, a neighbour it rules out (told()) is
    no rival."""
    b, near_by = boards[i][1], [k for k in (j - 1, j + 1) if 0 <= k < len(votes)]
    if said and said.get((i, j)):
        near_by = [k for k in near_by if said.get((i, k)) is not False]
    exact = [k for k in near_by if fits(b, votes[k]) == 2]
    if fits(b, votes[j]) != 2:
        return bool(exact) or any(near(b, votes[k]) for k in near_by)
    return any(not 0 <= i + k - j < len(boards) or boards[i + k - j][1] != b for k in exact)


def rematch(conn, reads):
    """Match every read's boards to the votes the store holds NOW: an acta read
    again by a newer parser gains votes and corrects totals (11 December 2026,
    two boards had been matched to the vote before their own). Nothing is
    fetched. A vote whose match the boards' own initiative numbers undo goes
    into the read's `ruled_out`, so that what was stored from it is held back
    rather than left standing."""
    for d, r in reads.items():
        votes = day_votes(conn, d)[0]
        boards = [(b["t"], b.get("board") or b["tiles"]) for b in r["boards"]]
        r.pop("ruled_out", None)
        said = told(r, votes, vote_bills(conn, d)) if any(b.get("bill") for b in r["boards"]) else {}
        pairs = pair(boards, votes, said)
        if said:
            good = {j for j, f in pairs.values() if f in (2, NEAR)}
            lost = {(votes[j][0], votes[j][1]): i for i, (j, f) in pair(boards, votes).items()
                    if f in (2, NEAR) and j not in good}
            if lost:
                r["ruled_out"] = [{"acta": a, "vote": n, "board": i} for (a, n), i in sorted(lost.items())]
        for i, b in enumerate(r["boards"]):
            for k in ("acta", "vote", "fit", "acta_yes", "unconfirmed"):
                b.pop(k, None)
            if i in pairs:
                j, f = pairs[i]
                b.update({"acta": votes[j][0], "vote": votes[j][1], "fit": f})
                if f == NEAR:
                    b["acta_yes"] = votes[j][2]
                if f in (2, NEAR) and doubtful_match(boards, votes, i, j, said):
                    b["unconfirmed"] = True


def reseat(reads, period):
    """Fill the tiles a sitting's pictures did not identify (25 August to 22
    November 2023: five or six of 32, drawn between two crops) from the
    nearest fully named sittings before and after it. A neighbour speaks only
    when it seats the same senator as every tile this sitting did identify, at
    least SEATED of them; two that speak must agree. Returns the dates filled."""
    named = {int(k): v["name"] for k, v in (period.get("tiles") or {}).items()}
    days = [r for d, r in sorted(reads.items()) if period["from"] <= d <= period["to"] and r.get("seats")]
    full = [len({named[k] for k in r["seats"] if k in named}) == 32 for r in days]
    out = []
    for n, r in enumerate(days):
        if None not in r["seats"]:
            continue
        here = {i: named.get(k) for i, k in enumerate(r["seats"]) if k is not None}
        near_by = [next((days[i] for i in range(n - 1, -1, -1) if full[i]), None),
                   next((days[i] for i in range(n + 1, len(days)) if full[i]), None)]
        say = [x for x in near_by if x and len(here) >= SEATED
               and all(named[x["seats"][i]] == who for i, who in here.items())]
        if not say or len({tuple(named[k] for k in x["seats"]) for x in say}) != 1:
            continue
        r["seats"] = [say[0]["seats"][i] if k is None else k for i, k in enumerate(r["seats"])]
        r["seated_as"] = [x["date"] for x in say]
        seats = dict(enumerate(r["seats"]))
        for x in r["boards"]:
            x["tiles"] = by_portrait(x["board"], seats, len(period["portraits"]))
        out.append(r["date"])
    return out


def apply(conn, today, reads=None, maps=None, log=print, write=True):
    """Name tiles, check each day, write the board files of the clean days of
    verified maps and re-store their actas. Returns stats."""
    from tools import do_senate_actas as tool
    reads = load_reads() if reads is None else reads
    maps = load_maps() if maps is None else maps
    rematch(conn, reads)
    known = known_positions(conn)
    add_names(maps)
    stats = {"named": 0, "verified": [], "days_written": 0, "broken": 0}
    written = {}
    for p in maps["periods"]:
        reseat(reads, p)
        days = []
        for d, r in sorted(reads.items()):
            if p["from"] <= d <= p["to"]:
                days.append((r, day_votes(conn, d)[1]))
        if not days:
            continue
        stats["named"] += len(solve(p, days, known))
        ok, clean, broken, doubtful = verify(p, days, known)
        p["checked"] = {"days": len(days), "clean": len(clean), "broken": len(broken), "verified": ok,
                        "doubtful_tiles": doubtful}
        stats["broken"] += len(broken)
        stats.setdefault("doubtful", {})[p["name"]] = doubtful
        for i in doubtful:
            gap(conn, today, "vote board map %s: tile %d (%s) breaks the roll calls on more than one sitting in "
                             "ten; it stores nothing" % (p["name"], i, p["tiles"][str(i)]["name"]))
        for d, why in broken.items():
            gap(conn, today, "vote board %s: the tile map breaks (%s); nothing stored" % (d, "; ".join(why[:3])))
        if not ok:
            continue
        stats["verified"].append(p["name"])
        if not p.get("store"):
            log("do-senate-boards: map %s checks out over %d clean days; storing is off "
                "(senate-tile-maps.json, \"store\")" % (p["name"], len(clean)))
            continue
        for d in clean:
            if hand_read(d):
                continue
            written[d] = board_file(reads[d], p["tiles"], drop=set(doubtful))
    if write:
        save_maps(maps)
        for d, f in written.items():
            with open(os.path.join(BOARDS, d + ".json"), "w", encoding="utf-8") as fh:
                fh.write(json.dumps(f, ensure_ascii=False, indent=1) + "\n")
    stats["days_written"] = len(written)
    if written:
        boards = {k: v for d, f in written.items() for k, v in f["boards"].items()}
        tool.apply_boards(conn, today, tool.load_dissent(), boards=boards, log=log)
    return stats


# ---------------------------------------------------------------- run

def read_day(conn, today, date, videos, read_video_=read_video, download_=download, log=print, portraits=None):
    """Read one sitting day's videos and match its boards. Returns the read."""
    votes, _ = day_votes(conn, date)
    boards, lines = [], []
    for _, vid in videos:
        path = download_(vid)
        try:
            found = read_video_(path)
            boards += found
            lines += (bill_lines(path, [b[0] for b in found]) if read_video_ is read_video else []) or [""] * len(found)
        finally:
            if os.path.exists(path):
                os.remove(path)
    said = told({"boards": [{"bill": x} for x in lines]}, votes, vote_bills(conn, date)) if any(lines) else {}
    pairs = pair(boards, votes, said)
    prints = [b[2] for b in boards if len(b) > 2]
    seats = None
    if prints and portraits is not None:
        seats = seating(prints, portraits)
        # a board drawn narrower or wider: the known pictures, not new ones
        drifted = drift_seating(prints, portraits) if len(seats) < 32 and len(portraits) >= 32 else {}
        if drifted:
            seats = drifted
        else:
            learn(prints, portraits)
            seats = seating(prints, portraits)
        if len(seats) < 32:
            gap(conn, today, "vote board %s: %d of 32 tiles not identified by portrait" % (date, 32 - len(seats)))
    out = []
    for i, board in enumerate(boards):
        t, tl = board[0], board[1]
        # `tiles` is in portrait order, so a senator keeps one place whatever seat the board shows them in
        b = {"t": round(t, 1), "board": tl, "tiles": by_portrait(tl, seats, len(portraits)) if seats else tl}
        if lines[i]:
            b["bill"] = lines[i]
        if i in pairs:
            j, f = pairs[i]
            b.update({"acta": votes[j][0], "vote": votes[j][1], "fit": f})
            if f == NEAR:
                b["acta_yes"] = votes[j][2]
            if f == 1:
                if fits(tl, votes[j]) == 2:
                    gap(conn, today, "vote board %s acta %s vote %s: votes in a row share these totals and the "
                        "boards do not pair off, not stored" % (date, votes[j][0], votes[j][1]))
                else:
                    gap(conn, today, "vote board %s acta %s vote %s: %d live tiles, the acta %s present" % (
                        date, votes[j][0], votes[j][1], sum(c in LIVE for c in tl), votes[j][3]))
        out.append(b)
    if votes and not boards:
        gap(conn, today, "vote board %s: no board found in the video (%d acta votes)" % (date, len(votes)))
    loose = [b for b in out if not b.get("vote")]
    if loose:
        gap(conn, today, "vote board %s: %d board(s) match no acta vote (%s)" % (
            date, len(loose), ", ".join(clock(b["t"]) for b in loose[:6])))
    log("  %s: %d boards read, %d matched of %d acta votes" % (
        date, len(boards), sum(1 for b in out if b.get("fit") in (2, NEAR)), len(votes)))
    return {"date": date, "videos": [v for _, v in videos], "read_on": today, "reader": READER,
            "seats": [seats.get(i) for i in range(32)] if seats else None, "boards": out}


def run(conn, today, budget, max_days, lister=None, log=print, **kw):
    vids = channel_videos(lister)
    have = load_reads()
    maps = load_maps()
    add_names(maps)
    # a sitting in which an older reader saw no board, or none it could tell
    # the pictures of, is read again
    again = {d for d, r in have.items() if (not r["boards"] or not r.get("seats")) and r.get("reader", 1) < READER
             and d not in NO_BOARD and day_votes(conn, d)[0]}
    dates = [d for (d,) in conn.execute(
        "SELECT DISTINCT date FROM do_senate_actas WHERE date>=? AND parsed IS NOT NULL", (FIRST_DATE,))]
    todo = sorted((d for d in dates if d in vids and (d not in have or d in again)), reverse=True)
    stats = {"days": len(dates), "with_video": sum(d in vids for d in dates), "todo": len(todo), "read": 0,
             "boards": 0, "matched": 0}
    os.makedirs(READS, exist_ok=True)
    for d in todo[:max_days]:
        if budget.exhausted():
            log(budget.disclose("sitting days", stats["read"]))
            break
        try:
            p = period_of(maps, d)
            r = read_day(conn, today, d, vids[d], log=log,
                         portraits=p.setdefault("portraits", []) if p else None, **kw)
        except (OSError, subprocess.SubprocessError, ValueError) as e:
            gap(conn, today, "vote board %s: video not read (%s)" % (d, str(e)[:160]))
            if BOT_CHECK in str(e):
                # YouTube asks for proof of a person: stop, never work round it
                log("do-senate-boards: YouTube's bot check; stopping here, run again another day")
                break
            continue
        with open(os.path.join(READS, d + ".json"), "w", encoding="utf-8") as fh:
            fh.write(json.dumps(r, ensure_ascii=False, indent=1) + "\n")
        save_maps(maps)
        have[d] = r
        conn.commit()
        stats["read"] += 1
        stats["boards"] += len(r["boards"])
        stats["matched"] += sum(1 for b in r["boards"] if b.get("fit") == 2)
    stats["left"] = len(todo) - stats["read"]
    return stats


def counts_in_store(conn):
    return conn.execute("SELECT COUNT(*) FROM do_votes WHERE label LIKE '%tablero%'").fetchone()[0]


def main(argv=None):
    from src import db, do_store, drain
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--db", default=os.path.join(ROOT, "data", "parl-monitor.db"))
    ap.add_argument("--budget-seconds", type=float, default=drain.DEFAULT_S)
    ap.add_argument("--max-days", type=int, default=400)
    ap.add_argument("--apply-only", action="store_true")
    ap.add_argument("--date")
    args = ap.parse_args(argv)
    today = args.date or datetime.date.today().isoformat()
    conn = db.init_db(db.connect(args.db))
    do_store.ensure_schema(conn)
    before = counts_in_store(conn)
    stats = {"left": 0}
    if not args.apply_only:
        stats = run(conn, today, drain.Budget(args.budget_seconds), args.max_days)
        print("do-senate-boards: {days} sitting days since April 2022, {with_video} with a video; {read} read this "
              "run ({boards} boards, {matched} matched to acta votes); {left} left".format(**stats))
    ap_stats = apply(conn, today)
    conn.commit()
    after = counts_in_store(conn)
    gaps = conn.execute("SELECT COUNT(*) FROM gaps WHERE edition=? AND feed=?", (today, FEED)).fetchone()[0]
    conn.close()
    print("do-senate-boards: {named} tiles named; verified maps: {v}; {days_written} day(s) written; "
          "{broken} day(s) where the map breaks; board rows in the store {b} -> {a}; {g} gap(s)".format(
              v=", ".join(ap_stats["verified"]) or "none", b=before, a=after, g=gaps, **ap_stats))
    return GAPS_EXIT if stats.get("left") or gaps else 0


if __name__ == "__main__":
    sys.exit(main())
