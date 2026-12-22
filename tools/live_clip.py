"""Clip speeches from the live stream onto the staff site, as they happen.

    python3 tools/live_clip.py watch                  # today's flagged debate (config/debate_watch.yaml)
    python3 tools/live_clip.py watch --term "Assisted Dying" --area 2 --house Commons
    python3 tools/live_clip.py watch --event <parliamentlive guid> --area 2 --minutes 30
    python3 tools/live_clip.py watch --parliament ie --house dail --area 1 --note "..."   # the Dail live
    python3 tools/live_clip.py watch --parliament ie --wait   # today's Irish flags (config/live-clip.yaml ie.watches)
    python3 tools/live_clip.py serve                  # cut the clips staff ask for on the page or in Slack
    python3 tools/live_clip.py purge                  # delete fetched footage past keep_days

Chris, 28 November 2026: "live post parliamentary debates ... clip and post
speeches as soon as they happen"; 29 November: "a place where I can
automatically grab or download the video and share from there ... in the
debate packs section ... transcribe and score live as the debate is
happening". So the listener (src/livewatch.py) puts the sitting's state and
every clip on the staff site's Key debate today page (debate-packs/today.html,
partner_site/api/live.js) through the site's own Blob store
(tools/live_publish.mjs). No new keys, nothing posted by the monitor. The one
Slack piece (1 December 2026): `serve` also cuts clips asked for by tagging
James Bot in #campaigns-en-gb and answers in that thread (src/slack_clips.py).

On the Mini, jobs/live-clip.sh runs `watch` every sitting day and exits at
once when nothing is flagged for today. It never publishes the store. Without
LIVE_PUBLISH (the Blob helper the job sets up) the page files are written to
data/live/ only.
"""

from __future__ import annotations

import argparse
import datetime
import glob
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import livewatch as lw  # noqa: E402

LIVE = os.path.join(ROOT, "data", "live")
LOCK = threading.RLock()        # the sitting's state: listener and cutter share it
PUBLISH_EVERY_S = 30            # the page's state at most this often (and at once for a new clip)
_LONDON = None


def london():
    global _LONDON
    if _LONDON is None:
        from zoneinfo import ZoneInfo
        _LONDON = ZoneInfo("Europe/London")
    return _LONDON


def settings(cc="uk"):
    import yaml
    with open(os.path.join(ROOT, "config", "live-clip.yaml"), encoding="utf-8") as fh:
        return (yaml.safe_load(fh) or {}).get(cc) or {}


def tools():
    yt = shutil.which("yt-dlp") or os.path.expanduser("~/Library/Python/{0}.{1}/bin/yt-dlp".format(*sys.version_info[:2]))
    from src.ffmpegpick import find_ffmpeg
    return (yt if os.path.exists(yt) else None), find_ffmpeg()


def patterns_for(areas):
    from src import filter as filt
    tax = filt.load_taxonomy(os.path.join(ROOT, "config", "taxonomy.yaml"))
    areas = [a for a in areas if a and a != 11] or list(tax.terms)
    return [it[1] for a in areas for _t, items in sorted((tax.terms.get(a) or {}).items()) for it in items]


def store():
    """The store, READ-ONLY: this job never publishes it, and db.init_db could
    apply a migration that mini_run.sh would then fail as an unpublished change."""
    import sqlite3
    path = os.path.join(ROOT, "data", "parl-monitor.db")
    if not os.path.exists(path):
        return None
    return sqlite3.connect("file:%s?mode=ro" % path, uri=True, check_same_thread=False)


def members(conn, house):
    if conn is None:
        return []
    rows = conn.execute("SELECT id, name, party, seat, house FROM members WHERE house = ?", (house,)).fetchall()
    try:                                                   # X handles, where the Members API has one
        x = dict(conn.execute("SELECT member_id, value FROM member_contact WHERE kind = 'x'").fetchall())
    except Exception:                                       # noqa: BLE001
        x = {}
    return [{"id": r[0], "name": r[1], "party": r[2], "seat": r[3], "house": r[4], "x": x.get(r[0]) or ""}
            for r in rows]


def ie_members(conn, house):
    """The sitting TDs or Senators (ie_members), shaped like members(): the
    Oireachtas member code as the id, the constituency or panel as the seat,
    and the surname, which the Ceann Comhairle calls on its own ("Deputy
    McDonald"; src/livewatch.match_member keys it when no one shares it)."""
    if conn is None:
        return []
    try:
        rows = conn.execute("SELECT member_code, name, party, represents, last_name FROM ie_members "
                            "WHERE house = ? AND end_date IS NULL", (house,)).fetchall()
    except Exception:                                       # noqa: BLE001 - a store without the table
        return []
    return [{"id": r[0], "name": r[1], "party": r[2] or "", "seat": "", "constituency": r[3] or "",
             "house": house, "last": r[4] or "", "x": ""} for r in rows]


def people_for(conn, house):
    from src import oireachtas_tv as otv
    if otv.is_committee(house):                              # TDs and Senators both sit on a joint committee
        return ie_members(conn, "dail") + ie_members(conn, "seanad")
    return ie_members(conn, house) if house in ("dail", "seanad") else members(conn, house)


def ie_watches(day, cfg):
    """Today's Irish flags: config/live-clip.yaml ie.watches, [{date, house,
    area, note}]. The UK's config/debate_watch.yaml feeds the Hansard tasks,
    which know nothing of the Oireachtas, so Irish flags live here."""
    return [dict(w, house=(w.get("house") or "dail").lower()) for w in cfg.get("watches") or []
            if str(w.get("date")) == day]


def score_of(conn, member, area):
    """{placement, record}: the monitor's 5CA column on the area and the last vote."""
    if conn is None or not member or not area or member.get("house") in ("dail", "seanad"):
        return {}                                           # no Irish 5CA placements yet (src/ie_5ca: none signed)
    from src import livedebate
    out = {}
    try:
        row = conn.execute("SELECT placement FROM cgo_member_state WHERE member_id = ? AND area = ?",
                           (member["id"], area)).fetchone()
        out["placement"] = row[0] if row else ""
    except Exception:                                       # noqa: BLE001
        out["placement"] = ""
    try:
        out["record"] = lw.record_line(livedebate.last_vote_on_area(conn, member["id"], area))
    except Exception:                                       # noqa: BLE001
        out["record"] = ""
    return out


# -- the site -------------------------------------------------------------------------

def publish(local, pathname, ctype):
    """Put one file into the site's Blob store. -> True when it went."""
    helper = os.environ.get("LIVE_PUBLISH")
    if not helper:
        return False
    out = subprocess.run(["node", helper, "put", local, pathname, ctype], capture_output=True, text=True,
                         timeout=300, stdin=subprocess.DEVNULL)
    if out.returncode:
        print("  site: %s not sent: %s" % (pathname, (out.stderr or out.stdout).strip()[-200:]))
        return False
    return True


CATALOGUE = os.path.join(LIVE, "clips.json")


def catalogue(entry):
    """Add a clip to the catalogue (src/livewatch.py, "the clips catalogue") and publish it: live/clips.json, read
    by the Clips page. Never stops a cut."""
    if not entry:
        return
    try:
        with LOCK:
            have = json.load(open(CATALOGUE, encoding="utf-8")) if os.path.exists(CATALOGUE) else {"clips": []}
            have["clips"] = lw.catalogue_add(have.get("clips") or [], entry)
            os.makedirs(LIVE, exist_ok=True)
            with open(CATALOGUE + ".tmp", "w", encoding="utf-8") as fh:
                json.dump(have, fh, ensure_ascii=False)
            os.replace(CATALOGUE + ".tmp", CATALOGUE)
        publish(CATALOGUE, "live/clips.json", "application/json")
    except Exception as exc:                                # noqa: BLE001
        print("  catalogue: %s" % exc)


def run(cmd, timeout=900):
    out = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, stdin=subprocess.DEVNULL)
    if out.returncode:
        raise RuntimeError((out.stderr or out.stdout).strip()[-300:])
    return out


def fetch_span(yt, ff, manifest, start, end, out_path, height, guid=None, event_start=None, honoured=None):
    """A stretch of a sitting between two wall-clock times, as an mp4.

    The live stream honours start/end on its manifest and is copied segment
    by segment. An archive recording ignores them and returns the whole
    sitting (3 December 2026: 1,938 fragments, 2.8 GB, for a 90-second ask,
    so the fetch ran out of time), so with the event's guid and start the
    span is cut by offset instead, from the recording's own segments muxed on
    their timestamps (src/hlsfetch.cut_window). Not yt-dlp's --download-sections:
    that put the sound up to a segment (5.76 s) behind the picture."""
    from src import debatepack as dp
    cmd = [yt, "--no-warnings", "-f", dp.format_selector(height), "--merge-output-format", "mp4",
           "--ffmpeg-location", ff, "-o", out_path]
    if guid and event_start:
        if honoured is None:
            honoured = dp.window_is_honoured(manifest, start, end)
        if not honoured:
            from src import hlsfetch
            return hlsfetch.cut_window(manifest, (start - event_start).total_seconds(),
                                       (end - event_start).total_seconds(), out_path, ff, height=height)
    run(cmd + [dp.window_url(manifest, start, end)], timeout=600)
    return out_path


_VT = {}


def has_videotoolbox(ff):
    """Does this ffmpeg have the Mac's hardware H.264 encoder?"""
    if ff not in _VT:
        try:
            out = subprocess.run([ff, "-hide_banner", "-encoders"], capture_output=True, text=True, timeout=30,
                                 stdin=subprocess.DEVNULL).stdout
            _VT[ff] = "h264_videotoolbox" in out
        except Exception:                                   # noqa: BLE001
            _VT[ff] = False
    return _VT[ff]


def _esc(path):
    """A path for a filter option written inside single quotes (ass='...'):
    backslash and colon escaped for the option parser; a single quote closes
    the quoting, is passed escaped twice (graph, then option), and reopens it.
    Spaces and commas are safe inside the quotes."""
    return path.replace("\\", "\\\\").replace(":", "\\:").replace("'", "'\\\\\\''")


def credit_text(template, clip):
    """The burned-in credit, with the sitting's House and date where the template asks for them
    (config/live-clip.yaml ie.credit; the PSI licence 4.1(3) asks for the date, and the narrow
    shapes crop out the broadcaster's own dated logo)."""
    if not template:
        return ""
    when = clip.get("start")
    year = str(datetime.datetime.now(london()).year)
    if clip.get("date"):                                    # a clip from a sent file: the record's own date
        got = datetime.date.fromisoformat(clip["date"])
        day, year = got.strftime("%-d %B %Y"), str(got.year)
    elif clip.get("from_file"):                             # a sent file's times are into the file, not a clock
        day = ""
    else:
        day = datetime.datetime.fromtimestamp(when, tz=london()).strftime("%-d %B %Y") if when else ""
    text = (template.replace("{date}", day).replace("{house}", clip.get("house_name") or "")
            .replace("{year}", year))
    return re.sub(r"\s*,\s*(?=[,.])|^\s*,\s*", "", re.sub(r"\s+", " ", text)).strip()


MARK_MARGIN = (40, 110)      # a kept source mark: from the right edge, and below the credit line


def _closing(card, k, frame):
    """Filter lines closing shape `k` ([c k] video, [a k] sound, [e k] the card's picture) with the end card,
    sound silent: [v k] and [o k]. A brand card is its mark on its colour; a chamber's card is its own image
    for the shape, fitted and padded with the card's colour (Scotland's 4:5 takes its square card)."""
    cw, ch = frame
    colour = card["colour"].lstrip("#")
    if "images" in card:
        lines = ["[e%s]scale=%d:%d:force_original_aspect_ratio=decrease,pad=%d:%d:(ow-iw)/2:(oh-ih)/2:color=0x%s,"
                 "fps=25,format=yuv420p,setsar=1,fade=t=in:st=0:d=0.25[ec%s]" % (k, cw, ch, cw, ch, colour, k)]
    else:
        lines = ["color=c=0x%s:s=%dx%d:r=25:d=%.2f,format=yuv420p[bg%s]" % (colour, cw, ch, card["seconds"], k),
                 "[e%s]scale=%d:-1[em%s]" % (k, int(cw * card["width"]) // 2 * 2, k),
                 "[bg%s][em%s]overlay=(W-w)/2:(H-h)/2:shortest=1,fade=t=in:st=0:d=0.25,format=yuv420p,setsar=1[ec%s]"
                 % (k, k, k)]
    return lines + ["[a%s]aresample=48000,aformat=channel_layouts=stereo[ar%s]" % (k, k),
                    "anullsrc=r=48000:cl=stereo,atrim=0:%.2f[az%s]" % (card["seconds"], k),
                    "[c%s][ar%s][ec%s][az%s]concat=n=2:v=1:a=1[v%s][o%s]" % (k, k, k, k, k, k)]


def render(folder, clip, member, cfg, ff, transcript, chunks, fetch=None, log=print, source=None, framing=None):
    """Cut one clip in every format in ONE ffmpeg pass, from the sitting the
    Mini has already recorded (Chris, 29 November 2026: "All social cuts with
    logos must be available minutes after a speech has been made"). The
    captions are timed on the live transcript's own words, so nothing is
    transcribed twice. Only when the recording has a hole is the span fetched
    again from Parliament (`fetch(start, end, path)`).
    -> {raw, landscape, vertical, square, portrait, srt, seconds, framing}, or None. `framing` there is the
    face check's note, "" when every speaker is centred; the argument is the check's own, for cutting again."""
    from src import socialcut as sc, speechcut
    from src import country_clips as cclips
    cid = clip["id"]
    wdir, final = os.path.join(folder, "windows"), os.path.join(folder, "final")
    os.makedirs(wdir, exist_ok=True)
    os.makedirs(final, exist_ok=True)
    if clip.get("first_i") is not None and clip.get("last_i") is not None:
        start, end = sc.cut_bounds(transcript, clip["first_i"], clip["last_i"])
    else:
        start, end = clip["start"], clip["end"]                 # a custom clip: exactly as asked
    dur = round(end - start, 3)
    source_arg = source
    plan = None if source else lw.concat_plan(chunks, start, end)
    if source:
        # a whole file of our own (a video attached in Slack, src/file_clips.py): (path, time of its start)
        source_file, offset = source[0], start - source[1]
        source = ["-i", source_file]
    elif plan:
        parts, offset = plan
        # The listener's half-minute chunks joined with the concat FILTER, each kept to its own
        # length on both streams. Not the concat demuxer: on flash-and-beep chunks it put the
        # sound 10 ms later at every join, 0.4 s by the end of a 20-minute clip (3 December 2026).
        joined = os.path.join(wdir, cid + "-chunks.mp4")
        run(sc.join_command(ff, [path for path, _keep in parts], joined,
                            lw.encoder(has_videotoolbox(ff), "landscape"),
                            ends=[keep for _path, keep in parts]), timeout=900)
        source, source_file = ["-i", joined], joined
    elif fetch:
        log("  %s: not all recorded here; fetching it from Parliament" % cid)
        window = os.path.join(wdir, cid + "-window.mp4")
        a = datetime.datetime.fromtimestamp(start - lw.CUT_MARGIN_S, tz=datetime.timezone.utc)
        b = datetime.datetime.fromtimestamp(end + lw.CUT_MARGIN_S, tz=datetime.timezone.utc)
        fetch(a, b, window)
        source, source_file, offset = ["-i", window], window, lw.CUT_MARGIN_S
    else:
        return None
    # the cut starts on a frame of the source, or the sound comes out up to 60 ms early (src/avsync.py)
    from src import avsync
    offset = avsync.on_frame(ff, source_file, offset)
    heard = [(w, x - start, y - start) for w, x, y in transcript if x >= start - 0.05 and y <= end + 0.6]
    name = (member or {}).get("name") or ""
    party = (member or {}).get("party") or ""
    passage = clip["passage"]
    house_style = (cfg.get("edits") or "trim-only") == "full"
    # `crop: false` (config/clip-sources.yaml): the source's own mark must stay on screen (Brazil's Câmara:
    # "A remoção da marca d'água é vedada"), so every shape keeps the whole picture, letterboxed, and our
    # logo stays off the landscape picture where it could cover theirs. Captions, plate and credit as usual.
    keep_picture = cfg.get("crop") is False
    # A clean clip, by request only (Chris, 3 December 2026: "If requested also make it so it can pass on
    # clean clips with no logo etc. but that is by request not default"): the house shapes' framing with
    # no logo, name plate or captions. A source credit the licence asks for (Ireland's watermark,
    # config/live-clip.yaml) stays.
    clean = bool(clip.get("clean"))
    panel = (cfg.get("layout") or "") == "panel"           # Ireland: picture above their straps, our panel below
    credit = credit_text(cfg.get("credit") or "", clip)
    stem = os.path.join(final, cid)
    fontsdir = os.path.join(wdir, "fonts")
    # the clip's brand (config/clip-sources.yaml `brand`; "in CitizenGO style" asks for ours): its logo,
    # name plate colours and end card. HazteOir's videos carry no mark on the picture and close on a card.
    brand = sc.BRANDS.get(cfg.get("brand") or "citizengo") or sc.BRANDS["citizengo"]
    logo = (os.path.abspath(brand["logo"]) if brand["logo"] and house_style and not clean and cfg.get("logo", True)
            and os.path.exists(brand["logo"]) else None)
    card = brand["end_card"] if house_style and not clean and brand["end_card"] else None
    if card and not os.path.exists(card["logo"]):
        card = None
    # the chamber's own end card, one image a shape (config/clip-sources.yaml `end_card`: the Scottish
    # Parliament's terms require it), over the brand's: on every shape but raw, trim-only or not
    own_card = cfg.get("end_card") if isinstance(cfg.get("end_card"), dict) and not clean else None
    if own_card and all(os.path.exists(v) for v in own_card["images"].values()):
        card = own_card
    elif own_card:
        log("  %s: the chamber's end card images are missing; none added" % cid)
    if house_style:
        sc.copy_fonts(fontsdir)
    keys = [f[0] for f in lw.FORMATS]
    social = [k for k in keys if k != "raw"]
    # black borders burned into the source (letterboxed or pillarboxed footage) come off first, so every
    # shape is filled by picture (Chris, 4 December 2026: "it has black bars")
    unbox = lw.borders(ff, source_file, offset + min(5.0, dur / 4.0), min(20.0, max(2.0, dur)))
    if unbox:
        log("  %s: black borders in the source; cropping them off (%s)" % (cid, unbox))
    picture = ("%sscale=1920:1080:force_original_aspect_ratio=decrease:flags=lanczos,"
               "pad=1920:1080:(ow-iw)/2:(oh-ih)/2" % (unbox + "," if unbox else ""))
    base = "[0:v]" + picture + ",fps=25,format=yuv420p"
    # every cropped shape keeps the speaker in its centre, shot by shot (Chris, 5 December 2026: "We should
    # always ensure the speaker is centre"; src/speakercrop.py); a shot with no clear speaker, or
    # whose crop fails the check after the render, shows the whole picture over a blurred copy of itself
    from src import speakercrop
    filled = [k for k in keys if k not in ("raw", "landscape")] if not keep_picture else []
    look = lambda closer=False: speakercrop.look(                                          # noqa: E731
        ff, ["-ss", "%.3f" % offset, "-t", "%.3f" % dur] + source, picture, log=log, closer=closer)
    framing = framing or {"shots": look() if filled else [], "bad": {}, "closer": False}
    shots, bad = framing["shots"], framing["bad"]
    track = speakercrop.segments(shots or [])
    whole = {k: speakercrop.windows(shots, bad.get(k, ())) for k in filled}
    # `keep_mark: [x, y, w, h]` (config/clip-sources.yaml, on the 1920x1080 picture): a mark the source's
    # terms say must stay on screen, which the narrow shapes' centre crop would cut off (Mexico's Canal del
    # Congreso: "respetando el logotipo del Canal"). It is copied, unaltered, into the top right of each
    # narrow shape; the landscape shape shows the whole picture, mark included.
    # `blur: [[x, y, w, h], ...]` (clip-sources.yaml): the source's own burned-in graphics, blurred like
    # Ireland's (Murcia's live subtitles would sit under our captions)
    blurred = (cfg.get("layout") or "") == "blur" or bool(cfg.get("blur"))
    mark = (cfg.get("keep_mark") if house_style and not keep_picture and not clean and not blurred else None)
    narrow = [k for k in keys if k not in ("raw", "landscape")] if mark else []
    if blurred and house_style:
        # Ireland: their burned-in graphics blurred in every social shape; raw stays as broadcast
        regions = [tuple(int(v) for v in r) for r in cfg["blur"]] if cfg.get("blur") else (
            lw.ie_graphics(clip.get("house_name")))
        graph = [base + ",split=2[sraw][pre]",
                 "[pre]%s,split=%d%s" % (lw.graphics_blur(regions), len(social), "".join("[s%s]" % k for k in social))]
    else:
        graph = [base + ",split=%d%s" % (len(keys) + bool(narrow), "".join("[s%s]" % k for k in keys)
                                          + ("[smark]" if narrow else ""))]
    if narrow:
        graph.append("[smark]crop=%d:%d:%d:%d,split=%d%s" % (tuple(int(v) for v in mark[2:4] + mark[0:2])
                                                             + (len(narrow), "".join("[m%s]" % k for k in narrow))))
    logo_shapes = [k for k in social if not (keep_picture and k == "landscape")]
    if logo:
        graph.append("[1:v]split=%d%s" % (len(logo_shapes), "".join("[l%s]" % k for k in logo_shapes)))
    items = {}
    for k in social:
        if house_style:
            frame, _crop, pos, size, chars, words_per, (px, py), logo_w = lw.HOUSE[k]
            if panel and k == "landscape":
                pos = lw.PANEL_LANDSCAPE_CAPTION                # above their strap, picture as broadcast
            shape = lw.panel_filter(k, track) if panel and k != "landscape" else lw.frame_filter(k, track)
            if k in filled and not panel:
                shape = speakercrop.with_whole(shape, frame[0], frame[1], whole[k], "o" + k)
            if keep_picture:            # the whole broadcast picture, over a blurred copy of itself, never on
                # black (7 December 2026, the mock-up review: "black bars" on the Câmara's 4:5)
                shape = (lw.letterbox(frame[0], frame[1]) if k == "landscape"
                         else speakercrop.wide_fill(frame[0], frame[1], "w" + k))
            item = cclips.caption_item(name, party, dur, heard, passage, chars, words_per)
            items[k] = item
            if clean and not credit:
                graph.append("[s%s]%s,format=yuv420p[v%s]" % (k, shape, k))
                continue
            ass = sc.ass_document([] if clean else [item], sc.FONT, frame, pos, size, py, px,
                                  plate=not (panel and k == "landscape"), plate_colours=brand["plate"])
            ass_path = "%s-%s.ass" % (os.path.join(wdir, cid), k)
            with open(ass_path, "w", encoding="utf-8") as fh:
                fh.write(cclips.with_credit(ass, credit, dur, 34 if frame[1] > frame[0] else 30, frame[0]))
            chain = "[s%s]%s" % (k, shape)
            if k in narrow:
                chain += "[g%s];[g%s][m%s]overlay=%d:%d" % (k, k, k, frame[0] - int(mark[2]) - MARK_MARGIN[0],
                                                            MARK_MARGIN[1])
            if logo and not (keep_picture and k == "landscape"):
                graph.append("[l%s]scale=%d:-1[lg%s]" % (k, logo_w, k))
                at = lw.PANEL_LANDSCAPE_LOGO_AT if panel and k == "landscape" else lw.LOGO_AT
                chain += "[f%s];[f%s][lg%s]overlay=%d:%d" % (k, k, k, at[0], at[1])
            graph.append(chain + ",ass='%s':fontsdir='%s',format=yuv420p%s[%s%s]"
                         % (_esc(ass_path), _esc(fontsdir), ",setsar=1" if card else "", "c" if card else "v", k))
            if card:
                graph += _closing(card, k, frame)
        else:
            w, h = [f for f in lw.FORMATS if f[0] == k][0][3:5]
            # every shape filled with picture, centre-cropped (Chris, 5 December 2026: "Holyrood isn't cropping
            # correctly"), unless the chamber's terms keep a mark on screen or his rule says as broadcast
            # (`crop: false`: Australia, the Câmara's watermark, the Sénat's logo): then letterboxed
            fit = lw.frame_filter(k, track) if keep_picture is False and k != "landscape" else lw.letterbox(w, h)
            if k != "landscape" and keep_picture:                    # whole picture over its own blur, not black
                fit = speakercrop.wide_fill(w, h, "w" + k)
            elif k in filled and keep_picture is False:
                fit = speakercrop.with_whole(fit, w, h, whole[k], "o" + k)
            if not cfg.get("trim_captions"):
                graph.append("[s%s]%s[v%s]" % (k, fit, k))
                continue
            # trim-only with captions (config/clip-sources.yaml `edits: trim-only`, France's rule): the whole
            # picture letterboxed, the passage's captions and the credit, nothing else: no logo, no name plate
            sc.copy_fonts(fontsdir)
            frame, _crop, pos, size, chars, words_per, (px, py), _logo_w = lw.HOUSE[k]
            item = cclips.caption_item("", "", dur, heard, passage, chars, words_per)
            items[k] = item
            ass = sc.ass_document([] if clean else [item], sc.FONT, frame, pos, size, py, px, plate=False)
            ass_path = "%s-%s.ass" % (os.path.join(wdir, cid), k)
            with open(ass_path, "w", encoding="utf-8") as fh:
                fh.write(cclips.with_credit(ass, credit, dur, 34 if frame[1] > frame[0] else 30, frame[0]))
            graph.append("[s%s]%s,ass='%s':fontsdir='%s',format=yuv420p%s[%s%s]"
                         % (k, fit, _esc(ass_path), _esc(fontsdir), ",setsar=1" if card else "",
                            "c" if card else "v", k))
            if card:
                graph += _closing(card, k, frame)
    graph.append("[sraw]null[vraw]")
    carded = [k for k in social if card and k in items and not (clean and not credit)]
    if carded:
        n = len(carded)
        first = 1 + bool(logo)
        if "images" in card:
            graph += ["[%d:v]null[e%s]" % (first + i, k) for i, k in enumerate(carded)]
        else:
            graph.append("[%d:v]split=%d%s" % (first, n, "".join("[e%s]" % k for k in carded)))
        graph.append("[0:a]asplit=%d%s" % (n + 1, "".join("[a%s]" % k for k in carded) + "[araw]"))
    vt = has_videotoolbox(ff)
    cmd = [ff, "-y", "-loglevel", "error", "-ss", "%.3f" % offset, "-t", "%.3f" % dur] + source
    if logo:
        cmd += ["-i", logo]
    if carded:
        for img in ([card["images"][k] for k in carded] if "images" in card else [card["logo"]]):
            cmd += ["-loop", "1", "-t", "%.2f" % card["seconds"], "-i", os.path.abspath(img)]
    cmd += ["-filter_complex", ";".join(graph)]
    outs = {}
    for k in keys:
        out = "%s-%s.mp4" % (stem, k)
        audio = "[o%s]" % k if k in carded else "[araw]" if carded and k == "raw" else "0:a?"
        cmd += ["-map", "[v%s]" % k, "-map", audio] + lw.encoder(vt, k) + [
            "-c:a", "aac", "-b:a", "160k", "-ar", "48000", "-ac", "2", "-movflags", "+faststart", out]
        outs[k] = out
    run(cmd, timeout=max(600, int(dur * 6)))
    # the A/V check (Chris, 5 December 2026: "voice and mouth are also off"): every file's sound and picture
    # start together, or the file is evened, their relation kept (src/avsync.even_starts; over 40 ms)
    for k in keys:
        try:
            avsync.even_starts(ff, outs[k], log=log)
        except Exception as e:                              # noqa: BLE001 - the clip as cut, said in the log
            log("  %s: A/V check on %s failed (%s)" % (cid, k, e))
    # the face check (src/speakercrop.py): the speaker centred at the start, middle and end of every shot, in
    # every cropped shape; else a closer look and a new crop, then the whole picture for the shots that still fail
    said = ""
    if filled:
        ran = shots is not None
        if shots and not framing.get("final"):
            off = {}
            for k in filled:
                got = speakercrop.check(ff, outs[k], shots, (lw.HOUSE[k][1] or 1920) / 1920.0, log=log)
                ran = ran and got is not None
                if got:
                    off[k] = got
            again = None
            if off and not framing["closer"]:
                closer = look(closer=True)
                again = {"shots": closer, "bad": {}, "closer": True} if closer else None
            if off and not panel and not again:
                again = {"shots": shots, "bad": off, "closer": True, "final": True}
            if again:
                log("  %s: the speaker is off centre in %s; cutting it again%s" % (
                    cid, ", ".join(off), " with the whole picture there" if again.get("final") else ", looking closer"))
                return render(folder, clip, member, cfg, ff, transcript, chunks, fetch=fetch, log=log,
                              source=source_arg, framing=again)
            bad = off
        said = speakercrop.note(shots if ran else None, set().union(*bad.values()) if bad else (), fixed=not panel)
        if said:
            log("  %s: %s" % (cid, said))
    if not items:
        items["landscape"] = cclips.caption_item(name, party, dur, heard, passage, speechcut.CAPTION_MAX_CHARS,
                                                 speechcut.CAPTION_MAX_WORDS)
    with open(stem + ".srt", "w", encoding="utf-8") as fh:
        fh.write(speechcut.srt(items["landscape"]))
    outs["srt"] = stem + ".srt"
    outs["seconds"] = round(dur, 1)
    outs["framing"] = said
    return outs


def _duration(ff, path):
    """Seconds of a media file (ffmpeg's own report; no ffprobe needed)."""
    out = subprocess.run([ff, "-i", path], capture_output=True, text=True, stdin=subprocess.DEVNULL).stderr
    m = re.search(r"Duration: (\d+):(\d+):([\d.]+)", out or "")
    return int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3)) if m else 0.0


# -- watch -------------------------------------------------------------------------------

def todays_watches(day):
    from src import debatewatch
    return debatewatch.for_day(debatewatch.load(), day)


def find_event(day, house, venue):
    from src import debatepack as dp
    guid = None
    try:
        guid = dp.pick_event(dp.search_events(day, house), venue)
    except Exception as exc:                                # noqa: BLE001
        print("parliamentlive.tv search unavailable (%s)" % exc)
    if not guid:
        try:
            with urllib.request.urlopen(urllib.request.Request("https://parliamentlive.tv/" + house, headers={
                    "User-Agent": "Mozilla/5.0"}), timeout=30) as resp:
                guid = dp.pick_event(dp.todays_events(resp.read().decode("utf-8", "replace")), venue)
        except Exception as exc:                            # noqa: BLE001
            print("parliamentlive.tv listing unavailable (%s)" % exc)
    return guid


def publish_index(day, sitting):
    """live/<date>/index.json: the sittings followed today, this one added."""
    path = os.path.join(LIVE, "index-%s.json" % day)
    have = json.load(open(path)) if os.path.exists(path) else {"sittings": []}
    if sitting not in have["sittings"]:
        have["sittings"].append(sitting)
    with open(path, "w") as fh:
        json.dump(have, fh)
    publish(path, "live/%s/index.json" % day, "application/json")


def watch(args):
    from src import debatepack as dp, alignclip
    from src import oireachtas_tv as otv
    ie = (getattr(args, "parliament", None) or "uk") == "ie"
    cfg = settings("ie" if ie else "uk")
    now = datetime.datetime.now(london())
    day = args.date or now.date().isoformat()
    house_arg = (args.house or "").lower() if ie else args.house
    if args.term or args.event or (ie and house_arg in otv.HOUSES):
        targets = [{"term": args.term or "", "house": house_arg if ie else args.house, "area": args.area,
                    "note": args.note or args.term or ""}]
    else:
        targets = ie_watches(day, cfg) if ie else todays_watches(day)
    if not targets:
        print("no live watch for %s: nothing flagged in %s" % (
            day, "config/live-clip.yaml ie.watches" if ie else "config/debate_watch.yaml"))
        return 0
    target = targets[0]
    yt, ff = tools()
    if not (yt and ff):
        raise SystemExit("needs yt-dlp and ffmpeg (tools/macmini_setup.sh step 3)")
    until = cfg.get("until") or "23:00"
    plain = (cfg.get("posts") or "") == "plain"            # Ireland: a plain report (the licence's balance)
    credit_line = " ".join((cfg.get("post_credit") or "").split())
    if ie:
        # The Dáil or Seanad on Oireachtas TV (src/oireachtas_tv.py). The live
        # stream is always up; its "now on" feed says when the House sits.
        house = target.get("house") if target.get("house") in otv.HOUSES else "dail"
        venue = otv.HOUSES[house]
        while args.wait and otv.on_air(house) is False and datetime.datetime.now(london()).strftime("%H:%M") < until:
            time.sleep(300)
        if args.wait and otv.on_air(house) is False:
            print("%s did not sit on Oireachtas TV before %s (%s)" % (venue, until, day))
            return 0
        manifest, event_start = otv.live_manifest(house), None
        from src import robots_guard
        why = robots_guard.probe_refusal(manifest, otv.FEED)
        if why:
            raise SystemExit("Oireachtas TV refused: %s" % why)
        guid = "ie-%s-%s" % (house, day)
        sitting = "ie-" + house

        def link_at(epoch):
            return otv.post_link(house, epoch)
        opener_link = otv.LIVE_PAGE.format(house)
    else:
        if args.house not in (None, "Commons", "Lords"):
            raise SystemExit("--house is Commons or Lords (dail or seanad with --parliament ie)")
        house = target.get("house") or "Commons"
        venue = args.venue or ("House of Lords" if house == "Lords" else "House of Commons")
        guid = args.event or find_event(day, house, venue)
        while not guid and args.wait and datetime.datetime.now(london()).strftime("%H:%M") < until:
            time.sleep(300)                                 # the job starts before the House sits
            guid = find_event(day, house, venue)
        if not guid:
            print("no %s sitting live on parliamentlive.tv yet for %s" % (venue, day))
            return 0
        guid = dp.event_guid(guid) or guid
        manifest, event_start = dp.manifest_for(guid, yt)
        sitting = guid[:8]

        def link_at(epoch):
            return dp.offset_link(guid, datetime.datetime.fromtimestamp(epoch, tz=datetime.timezone.utc),
                                  event_start)
        opener_link = "https://parliamentlive.tv/Event/Index/" + guid
    folder = os.path.join(LIVE, "%s-%s" % (day, sitting))
    os.makedirs(os.path.join(folder, "chunks"), exist_ok=True)
    state_path = os.path.join(folder, "state.json")
    state = lw.load_state(state_path)
    meta = {"sitting": sitting, "event": guid, "stream": manifest, "house": house, "venue": venue, "area": target.get("area"),
            "parliament": "ie" if ie else "uk", "watch_link": opener_link if ie else "",
            "title": target.get("note") or target.get("term") or "",
            "event_start": event_start.isoformat().replace("+00:00", "Z") if event_start else None}
    meta["opener"] = lw.thread_opener(meta["title"], house, opener_link)
    state.update(meta, date=day, manifest=manifest)
    lw.save_state(state_path, state)
    publish_index(day, sitting)
    conn = store()
    people = people_for(conn, house)
    pats = patterns_for([target.get("area")] if target.get("area") else [])
    model = cfg.get("whisper_model") or "small.en"
    hh, mm = until.split(":")
    stop = now.replace(hour=int(hh), minute=int(mm), second=0, microsecond=0)
    if args.minutes:
        stop = min(stop, now + datetime.timedelta(minutes=args.minutes))
    idle_limit = float(cfg.get("idle_minutes") or 12) * 60
    words_path = os.path.join(folder, "words.json")
    transcript = [tuple(w) for w in json.load(open(words_path))] if os.path.exists(words_path) else []
    last_end = datetime.datetime.fromtimestamp(state["listened_to"], tz=datetime.timezone.utc) \
        if state.get("listened_to") else None
    scores = {}
    page = {"turns": [], "sent": 0.0, "status": "live"}

    def score(member):
        if member and member["id"] not in scores:
            scores[member["id"]] = score_of(conn, member, target.get("area"))
        return scores.get((member or {}).get("id")) or {}

    def push_page(force=False):
        """The page's state.json: every PUBLISH_EVERY_S, and at once for a new clip."""
        if not force and time.time() - page["sent"] < PUBLISH_EVERY_S:
            return
        with LOCK:
            for t in page["turns"]:
                score(t.get("member"))
            view_meta = dict(meta, proxy=state.get("proxy") or [])
            view = lw.site_state(view_meta, transcript, page["turns"], pats, scores, list(state["clips"].values()),
                                 page["status"], datetime.datetime.now(datetime.timezone.utc))
            path = os.path.join(folder, "site.json")
            with open(path, "w", encoding="utf-8") as fh:
                json.dump(view, fh, ensure_ascii=False)
            page["sent"] = time.time()
        publish(path, "live/%s/%s/state.json" % (day, sitting), "application/json")

    def fetch(start, end, path):
        return fetch_span(yt, ff, manifest, start, end, path, 1080)

    def cut(clip, member):
        with LOCK:
            words_now, chunks_now = list(transcript_box[0]), [tuple(c) for c in state.get("chunks") or []]
        try:
            files = render(folder, clip, member, cfg, ff, words_now, chunks_now, fetch=fetch)
        except Exception as exc:                            # noqa: BLE001
            files = None
            print("  clip %s: cut failed: %s" % (clip["id"], exc))
        if not files:
            with LOCK:
                clip["status"] = "not cut"
                lw.save_state(state_path, state)
            push_page(force=True)
            return
        link = link_at(clip["start"])
        site = {}
        for key in lw.FORMAT_KEYS + ("srt",):
            path = lw.site_path(day, sitting, clip["id"], key)
            if files.get(key) and publish(files[key], path, "text/plain" if key == "srt" else "video/mp4"):
                site[key] = path
        with LOCK:
            side = "open" if plain else lw.side_of(score(member).get("placement"))
        quote = lw.best_quote(clip["passage"], pats, side=side)
        with LOCK:
            advice = lw.suggest(member, score(member), clip["passage"], pats, quote)
        with LOCK:
            used = set(state.get("frames_used") or [])     # no frame twice in one thread while others fit
            head = "" if plain else lw.frame(member, clip["passage"], side, quote, used)
            state["frames_used"] = sorted(used)
            clip.update(files=files, link=link, seconds=files["seconds"], framing=files.get("framing") or "", quote=quote, suggest=advice,
                        frame=head,
                        x_text=lw.x_text(lw.who_of(member), quote or clip["passage"], link, side=side,
                                         head=head),
                        post_text=lw.post_text(member, house, meta["title"], clip["passage"], link, side=side,
                                               credit=credit_line),
                        counters=[] if plain else lw.counters(clip["passage"], side, quote=quote),
                        site=site or None, status="on the site" if site else "cut",
                        ready_at=datetime.datetime.now(datetime.timezone.utc).isoformat())
            lw.save_state(state_path, state)
        print("  clip %s: %s (%.0fs)" % (clip["id"], clip["status"], files["seconds"]))
        push_page(force=True)
        catalogue(lw.catalogue_entry(day, sitting, clip, meta.get("title"), house, meta.get("venue")))

    # Short cuts first; full speeches beside them; the page's player copy apart.
    fast, slow, proxies = (ThreadPoolExecutor(max_workers=1), ThreadPoolExecutor(max_workers=1),
                           ThreadPoolExecutor(max_workers=1))

    def proxy(chunk, a, b):
        """The page's own player: this half minute as a 360p HLS segment."""
        with LOCK:
            have = state.setdefault("proxy", [])
            n, first = len(have), (have[0][0] if have else a)
        name = lw.proxy_name(n)
        out = os.path.join(folder, "proxy", name)
        os.makedirs(os.path.dirname(out), exist_ok=True)
        try:
            run(lw.proxy_command(ff, chunk, out, a - first, has_videotoolbox(ff)), timeout=120)
        except Exception as exc:                            # noqa: BLE001
            print("  player copy %s: %s" % (name, exc))
            return
        if publish(out, "live/%s/%s/%s" % (day, sitting, name), "video/mp2t"):
            with LOCK:
                state["proxy"].append([a, b, name])
                lw.save_state(state_path, state)
    transcript_box = [transcript]
    record_height = int(cfg.get("record_height") or 1080)
    idle_since = None
    off_air = {"since": None, "checked": 0.0}

    def ended_off_air():
        """Ireland: the stream never falls silent (a slate runs between
        sittings), so the House's "now on" feed says when it has risen."""
        if not ie or time.time() - off_air["checked"] < 120:
            return False
        off_air["checked"] = time.time()
        if otv.on_air(house) is False:
            off_air["since"] = off_air["since"] or time.time()
            return time.time() - off_air["since"] > idle_limit
        off_air["since"] = None
        return False
    print("listening to %s (%s), %d members known, until %s" % (venue, guid, len(people), stop.strftime("%H:%M")))
    while datetime.datetime.now(london()) < stop:
        if ended_off_air():
            print("%s off air for %d minutes: the sitting has ended" % (venue, idle_limit // 60))
            break
        span = lw.next_chunk(last_end, datetime.datetime.now(datetime.timezone.utc))
        if not span:
            time.sleep(5)
            continue
        a, b = span
        chunk = os.path.join(folder, "chunks", a.strftime("%H%M%S") + ".mp4")
        try:
            fetch_span(yt, ff, manifest, a, b, chunk, record_height)   # the sitting, kept byte for byte
            rel = alignclip.transcribe(chunk, chunk[:-4] + ".wav", ff, model_size=model,
                                       words_json=chunk[:-4] + ".words.json", log=lambda *_x: None)
            idle_since = None
        except Exception as exc:                            # noqa: BLE001
            idle_since = idle_since or time.time()
            if time.time() - idle_since > idle_limit:
                print("stream silent for %d minutes: the sitting has ended" % (idle_limit // 60))
                break
            print("  %s: %s" % (a.strftime("%H:%M:%S"), exc))
            time.sleep(20)
            continue
        with LOCK:
            transcript = lw.append_words(transcript, lw.absolute_words(rel, a))
            transcript_box[0] = transcript
            last_end = b
            state["listened_to"] = b.timestamp()
            state.setdefault("chunks", []).append([a.timestamp(), b.timestamp(), chunk])
            with open(words_path, "w") as fh:
                json.dump(transcript, fh)
            page["turns"] = lw.turns(transcript, lw.chair_calls(transcript, people))
        proxies.submit(proxy, chunk, a.timestamp(), b.timestamp())
        tail = transcript[-1][2] if transcript else 0
        for turn in page["turns"]:
            cand = lw.candidate(transcript, turn, pats, tail)
            if not cand or not cand["ready"]:
                continue
            member = turn["member"]
            # The short cut (30 to 60 seconds, to catch up with the debate) at
            # once; the full speech when the member sits down.
            for kind, got, pool in (("short", cand, fast), ("full", lw.full_speech(transcript, turn, pats), slow)):
                if not got:
                    continue
                cid = lw.clip_id(guid, transcript[turn["start_i"]][1], cand["passage"])
                cid = cid if kind == "short" else "full-" + cid
                if cid in state["clips"]:
                    continue
                clip = dict(got, id=cid, kind=kind, member=member, status="cutting",
                            found_at=datetime.datetime.now(datetime.timezone.utc).isoformat())
                with LOCK:
                    state["clips"][cid] = clip
                    lw.save_state(state_path, state)
                print("  %s %s: %s, %.0fs" % (kind, cid, (member or {}).get("name") or "unnamed", got["end"] - got["start"]))
                pool.submit(cut, clip, member)          # beside the listener, never in its way
        with LOCK:
            lw.save_state(state_path, state)
        push_page()
    page["status"] = "ended"
    push_page(force=True)
    for pool in (proxies, fast, slow):
        pool.shutdown(wait=True)
    push_page(force=True)
    print("done: %d clip(s) on the site" % sum(1 for c in state["clips"].values() if c.get("site")))
    return 0


# -- clips staff ask for -----------------------------------------------------------
#
# Chris, 29 November 2026: "add the ability to play the full video ... to
# download custom clips and offer social media cuts for each", then "Make it so
# people can cut speeches and video from parliament tv after we've deleted local
# copies." The page asks (partner_site/api/live.js POST puts the request in
# live/requests/ and stamps live/requests/latest.json); `serve`, its own lane on
# the Mini from morning to night, reads the stamp every half minute (one cheap
# read) and only lists the queue when it changes. A clip of a sitting the Mini
# recorded is cut from the recording; anything else (an older sitting, or a
# span the recording missed) is fetched from Parliament TV's archive first.

def helper(*args, timeout=120):
    path = os.environ.get("LIVE_PUBLISH")
    if not path:
        return None
    out = subprocess.run(["node", path] + list(args), capture_output=True, text=True, timeout=timeout,
                         stdin=subprocess.DEVNULL)
    return out.stdout if out.returncode == 0 else None


def own_member(name, people):
    """A typed speaker name -> the member, when it is one; else just the name."""
    name = (name or "").strip()[:80]
    if not name:
        return None
    got = next((p for p in people or [] if p.get("name") == name), None) \
        or (lw.match_member(name.split(), people) if people else None)
    return got or {"id": None, "name": name, "party": "", "seat": ""}


def session_transcripts(guid, client=None):
    """The published transcripts (committee_clips.transcript) of the evidence sessions a Parliament TV recording
    holds; [] for a sitting with no witnesses in its log, or a transcript not out yet."""
    from src import committee_clips as comm
    client = client or _client()
    log = comm.log_times(_page(client)(comm.LOGS.format(guid)))
    if not any(re.match(r"witness", what, re.I) for _t, what in log):
        return []
    day = datetime.datetime.fromtimestamp(log[0][0], london()).date()
    get_json = lambda u: client.get_json(u, "clips", "committee", archive=False)
    return [comm.transcript(comm.document(get_json("%s/%s/Document/Html" % (comm.UK_API, x["id"]))))
            for x in comm.recorded(comm.uk_sessions(day, day, get_json), log)]


def who_speaks(passage, guid, named, said_name, transcripts=None, log=print):
    """The clip's speaker by its committee's transcript (src/clip_speaker.py), or None. Never stops a cut."""
    from src import clip_speaker as cs
    try:
        for got in (transcripts or session_transcripts)(guid):
            who = cs.speaker(passage, got, named or cs.witness_named(said_name, got))
            if who:
                return who
    except Exception as exc:                                # noqa: BLE001
        log("  no transcript to name the speaker from: %s" % exc)
    return None


def called(words, people, start, end):
    """The member the Chair calls just before the clip, when no one else is called in it; else None."""
    calls = lw.chair_calls(words, people)
    on = [t for t in lw.turns(words, calls) if t["start_i"] < len(words) and words[t["start_i"]][1] <= end]
    return on[0]["member"] if len(on) == 1 and words[on[0]["start_i"]][1] <= start + 1 else None


def sitting_index(day, slug):
    """Add an archive cut's page section to live/<date>/archive.json."""
    path = os.path.join(LIVE, "archive-%s.json" % day)
    have = json.load(open(path)) if os.path.exists(path) else {"sittings": []}
    if slug not in have["sittings"]:
        have["sittings"].append(slug)
        with open(path, "w") as fh:
            json.dump(have, fh)
        publish(path, "live/%s/archive.json" % day, "application/json")


def cut_request(req, cfg, yt, ff, conn, log=print):
    """One request -> (page path, clip) or raises with the reason staff see."""
    from src import debatepack as dp, alignclip
    from src import oireachtas_tv as otv
    if req.get("kind") == "file":
        return cut_file(req, ff, log=log)
    if req.get("kind") in FETCHED:
        return cut_fetched(req, ff, log=log)
    today = datetime.datetime.now(london()).date().isoformat()
    rid = req["id"]
    ie_src, ie_house = None, None
    if req.get("kind") == "live":
        st0 = lw.load_state(os.path.join(LIVE, "%s-%s" % (req.get("date"), req.get("sitting")), "state.json"))
        if st0.get("parliament") == "ie":
            ie_house = st0.get("house")
    elif otv.is_link(req.get("link")):
        ie_house = otv.parse_link(req.get("link"))[0]
    if ie_house:
        cfg = settings("ie")                                # Ireland's credit, style and plain posts
    model = cfg.get("whisper_model") or "small.en"
    plain = (cfg.get("posts") or "") == "plain"
    credit_line = " ".join((cfg.get("post_credit") or "").split())
    if req.get("kind") == "live":
        day, sitting = req["date"], req["sitting"]
        folder = os.path.join(LIVE, "%s-%s" % (day, sitting))
        st = lw.load_state(os.path.join(folder, "state.json"))
        if not st.get("event"):
            raise ValueError("That sitting isn't on the Mini any more: cut it from its Parliament TV link.")
        guid, house, title = st["event"], st.get("house") or "Commons", st.get("title") or ""
        area = st.get("area")
        manifest = st.get("manifest")
        event_start = datetime.datetime.fromisoformat(st["event_start"].replace("Z", "+00:00")) \
            if st.get("event_start") else None
        start, end = float(req["start"]), float(req["end"])
        words_path = os.path.join(folder, "words.json")
        words = [tuple(w) for w in json.load(open(words_path))] if os.path.exists(words_path) else []
        problem = lw.custom_problem(start, end, words[0][1] if words else None, words[-1][2] if words else None)
        chunks = [tuple(c) for c in st.get("chunks") or []]
        if problem and not lw.concat_plan(chunks, start, end):
            raise ValueError(problem)
        people = people_for(conn, house)
        member = own_member(req.get("name"), people)
        if not member:
            for t in lw.turns(words, lw.chair_calls(words, people)):
                if t["start_i"] < len(words) and words[t["start_i"]][1] <= start + 1 and (
                        t["end_i"] >= len(words) or words[t["end_i"] - 1][2] >= start):
                    member = t["member"]
        page_day, slug, out_folder = day, sitting, folder
    elif ie_house:
        # An Oireachtas TV day page and two Irish clock times (the page lists
        # each item by its clock start: "12:02 Leaders' Questions").
        house, date = otv.parse_link(req.get("link"))
        start = otv.clock(date, str(req.get("start_in") or ""))
        end = otv.clock(date, str(req.get("end_in") or ""))
        if start is None or end is None:
            raise ValueError("For Oireachtas TV give the start and end as Irish clock times, like 12:03:10.")
        problem = lw.archive_problem("oireachtas", 0, end - start)
        if problem:
            raise ValueError(problem)
        ie_src = otv.source_for(house, date, start, end)
        if not ie_src:
            raise ValueError("Oireachtas TV has no video for that time yet.")
        guid, event_start, manifest = "ie-%s-%s" % (house, date), None, None
        title = "From Oireachtas TV, %s" % datetime.date.fromisoformat(date).strftime("%-d %B %Y")
        page_day, slug = today, "arc-ie-%s-%s" % (house, date.replace("-", ""))
        out_folder = os.path.join(LIVE, "%s-%s" % (page_day, slug))
        os.makedirs(out_folder, exist_ok=True)
        member = own_member(req.get("name"), people_for(conn, house))
        chunks, words, area = [], [], None
    else:
        guid, start_in = lw.parse_link(req.get("link"))
        end_in = lw.parse_in(str(req.get("end_in") or ""))
        start_in = lw.parse_in(str(req.get("start_in"))) if req.get("start_in") not in (None, "") else start_in
        problem = lw.archive_problem(guid, start_in, end_in)
        if problem:
            raise ValueError(problem)
        manifest, event_start = dp.manifest_for(guid, yt)
        if not event_start:
            raise ValueError("Parliament TV gave no start time for that recording.")
        start = event_start.timestamp() + start_in
        end = event_start.timestamp() + end_in
        house = "Lords" if "lords" in (req.get("link") or "").lower() else "Commons"
        title = "From Parliament TV, %s" % event_start.astimezone(london()).strftime("%-d %B %Y")
        page_day, slug = today, "arc-" + guid[:8]
        out_folder = os.path.join(LIVE, "%s-%s" % (page_day, slug))
        os.makedirs(out_folder, exist_ok=True)
        member = own_member(req.get("name"), members(conn, house))
        if member and not member.get("id"):                 # a joint committee sits members of both Houses
            member = own_member(req["name"], members(conn, "Commons" if house == "Lords" else "Lords"))
        chunks, words, area = [], [], None
    # Not recorded here (or a hole in it): fetch the span, byte for byte, and
    # hear it for the captions.
    if not lw.concat_plan(chunks, start, end):
        wdir = os.path.join(out_folder, "windows")
        os.makedirs(wdir, exist_ok=True)
        window = os.path.join(wdir, "req-%s.mp4" % rid)
        wa = datetime.datetime.fromtimestamp(start - lw.CUT_MARGIN_S, tz=datetime.timezone.utc)
        wb = datetime.datetime.fromtimestamp(end + lw.CUT_MARGIN_S, tz=datetime.timezone.utc)
        if ie_house:
            if ie_src is None:                              # a hole in the Mini's own recording
                ie_src = otv.source_for(house, datetime.datetime.fromtimestamp(start, tz=otv.dublin()).date()
                                        .isoformat(), start, end)
            if not ie_src:
                raise ValueError("Oireachtas TV has no video for that time.")
            log("  request %s: fetching %.0fs from Oireachtas TV" % (rid, end - start))
            first = otv.fetch_clock_window(ie_src, start, end, window, ff, margin=lw.CUT_MARGIN_S, log=log)
            wa = datetime.datetime.fromtimestamp(first, tz=datetime.timezone.utc)
            wb = datetime.datetime.fromtimestamp(end + lw.CUT_MARGIN_S, tz=datetime.timezone.utc)
        else:
            log("  request %s: fetching %.0fs from Parliament TV" % (rid, end - start))
            fetch_span(yt, ff, manifest, wa, wb, window, 1080, guid=guid, event_start=event_start)
        rel = alignclip.transcribe(window, window[:-4] + ".wav", ff, model_size=model,
                                   words_json=window[:-4] + ".words.json", log=lambda *_x: None)
        words = lw.absolute_words(rel, wa)
        chunks = [(wa.timestamp(), wb.timestamp() if not ie_house else wa.timestamp() + _duration(ff, window),
                   window)]
    if req.get("speech_text") and words:
        # A request in words (src/clip_describe.py): the record only places the
        # speech to the minute, so find its first and last words in what was
        # heard, then keep the whole of it or its best minute or so.
        from src import speechcut, clip_describe as cd
        base = min(w[1] for w in words)
        rel_words = [(w, x - base, y - base) for w, x, y in words]
        a, b, _h, _t = speechcut.trim_bounds(rel_words, req["speech_text"], base, (start + cd.WINDOW_MARGIN_S,
                                                                                    end - cd.WINDOW_MARGIN_S), log=log)
        a, b = base + a, base + b
        heard_all = [w for w in words if w[1] >= a - 0.05 and w[2] <= b + 0.3]
        quote = lw.best_quote(lw.text_of(heard_all, 0, len(heard_all)), patterns_for([]))
        if req.get("passage"):                              # a supercut's part: its best whole sentences
            from src import supercut as su
            got = su.passage([w for w in words if w[1] >= a - 0.05 and w[2] <= b + 0.3],
                             patterns_for(req.get("areas") or []))
            if not got:
                raise ValueError("No words heard in %s's speech." % (req.get("name") or "the"))
            start, end = got
        else:
            start, end = cd.choose_span(words, a, b, req.get("topics") or [], quote=quote or "",
                                        whole_speech=bool(req.get("whole")))
        req["speech_seconds"] = round(b - a, 1)
    said = [w for w in words if w[1] >= start - 0.05 and w[2] <= end + 0.3]
    cid = "own-" + rid[-10:]
    passage = lw.text_of(said, 0, len(said)) or ""
    spoken, speaker = None, None                            # by the transcript: whose words, and which to quote
    if slug.startswith("arc-") and not req.get("no_site"):
        if not ie_house:
            from src import clip_speaker as cs
            spoken = who_speaks(passage, guid, (member or {}).get("name") or "", req.get("said_name") or "", log=log)
            if spoken and not member:
                speaker = cs.as_member(spoken["name"], members(conn, "Commons") + members(conn, "Lords"))
                # the plate stays on the whole clip, so it is only for someone who speaks all of it
                member = speaker if spoken["alone"] else None
        if not member and not speaker:
            member = called(words, people_for(conn, ie_house or house), start, end)
    clip = {"id": cid, "kind": "custom", "start": start, "end": end, "member": member, "speaker": speaker,
            "passage": passage, "clean": bool(req.get("clean")),
            "post_credit": cfg.get("post_credit") or "",
            "house_name": {"dail": "Dáil Éireann", "seanad": "Seanad Éireann"}.get(
                ie_house or "", otv.committee_name(ie_house) if otv.is_committee(ie_house) else "")}
    files = render(out_folder, clip, member, cfg, ff, words, chunks)
    if not files:
        raise ValueError("The cut failed.")
    if req.get("no_site"):                                  # a supercut's part: the files, nothing published
        link = otv.post_link(ie_house, start) if ie_house else dp.offset_link(
            guid, datetime.datetime.fromtimestamp(start, tz=datetime.timezone.utc), event_start)
        clip.update(files=files, seconds=files["seconds"], framing=files.get("framing") or "", link=link, request=rid)
        return clip
    site = {}
    for key in lw.FORMAT_KEYS + ("srt",):
        path = lw.site_path(page_day, slug, cid, key)
        if files.get(key) and publish(files[key], path, "text/plain" if key == "srt" else "video/mp4"):
            site[key] = path
    if ie_house:
        link = otv.post_link(ie_house, start)
    else:
        link = dp.offset_link(guid, datetime.datetime.fromtimestamp(start, tz=datetime.timezone.utc), event_start)
    pats = patterns_for([])
    by = member or speaker
    side = lw.side_of(score_of(conn, by, area).get("placement")) if by and by.get("id") else "open"
    side = "open" if plain else side
    if spoken:                                              # only the speaker's own sentences, never the questioner's
        words_of = " ".join(spoken["sentences"]) or passage
        quote = cs.key_line(spoken, pats, side=side)
    else:
        words_of, quote = passage, lw.best_quote(passage, pats, side=side)
    head = "" if plain else lw.frame(by, words_of, side, quote)
    clip.update(files=files, site=site or None, link=link, seconds=files["seconds"], framing=files.get("framing") or "", quote=quote,
                frame=head,
                x_text=lw.x_text(lw.who_of(by), quote or words_of, link, side=side, head=head),
                post_text=lw.post_text(by, house, title, words_of, link, side=side, credit=credit_line),
                counters=[] if plain else lw.counters(clip["passage"], side, quote=quote),
                status="on the site" if site else "cut", request=rid)
    own_path = os.path.join(out_folder, "own.json")
    own = json.load(open(own_path)) if os.path.exists(own_path) else {"clips": []}
    own["clips"] = [c for c in own["clips"] if c.get("id") != cid] + [clip]
    with open(own_path, "w") as fh:
        json.dump(own, fh, ensure_ascii=False)
    if slug.startswith("arc-"):
        # an archive cut gets a page section of its own
        view = lw.site_state({"sitting": slug, "event": guid, "house": house, "title": title,
                              "venue": "Oireachtas TV" if ie_house else "Parliament TV",
                              "parliament": "ie" if ie_house else "uk",
                              "watch_link": req.get("link") if ie_house else "",
                              "event_start": event_start.isoformat() if event_start else None},
                             [], [], pats, {}, own["clips"], "archive", datetime.datetime.now(datetime.timezone.utc))
        vpath = os.path.join(out_folder, "site.json")
        with open(vpath, "w") as fh:
            json.dump(view, fh, ensure_ascii=False)
        publish(vpath, "live/%s/%s/state.json" % (page_day, slug), "application/json")
        sitting_index(page_day, slug)
    else:
        view = {"clips": lw.site_state({"sitting": slug}, [], [], pats, {}, own["clips"], "live",
                                       datetime.datetime.now(datetime.timezone.utc))["clips"]}
        vpath = os.path.join(out_folder, "own-site.json")
        with open(vpath, "w") as fh:
            json.dump(view, fh, ensure_ascii=False)
        publish(vpath, "live/%s/%s/own.json" % (page_day, slug), "application/json")
    clip["page_day"], clip["page_sitting"] = page_day, slug
    catalogue(lw.catalogue_entry(page_day, slug, clip, title, house,
                                 "Oireachtas TV" if ie_house else "Parliament TV" if slug.startswith("arc-") else ""))
    return clip


def cut_file(req, ff, log=print):
    """A video attached to a James Bot message (src/file_clips.py) -> the clip,
    cut under its parliament's own rule (req["settings"]: edits, credit, logo).
    Nothing is fetched and nothing goes on the site: the file is the sender's,
    and the clip goes back to the thread."""
    from src import alignclip, speechcut, clip_describe as cd
    paths = req.get("paths") or [req["path"]]
    if len(paths) > 1:
        return cut_files_back_to_back(req, paths, ff, log=log)
    path, rid = req["path"], req["id"]
    if not os.path.exists(path):
        raise ValueError("The video you sent has been cleared from the Mini: attach it again.")
    cfg = dict(req.get("settings") or {})
    # trim-only still carries captions and credit; playback (Australia) carries nothing at all
    cfg["trim_captions"] = cfg.get("edits") == "trim-only"
    today = datetime.datetime.now(london()).date().isoformat()
    out_folder = os.path.join(LIVE, "%s-file-%s" % (today, req.get("country") or "xx"))
    wdir = os.path.join(out_folder, "windows")
    os.makedirs(wdir, exist_ok=True)
    stem = os.path.join(wdir, "file-%s" % rid)
    lang = cfg.get("language", "en")                       # a list: the likeliest of the chamber's languages
    log("  request %s: hearing the file sent (%s)" % (rid, os.path.basename(path)))
    alignclip.HEARD.clear()
    words = [tuple(w) for w in alignclip.transcribe(path, stem + ".wav", ff, model_size=cfg.get("whisper_model")
                                                     or "small.en", words_json=stem + ".words.json",
                                                     log=lambda *_x: None, language=lang,
                                                     captions=cfg.get("captions"))]
    heard_note = ("captions translated into English from %s by machine" % LANGUAGES.get(
        alignclip.HEARD.get("language"), alignclip.HEARD.get("language"))) if alignclip.HEARD.get("translated") else ""
    if not words:
        raise ValueError("I couldn't hear any speech in the video you sent.")
    dur = _duration(ff, path) or words[-1][2]
    unmatched = False
    if req.get("start_in") and req.get("end_in"):
        start, end = lw.parse_in(str(req["start_in"])), lw.parse_in(str(req["end_in"]))
        if start is None or end is None or end <= start:
            raise ValueError("Give the start and end as times into the video, like 3:10 to 4:25.")
        end = min(float(end), dur)
    else:
        a, b = 0.0, dur
        if req.get("speech_text"):
            a, b, _h, _t = speechcut.trim_bounds(words, req["speech_text"], 0.0, (0.0, dur), log=log)
            # a French speech against Parliament's English record (Andréanne Larouche, 15 December 2026): the times only
            unmatched = _h is None
            if req.get("must_find") and _h is None and _t is None:
                raise ValueError("I fetched the video but couldn't hear that speech in it, so I haven't cut "
                                 "anything. Attach the video instead.")
        if req.get("name") and not req.get("whole_video"):     # by name: the chair's handovers bound the turn
            from src import turn_guard
            got = turn_guard.bound(words, a, b, (req.get("member") or {}).get("name") or req.get("name"))
            if got is None:
                raise ValueError("I fetched %s's turn but heard the floor given to them only at its end, so it "
                                 "holds someone else's speech; I haven't cut it. Send the times instead "
                                 "(\"from 1:02:10 to 1:05:00\")." % (req.get("name") or "the member"))
            if got != (a, b):
                log("  request %s: the chair's handover bounds the turn to %.0f-%.0f s (was %.0f-%.0f)"
                    % (rid, got[0], got[1], a, b))
            a, b = got
        heard_all = [w for w in words if w[1] >= a - 0.05 and w[2] <= b + 0.3]
        quote = lw.best_quote(lw.text_of(heard_all, 0, len(heard_all)), patterns_for([]))
        start, end = cd.choose_span(words, a, b, req.get("topics") or [], quote=quote or "",
                                    whole_speech=bool(req.get("whole")))
        req["speech_seconds"] = round(b - a, 1)
    member = req.get("member") or own_member(req.get("name"), [])
    from src import turn_guard
    unsure = bool(member and member.get("name") and not turn_guard.plate_ok(words, start, end, member["name"]))
    if unsure:      # the floor comes to them only inside the clip: what is before it is someone else's
        log("  request %s: the clip hands the floor to %s inside it; no name plate" % (rid, member["name"]))
        member = None
    said = [w for w in words if w[1] >= start - 0.05 and w[2] <= end + 0.3]
    cid = "own-" + rid[-10:]
    clip = {"id": cid, "kind": "custom", "start": start, "end": end, "member": member,
            "passage": lw.text_of(said, 0, len(said)) or "", "clean": bool(req.get("clean")),
            "post_credit": cfg.get("post_credit") or "", "house_name": "",
            "date": req.get("date") or "", "from_file": True}
    if heard_note:
        clip["note"] = heard_note
    if unmatched:
        clip["note"] = (clip["note"] + "; " if clip.get("note") else "") + (
            "I couldn't match its opening to the official record, so it's placed by the record's time alone: check it "
            "starts with %s" % (req.get("name") or "the member"))
    if unsure:
        clip["note"] = (clip["note"] + "; " if clip.get("note") else "") + (
            "no name plate: the chair gives %s the floor partway through, so the opening is someone else's"
            % (req.get("name") or "the member"))
    files = render(out_folder, clip, member, cfg, ff, words, [], source=(path, 0.0), log=log)
    if not files:
        raise ValueError("The cut failed.")
    quote = lw.best_quote(clip["passage"], patterns_for([]), side="open")
    clip.update(files=files, seconds=files["seconds"], framing=files.get("framing") or "", link=req.get("link") or "", quote=quote,
                x_text=lw.x_text(lw.who_of(member), quote or clip["passage"], req.get("link") or "",
                                 side="open", head=""),
                request=rid, local_only=True, trim_only=cfg.get("edits") == "trim-only", brand=cfg.get("brand"),
                playback=cfg.get("edits") == "playback")
    return clip


def framing_of(named):
    """The joined cut's face-check note, from its parts' [(name, clip)]."""
    said = [(name, (c.get("framing") or "").replace("Framing unchecked: ", "")) for name, c in named]
    said = ["%s: %s" % (name, text) for name, text in said if text]
    return "Framing unchecked in " + "; in ".join(said) if said else ""


def cut_files_back_to_back(req, paths, ff, log=print):
    """Several videos sent together -> each cut on its own, then played back to back with
    hard cuts, shape by shape (Australia's rule: solo or back to back, nothing else).
    A trim-only parliament allows one continuous span only, so it is refused."""
    from src import socialcut
    cfg = req.get("settings") or {}
    if cfg.get("edits") == "trim-only":
        raise ValueError("This parliament's terms allow one continuous clip only: send one video at a time.")
    clips = []
    for i, p in enumerate(paths[:8]):
        clips.append(cut_file(dict(req, path=p, paths=[p], id="%s-%d" % (req["id"], i + 1),
                                   start_in=None, end_in=None, speech_text=req.get("speech_text") if i == 0
                                   else None), ff, log=log))
    first = clips[0]
    out_dir = os.path.dirname(first["files"]["landscape"])
    files = {}
    for k, path in first["files"].items():
        if k in ("seconds", "srt") or not all(os.path.exists(c["files"].get(k) or "") for c in clips):
            continue
        out = os.path.join(out_dir, "own-%s-back-to-back-%s.mp4" % (req["id"][-10:], k))
        run(socialcut.join_command(ff, [c["files"][k] for c in clips], out), timeout=1800)
        files[k] = out
    files["seconds"] = round(sum(c["seconds"] for c in clips), 1)
    return dict(first, files=files, seconds=files["seconds"], parts=len(clips),
                framing=framing_of([("video %d" % (i + 1), c) for i, c in enumerate(clips)]),
                note="%d videos played back to back" % len(clips),
                passage=" ... ".join(c.get("passage") or "" for c in clips))


# Chambers James Bot fetches itself (src/file_clips.fetched): kind -> (source name, fetch).
# Each fetch writes `path` covering [start_s, end_s] of the recording; only those segments are asked for.
def _fetch_houselive(req, path, ff, log):
    from src import us_houselive as hl
    hl.fetch_window(req["hls"], req["start_s"], req["end_s"], path, ff, log=log)


def _fetch_parlvu(req, path, ff, log):
    from src import ca_parlvu as pv
    try:
        pv.fetch_window(req["hls"], req["start_s"], req["end_s"], path, ff, pv.GET, log=log)
    except pv.Refused as exc:                   # Chris's rule: if ParlVU refuses, stop and say so
        raise ValueError("%s, so I've stopped: attach the video instead." % exc)


def _fetch_canal(req, path, ff, log):
    """Mexico: hear a wide stretch around the speech's estimated place to find its opening words,
    then fetch only the speech itself (src/mx_canal.py)."""
    from src import mx_canal as mxc
    at = mxc.locate(req["video_id"], req["estimate"], req.get("speech_text") or "", ff, os.path.dirname(path),
                    log=log)
    if at is None:
        raise ValueError("I couldn't hear that speech in the session's video near where the record puts it. "
                         "Attach the video, or give its time into the session.")
    mxc.cut_stretch(mxc.stream(req["video_id"]), at - 15, at + req["end_s"], path, ff)


def _fetch_sejm(req, path, ff, log):
    from src import pl_sejm_video as sv
    sv.fetch(req["hls"], path, ff)


def _fetch_eerste_kamer(req, path, ff, log):
    from src import nl_ek_video as ek
    ek.fetch(req["mp4"], path, ff)


def _fetch_congreso(req, path, ff, log):
    """Spain's Congreso: the intervention's own MP4, floor sound only (src/es_video.py)."""
    from src import es_video as ev
    ev.fetch_floor(req["mp4"], path, ff)


def _fetch_cantabria(req, path, ff, log):
    """The Parlamento de Cantabria: only the speaker's stretch of the sitting's recording."""
    from src import es_video as ev
    ev.cut_stretch(req["mp4"], req["from_s"], req["to_s"], path, ff)


def _fetch_youtube(req, path, ff, log):
    """A Spanish chamber's own YouTube channel: only the stretch asked for (src/es_youtube.py)."""
    from src import es_youtube as yt
    yt.fetch_stretch(req["video"], req["from_s"], req["to_s"], path, ff)


LANGUAGES = {"de": "German", "fr": "French", "it": "Italian", "es": "Spanish", "pl": "Polish", "nl": "Dutch",
             "pt": "Portuguese", "ro": "Romanian", "el": "Greek", "hu": "Hungarian", "cs": "Czech", "sv": "Swedish",
             "bg": "Bulgarian", "da": "Danish", "fi": "Finnish", "sk": "Slovak", "hr": "Croatian", "lt": "Lithuanian",
             "lv": "Latvian", "sl": "Slovenian", "et": "Estonian", "ga": "Irish", "mt": "Maltese", "ru": "Russian",
             "zh": "Chinese", "ar": "Arabic", "cy": "Welsh"}


def _fetch_un(req, path, ff, log):
    """UN Web TV: only the stretch asked for, with the floor sound (src/un_webtv.py)."""
    from src import un_webtv as un
    un.fetch_stretch(req["entry"], req["from_s"], req["to_s"], path, ff)


def _fetch_ebs(req, path, ff, log):
    """EbS (the EU's chambers): only the stretch asked for, with the floor sound (src/ebs.py)."""
    from src import ebs
    ebs.fetch_stretch(req["source"], req["from_s"], req["to_s"], path, ff)


def _fetch_be(req, path, ff, log):
    """The Belgian Chamber, and the Italian Chamber's WebTV: only the stretch asked for from the sitting's own
    MP4, one input (src/be_video.py)."""
    from src import be_video
    be_video.fetch_stretch(req["source"]["mp4"], req["from_s"], req["to_s"], path, ff)


def _fetch_ut(req, path, ff, log):
    """Utah's House and Senate: the recording's HLS read afresh from its Vimeo player (the signed link lasts
    hours), then only the stretch asked for (src/ut_video.py)."""
    from src import ut_video
    ut_video.fetch_stretch(req["source"]["vimeo"], req["from_s"], req["to_s"], path, ff)


def _fetch_fl(req, path, ff, log):
    """Florida's House and Senate: the session's HLS read afresh from Kaltura's playManifest (the signed link
    lasts about a day), then only the stretch asked for (src/fl_video.py)."""
    from src import fl_video
    fl_video.fetch_stretch(req["source"]["entry"], req["from_s"], req["to_s"], path, ff)


def _fetch_mi(req, path, ff, log):
    """The Michigan Senate: only the stretch asked for, from the recording's MP4 through the US in-country route
    (the host serves only the United States; src/mi_video.py)."""
    from src import mi_video
    mi_video.fetch_stretch(req["source"]["video"], req["from_s"], req["to_s"], path, ff)


def _fetch_nds(req, path, ff, log):
    """Niedersachsen's Plenar-TV: the server's own trim of the stream, then only the speech (src/nds_plenartv.py)."""
    from src import nds_plenartv
    nds_plenartv.fetch_stretch(req["source"]["hls"], req["source"]["start"], req["source"]["end"], path, ff)


def _fetch_consilium(req, path, ff, log):
    """The Council of the EU's video site: only the stretch asked for, the 720p picture and the floor sound
    cut on their shared clock, fetched under our own user agent (src/consilium.py)."""
    from src import avsync
    from src.es_video import user_agent
    avsync.cut_renditions(avsync.system_ffmpeg(ff), req["source"]["video"], req["source"].get("audio"),
                          req["from_s"], req["to_s"], path, log=log, user_agent=user_agent())


def _fetch_holyrood(req, path, ff, log):
    """Holyrood: hear the item's sound outward from the speech's place in the Official Report until its
    opening words are found, then fetch only the speech (src/sp_tv.py)."""
    from src import sp_tv
    for v in req["videos"]:
        length = sp_tv.duration(v["audio"], ff) or sp_tv.duration(v["hls"], ff)
        if not length:
            continue
        at = sp_tv.locate(v["audio"], length, req.get("fraction", 0.0) * length, req.get("speech_text") or "", ff,
                          os.path.dirname(path), log=log)
        if at is not None:
            sp_tv.cut_stretch(v["hls"], at - 15, min(length, at + req["end_s"]), path, ff)
            return
    raise ValueError("I couldn't hear that speech in Scottish Parliament TV's video of the item. "
                     "Attach the video, or give its time into the video.")


FETCHED = {"sp-tv": ("Scottish Parliament TV", _fetch_holyrood), "us-house": ("HouseLive", _fetch_houselive), "ca-parlvu": ("ParlVU", _fetch_parlvu),
           "mx-canal": ("the Canal del Congreso", _fetch_canal), "pl-sejm": ("the Sejm", _fetch_sejm),
           "nl-ek": ("the Eerste Kamer", _fetch_eerste_kamer), "es-congreso": ("the Congreso", _fetch_congreso),
           "es-cantabria": ("the Parlamento de Cantabria", _fetch_cantabria),
           "es-regional": ("a Spanish regional parliament", _fetch_cantabria),
           "es-youtube": ("the chamber's YouTube channel", _fetch_youtube),
           "un-webtv": ("UN Web TV", _fetch_un), "ebs": ("EbS", _fetch_ebs),
           "consilium": ("the Council of the EU's video site", _fetch_consilium),
           "be-chamber": ("the Belgian Chamber's video archive", _fetch_be),
           "nl-dd": ("Debat Direct", _fetch_be),
           "fr-an-com": ("the Assemblée nationale's video portal", _fetch_be),
           "it-camera": ("the Italian Chamber's WebTV", _fetch_be),
           "it-senato": ("Radio Radicale's recording of the Senate", _fetch_be),
           "us-ca-floor": ("the California Legislature's video archive", _fetch_be),
           "isilive": ("the Legislature's own webcast", _fetch_be),
           "recapp": ("the canton's Recapp video archive", _fetch_be),
           "tvw": ("TVW's archive", _fetch_be),
           "utleg": ("the Utah Legislature's streaming archive", _fetch_ut),
           "flchannel": ("The Florida Channel", _fetch_fl),
           "mi-senate": ("the Michigan Senate's Castus archive", _fetch_mi),
           "nds-plenartv": ("Plenar-TV", _fetch_nds)}


def cut_fetched(req, ff, log=print):
    """A speech from a chamber whose video James Bot fetches itself: only the stretch around the
    speech is fetched, then it is cut like a sent file under that chamber's settings."""
    kind = req["kind"]
    name, fetch = FETCHED[kind]
    today = datetime.datetime.now(london()).date().isoformat()
    wdir = os.path.join(LIVE, "%s-%s" % (today, kind), "windows")
    os.makedirs(wdir, exist_ok=True)
    path = os.path.join(wdir, "%s-%s.mp4" % (kind.split("-")[0], req["id"]))
    log("  request %s: fetching %s from %s" % (req["id"], "%.0fs" % (req["end_s"] - req["start_s"])
                                              if req.get("end_s") else "the speech", name))
    fetch(req, path, ff, log)
    return cut_file(dict(req, kind="file", path=path, paths=[path]), ff, log=log)


def report(req, status, day):
    """The request's answer for the page: live/<date>/requests.json."""
    path = os.path.join(LIVE, "requests-%s.json" % day)
    with LOCK:                                              # Slack's lane and serve's loop both report
        have = json.load(open(path)) if os.path.exists(path) else {"requests": []}
        have["requests"] = [r for r in have["requests"] if r.get("id") != req["id"]][-40:] + [{
            "id": req["id"], "status": status, "at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
            "what": req.get("link") or ("%s %s" % (req.get("sitting") or "", "own clip"))}]
        with open(path, "w") as fh:
            json.dump(have, fh)
        publish(path, "live/%s/requests.json" % day, "application/json")


def serve(args):
    cfg = settings("uk")
    yt, ff = tools()
    if not (yt and ff):
        raise SystemExit("needs yt-dlp and ffmpeg (tools/macmini_setup.sh step 3)")
    if not os.environ.get("LIVE_PUBLISH"):
        print("  [gap] no Blob key: nothing to serve")
        return 0
    conn = store()
    until = args.until or cfg.get("serve_until") or "23:30"
    seen = None
    slack = slack_setup()
    lane = SlackLane(slack, cfg, yt, ff).start() if slack and not args.once else None
    engine, engine_tried = engine_setup(), time.time()
    print("taking clip requests until %s%s%s" % (until, " (and Slack tags)" if slack else "",
                                                " (and the content engine's)" if engine else ""))
    while datetime.datetime.now(london()).strftime("%H:%M") < until:
        stamp = helper("peek", "live/requests/latest.json", timeout=60)
        if stamp and stamp != seen:
            seen = stamp
            listed = helper("queue", "live/requests/", timeout=120) or "[]"
            try:
                queue = json.loads(listed)
            except ValueError:
                queue = []
            for req in queue:
                day = datetime.datetime.now(london()).date().isoformat()
                report(req, "cutting", day)
                try:
                    cut_request(req, cfg, yt, ff, conn)
                    report(req, "ready", day)
                except Exception as exc:                    # noqa: BLE001
                    print("  request %s: %s" % (req.get("id"), exc))
                    report(req, "couldn't be cut: %s" % str(exc)[:160], day)
                helper("del", req["pathname"], timeout=60)
        if lane is None and slack_due(slack):
            slack_requests(slack, cfg, yt, ff, conn)
        if engine is None and time.time() - engine_tried > 600:
            # the engine's checkout may be updated later in the day (its hourly pull)
            engine, engine_tried = engine_setup(), time.time()
            if engine:
                print("  the content engine's requests are on")
        if slack_due(engine):
            engine_requests(engine, cfg, yt, ff, conn)
            engine_suggest(engine, conn=conn)
        if args.once:
            break
        time.sleep(30)
    if lane is not None:
        lane.finish()
    return 0


# -- requests from Slack (src/slack_clips.py) ------------------------------------------
#
# Chris, 1 December 2026: "Can you make videos by request if someone tags James
# Bot with the necessary speech", then "build it". `serve` looks for new tags
# once a minute beside the page's queue and answers in the Slack thread.

SLACK_STATE = os.path.join(LIVE, "slack-requests.json")
SLACK_SEEN = "slack-seen.json"           # in LIVE: the tags taken, so an edited message isn't answered again
SLACK_THREADS = "slack-threads.json"     # in LIVE: each clip thread's last request, for replies in it
THREADS_KEPT = 300


def thread_requests(path=None):
    path = path or os.path.join(LIVE, SLACK_THREADS)
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return {}


def remember_request(key, req, path=None):
    """Keep `req` as the thread's request (the newest THREADS_KEPT threads)."""
    path = path or os.path.join(LIVE, SLACK_THREADS)
    threads = thread_requests(path)
    threads.pop(key, None)
    threads[key] = {k: v for k, v in req.items() if k not in ("id", "from")}
    threads = dict(list(threads.items())[-THREADS_KEPT:])
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(threads, fh, ensure_ascii=False)
    os.replace(tmp, path)


def slack_setup():
    """-> the Slack settings, or None when Slack requests are off.

    On when James Bot's listener has an inbox folder (`slack.inbox`: tags from
    any channel he is in), or when channels are polled with the Monitor's token."""
    sc = settings("slack")
    folder = os.path.expanduser(sc.get("inbox") or "")
    from src.publish import load_secrets
    try:
        token = (load_secrets() or {}).get("slack_bot_token")
    except Exception:                                       # noqa: BLE001
        token = None
    polls = bool(sc.get("channels") and sc.get("mention_ids") and token)
    if not folder and not polls:
        print("  [gap] no slack.inbox and nothing to poll: Slack clip requests are off")
        return None
    if folder:
        os.makedirs(folder, exist_ok=True)
    return dict(sc, token=token, inbox=folder, polls=polls, last=0.0)


def slack_due(slack):
    if not slack:
        return False
    if time.time() - slack["last"] < float(slack.get("every_seconds") or 60):
        return False
    slack["last"] = time.time()
    return True


def queued_text(ahead):
    """The thread's answer when a tag has to wait for clips asked before it."""
    if ahead <= 1:
        return "Got it. I'm cutting one clip ahead of yours; I'll start this as soon as it's done."
    return "Got it. There are %d clips ahead of yours; I'll start this as soon as they're done." % ahead


class SlackLane:
    """Slack clip tags in a queue of their own (Chris, 11 December 2026: "Rework
    his logic if needed so he can queue requests").

    One thread reads new tags every `intake_seconds` and answers at once when a
    tag has to wait ("Got it. There is one clip ahead of yours"); another cuts
    them one at a time, oldest first, with its own read-only store connection.
    The page's queue and the content engine's requests keep running in serve's
    own loop meanwhile, so a long cut no longer holds up the other two."""

    def __init__(self, slack, cfg, yt, ff, connect=None, read=None, handle=None, send=None, log=print):
        import queue
        from src import slack_clips as sc
        self.slack, self.cfg, self.yt, self.ff, self.log = slack, cfg, yt, ff, log
        self.connect = connect or store
        self.read = read or (lambda: slack_tags(slack, log=log))
        self.handle = handle or (lambda tag, conn: slack_requests(slack, cfg, yt, ff, conn, log=log, tags=[tag]))
        self.send = send or (lambda ch, ts, text: sc.reply(ch, ts, text, token=slack.get("token")))
        self.queue = queue.Queue()
        self.busy = threading.Event()
        self.stop = threading.Event()
        self.threads = []

    def ahead(self):
        return self.queue.qsize() + (1 if self.busy.is_set() else 0)

    def intake(self):
        """Read new tags once; queue them, answering any that must wait. -> tags read."""
        try:
            tags = self.read() or []
        except Exception as exc:                            # noqa: BLE001
            self.log("  slack: %s" % exc)
            return []
        for tag in tags:
            ahead = self.ahead()
            if ahead:
                try:
                    self.send(tag["channel"], tag.get("thread_ts") or tag["ts"], queued_text(ahead))
                except Exception as exc:                    # noqa: BLE001
                    self.log("  slack queue note %s: %s" % (tag.get("ts"), exc))
            self.queue.put(tag)
        return tags

    def work_one(self, conn, timeout=1.0):
        """Cut the oldest waiting tag, if any. -> True when one was handled."""
        import queue
        try:
            tag = self.queue.get(timeout=timeout)
        except queue.Empty:
            return False
        self.busy.set()
        try:
            self.handle(tag, conn)
        except Exception as exc:                            # noqa: BLE001
            self.log("  slack request %s: %s" % (tag.get("ts"), exc))
        finally:
            self.busy.clear()
            self.queue.task_done()
        return True

    def _reader(self):
        every = float(self.slack.get("intake_seconds") or 10)
        while not self.stop.is_set():
            self.intake()
            self.stop.wait(every)

    def _worker(self):
        conn = self.connect()
        while not (self.stop.is_set() and self.queue.empty()):
            self.work_one(conn)

    def start(self):
        for fn in (self._reader, self._worker):
            t = threading.Thread(target=fn, daemon=True)
            t.start()
            self.threads.append(t)
        return self

    def finish(self, wait=3600):
        """Stop reading; let the worker finish what is queued (up to `wait` seconds)."""
        self.stop.set()
        for t in self.threads:
            t.join(wait)


def slack_page(clip=None):
    """The clip's permanent address (the Clips page at its day; Chris's Asana task, 17 December 2026: never
    debate-packs/today.html, which rolls over at midnight)."""
    import yaml
    with open(os.path.join(ROOT, "config", "settings.yaml"), encoding="utf-8") as fh:
        base = (yaml.safe_load(fh) or {}).get("partner_site_url") or ""
    clip = clip or {}
    day = clip.get("page_day") or datetime.datetime.now(london()).date().isoformat()
    return lw.clip_page(base, day, clip.get("id"))


def failure_text(exc):
    """A short answer for the thread when a cut fails. The reasons written for
    people (ValueError) are passed on; anything else (a command that failed, a
    timeout) stays in the log, never in Slack."""
    if isinstance(exc, ValueError) and str(exc):
        return "I couldn't cut that: %s" % str(exc)[:300]
    return ("I couldn't cut that one: something went wrong on my side fetching or cutting the video. It's in "
            "the clip log; try again in a few minutes, or ask Christopher.")


def slack_tags(slack, get=None, log=print):
    """The new clip tags: polled channels and James Bot's inbox, oldest first.
    Each is read once (the inbox files are removed, the poll state saved), and
    taken once however often its message is edited, across restarts too."""
    from src import slack_clips as sc
    tags = []
    if slack.get("polls", True) and slack.get("channels"):
        state = json.load(open(SLACK_STATE)) if os.path.exists(SLACK_STATE) else {}
        kw = {"get": get} if get else {}
        try:
            tags = sc.mentions(slack["token"], slack["channels"], slack["mention_ids"], state, log=log, **kw)
        except Exception as exc:                            # noqa: BLE001
            log("  slack: %s" % exc)
        os.makedirs(LIVE, exist_ok=True)
        with open(SLACK_STATE, "w") as fh:
            json.dump(state, fh)
    if slack.get("inbox"):
        tags += sc.inbox(slack["inbox"], log=log)
    tags = sc.not_announcements(tags, log=log)
    if not tags:
        return tags
    path = os.path.join(LIVE, SLACK_SEEN)
    try:
        with open(path, encoding="utf-8") as fh:
            seen = list(json.load(fh))
    except (OSError, ValueError):
        seen = []
    tags = sc.once(tags, seen, log=log)
    os.makedirs(LIVE, exist_ok=True)
    with open(path + ".tmp", "w", encoding="utf-8") as fh:
        json.dump(seen, fh)
    os.replace(path + ".tmp", path)
    return tags


def slack_people(link, conn):
    """Who a clip of this link may name: the Oireachtas House's members, or both Westminster Houses'."""
    from src import oireachtas_tv as otv
    if otv.is_link(link):
        return people_for(conn, otv.parse_link(link)[0])
    return members(conn, "Commons") + members(conn, "Lords")


def slack_requests(slack, cfg, yt, ff, conn, get=None, send=None, cut=None, find=None, attach=None, log=print,
                   threads_path=None, tags=None, judge=None, place=None, people=None):
    """Read the new tags (or take `tags`) and answer each in turn."""
    from src import heard
    from src import slack_clips as sc
    from src import supercut as su
    if tags is None:
        tags = slack_tags(slack, get=get, log=log)
    send = send or (lambda ch, ts, text: sc.reply(ch, ts, text, token=slack.get("token")))
    attach = attach or sc.reply_files
    cut = cut or (lambda req, *a, **k: (supercut_request if req.get("kind") == "supercut" else cut_request)(
        req, *a, **k))
    find = find or (lambda text: (describe_supercut if su.is_supercut(text) else describe)(text, conn, log=log))
    done = []
    for tag in tags:
        where = tag.get("thread_ts") or tag["ts"]
        key = "%s/%s" % (tag["channel"], where)
        prev = thread_requests(threads_path).get(key) if where != tag["ts"] and not tag.get("fresh") else None
        req, problem, found, change, fresh = None, None, "", None, None
        if prev:
            # a reply in a clip thread: the thread's request again, changed (sc.follow_up)
            req, change = sc.follow_up(tag["text"], prev)
            if req is None and not (tag.get("files") or tag.get("file_error")):
                # not a change to this thread's clip: a new speech asked for by name in the same thread?
                # (also when it reads as a new request of its own: "clip Senator Perez on 4 December, Guam
                # Legislature" went to the Commons reader, 5 December 2026)
                from src import file_clips as fc
                try:
                    fresh = (fc.fetched(tag, conn) if fc.named_country(tag["text"]) or fc.links_ours(tag["text"])
                             else None)
                except Exception as exc:                    # noqa: BLE001 - answered below, as a new request
                    fresh = exc
                if fresh is not None:
                    prev, change = None, None
            if req is None and change:
                send(tag["channel"], where, change)
                done.append((tag["ts"], "help"))
                continue
            if req is not None:
                found = req.pop("found", "")
        if req is None and (tag.get("files") or tag.get("file_error")):
            # a video attached to the message: cut from the file (src/file_clips.py)
            from src import file_clips as fc
            try:
                req = fc.request(tag, conn)
            except Exception as exc:                        # noqa: BLE001
                log("  slack request %s: %s" % (tag["ts"], exc))
                send(tag["channel"], where, str(exc)[:400] if isinstance(exc, ValueError)
                     else "I couldn't read the video you attached.")
                done.append((tag["ts"], "help"))
                continue
            found = req.pop("found", "")
        if req is None and not prev:
            # a speech in words from a chamber whose video we fetch ourselves (src/file_clips.fetched):
            # the US House (HouseLive), Canada (ParlVU, SenVU)
            from src import file_clips as fc
            try:
                if isinstance(fresh, Exception):
                    raise fresh
                req = fresh if fresh is not None else fc.fetched(tag, conn)
            except Exception as exc:                        # noqa: BLE001
                log("  slack request %s: %s" % (tag["ts"], exc))
                send(tag["channel"], where, str(exc)[:400] if isinstance(exc, ValueError)
                     else "I couldn't reach that parliament's video just now.")
                done.append((tag["ts"], "help"))
                continue
            if req is not None:
                found = req.pop("found", "")
        if req is None:
            req, problem = sc.parse(tag["text"])
            if su.is_supercut(tag["text"]):                 # a supercut is always looked up (src/supercut.py)
                req, problem = None, "supercut"
            if req is not None:                             # a name only when it is a member's; a witness's is
                said = req["name"]                          # looked for in the transcript, at the cut
                req["name"] = sc.speaker_named(said, (people or slack_people)(req["link"], conn))
                if said and not req["name"]:
                    req["said_name"] = said
        if problem:
            # no link and times: a request in words (src/clip_describe.py)
            send(tag["channel"], where, "Looking for it now.")
            try:
                try:
                    req = (place or placed)(find(tag["text"]), tag, log=log)
                except (NoSpeaker, NotFound):
                    # a link and no speaker to look up: he listens to the sitting and chooses (src/clip_judge.py)
                    req = None if su.is_supercut(tag["text"]) else (judge or describe_judged)(tag, log=log)
                    if req is None:
                        raise
            except heard.Queued as exc:
                send(tag["channel"], where, str(exc))
                done.append((tag["ts"], "queued"))
                continue
            except Exception as exc:                        # noqa: BLE001
                log("  slack request %s: %s" % (tag["ts"], exc))
                send(tag["channel"], where, "%s\n%s" % (str(exc)[:400] if isinstance(exc, ValueError)
                                                        else "I couldn't look that up just now.", sc.HELP))
                done.append((tag["ts"], "help"))
                continue
            found = req.pop("found", "")
        req["id"] = "slack-" + tag["ts"].replace(".", "")
        req["from"] = "slack"
        remember_request(key, dict(req, found=found), threads_path)
        if change:
            send(tag["channel"], where, "Cutting it %s now. It takes a few minutes." % (
                "again" if change == "again" else "again with %s" % change))
        elif req.get("kind") == "supercut":
            send(tag["channel"], where, "Found it: %s. Cutting %d speakers' best passages now, %s. It takes "
                 "ten minutes or so." % (found, len(req["parts"]), "both sides" if req.get("side") == "both"
                                         else "our side only, as asked" if req.get("side") == "ally"
                                         else "opponents only, as asked"))
        else:
            send(tag["channel"], where, ("Found it: %s. " % found if found else "")
                 + "Cutting it now. It takes a few minutes.")
        day = datetime.datetime.now(london()).date().isoformat()
        report(req, "cutting", day)
        try:
            clip = cut(req, cfg, yt, ff, conn)
            report(req, "ready", day)
            clip = dict(clip, speech_seconds=req.get("speech_seconds"), note=req.get("note") or "")
            if found and clip.get("page_sitting"):          # the catalogue says what was found, not "From Parliament TV"
                catalogue(lw.catalogue_entry(clip["page_day"], clip["page_sitting"], clip, found, req.get("house") or ""))
            if not (clip.get("speaker") or {}).get("name") and (
                    req.get("judged") or not (clip.get("member") or {}).get("name")):
                clip.pop("x_text", None)                    # it would put the words in "A member"'s mouth, or the wrong one's
            shapes = req.get("shapes")
            if req.get("kind") == "supercut":
                ie = "oireachtas" in (req.get("link") or "")
                text = su.answer(req.get("title") or found, req.get("venue") or "", req.get("day") or "",
                                 clip["parts"], clip["seconds"], shapes, req.get("side"), req.get("link"),
                                 clean=req.get("clean"), credit=settings("ie").get("post_credit") if ie else "",
                                 note=("%d speaker(s) couldn't be cut and are left out" % clip["missing"])
                                 if clip.get("missing") else "")
                if clip.get("framing"):
                    text += "\n" + clip["framing"] + "."
                if not attach(tag["channel"], where, text, sc.files_for(clip, shapes)):
                    send(tag["channel"], where, text + "\n(The files couldn't be attached: ask Christopher.)")
                done.append((tag["ts"], "ready"))
            elif attach(tag["channel"], where, sc.answer(clip, slack_page(clip), shapes, found, attached=True),
                        sc.files_for(clip, shapes)):
                done.append((tag["ts"], "ready"))
            else:
                send(tag["channel"], where, sc.answer(clip, slack_page(clip), shapes, found))
                done.append((tag["ts"], "ready"))
        except Exception as exc:                            # noqa: BLE001
            log("  slack request %s: %s" % (req["id"], exc))
            report(req, "couldn't be cut: %s" % str(exc)[:160], day)
            send(tag["channel"], where, failure_text(exc))
            done.append((tag["ts"], "failed"))
    return done


# -- requests in words (src/clip_describe.py) ------------------------------------------
#
# Chris, 3 December 2026: "Can you make it so you don't need exact time stamps
# but can be descriptive". A tag naming a member (and, if they like, the day,
# the subject, the sitting's link and the shapes) is found in the record:
# Hansard for Westminster, the Oireachtas debate record for the Dáil and
# Seanad. The record places the speech to the minute; cut_request then hears
# that stretch and cuts it at the speech's own first and last words.

UK_VENUES = {"commons chamber": "House of Commons", "westminster hall": "Westminster Hall",
             "lords chamber": "House of Lords", "grand committee": "Lords Grand Committee"}


def _client():
    from src.http import HttpClient
    return HttpClient(raw_dir=os.path.join(ROOT, "data", "raw"))


def describe(text, conn, client=None, today=None, events=None, manifest=None, log=print):
    """A clip request in words -> the request cut_request takes, with `found`
    (what was found, for the thread's answer). Raises ValueError with what to
    send instead when nothing fits."""
    from src import clip_describe as cd
    from src import oireachtas_tv as otv
    today = today or datetime.datetime.now(london()).date()
    link = None
    for m in re.finditer(r"<(https?://[^>|\s]+)(?:\|[^>]*)?>|(https?://\S+)", text or ""):
        u = (m.group(1) or m.group(2) or "").rstrip(".,;)")
        if lw.parse_link(u)[0] or otv.is_link(u):
            link = u
            break
    ie_link = otv.parse_link(link)[0] if link else None
    uk_link = lw.parse_link(link)[0] if link and not ie_link else None
    first, last = cd.when(text, today)
    if ie_link:
        first = last = datetime.date.fromisoformat(otv.parse_link(link)[1])
    pools = []
    if not uk_link:
        pools += [("ie", h, ie_members(conn, h)) for h in ((ie_link,) if ie_link in ("dail", "seanad") else ("dail", "seanad"))]
    if not ie_link:
        pools += [("uk", h, members(conn, h)) for h in ("Commons", "Lords")]
    named = [(parl, house, m) for parl, house, people in pools for m in [cd.find_member(text, people)] if m]
    plain = lambda x: " %s " % " ".join(re.sub(r"[^a-z0-9']+", " ", cd.fold(x)).split())
    # a whole name in any House comes before a surname in the first ("Alice-Mary Higgins" isn't Emer Higgins)
    named.sort(key=lambda n: plain(n[2]["name"]) not in plain(text))
    if named:
        parl, house, member = named[0]
    else:
        # no one named: a UK committee session, by its Parliament TV link or its name, is judged for its sharpest
        # exchange (src/committee_clips.judge; Chris, 16 December 2026)
        found = None if ie_link else _describe_uk_unnamed(text, first, last, uk_link, client or _client(),
                                                          manifest=manifest)
        if found is None:
            raise NoSpeaker("I couldn't tell whose speech you mean: give their name as it is in Parliament or "
                             "the Oireachtas (\"Danny Kruger\", \"Mary Lou McDonald\").")
        base = {"kind": "archive", "name": found.pop("name"), "topics": found.pop("topics"), "whole": cd.whole(text),
                "shapes": cd.shapes(text), "clean": cd.clean(text)}
        base.update(found)
        return base
    topics = cd.topic_words(text, member)
    client = client or _client()
    base = {"kind": "archive", "name": member["name"], "topics": topics, "whole": cd.whole(text),
            "shapes": cd.shapes(text), "clean": cd.clean(text)}
    # "at the Health committee": the committees (src/committee_clips.py), and where a member who didn't speak on the
    # floor that day is looked for. The Lords' Grand Committee is a floor of its own, in Hansard.
    from src import committee_clips as comm
    words = None if uk_link or re.search(r"\bgrand committee\b", text or "", re.I) else comm.asked(text)
    in_committee = words is not None or otv.is_committee(ie_link)
    topics = base["topics"] = [t for t in topics if not in_committee or cd.fold(t) not in (words or set()) | comm.PLAIN]
    linked = None
    if uk_link:                                             # the link says which day, and which committee
        try:
            marks = comm.log_times(_page(client)(comm.LOGS.format(uk_link)))
        except Exception as exc:                            # noqa: BLE001 - as before, by the message's own words
            log("  no Parliament TV log for %s: %s" % (uk_link, exc))
            marks = []
        if marks:
            first = last = datetime.datetime.fromtimestamp(marks[0][0], london()).date()
            linked = (uk_link, marks) if any(re.match(r"witness", what, re.I) for _t, what in marks) else None
    if linked:
        found = _describe_uk_committee(member, set(), first, last, topics, client, manifest=manifest, linked=linked)
        if found is None:
            raise NotFound("That session's transcript isn't out yet, or doesn't have %s speaking: send the start and end "
                           "times." % member["name"])
    elif parl == "uk":
        bill = re.search(r"\b(bill|legislation) committee\b", text or "", re.I)
        try:
            found = (_describe_uk_committee(member, words, first, last, topics, client, manifest=manifest)
                     if in_committee and not bill else None)
            if found is None:
                found = _describe_uk(member, house, first, last, topics, uk_link, client, events=events,
                                     manifest=manifest, log=log, committee=bool(in_committee))
        except NotFound:
            if in_committee or uk_link or first != last:
                raise
            found = _describe_uk_committee(member, set(), first, last, topics, client, manifest=manifest)
            if found is None:
                raise
    else:
        found = None
        if not in_committee:
            try:
                found = _describe_ie(member, house, first, last, topics, client, log=log)
            except NotFound:
                if first == last and not ie_link:
                    found = _describe_ie_committee(member, set(), first, last, topics, client, log=log)
                if found is None:
                    raise
        else:
            found = _describe_ie_committee(member, words or set(), first, last, topics, client, log=log,
                                           only=ie_link if otv.is_committee(ie_link) else None)
        if found is None:
            raise NotFound("I couldn't find %s speaking in %s %s. The committees' record takes a few days to appear: send "
                           "the Oireachtas TV link with the times." % (
                               member["name"], "that committee" if words else "an Oireachtas committee", _days(first, last)))
    base.update(found)
    return base


class NotFound(ValueError):
    """The record doesn't show them speaking there."""


class NoSpeaker(ValueError):
    """The message names no member."""


def sitting_words(guid, tag, subject="", manifest=None, live=None, words=None, ask=None):
    """A Parliament TV recording's heard words [(seconds in, word)]; raises heard.Queued while they are being made."""
    from src import clip_judge as cj, debatepack as dp, heard
    got = (words or heard.words)(cj.key_of(guid))
    if got is not None:
        return got
    yt, _ff = tools()
    man, start = (manifest or dp.manifest_for)(guid, yt)
    if not start:
        raise ValueError("Parliament TV gave no start time for that recording.")
    # a sitting still going would be heard only in part, and kept as if it were the whole
    if (live or dp.window_is_honoured)(man, start, start + datetime.timedelta(seconds=30)):
        raise ValueError("That recording is still live or only just over: ask me again once Parliament TV has the "
                         "full sitting, or send the start and end times.")
    label = "%s of %s" % ("“%s”" % subject if subject else "the sitting",
                          start.astimezone(london()).strftime("%-d %B"))
    (ask or heard.ask)(cj.key_of(guid), {"url": man, "lang": "en"}, label, tag=tag)


def placed(req, tag, log=print, words=None, **kw):
    """A request found in a transcript, put where its words are HEARD in the recording. The record gives no times, and
    counting words from the log put the second panel of 14 December's joint committee five minutes or more early
    (16 December 2026), outside the stretch fetched. A committee exchange is always placed this
    way, so its sitting is heard first; a speech on the floor has Hansard's clock, and is only checked when the
    sitting has been heard already."""
    from src import clip_judge as cj, heard
    guid = lw.parse_link(req.get("link") or "")[0]
    if not guid or not req.get("speech_text"):
        return req
    if req.get("estimated"):
        got = sitting_words(guid, tag, words=words, **kw)
    else:
        got = (words or heard.words)(cj.key_of(guid))
    at = cj.locate(req["speech_text"], got or [])
    if at:
        from src import clip_describe as cd
        return dict(req, start_in=cd.clock(max(0, at[0] - cd.WINDOW_MARGIN_S)), end_in=cd.clock(at[1] + cd.WINDOW_MARGIN_S))
    if req.get("estimated"):
        log("  clip judge: the transcript's exchange isn't heard in %s; choosing from what is" % guid)
        raise NotFound("I found it in the transcript but couldn't hear it in the recording: send the link with the "
                       "start and end times.")
    return req


def _named_session(text, client, today=None):
    """The recording of the UK committee a message names, on the one day it gives ("the Health Committee on Monday")
    -> its guid, or None."""
    from src import clip_describe as cd, committee_clips as comm, debatepack as dp
    words = comm.asked(text)
    first, last = cd.when(text, today or datetime.datetime.now(london()).date())
    if not words or first != last or re.search(r"\b(d[aá]il|seanad|oireachtas|tds?)\b", cd.fold(text)):
        return None
    return comm.find_recording(" ".join(sorted(words)), first.isoformat(), None, _page(client), dp.search_events_html)[0]


def describe_judged(tag, client=None, manifest=None, live=None, words=None, ask=None, answer=None, log=print, today=None):
    """A tag with a Parliament TV link, or a committee and its day, but no speaker we can place -> the request for the stretch James Bot
    chooses himself (src/clip_judge.py); None when it has no such link. Raises heard.Queued while the sitting
    is being heard on the Mini: the hearer hands the tag back when the words are there."""
    from src import clip_judge as cj, committee_clips as comm
    text = tag.get("text") or ""
    link = next((u for u in ((m.group(1) or m.group(2) or "").rstrip(".,;)") for m in
                             re.finditer(r"<(https?://[^>|\s]+)(?:\|[^>]*)?>|(https?://\S+)", text))
                 if lw.parse_link(u)[0]), None)
    client = client or _client()
    guid = lw.parse_link(link)[0] if link else _named_session(text, client, today=today)
    if not guid:
        return None
    link = "https://parliamentlive.tv/Event/Index/%s" % guid
    marks = []
    try:
        marks = comm.log_times(_page(client)(comm.LOGS.format(guid)))
    except Exception as exc:                                # noqa: BLE001 - the log only helps
        log("  clip judge: no log for %s: %s" % (guid, exc))
    subject = next((what.split(":", 1)[1].strip() for _t, what in marks if re.match(r"subject\S*:", what, re.I)), "")
    heard_words = sitting_words(guid, tag, subject, manifest=manifest, live=live, words=words, ask=ask)
    lines = [what for _t, what in marks][:60]
    picks = cj.choose(text, heard_words, lines, log=log, **({"answer": answer} if answer else {}))
    return cj.request(link, text, picks, "“%s”" % subject if subject else "in that sitting")


def _pick(turns, topics):
    """The best of [{text, title, when, ...}]: most topic words, then the latest day, then the longest."""
    from src import clip_describe as cd
    scored = [(cd.score_text(t["title"] + " " + t["text"], topics), t["day"], len(t["text"].split()), t)
              for t in turns]
    best = max(scored, key=lambda x: x[:3])
    if topics and best[0] == 0:
        latest = max(scored, key=lambda x: (x[1], x[2]))
        latest[3]["note"] = "nothing matched “%s”, so this is the latest" % " ".join(topics)
        return latest[3]
    return best[3]


def _describe_uk(member, house, first, last, topics, guid, client, events=None, manifest=None, log=print,
                 committee=False):
    from src import debatepack as dp
    from src import clip_describe as cd
    url = ("{0}/search/contributions/Spoken.json?queryParameters.memberId={1}&queryParameters.startDate={2}"
           "&queryParameters.endDate={3}&queryParameters.take=100").format(dp.HANSARD_API, member["id"],
                                                                         first.isoformat(), last.isoformat())
    found = client.get_json(url, "hansard", "clip-member-%s-%s" % (member["id"], last.isoformat()),
                            archive=False) or {}
    debates = {}
    for r in found.get("Results") or []:
        ext = r.get("DebateSectionExtId")
        if not ext:
            continue
        d = debates.setdefault(ext, {"ext": ext, "title": (r.get("DebateSection") or "").strip(),
                                     "venue": (r.get("Section") or "").strip(),
                                     "day": (r.get("SittingDate") or "")[:10], "text": ""})
        d["text"] += " " + (r.get("ContributionText") or "")
    if committee:                                           # a bill or delegated legislation committee only
        debates = {k: d for k, d in debates.items()
                   if d["venue"].lower() not in UK_VENUES and "committee" in d["venue"].lower()}
    if not debates:
        raise NotFound("I couldn't find %s speaking in Hansard %s. Hansard can take a few hours after a "
                         "sitting: try again later, or send the Parliament TV link with the times."
                         % (member["name"], _days(first, last)))
    chosen = _pick(list(debates.values()), topics)
    payload = dp.fetch_debate(client, chosen["ext"]) or {}
    rows = _speeches(dp.contributions(payload, chosen["day"]), member["id"])
    if not rows:
        raise ValueError("Hansard has %s in “%s” but no time for the speech yet: send the Parliament TV "
                         "link with the times." % (member["name"], chosen["title"]))
    turns = [dict(text=r["text"], title=chosen["title"], day=chosen["day"], row=r) for r in rows]
    row = _pick(turns, topics)["row"]
    speech_start, speech_end = row["start"], row["end"] or row["start"] + datetime.timedelta(seconds=row["est_seconds"])
    venue = UK_VENUES.get(chosen["venue"].lower())
    if not guid:
        if not venue and "committee" in chosen["venue"].lower():
            from src import committee_clips as comm
            at = speech_start.astimezone(london())
            guid, _log = comm.find_recording(re.sub(r"\([^)]*sitting\)", "", chosen["title"]), chosen["day"],
                                             at.hour * 60 + at.minute, _page(client), dp.search_events_html,
                                             subject=chosen["title"])
            venue = chosen["venue"]
            listed = [(guid, venue)] if guid else []
        elif not venue:
            raise ValueError("%s spoke in %s, which isn't on Parliament TV's main feeds: send its Parliament TV "
                             "link with the times." % (member["name"], chosen["venue"] or "a committee"))
        else:
            listed = events(chosen["day"], house) if events else dp.search_events(chosen["day"], house)
        guid = dp.pick_event(listed, venue)
        if not guid:
            raise ValueError("I found the speech (“%s”, %s) but not its Parliament TV recording: send "
                             "the link with the times." % (chosen["title"], chosen["day"]))
    yt, _ff = tools()
    _m, event_start = (manifest or dp.manifest_for)(guid, yt)
    if not event_start:
        raise ValueError("Parliament TV gave no start time for that recording.")
    a = (speech_start - event_start).total_seconds() - cd.WINDOW_MARGIN_S
    b = (speech_end - event_start).total_seconds() + cd.WINDOW_MARGIN_S
    day = datetime.date.fromisoformat(chosen["day"])
    return {"link": "https://parliamentlive.tv/Event/Index/%s" % guid, "start_in": cd.clock(max(0, a)),
            "end_in": cd.clock(b), "speech_text": row["text"],
            "found": "%s, %s (%s, %s)" % (member["name"], chosen["title"], venue or chosen["venue"],
                                          day.strftime("%A %-d %B")),
            "note": chosen.get("note") or ""}


def _page(client):
    """url -> the page's text, for src/committee_clips.py."""
    return lambda u: client.get_text(u, "clips", "committee", archive=False)


def _describe_uk_committee(member, words, first, last, topics, client, manifest=None, linked=None):
    """A question or an answer in a select or Lords committee's evidence session (src/committee_clips.py), or None
    when the message names no committee and no transcript of those days has them. `linked`: (guid, log) of the
    recording the message links to, whose session alone is read."""
    from src import committee_clips as comm
    from src import debatepack as dp
    from src import clip_describe as cd
    get_json = lambda u: client.get_json(u, "clips", "committee", archive=False)
    sessions = [x for x in comm.uk_sessions(first, last, get_json)
                if not words or max([comm.same(words, n) for n in x["committees"]] or [0]) >= 0.6]
    if linked:
        sessions = comm.recorded(sessions, linked[1])
    turns = []
    for x in sorted(sessions, key=lambda x: x["start"], reverse=True)[:UK_SESSIONS_READ]:
        got = comm.transcript(comm.document(get_json("%s/%s/Document/Html" % (comm.UK_API, x["id"]))))
        for t in comm.exchanges(got, member):
            turns.append(dict(t, day=x["day"], title=" and ".join(x["committees"]), session=x, said=got["said"]))
    if not turns:
        if words and not sessions:
            raise NotFound("I couldn't find a transcript of that committee %s. A committee's transcript takes a few days: "
                           "try later, or send the Parliament TV link with the times." % _days(first, last))
        if words:
            raise NotFound("I read that committee's transcript %s and couldn't find %s speaking in it. Send the Parliament "
                           "TV link with the times." % (_days(first, last), member["name"]))
        return None
    if words or linked:                                     # one committee: the words about the clip aren't a subject
        skip = comm.JUDGE_WORDS | comm.PLAIN | set(words or ())
        topics = [w for w in topics if cd.fold(w) not in skip]
    if (words or linked) and not topics:
        # no subject: their sharpest turn of the latest session, said so (Chris, 16 December 2026: "use judgment")
        latest = max(t["session"]["start"] for t in turns)
        turns = [dict(t, question=str(t["before"] or "")) for t in turns if t["session"]["start"] == latest]
        chosen = comm.judge(turns, [])
        if len(turns) > 1:
            chosen["note"] = "you didn't name a subject, so I picked their sharpest exchange; name one to change it"
    else:
        chosen = _pick(turns, topics)
    at = datetime.datetime.fromisoformat(chosen["session"]["start"])
    name = chosen["session"]["committees"][0]
    guid, marks = linked or comm.find_recording(name, chosen["day"], at.hour * 60 + at.minute, _page(client),
                                                dp.search_events_html)
    if not guid:
        raise ValueError("I found it in the %s's transcript (%s) but not its Parliament TV recording: send the link with "
                         "the times." % (name, chosen["day"]))
    yt, _ff = tools()
    _m, event_start = (manifest or dp.manifest_for)(guid, yt)
    if not event_start:
        raise ValueError("Parliament TV gave no start time for that recording.")
    a, b = comm.place(chosen, marks, event_start.timestamp(), said=chosen.get("said"))
    day = datetime.date.fromisoformat(chosen["day"])
    return {"link": "https://parliamentlive.tv/Event/Index/%s" % guid,
            "start_in": cd.clock(max(0, a - event_start.timestamp())), "end_in": cd.clock(b - event_start.timestamp()),
            "speech_text": chosen["text"], "estimated": True,
            "found": "%s%s, %s (%s)" % (member["name"], "'s question and the answers" if chosen["asks"] else "'s answer",
                                        name, day.strftime("%A %-d %B")),
            "note": chosen.get("note") or ""}


def _describe_uk_unnamed(text, first, last, guid, client, manifest=None):
    """A request naming no one -> the sharpest exchange (src/committee_clips.judge) of the UK committee session its
    Parliament TV link shows or its words name, or None when it points at neither."""
    from src import committee_clips as comm
    from src import debatepack as dp
    from src import clip_describe as cd
    words = comm.asked(text)
    if words is None and not guid:
        return None
    get_json = lambda u: client.get_json(u, "clips", "committee", archive=False)
    log = comm.log_times(_page(client)(comm.LOGS.format(guid))) if guid else []
    if guid:
        if not log:
            return None
        first = last = datetime.datetime.fromtimestamp(log[0][0], london()).date()
    sessions = comm.uk_sessions(first, last, get_json)
    if log:                                                 # the sessions this recording holds, by its log's words
        sessions = comm.recorded(sessions, log)
    elif words:
        sessions = [x for x in sessions if max([comm.same(words, n) for n in x["committees"]] or [0]) >= 0.6]
    if not sessions:
        if guid or words:
            raise NotFound("You didn't name anyone, so I looked for that session's transcript to pick the sharpest exchange, "
                           "but it isn't published yet (a committee's transcript takes a few days). Name the speaker, or "
                           "send the link with the start and end times.")
        return None
    turns = []
    for x in sorted(sessions, key=lambda x: x["start"], reverse=True)[:UK_SESSIONS_READ]:
        got = comm.transcript(comm.document(get_json("%s/%s/Document/Html" % (comm.UK_API, x["id"]))))
        for t in comm.all_exchanges(got):
            turns.append(dict(t, day=x["day"], session=x, said=got["said"]))
    if not turns:
        raise NotFound("I read that session's transcript but found no question and answer in it to pick from. Name the "
                       "speaker, or send the link with the start and end times.")
    topics = comm.judged_topics(text, words)
    chosen = comm.judge(turns, topics)
    name = chosen["session"]["committees"][0]
    if not guid:
        at = datetime.datetime.fromisoformat(chosen["session"]["start"])
        guid, log = comm.find_recording(name, chosen["day"], at.hour * 60 + at.minute, _page(client), dp.search_events_html)
        if not guid:
            raise ValueError("I found it in the %s's transcript (%s) but not its Parliament TV recording: send the link "
                             "with the times." % (name, chosen["day"]))
    yt, _ff = tools()
    _m, event_start = (manifest or dp.manifest_for)(guid, yt)
    if not event_start:
        raise ValueError("Parliament TV gave no start time for that recording.")
    a, b = comm.place(chosen, log, event_start.timestamp(), said=chosen.get("said"))
    day = datetime.date.fromisoformat(chosen["day"])
    asker, answerer = chosen["who"], chosen["answering"]
    # no name plate: the clip opens on the question, and the answerer's plate sat over the questioner (16 December 2026)
    return {"name": "", "judged": True, "topics": topics, "estimated": True, "link": "https://parliamentlive.tv/Event/Index/%s" % guid,
            "start_in": cd.clock(max(0, a - event_start.timestamp())), "end_in": cd.clock(b - event_start.timestamp()),
            "speech_text": chosen["text"],
            "found": "%s's question and %s's answer, %s (%s)" % (asker, answerer, name, day.strftime("%A %-d %B")),
            "note": "you didn't name anyone, so I picked the sharpest exchange I could find; name a speaker to change it"}


UK_SESSIONS_READ = 25         # evidence sessions read when the message doesn't name the committee
INTERVENTION_WORDS = 120      # another member's turn this short, between two of theirs, is an intervention


def _speeches(rows, member_id):
    """One member's speeches in a debate: their contributions with a clock,
    joined across the short interventions they took ("Will the hon. Member
    give way?"), so a speech is cut whole rather than its longest piece."""
    out, cur, gap = [], None, 0
    for r in rows:
        mine = str(r.get("member_id")) == str(member_id)
        if mine and r.get("start"):
            if cur is not None and gap <= INTERVENTION_WORDS:
                cur["text"] += " " + r["text"]
                cur["end"] = r.get("end") or cur["end"]
                cur["est_seconds"] += r.get("est_seconds") or 0
            else:
                cur = dict(r)
                out.append(cur)
            gap = 0
        elif cur is not None:
            gap += len((r.get("text") or "").split())
            if gap > INTERVENTION_WORDS:
                cur = None
    return out


def _ie_turns(xml_text, member_code, section=None):
    """[{section, title, start, next, text, code}] of one member's turns in a day's record
    (every member's, in `section` if given, when member_code is None: a supercut)."""
    import xml.etree.ElementTree as ET
    from src import oireachtas_tv as otv
    root = ET.fromstring(xml_text.encode("utf-8") if isinstance(xml_text, str) else xml_text)
    local = otv._local
    codes = {}
    for el in root.iter():
        if local(el.tag) == "TLCPerson":
            href = el.get("href") or ""
            codes[el.get("eId")] = href.rsplit("/", 1)[-1] if "/member/id/" in href else None
    seq = []
    for sec in root.iter():
        if local(sec.tag) != "debateSection":
            continue
        heading = next((" ".join("".join(h.itertext()).split()) for h in sec if local(h.tag) == "heading"), "")
        for sp in sec:
            if local(sp.tag) != "speech":
                continue
            t = None
            for el in sp.iter():
                if local(el.tag) == "recordedTime" and el.get("time"):
                    try:
                        t = otv._pdt(el.get("time"))
                    except ValueError:
                        t = None
                    break
            words = " ".join(" ".join("".join(p.itertext()).split()) for p in sp.iter() if local(p.tag) == "p")
            before = sum(len(x["text"].split()) for x in seq if x["section"] == sec.get("eId"))
            seq.append({"section": sec.get("eId"), "title": heading, "code": codes.get((sp.get("by") or "").lstrip("#")),
                        "start": t, "text": words, "before_words": before})
    timed = sorted([x for x in seq if x["start"] is not None], key=lambda x: x["start"])
    out = []
    for x in seq:
        if (x["code"] != member_code if member_code else not x["code"]) or x["start"] is None \
                or len(x["text"].split()) < 25 or (section and x["section"] != section):
            continue
        x["next"] = next((y["start"] for y in timed if y["start"] > x["start"]), None)
        out.append(x)
    return out


IE_COMMITTEES_READ = 40


def _describe_ie_committee(member, words, first, last, topics, client, log=print, only=None):
    """One member's speech in an Oireachtas committee, or None when the record of those days doesn't have one."""
    from src import committee_clips as comm
    from src import oireachtas_tv as otv
    from src import ie_live
    turns, read = [], 0
    get_json = lambda u: client.get_json(u, "clips", "ie-committees", archive=False)
    for day, slug, name in comm.ie_meetings(first, last, get_json):
        page = slug.replace("_", "-")
        if only and page != only or comm.same(words, name) < 0.6 or read >= IE_COMMITTEES_READ:
            continue
        read += 1
        try:
            raw = client.get_text(ie_live.RECORD.format(slug, day), otv.FEED, "clip-%s-%s" % (slug, day))
            turns += [dict(t, day=day, page=page, committee=name) for t in _ie_turns(raw, member["id"])]
        except Exception as exc:                            # noqa: BLE001 - a meeting whose record isn't out
            log("  clip describe: %s record %s: %s" % (slug, day, exc))
    if not turns:
        return None
    t = _pick(turns, topics)
    a, b = _ie_window(t, [])                                # the record's own ten-minute marks
    hms = lambda e: datetime.datetime.fromtimestamp(e, tz=otv.dublin()).strftime("%H:%M:%S")
    d = datetime.date.fromisoformat(t["day"])
    return {"link": otv.vod_day_url(t["page"], t["day"]), "start_in": hms(a), "end_in": hms(b), "speech_text": t["text"],
            "found": "%s, %s (%s, %s)" % (member["name"], (t["title"] or "the meeting").split(" - ")[-1], t["committee"],
                                          d.strftime("%A %-d %B")),
            "note": t.get("note") or ""}


def _describe_ie(member, house, first, last, topics, client, log=print):
    from src import oireachtas_tv as otv
    from src import ie_live
    from src import clip_describe as cd
    turns = []
    day = last
    while day >= first and len(turns) < 40:
        if day.weekday() < 5:
            try:
                raw = client.get_text(ie_live.RECORD.format(house, day.isoformat()), otv.FEED,
                                      "clip-%s-%s" % (house, day.isoformat()))
            except Exception:                               # noqa: BLE001 - no sitting that day
                raw = None
            if raw:
                try:
                    for t in _ie_turns(raw, member["id"]):
                        turns.append(dict(t, day=day.isoformat()))
                except Exception as exc:                    # noqa: BLE001
                    log("  clip describe: %s record %s: %s" % (house, day, exc))
        day -= datetime.timedelta(days=1)
    if not turns:
        raise NotFound("I couldn't find %s speaking in the %s record %s. The record can take a day to appear: "
                         "send the Oireachtas TV link with the times." % (member["name"],
                                                                         lw.HOUSE_NAMES.get(house, house),
                                                                         _days(first, last)))
    t = _pick(turns, topics)
    a, b = _ie_window(t, _ie_items(client, house, t["day"]))
    hms = lambda e: datetime.datetime.fromtimestamp(e, tz=otv.dublin()).strftime("%H:%M:%S")
    d = datetime.date.fromisoformat(t["day"])
    return {"link": otv.vod_day_url(house, t["day"]), "start_in": hms(a), "end_in": hms(b),
            "speech_text": t["text"],
            "found": "%s, %s (%s, %s)" % (member["name"], (t["title"] or "the debate").split(" - ")[-1],
                                          lw.HOUSE_NAMES.get(house, house), d.strftime("%A %-d %B")),
            "note": t.get("note") or ""}


IE_WORDS_PER_SECOND = 2.5


def _ie_items(client, house, day):
    """The day page's items [{time 'HH:MM', title}], or [] when it can't be read."""
    from src import oireachtas_tv as otv
    try:
        return otv.day_items(client.get_text(otv.vod_day_url(house, day), otv.FEED, "clip-day-%s-%s" % (house, day)))
    except Exception:                                       # noqa: BLE001
        return []


def _ie_window(turn, items):
    """(start, end) epoch seconds to hear for one turn.

    The record's recordedTime is coarse (ten-minute marks, 2 December 2026:
    Leaders' Questions' speeches all read 12:00 or 12:10), so the turn is
    placed from its item's start on the day page ("12:02 Leaders' Questions")
    plus the words spoken before it in that section at spoken pace, with a
    margin that grows the further in it is, and kept inside the record's marks."""
    from src import clip_describe as cd
    from src import oireachtas_tv as otv
    length = len(turn["text"].split()) / IE_WORDS_PER_SECOND
    item_start = None
    title = cd.fold(turn.get("title") or "")
    for it in items or []:
        name = cd.fold(it.get("title") or "").rstrip(". ")
        if name and (name in title or title in name) and re.fullmatch(r"\d{1,2}:\d{2}", it.get("time") or ""):
            item_start = otv.clock(turn["day"], it["time"])
            break
    if item_start is not None:
        into = turn.get("before_words", 0) / IE_WORDS_PER_SECOND
        est = item_start + 10 + into
        margin = cd.WINDOW_MARGIN_S + min(240.0, 0.12 * into)
        a, b = est - margin, est + length + margin
        if turn.get("start"):
            a = max(a, turn["start"] - cd.WINDOW_MARGIN_S)
        if turn.get("next"):
            b = min(b, turn["next"] + length + cd.WINDOW_MARGIN_S)
        if b - a > 60:
            return a, b
    a = turn["start"] - cd.WINDOW_MARGIN_S
    nxt = turn.get("next") or turn["start"] + 600
    return a, max(nxt, turn["start"] + length) + cd.WINDOW_MARGIN_S


def _days(first, last):
    if first == last:
        return "on %s" % first.strftime("%A %-d %B")
    return "between %s and %s" % (first.strftime("%-d %B"), last.strftime("%-d %B"))


# -- supercuts of a debate on our issues (src/supercut.py) ------------------------------
#
# Chris, 3 December 2026: "Also make it so it can do supercuts of debates on our
# issues". A request naming the debate (or carrying its link) and the day is
# found in the record; src/supercut.py picks a passage per speaker, both sides
# by default; each is cut as a clip of its own (house style, or clean) and the
# shapes are joined in debate order.

SUPERCUT_WORDS = {"supercut", "super", "montage", "highlight", "highlights", "round", "roundup", "compilation",
                  "mash", "mashup", "best", "bits", "side", "allies", "supporters", "opponents", "opponent",
                  "against", "other", "seconds", "second", "secs", "minutes", "minute", "mins", "clean", "logo",
                  "logos", "captions", "subs", "subtitles", "unbranded", "branding", "graphics", "raw", "issues",
                  "issue"}
SITTING_DAYS_LOOKED = 10


def _issue_area(text):
    """The taxonomy area a debate's words are most about (None when none)."""
    from src import filter as filt
    tax = filt.load_taxonomy(os.path.join(ROOT, "config", "taxonomy.yaml"))
    best = (0, None)
    for area in sorted(tax.terms):
        if area == 11:
            continue
        hits = lw.mentions(text, patterns_for([area]))
        if hits > best[0]:
            best = (hits, area)
    return best[1]


def describe_supercut(text, conn, client=None, today=None, events=None, manifest=None, log=print):
    """A supercut request in words -> {kind: 'supercut', parts: [part requests], ...}.
    Raises ValueError with what to send instead when nothing fits."""
    from src import clip_describe as cd
    from src import oireachtas_tv as otv
    from src import supercut as su
    today = today or datetime.datetime.now(london()).date()
    link = None
    for m in re.finditer(r"<(https?://[^>|\s]+)(?:\|[^>]*)?>|(https?://\S+)", text or ""):
        u = (m.group(1) or m.group(2) or "").rstrip(".,;)")
        if lw.parse_link(u)[0] or otv.is_link(u):
            link = u
            break
    topics = [w for w in cd.topic_words(text) if w not in SUPERCUT_WORDS]
    first, last = cd.when(text, today)
    client = client or _client()
    side = su.side_wanted(text)
    base = {"kind": "supercut", "shapes": cd.shapes(text), "clean": cd.clean(text), "side": side,
            "target": su.target_seconds(text), "topics": topics}
    ie_link = otv.parse_link(link)[0] if link else None
    if ie_link or (not link and re.search(r"\b(d[aá]il|seanad|td|tds|senators?|oireachtas)\b", cd.fold(text))):
        if ie_link:
            first = last = datetime.date.fromisoformat(otv.parse_link(link)[1])
        found = _supercut_ie(conn, ie_link, first, last, topics, client, log=log)
    else:
        found = _supercut_uk(conn, lw.parse_link(link)[0] if link else None, first, last, topics, client,
                             events=events, manifest=manifest, log=log)
    base.update(found)
    parts = su.choose_speeches(found.pop("speeches"), patterns_for([base.get("area")] if base.get("area") else []),
                               target=base["target"], side=side)
    base.pop("speeches", None)
    if not parts:
        raise ValueError("I found “%s” but no one in it %son our issues: nothing to put in a supercut." % (
            base["title"], {"ally": "on our side ", "opponent": "against us "}.get(side, "")))
    base["parts"] = [{"kind": "archive", "link": base["link"], "start_in": p["start_in"], "end_in": p["end_in"],
                      "speech_text": p["text"], "name": p["name"], "party": p.get("party") or "",
                      "side": p.get("side") or "open", "passage": True, "no_site": True,
                      "areas": [base["area"]] if base.get("area") else [], "clean": base["clean"]} for p in parts]
    return base


def _supercut_uk(conn, guid, first, last, topics, client, events=None, manifest=None, log=print):
    """The best-matching Commons or Lords debate in the days asked (latest first) and its speeches."""
    from src import debatepack as dp
    from src import clip_describe as cd
    from src import supercut as su
    issue = patterns_for([])
    found = []
    day = last
    looked = 0
    while day >= first and looked < SITTING_DAYS_LOOKED:
        if day.weekday() < 5:
            looked += 1
            for house in ("Commons", "Lords"):
                try:
                    have = dp._find_debate_once(client, day.isoformat(), "", house)
                except Exception as exc:                    # noqa: BLE001
                    log("  supercut: Hansard %s %s: %s" % (house, day, exc))
                    have = []
                for title, sec, ext in have:
                    score = cd.score_text(title, topics) * 10 + lw.mentions(title, issue)
                    if score:
                        found.append((score, day.isoformat(), title, sec, ext, house))
        day -= datetime.timedelta(days=1)
    if not found:
        raise ValueError("I couldn't find a debate called that in Hansard %s. Name the debate as Hansard "
                         "titles it (\"Assisted Dying\", \"Terminally Ill Adults (End of Life) Bill\") and the day."
                         % _days(first, last))
    _score, day, title, sec, ext, house = max(found, key=lambda f: (f[0], f[1]))
    title = " ".join(title.split())
    rows = [r for r in dp.contributions(dp.fetch_debate(client, ext) or {}, day) if r.get("start")]
    if not rows:
        raise ValueError("Hansard has “%s” on %s but no times for its speeches yet: try again later." % (title, day))
    area = _issue_area(" ".join(r["text"] for r in rows))
    venue = UK_VENUES.get((sec or "").lower()) or ("House of Lords" if house == "Lords" else "House of Commons")
    if not guid:
        listed = events(day, house) if events else dp.search_events(day, house)
        guid = dp.pick_event(listed, venue)
        if not guid:
            raise ValueError("I found “%s” (%s) but not its Parliament TV recording: send its link with "
                             "\"supercut\"." % (title, day))
    yt, _ff = tools()
    _m, event_start = (manifest or dp.manifest_for)(guid, yt)
    if not event_start:
        raise ValueError("Parliament TV gave no start time for that recording.")
    people = {str(m["id"]): m for m in members(conn, house)}
    speeches = []
    for mid in dict.fromkeys(r["member_id"] for r in rows if r.get("member_id") and not r.get("chair")):
        who = people.get(str(mid)) or {}
        for sp in _speeches(rows, mid):
            end = sp["end"] or sp["start"] + datetime.timedelta(seconds=sp["est_seconds"])
            a = (sp["start"] - event_start).total_seconds() - cd.WINDOW_MARGIN_S
            b = (end - event_start).total_seconds() + cd.WINDOW_MARGIN_S
            placed = score_of(conn, {"id": mid, "house": house}, area).get("placement") if area else ""
            speeches.append({"member_id": mid, "name": who.get("name") or sp["name"],
                             "party": who.get("party") or sp.get("party") or "",
                             "side": lw.side_of(placed), "text": sp["text"], "start": sp["start"],
                             "start_in": cd.clock(max(0, a)), "end_in": cd.clock(b), "chair": sp.get("chair")})
    speeches.sort(key=lambda s: s["start"])
    d = datetime.date.fromisoformat(day)
    return {"title": title, "venue": venue, "day": d.strftime("%A %-d %B"), "area": area,
            "link": "https://parliamentlive.tv/Event/Index/%s" % guid, "speeches": speeches,
            "found": "%s (%s, %s)" % (title, venue, d.strftime("%A %-d %B"))}


def _supercut_ie(conn, house, first, last, topics, client, log=print):
    """The best-matching Dáil or Seanad debate in the store's speeches (ie_speeches) and its turns."""
    from src import clip_describe as cd
    from src import oireachtas_tv as otv
    from src import ie_live
    if conn is None:
        raise ValueError("The Monitor's store isn't here, so I can't find the debate.")
    rows = conn.execute("SELECT date, chamber, debate_section, section_title, COUNT(*), "
                        "SUM(CASE WHEN matched_terms IS NOT NULL AND matched_terms NOT IN ('', '[]') THEN 1 ELSE 0 END) "
                        "FROM ie_speeches WHERE date BETWEEN ? AND ? AND chamber IN ('dail', 'seanad') "
                        "AND committee IS NULL GROUP BY date, chamber, debate_section, section_title",
                        (first.isoformat(), last.isoformat())).fetchall()
    scored = [(cd.score_text(r[3] or "", topics) * 10 + (r[5] or 0), r[0], r) for r in rows
              if (not house or r[1] == house)]
    scored = [s for s in scored if s[0]]
    if not scored:
        raise ValueError("I couldn't find a Dáil or Seanad debate like that %s in the record. Name the debate "
                         "(\"Leaders' Questions\", the bill's name) and the day." % _days(first, last))
    _s, day, (day, chamber, section, title, _n, _m) = max(scored, key=lambda s: (s[0], s[1]))
    raw = client.get_text(ie_live.RECORD.format(chamber, day), otv.FEED, "supercut-%s-%s" % (chamber, day))
    turns = _ie_turns(raw, None, section=section)
    if not turns:
        raise ValueError("The record for “%s” (%s) has no speeches with times yet." % (title, day))
    area = _issue_area(" ".join(t["text"] for t in turns))
    items = _ie_items(client, chamber, day)
    people = {p["id"]: p for p in ie_members(conn, chamber)}
    hms = lambda e: datetime.datetime.fromtimestamp(e, tz=otv.dublin()).strftime("%H:%M:%S")
    speeches = []
    for t in turns:
        a, b = _ie_window(dict(t, day=day), items)
        who = people.get(t["code"]) or {}
        speeches.append({"member_id": t["code"], "name": who.get("name") or t["code"], "party": who.get("party") or "",
                         "side": "open", "text": t["text"], "start": a, "start_in": hms(a), "end_in": hms(b)})
    d = datetime.date.fromisoformat(day)
    venue = lw.HOUSE_NAMES.get(chamber, chamber)
    return {"title": (title or "the debate").split(" - ")[-1], "venue": venue, "day": d.strftime("%A %-d %B"),
            "area": area, "link": otv.vod_day_url(chamber, day), "speeches": speeches,
            "found": "%s (%s, %s)" % ((title or "the debate").split(" - ")[-1], venue, d.strftime("%A %-d %B"))}


def join_command(ff, paths, out, key):
    """The supercut's join: the concat filter, sound kept on picture (src/socialcut.join_command)."""
    from src import socialcut as sc
    return sc.join_command(ff, paths, out, lw.encoder(has_videotoolbox(ff), key))


def supercut_request(req, cfg, yt, ff, conn, log=print, cut=None):
    """Cut each part (cut_request, house style or clean) and join the shapes in
    debate order. -> {files: {shape: path}, seconds, parts, ...}."""
    cut = cut or cut_request
    rid = req["id"]
    shapes = req.get("shapes") or ["portrait"]
    done = []
    for i, part in enumerate(req["parts"]):
        sub = dict(part, id="%s-p%d" % (rid, i + 1), shapes=shapes, clean=req.get("clean"))
        try:
            clip = cut(sub, cfg, yt, ff, conn, log=log)
        except Exception as exc:                            # noqa: BLE001 - one speaker missing is not the end
            log("  supercut %s: part %d (%s): %s" % (rid, i + 1, part.get("name"), exc))
            continue
        at = datetime.datetime.fromtimestamp(clip["start"], tz=london()).strftime("%H:%M:%S") \
            if clip.get("start") else ""
        done.append(dict(part, files=clip.get("files") or {}, seconds=clip.get("seconds") or 0,
                         framing=clip.get("framing") or "", source_link=clip.get("link") or "", source_at=at))
    if not done:
        raise ValueError("None of the speeches could be cut.")
    folder = os.path.join(LIVE, "supercuts", rid)
    os.makedirs(folder, exist_ok=True)
    files = {}
    for k in list(dict.fromkeys(list(shapes) + ["portrait"])):
        paths = [p["files"].get(k) for p in done]
        if not all(paths):
            continue
        out = os.path.join(folder, "supercut-%s-%s.mp4" % (rid[-10:], k))
        run(join_command(ff, paths, out, k), timeout=900)
        files[k] = out
    return {"files": files, "seconds": round(sum(p["seconds"] for p in done), 1), "parts": done,
            "framing": framing_of([(p.get("name") or "part %d" % (i + 1), p) for i, p in enumerate(done)]),
            "missing": len(req["parts"]) - len(done)}


# -- the content engine's video requests (citizengo-meta-reports collector/clip-queue.js) --
#
# Chris, 1 December 2026: "Is it possible to have it automatically suggest video
# from key debates in the content engine but rather than spend tokens generating
# the videos work in a way of requesting it?" So the engine's Cut it (and Tools ›
# Clip a video for Parliament TV and Oireachtas TV links) is cut here, for free,
# beside the page's queue; and every short clip the live watcher cut from a key
# debate is offered to the engine's morning run as footage (engine_sources key_clips).

ENGINE_SENT = os.path.join(LIVE, "engine-suggested.json")
# Tools › Clip a video's versions -> our shapes.
ENGINE_VERSIONS = {"reel": "vertical", "facebook": "portrait", "x": "landscape"}


def engine_setup():
    ec = settings("engine")
    if ec.get("enabled") is False:
        return None
    base = os.path.expanduser(os.environ.get("META_REPORTS") or ec.get("dir") or "~/runner/meta-reports")
    script = os.path.join(base, "collector", "clip-queue.js")
    if not os.path.exists(script):
        return None
    return dict(ec, dir=base, script=script, every_seconds=ec.get("every_seconds") or 90, last=0.0)


def engine_node(engine, *args, timeout=600, runner=subprocess.run):
    """Run one of the engine's collector scripts; -> its last stdout line parsed, or raises."""
    script = engine["script"] if args[0] != "upload" else os.path.join(engine["dir"], "collector", "clip-upload.js")
    rest = list(args[1:]) if args[0] == "upload" else list(args)
    out = runner(["node", script] + rest, capture_output=True, text=True, timeout=timeout, cwd=engine["dir"],
                 stdin=subprocess.DEVNULL)
    if out.returncode:
        raise RuntimeError((out.stderr or out.stdout or "failed").strip()[-300:])
    last = (out.stdout or "").strip().splitlines()[-1:] or [""]
    try:
        return json.loads(last[0])
    except ValueError:
        return last[0]


def engine_requests(engine, cfg, yt, ff, conn, node=None, cut=None, find=None, log=print):
    node = node or (lambda *a: engine_node(engine, *a))
    cut = cut or cut_request
    try:
        queue = node("list") or []
    except Exception as exc:                                # noqa: BLE001
        log("  engine: %s" % exc)
        return []
    done = []
    for r in queue if isinstance(queue, list) else []:
        rid = r["id"]
        try:
            node("mark", rid, "cutting")
        except Exception as exc:                            # noqa: BLE001
            log("  engine %s: %s" % (rid, exc))
            continue
        req = {"id": "eng-" + re.sub(r"[^a-z0-9]", "", rid.lower())[-24:], "kind": "archive", "link": r.get("url") or "",
               "start_in": r.get("start") or "", "end_in": r.get("end") or "", "name": r.get("speaker") or "",
               "from": "engine"}
        try:
            if r.get("kind") == "suggestion":
                engine_approved(r, req, cfg, yt, ff, conn, node, cut, find=find, log=log)
                done.append((rid, "ready"))
                continue
            clip = cut(req, cfg, yt, ff, conn)
            files = clip.get("files") or {}
            if clip.get("framing"):                         # kept on the request as its reason, for the desk
                node("mark", rid, "cutting", clip["framing"][:300])
            if r.get("kind") == "clip":
                want = [v for v in (r.get("versions") or list(ENGINE_VERSIONS)) if v in ENGINE_VERSIONS]
                have = [(v, files.get(ENGINE_VERSIONS[v])) for v in want if files.get(ENGINE_VERSIONS[v])]
                if not have:
                    raise ValueError("The cut made none of the versions asked for.")
                for i, (v, path) in enumerate(have):
                    node("upload", rid, r.get("team") or "uk", v, path, *(["--last"] if i == len(have) - 1 else []))
            else:
                path = files.get("vertical") or files.get("landscape")
                if not path:
                    raise ValueError("The cut failed.")
                node("attach", rid, path, path)
            done.append((rid, "ready"))
        except Exception as exc:                            # noqa: BLE001
            log("  engine %s: %s" % (rid, exc))
            try:
                node("mark", rid, "failed", str(exc)[:200])
            except Exception:                               # noqa: BLE001
                pass
            done.append((rid, "failed"))
    return done


# Chris, 6 December 2026 ("Can we suggest videos for the content engine and have them be requested if
# approved?", then "BUILD IT"): src/clip_suggest.py offers recent speeches on our issues from every chamber this
# lane cuts by name; the desk's Approve turns one to "requested"; here it is found and cut exactly as the same
# words sent to James Bot would be (the chamber's own reader, its house style, every shape, the speaker centred),
# every shape is stored beside the request, and the clip goes on a new draft in the engine's Review with its text.
ENGINE_SHAPES = (("reel", "vertical"), ("facebook", "portrait"), ("x", "landscape"))


def engine_find(ask, conn, find=None, fetched=None, log=print):
    """The approved suggestion's words -> the lane's request, as for a James Bot tag in words."""
    from src import file_clips as fc
    tag = {"text": ask, "ts": "0", "channel": "engine"}
    req = (fetched or fc.fetched)(tag, conn)
    if req is None:
        req = (find or (lambda text: describe(text, conn, log=log)))(ask)
    return req


def engine_approved(r, req, cfg, yt, ff, conn, node, cut, find=None, fetched=None, log=print):
    """One approved suggestion: found, cut, its shapes stored, delivered as a draft in Review."""
    from src import clip_suggest as cs
    rid = r["id"]
    if r.get("ask"):
        got = engine_find(r["ask"], conn, find=find, fetched=fetched, log=log)
        found = got.pop("found", "")
        warning = got.pop("warning", "") if isinstance(got.get("warning"), str) else ""
        req = dict(got, id=req["id"], **{"from": "engine"})
    else:
        found, warning = "", ""                     # a key-debate clip: its Parliament TV / Oireachtas TV span
    clip = cut(req, cfg, yt, ff, conn)
    files = clip.get("files") or {}
    shapes = [(v, files.get(k)) for v, k in ENGINE_SHAPES if files.get(k)]
    if not shapes:
        raise ValueError("The cut made no shapes.")
    team = r.get("team") or "uk"
    for v, path in shapes:
        node("upload", rid, team, v, path)
    draft = cs.draft_text(dict(clip, found=found, warning="; ".join(x for x in (warning, clip.get("framing")) if x)), r)
    tmp = os.path.join(LIVE, "engine-draft-%s.json" % re.sub(r"[^a-z0-9-]", "-", rid.lower())[-60:])
    os.makedirs(LIVE, exist_ok=True)
    with open(tmp, "w") as fh:
        json.dump(draft, fh, ensure_ascii=False)
    main_file = files.get("portrait") or shapes[0][1]
    node("deliver", rid, main_file, tmp)
    return clip


def _hms(secs):
    secs = max(0, int(round(secs)))
    return "%d:%02d:%02d" % (secs // 3600, secs % 3600 // 60, secs % 60)


def engine_clips(days=(), live=None):
    """Short clips the live watcher cut from key debates, as the engine's footage."""
    from src import oireachtas_tv as otv
    live = live or LIVE
    teams = settings("engine").get("teams") or {"uk": "uk"}
    out = []
    for day in days:
        for path in sorted(glob.glob(os.path.join(live, "%s-*" % day, "state.json"))):
            st = lw.load_state(path)
            team = teams.get(st.get("parliament") or "uk")
            if not team or not st.get("event"):
                continue
            ev0 = None
            if st.get("event_start"):
                ev0 = datetime.datetime.fromisoformat(st["event_start"].replace("Z", "+00:00")).timestamp()
            for cid, c in sorted((st.get("clips") or {}).items()):
                if c.get("kind") != "short" or not (c.get("files") or c.get("site")) or c.get("start") is None:
                    continue
                m = c.get("member") or {}
                if st.get("parliament") == "ie":
                    tz = otv.dublin()
                    a = datetime.datetime.fromtimestamp(c["start"], tz=tz).strftime("%H:%M:%S")
                    b = datetime.datetime.fromtimestamp(c["end"], tz=tz).strftime("%H:%M:%S")
                    url, place = otv.post_link(st.get("house") or "dail", c["start"]), "Oireachtas"
                elif ev0 is not None:
                    a, b = _hms(c["start"] - ev0), _hms(c["end"] - ev0)
                    url = "https://parliamentlive.tv/Event/Index/%s?in=%s" % (st["event"], a)
                    place = "Westminster"
                else:
                    continue
                out.append({"id": "live-" + re.sub(r"[^a-z0-9-]", "-", cid.lower())[:100], "team": team, "url": url,
                            "start": a, "end": b, "who": m.get("name") or "", "party": m.get("party") or "",
                            "title": st.get("title") or "", "quote": (c.get("passage") or "")[:600],
                            "dated": day, "place": place})
    return out


RANK_EVERY = 3600          # seconds between looks for speeches to suggest (src/clip_suggest.py)
_RANKED = {"at": 0.0}


def ranked_suggestions(conn, today=None, now=None, log=print):
    """Speeches to approve, from every chamber the lane cuts by name: at most once an hour."""
    from src import clip_suggest as cs
    now = time.time() if now is None else now
    if conn is None or now - _RANKED["at"] < RANK_EVERY:
        return []
    _RANKED["at"] = now
    try:
        return cs.suggestions(conn, today=today, log=log)
    except Exception as exc:                                # noqa: BLE001 - suggestions never stop the lane
        log("  clip suggestions: %s" % exc)
        return []


def engine_suggest(engine, node=None, today=None, conn=None, log=print):
    """Offer today's and yesterday's key-debate clips to the engine, and the hour's speeches to approve, each
    once."""
    node = node or (lambda *a: engine_node(engine, *a))
    today = today or datetime.datetime.now(london()).date()
    days = [(today - datetime.timedelta(days=n)).isoformat() for n in (1, 0)]
    sent = set(json.load(open(ENGINE_SENT))) if os.path.exists(ENGINE_SENT) else set()
    new = [c for c in engine_clips(days) + ranked_suggestions(conn, today=today, log=log) if c["id"] not in sent]
    if not new:
        return 0
    tmp = os.path.join(LIVE, "engine-suggest.json")
    os.makedirs(LIVE, exist_ok=True)
    with open(tmp, "w") as fh:
        json.dump(new, fh, ensure_ascii=False)
    try:
        node("suggest", tmp)
    except Exception as exc:                                # noqa: BLE001
        log("  engine suggest: %s" % exc)
        return 0
    sent.update(c["id"] for c in new)
    with open(ENGINE_SENT, "w") as fh:
        json.dump(sorted(sent)[-2000:], fh)
    return len(new)


def purge(args):
    days = args.days or int(settings("uk").get("keep_days") or 30)
    cutoff = time.time() - days * 86400
    gone = 0
    for d in (glob.glob(os.path.join(LIVE, "*", "windows")) + glob.glob(os.path.join(LIVE, "*", "chunks"))
              + glob.glob(os.path.join(LIVE, "*", "final"))):
        for f in glob.glob(os.path.join(d, "*")):
            if os.path.isfile(f) and os.path.getmtime(f) < cutoff:
                os.remove(f)
                gone += 1
    print("purged %d fetched file(s) older than %d days" % (gone, days))
    helper = os.environ.get("LIVE_PUBLISH")
    if helper:
        subprocess.run(["node", helper, "purge", str(int(settings("uk").get("site_days") or 7))],
                       timeout=600, stdin=subprocess.DEVNULL)
    return 0


def rebuild_catalogue(args):
    """Seed or repair the clips catalogue from the sittings kept on the Mini (data/live/<date>-<sitting>/, or
    --root, a backup with the same layout). --republish also puts each clip's kept shapes and its day's page files
    back in the Blob store from the local copies, for a clip the site purged before the catalogue kept it."""
    root = args.root or LIVE
    entries = []
    have = json.load(open(CATALOGUE, encoding="utf-8")) if os.path.exists(CATALOGUE) else {"clips": []}
    entries = have.get("clips") or []
    put = 0
    for folder in sorted(glob.glob(os.path.join(root, "*", ""))):
        name = os.path.basename(folder.rstrip(os.sep))
        day, sitting = name[:10], name[11:]
        if not re.match(r"^\d{4}-\d{2}-\d{2}$", day) or not re.match(r"^[A-Za-z0-9_-]{1,40}$", sitting):
            continue
        st = lw.load_state(os.path.join(folder, "state.json"))
        view = json.load(open(os.path.join(folder, "site.json"), encoding="utf-8")) if os.path.exists(os.path.join(folder, "site.json")) else {}
        title, house = st.get("title") or view.get("title") or "", st.get("house") or view.get("house") or ""
        own = json.load(open(os.path.join(folder, "own.json"), encoding="utf-8")) if os.path.exists(os.path.join(folder, "own.json")) else {}
        clips = list((st.get("clips") or {}).values()) if isinstance(st.get("clips"), dict) else []
        clips += own.get("clips") or []
        for c in clips:
            if not c.get("id") or not isinstance(c.get("files"), dict):
                continue
            site = c.get("site") or {k: lw.site_path(day, sitting, c["id"], k) for k in lw.KEEP_SHAPES if c["files"].get(k)}
            if args.republish:
                for key in lw.KEEP_SHAPES:
                    local = c["files"].get(key)
                    if local and not os.path.isabs(local):
                        local = os.path.join(folder, local)
                    if local and os.path.exists(local) and publish(local, site.get(key) or lw.site_path(day, sitting, c["id"], key),
                                                                   "text/plain" if key == "srt" else "video/mp4"):
                        put += 1
            entries = lw.catalogue_add(entries, lw.catalogue_entry(day, sitting, dict(c, site=site), title, house))
        if args.republish:
            for local, target in (("site.json", "state.json"), ("own-site.json", "own.json")):
                if os.path.exists(os.path.join(folder, local)):
                    publish(os.path.join(folder, local), "live/%s/%s/%s" % (day, sitting, target), "application/json")
            if sitting.startswith("arc-"):
                sitting_index(day, sitting)
    os.makedirs(LIVE, exist_ok=True)
    with open(CATALOGUE, "w", encoding="utf-8") as fh:
        json.dump({"clips": entries}, fh, ensure_ascii=False)
    sent = publish(CATALOGUE, "live/clips.json", "application/json")
    print("catalogue: %d clip(s)%s; %d file(s) put back%s" % (len(entries), "" if sent else " (not published: no LIVE_PUBLISH)",
                                                              put, "" if args.republish else " (no --republish)"))
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    w = sub.add_parser("watch")
    w.add_argument("--date")
    w.add_argument("--term")
    w.add_argument("--area", type=int)
    w.add_argument("--parliament", default="uk", choices=("uk", "ie"),
                   help="ie: the Dáil or Seanad on Oireachtas TV (src/oireachtas_tv.py)")
    w.add_argument("--house", help="Commons or Lords (default Commons); with --parliament ie: dail or seanad")
    w.add_argument("--venue", help="e.g. 'Westminster Hall' (default the chamber)")
    w.add_argument("--event", help="a parliamentlive.tv event guid or URL")
    w.add_argument("--note")
    w.add_argument("--minutes", type=int, help="stop after this many minutes (a trial run)")
    w.add_argument("--wait", action="store_true", help="keep looking for the sitting until it starts")
    sv = sub.add_parser("serve", help="cut the clips staff ask for on the page")
    sv.add_argument("--until", help="London time to stop (default serve_until, 23:30)")
    sv.add_argument("--once", action="store_true", help="look once and stop")
    p = sub.add_parser("purge")
    p.add_argument("--days", type=int)
    c = sub.add_parser("catalogue", help="seed or repair the Clips page's list from the kept sittings")
    c.add_argument("--root", help="a folder laid out like data/live/ (a backup)")
    c.add_argument("--republish", action="store_true", help="put the kept shapes and page files back on the site")
    args = ap.parse_args(argv)
    return {"watch": watch, "serve": serve, "purge": purge, "catalogue": rebuild_catalogue}[args.cmd](args)


if __name__ == "__main__":
    sys.exit(main())
