"""Clip speeches from the live stream onto the staff site, as they happen.

    python3 tools/live_clip.py watch                  # today's flagged debate (config/debate_watch.yaml)
    python3 tools/live_clip.py watch --term "Assisted Dying" --area 2 --house Commons
    python3 tools/live_clip.py watch --event <parliamentlive guid> --area 2 --minutes 30
    python3 tools/live_clip.py serve                  # cut the clips staff ask for on the page
    python3 tools/live_clip.py purge                  # delete fetched footage past keep_days

Chris, 28 November 2026: "live post parliamentary debates ... clip and post
speeches as soon as they happen"; 29 November: "a place where I can
automatically grab or download the video and share from there ... in the
debate packs section ... transcribe and score live as the debate is
happening". So the listener (src/livewatch.py) puts the sitting's state and
every clip on the staff site's Key debate today page (debate-packs/today.html,
partner_site/api/live.js) through the site's own Blob store
(tools/live_publish.mjs). No Slack, no new keys, nothing posted by the monitor.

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


def score_of(conn, member, area):
    """{placement, record}: the monitor's 5CA column on the area and the last vote."""
    if conn is None or not member or not area:
        return {}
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


def run(cmd, timeout=900):
    out = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, stdin=subprocess.DEVNULL)
    if out.returncode:
        raise RuntimeError((out.stderr or out.stdout).strip()[-300:])
    return out


def fetch_span(yt, ff, manifest, start, end, out_path, height):
    """The live stream between two wall-clock times, as an mp4, copied segment
    by segment with no re-encoding (the live manifest honours start/end;
    src/debatepack.window_is_honoured)."""
    from src import debatepack as dp
    cmd = [yt, "--no-warnings", "-f", dp.format_selector(height), "--merge-output-format", "mp4",
           "--ffmpeg-location", ff, "-o", out_path, dp.window_url(manifest, start, end)]
    run(cmd, timeout=600)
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
    return path.replace("\\", "\\\\").replace(":", "\\:").replace("'", "\\'").replace(",", "\\,")


def render(folder, clip, member, cfg, ff, transcript, chunks, fetch=None, log=print):
    """Cut one clip in every format in ONE ffmpeg pass, from the sitting the
    Mini has already recorded (Chris, 29 November 2026: "All social cuts with
    logos must be available minutes after a speech has been made"). The
    captions are timed on the live transcript's own words, so nothing is
    transcribed twice. Only when the recording has a hole is the span fetched
    again from Parliament (`fetch(start, end, path)`).
    -> {raw, landscape, vertical, square, portrait, srt, seconds}, or None."""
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
    plan = lw.concat_plan(chunks, start, end)
    if plan:
        parts, offset = plan
        listing = os.path.join(wdir, cid + ".concat.txt")
        with open(listing, "w") as fh:
            for path, keep in parts:
                fh.write("file '%s'\noutpoint %.3f\n" % (path.replace("'", "'\\''"), keep))
        source = ["-f", "concat", "-safe", "0", "-i", listing]
    elif fetch:
        log("  %s: not all recorded here; fetching it from Parliament" % cid)
        window = os.path.join(wdir, cid + "-window.mp4")
        a = datetime.datetime.fromtimestamp(start - lw.CUT_MARGIN_S, tz=datetime.timezone.utc)
        b = datetime.datetime.fromtimestamp(end + lw.CUT_MARGIN_S, tz=datetime.timezone.utc)
        fetch(a, b, window)
        source, offset = ["-i", window], lw.CUT_MARGIN_S
    else:
        return None
    heard = [(w, x - start, y - start) for w, x, y in transcript if x >= start - 0.05 and y <= end + 0.6]
    name = (member or {}).get("name") or ""
    party = (member or {}).get("party") or ""
    passage = clip["passage"]
    house_style = (cfg.get("edits") or "trim-only") == "full"
    stem = os.path.join(final, cid)
    fontsdir = os.path.join(wdir, "fonts")
    logo = os.path.abspath(sc.LOGO) if house_style and os.path.exists(sc.LOGO) else None
    if house_style:
        sc.copy_fonts(fontsdir)
    keys = [f[0] for f in lw.FORMATS]
    social = [k for k in keys if k != "raw"]
    graph = ["[0:v]scale=1920:1080:force_original_aspect_ratio=decrease:flags=lanczos,"
             "pad=1920:1080:(ow-iw)/2:(oh-ih)/2,fps=25,format=yuv420p,split=%d%s"
             % (len(keys), "".join("[s%s]" % k for k in keys))]
    if logo:
        graph.append("[1:v]split=%d%s" % (len(social), "".join("[l%s]" % k for k in social)))
    items = {}
    for k in social:
        if house_style:
            frame, _crop, pos, size, chars, words_per, (px, py), logo_w = lw.HOUSE[k]
            item = cclips.caption_item(name, party, dur, heard, passage, chars, words_per)
            items[k] = item
            ass = sc.ass_document([item], sc.FONT, frame, pos, size, py, px)
            ass_path = "%s-%s.ass" % (os.path.join(wdir, cid), k)
            with open(ass_path, "w", encoding="utf-8") as fh:
                fh.write(cclips.with_credit(ass, cfg.get("credit") or "", dur, 34 if frame[1] > frame[0] else 30))
            chain = "[s%s]%s" % (k, lw.frame_filter(k))
            if logo:
                graph.append("[l%s]scale=%d:-1[lg%s]" % (k, logo_w, k))
                chain += "[f%s];[f%s][lg%s]overlay=%d:%d" % (k, k, k, lw.LOGO_AT[0], lw.LOGO_AT[1])
            graph.append(chain + ",ass='%s':fontsdir='%s',format=yuv420p[v%s]" % (_esc(ass_path), _esc(fontsdir), k))
        else:
            w, h = [f for f in lw.FORMATS if f[0] == k][0][3:5]
            graph.append("[s%s]%s[v%s]" % (k, lw.letterbox(w, h), k))
    graph.append("[sraw]null[vraw]")
    vt = has_videotoolbox(ff)
    cmd = [ff, "-y", "-loglevel", "error", "-ss", "%.3f" % offset, "-t", "%.3f" % dur] + source
    if logo:
        cmd += ["-i", logo]
    cmd += ["-filter_complex", ";".join(graph)]
    outs = {}
    for k in keys:
        out = "%s-%s.mp4" % (stem, k)
        cmd += ["-map", "[v%s]" % k, "-map", "0:a?"] + lw.encoder(vt, k) + [
            "-c:a", "aac", "-b:a", "160k", "-ar", "48000", "-ac", "2", "-movflags", "+faststart", out]
        outs[k] = out
    run(cmd, timeout=max(600, int(dur * 6)))
    if not items:
        items["landscape"] = cclips.caption_item(name, party, dur, heard, passage, speechcut.CAPTION_MAX_CHARS,
                                                 speechcut.CAPTION_MAX_WORDS)
    with open(stem + ".srt", "w", encoding="utf-8") as fh:
        fh.write(speechcut.srt(items["landscape"]))
    outs["srt"] = stem + ".srt"
    outs["seconds"] = round(dur, 1)
    return outs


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
    cfg = settings("uk")
    now = datetime.datetime.now(london())
    day = args.date or now.date().isoformat()
    if args.term or args.event:
        targets = [{"term": args.term or "", "house": args.house, "area": args.area, "note": args.note or args.term or ""}]
    else:
        targets = todays_watches(day)
    if not targets:
        print("no live watch for %s: nothing flagged in config/debate_watch.yaml" % day)
        return 0
    target = targets[0]
    house = target.get("house") or "Commons"
    venue = args.venue or ("House of Lords" if house == "Lords" else "House of Commons")
    yt, ff = tools()
    if not (yt and ff):
        raise SystemExit("needs yt-dlp and ffmpeg (tools/macmini_setup.sh step 3)")
    until = cfg.get("until") or "23:00"
    guid = args.event or find_event(day, house, venue)
    while not guid and args.wait and datetime.datetime.now(london()).strftime("%H:%M") < until:
        time.sleep(300)                                     # the job starts before the House sits
        guid = find_event(day, house, venue)
    if not guid:
        print("no %s sitting live on parliamentlive.tv yet for %s" % (venue, day))
        return 0
    guid = dp.event_guid(guid) or guid
    manifest, event_start = dp.manifest_for(guid, yt)
    sitting = guid[:8]
    folder = os.path.join(LIVE, "%s-%s" % (day, sitting))
    os.makedirs(os.path.join(folder, "chunks"), exist_ok=True)
    state_path = os.path.join(folder, "state.json")
    state = lw.load_state(state_path)
    meta = {"sitting": sitting, "event": guid, "stream": manifest, "house": house, "venue": venue, "area": target.get("area"),
            "title": target.get("note") or target.get("term") or "",
            "event_start": event_start.isoformat().replace("+00:00", "Z") if event_start else None}
    meta["opener"] = lw.thread_opener(meta["title"], house, "https://parliamentlive.tv/Event/Index/" + guid)
    state.update(meta, date=day, manifest=manifest)
    lw.save_state(state_path, state)
    publish_index(day, sitting)
    conn = store()
    people = members(conn, house)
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
        link = dp.offset_link(guid, datetime.datetime.fromtimestamp(clip["start"], tz=datetime.timezone.utc),
                              event_start)
        site = {}
        for key in lw.FORMAT_KEYS + ("srt",):
            path = lw.site_path(day, sitting, clip["id"], key)
            if files.get(key) and publish(files[key], path, "text/plain" if key == "srt" else "video/mp4"):
                site[key] = path
        with LOCK:
            side = lw.side_of(score(member).get("placement"))
        quote = lw.best_quote(clip["passage"], pats, side=side)
        with LOCK:
            advice = lw.suggest(member, score(member), clip["passage"], pats, quote)
        with LOCK:
            used = set(state.get("frames_used") or [])     # no frame twice in one thread while others fit
            head = lw.frame(member, clip["passage"], side, quote, used)
            state["frames_used"] = sorted(used)
            clip.update(files=files, link=link, seconds=files["seconds"], quote=quote, suggest=advice,
                        frame=head,
                        x_text=lw.x_text(lw.who_of(member), quote or clip["passage"], link, side=side,
                                         head=head),
                        post_text=lw.post_text(member, house, meta["title"], clip["passage"], link, side=side),
                        counters=lw.counters(clip["passage"], side, quote=quote),
                        site=site or None, status="on the site" if site else "cut",
                        ready_at=datetime.datetime.now(datetime.timezone.utc).isoformat())
            lw.save_state(state_path, state)
        print("  clip %s: %s (%.0fs)" % (clip["id"], clip["status"], files["seconds"]))
        push_page(force=True)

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
    print("listening to %s (%s), %d members known, until %s" % (venue, guid, len(people), stop.strftime("%H:%M")))
    while datetime.datetime.now(london()) < stop:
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
    got = lw.match_member(name.split(), people) if people else None
    return got or {"id": None, "name": name, "party": "", "seat": ""}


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
    today = datetime.datetime.now(london()).date().isoformat()
    model = cfg.get("whisper_model") or "small.en"
    rid = req["id"]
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
        people = members(conn, house)
        member = own_member(req.get("name"), people)
        if not member:
            for t in lw.turns(words, lw.chair_calls(words, people)):
                if t["start_i"] < len(words) and words[t["start_i"]][1] <= start + 1 and (
                        t["end_i"] >= len(words) or words[t["end_i"] - 1][2] >= start):
                    member = t["member"]
        page_day, slug, out_folder = day, sitting, folder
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
        chunks, words, area = [], [], None
    # Not recorded here (or a hole in it): fetch the span, byte for byte, and
    # hear it for the captions.
    if not lw.concat_plan(chunks, start, end):
        wdir = os.path.join(out_folder, "windows")
        os.makedirs(wdir, exist_ok=True)
        window = os.path.join(wdir, "req-%s.mp4" % rid)
        wa = datetime.datetime.fromtimestamp(start - lw.CUT_MARGIN_S, tz=datetime.timezone.utc)
        wb = datetime.datetime.fromtimestamp(end + lw.CUT_MARGIN_S, tz=datetime.timezone.utc)
        log("  request %s: fetching %.0fs from Parliament TV" % (rid, end - start))
        fetch_span(yt, ff, manifest, wa, wb, window, 1080)
        rel = alignclip.transcribe(window, window[:-4] + ".wav", ff, model_size=model,
                                   words_json=window[:-4] + ".words.json", log=lambda *_x: None)
        words = lw.absolute_words(rel, wa)
        chunks = [(wa.timestamp(), wb.timestamp(), window)]
    said = [w for w in words if w[1] >= start - 0.05 and w[2] <= end + 0.3]
    cid = "own-" + rid[-10:]
    clip = {"id": cid, "kind": "custom", "start": start, "end": end, "member": member,
            "passage": lw.text_of(said, 0, len(said)) or ""}
    files = render(out_folder, clip, member, cfg, ff, words, chunks)
    if not files:
        raise ValueError("The cut failed.")
    site = {}
    for key in lw.FORMAT_KEYS + ("srt",):
        path = lw.site_path(page_day, slug, cid, key)
        if files.get(key) and publish(files[key], path, "text/plain" if key == "srt" else "video/mp4"):
            site[key] = path
    link = dp.offset_link(guid, datetime.datetime.fromtimestamp(start, tz=datetime.timezone.utc), event_start)
    pats = patterns_for([])
    side = lw.side_of(score_of(conn, member, area).get("placement")) if member and member.get("id") else "open"
    quote = lw.best_quote(clip["passage"], pats, side=side)
    clip.update(files=files, site=site or None, link=link, seconds=files["seconds"], quote=quote,
                frame=lw.frame(member, clip["passage"], side, quote),
                x_text=lw.x_text(lw.who_of(member), quote or clip["passage"], link, side=side,
                                 head=lw.frame(member, clip["passage"], side, quote)),
                post_text=lw.post_text(member, house, title, clip["passage"], link, side=side),
                counters=lw.counters(clip["passage"], side, quote=quote),
                status="on the site" if site else "cut", request=rid)
    own_path = os.path.join(out_folder, "own.json")
    own = json.load(open(own_path)) if os.path.exists(own_path) else {"clips": []}
    own["clips"] = [c for c in own["clips"] if c.get("id") != cid] + [clip]
    with open(own_path, "w") as fh:
        json.dump(own, fh, ensure_ascii=False)
    if slug.startswith("arc-"):
        # an archive cut gets a page section of its own
        view = lw.site_state({"sitting": slug, "event": guid, "house": house, "title": title,
                              "venue": "Parliament TV", "event_start": event_start.isoformat()},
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
    return clip


def report(req, status, day):
    """The request's answer for the page: live/<date>/requests.json."""
    path = os.path.join(LIVE, "requests-%s.json" % day)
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
    print("taking clip requests until %s" % until)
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
        if args.once:
            break
        time.sleep(30)
    return 0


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


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    w = sub.add_parser("watch")
    w.add_argument("--date")
    w.add_argument("--term")
    w.add_argument("--area", type=int)
    w.add_argument("--house", default="Commons", choices=("Commons", "Lords"))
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
    args = ap.parse_args(argv)
    return {"watch": watch, "serve": serve, "purge": purge}[args.cmd](args)


if __name__ == "__main__":
    sys.exit(main())
