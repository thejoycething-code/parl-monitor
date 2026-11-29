"""Clip speeches from the live stream and send them for one-tap review.

    python3 tools/live_clip.py watch                  # today's flagged debate (config/debate_watch.yaml)
    python3 tools/live_clip.py watch --term "Assisted Dying" --area 2 --house Commons
    python3 tools/live_clip.py watch --event <parliamentlive guid> --area 2 --minutes 30
    python3 tools/live_clip.py approvals              # ticks and crosses on the review messages
    python3 tools/live_clip.py purge                  # delete fetched footage past keep_days

Chris, 28 November 2026: "live post parliamentary debates ... clip and post
speeches as soon as they happen". How it works, and why the UK clips are
trim-only: src/livewatch.py and docs/live-clip.md.

On the Mini, jobs/live-clip.sh runs `watch` every sitting day and exits at
once when nothing is flagged for today. It never publishes the store.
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
import time
import urllib.parse
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import livewatch as lw, xpost  # noqa: E402
import threading  # noqa: E402
from concurrent.futures import ThreadPoolExecutor  # noqa: E402

# One state per watched sitting, shared by the listener, the cutter and the
# approvals poller: every change and save happens under this lock.
LOCK = threading.RLock()
APPROVAL_POLL_S = 10


def x_on(cfg):
    return bool((cfg.get("x") or {}).get("enabled"))


def who_of(member):
    if not member:
        return ""
    bits = [x for x in (member.get("party"), member.get("seat")) if x]
    return "%s (%s)" % (member["name"], ", ".join(bits)) if bits else member.get("name") or ""

LIVE = os.path.join(ROOT, "data", "live")
LONDON = None


def london():
    global LONDON
    if LONDON is None:
        from zoneinfo import ZoneInfo
        LONDON = ZoneInfo("Europe/London")
    return LONDON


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
    return sqlite3.connect("file:%s?mode=ro" % path, uri=True)


def members(conn, house):
    if conn is None:
        return []
    rows = conn.execute("SELECT id, name, party, seat, house FROM members WHERE house = ?", (house,)).fetchall()
    return [{"id": r[0], "name": r[1], "party": r[2], "seat": r[3], "house": r[4]} for r in rows]


# -- Slack -------------------------------------------------------------------------

def _slack(secrets, method, payload=None, get=None):  # pragma: no cover - network
    token = secrets.get("slack_bot_token")
    if not token:
        return {"ok": False, "error": "no slack_bot_token"}
    url = "https://slack.com/api/" + method
    if get is not None:
        req = urllib.request.Request(url + "?" + urllib.parse.urlencode(get),
                                     headers={"Authorization": "Bearer " + token})
    else:
        req = urllib.request.Request(url, data=json.dumps(payload or {}).encode(), method="POST",
                                     headers={"Authorization": "Bearer " + token,
                                              "Content-Type": "application/json; charset=utf-8"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read().decode())


def channel_for(cfg, secrets):
    return cfg.get("channel") or secrets.get("live_clip_channel_id") or secrets.get("slack_channel_id")


# -- fetching and cutting -------------------------------------------------------------

def run(cmd, timeout=900):
    out = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, stdin=subprocess.DEVNULL)
    if out.returncode:
        raise RuntimeError((out.stderr or out.stdout).strip()[-300:])
    return out


def fetch_span(yt, ff, manifest, start, end, out_path, height):
    """The live stream between two wall-clock times, as an mp4 (the live
    manifest honours start/end; src/debatepack.window_is_honoured)."""
    from src import debatepack as dp
    cmd = [yt, "--no-warnings", "-f", dp.format_selector(height), "--merge-output-format", "mp4",
           "--ffmpeg-location", ff, "-o", out_path, dp.window_url(manifest, start, end)]
    run(cmd, timeout=600)
    return out_path


def render(folder, clip, member, cfg, yt, ff, manifest, log=print):
    """Cut one clip from a fresh 1080p window. -> {vertical, landscape, srt} paths, or None."""
    from src import alignclip, socialcut as sc, speechcut
    from src import country_clips as cclips
    cid = clip["id"]
    wdir, final = os.path.join(folder, "windows"), os.path.join(folder, "final")
    os.makedirs(wdir, exist_ok=True)
    os.makedirs(final, exist_ok=True)
    model = cfg.get("whisper_model") or "small.en"
    a = datetime.datetime.fromtimestamp(clip["start"], tz=datetime.timezone.utc)
    b = datetime.datetime.fromtimestamp(clip["end"], tz=datetime.timezone.utc)
    got = None
    for margin in (lw.CUT_MARGIN_S, lw.WIDE_MARGIN_S):
        window = os.path.join(wdir, "%s-%d.mp4" % (cid, margin))
        if not os.path.exists(window):
            fetch_span(yt, ff, manifest, a - datetime.timedelta(seconds=margin),
                       b + datetime.timedelta(seconds=margin), window, 1080)
        words = alignclip.transcribe(window, window[:-4] + ".wav", ff, model_size=model,
                                     words_json=window[:-4] + ".words.json", log=lambda *_x: None)
        span = sc.word_span(words, clip["passage"], min_ratio=0.5)
        if span:
            got = (window, words, span)
            break
        log("  %s: passage not in the %ds window" % (cid, margin))
    if not got:
        return None
    window, words, (first, last, _ratio) = got
    start, end = sc.cut_bounds(words, first, last)
    part = os.path.join(wdir, cid + "-part.mp4")
    run([ff, "-y", "-loglevel", "error", "-ss", "%.3f" % start, "-i", window, "-t", "%.3f" % (end - start),
         "-vf", "scale=1920:1080:force_original_aspect_ratio=decrease,pad=1920:1080:(ow-iw)/2:(oh-ih)/2,fps=25,format=yuv420p",
         "-c:v", "libx264", "-crf", "18", "-preset", "veryfast", "-c:a", "aac", "-b:a", "160k", "-ar", "48000", "-ac", "2", part])
    dur = sc._dur(ff, part)
    entry = {"edits": cfg.get("edits") or "trim-only"}
    trim = entry["edits"] == "trim-only"
    if trim:
        # Nothing is burned in, so the .srt can be timed on the window's words
        # rebased to the cut; a second transcription would cost the delay
        # Chris wants gone (29 November 2026).
        heard = [(w, x - start, y - start) for w, x, y in words if x >= start - 0.05 and y <= end + 0.6]
    else:
        heard = alignclip.transcribe(part, part[:-4] + ".wav", ff, model_size=model,
                                     words_json=part[:-4] + ".words.json", log=lambda *_x: None)
    name = (member or {}).get("name") or ""
    party = (member or {}).get("party") or ""
    stem = os.path.join(final, cid)
    outs = {}
    litem = cclips.caption_item(name, party, dur, heard, clip["passage"],
                                speechcut.CAPTION_MAX_CHARS, speechcut.CAPTION_MAX_WORDS)
    vitem = cclips.caption_item(name, party, dur, heard, clip["passage"], sc.CAPTION_MAX_CHARS, sc.CAPTION_MAX_WORDS)
    for kind, item in (("landscape", litem), ("vertical", vitem)):
        out = "%s-%s.mp4" % (stem, kind)
        vf = cclips.vertical_filter(entry, "centre") if kind == "vertical" else "format=yuv420p"
        if trim:
            # One continuous span, the whole picture, nothing added (cl. 2.1).
            run([ff, "-y", "-loglevel", "error", "-i", part, "-vf", vf, "-c:v", "libx264", "-crf", "20",
                 "-preset", "veryfast", "-c:a", "copy", "-movflags", "+faststart", out])
        else:
            src_v = part
            if kind == "vertical":
                src_v = os.path.join(wdir, cid + "-v.mp4")
                run([ff, "-y", "-loglevel", "error", "-i", part, "-vf", vf, "-c:v", "libx264", "-crf", "18",
                     "-preset", "veryfast", "-c:a", "copy", src_v])
            ass = (sc.ass_document([item], sc.FONT, (sc.FRAME_W, sc.FRAME_H), sc.CAPTION_POS, sc.CAPTION_SIZE,
                                   sc.PLATE_Y, 60) if kind == "vertical" else speechcut.ass_landscape(item))
            ass_path = "%s-%s.ass" % (os.path.join(wdir, cid), kind)
            with open(ass_path, "w", encoding="utf-8") as fh:
                fh.write(cclips.with_credit(ass, cfg.get("credit") or "", dur, 34 if kind == "vertical" else 30))
            fontsdir = os.path.join(wdir, "fonts")
            sc.copy_fonts(fontsdir)
            logo = sc.LOGO if os.path.exists(sc.LOGO) else None
            filt = ("[1:v]scale=%d:-1[lg];[0:v][lg]overlay=60:70[v1];[v1]" % (sc.LOGO_W if kind == "vertical" else 240)
                    if logo else "[0:v]") + "ass=%s:fontsdir=%s[v]" % (ass_path, fontsdir)
            run([ff, "-y", "-loglevel", "error", "-i", src_v] + (["-i", logo] if logo else []) +
                ["-filter_complex", filt, "-map", "[v]", "-map", "0:a", "-c:v", "libx264", "-crf", "18",
                 "-preset", "veryfast", "-c:a", "copy", "-movflags", "+faststart", out])
        with open(out[:-4] + ".srt", "w", encoding="utf-8") as fh:
            fh.write(speechcut.srt(item))
        outs[kind] = out
    outs["srt"] = outs["vertical"][:-4] + ".srt"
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


def send_review(secrets, cfg, folder, clip, member, record, house, debate, link):
    post = lw.post_text(member, house, debate, clip["passage"], link, credit=cfg.get("credit") or lw.UK_CREDIT)
    problems = lw.post_problems(post, link)
    if x_on(cfg):
        # The X post is the draft: it is what the tick sends.
        post = xpost.tweet_text(who_of(member), clip["passage"], link,
                                credit=(cfg.get("x") or {}).get("credit") or "Footage: UK Parliament")
        problems = lw.post_problems(post, link)
    text = lw.review_text(clip, member, record, post, problems, cfg.get("edits") or "trim-only")
    if x_on(cfg):
        text = text.replace("to approve it for posting", "to POST IT TO X NOW")
    clip["post"] = post
    clip["problems"] = problems
    channel = channel_for(cfg, secrets)
    if not channel or not secrets.get("slack_bot_token"):
        print("  no Slack channel or token: review text written to %s" % os.path.join(folder, clip["id"] + ".md"))
        with open(os.path.join(folder, clip["id"] + ".md"), "w", encoding="utf-8") as fh:
            fh.write(text + "\n")
        return
    from src import publish
    got = _slack(secrets, "chat.postMessage", {"channel": channel, "text": text, "unfurl_links": False})
    if not got.get("ok"):
        print("  Slack refused the review message: %s" % got.get("error"))
        return
    clip["slack"] = {"channel": got.get("channel") or channel, "ts": got["ts"]}
    for kind in ("vertical", "landscape", "srt"):
        path = (clip.get("files") or {}).get(kind)
        if path and os.path.exists(path):
            res = publish.slack_upload_file(secrets, path, os.path.basename(path), channel=clip["slack"]["channel"],
                                            thread_ts=got["ts"])
            if res.get("error"):
                print("  upload %s: %s" % (kind, res["error"]))


def watch(args):
    from src import debatepack as dp, livedebate, alignclip, publish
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
    guid = args.event or find_event(day, house, venue)
    while not guid and args.wait and datetime.datetime.now(london()).strftime("%H:%M") < (cfg.get("until") or "23:00"):
        # The job starts before the House sits: look again every five minutes.
        time.sleep(300)
        guid = find_event(day, house, venue)
    if not guid:
        print("no %s sitting live on parliamentlive.tv yet for %s" % (venue, day))
        return 0
    manifest, event_start = dp.manifest_for(dp.event_guid(guid) or guid, yt)
    guid = dp.event_guid(guid) or guid
    folder = os.path.join(LIVE, "%s-%s" % (day, guid[:8]))
    os.makedirs(os.path.join(folder, "chunks"), exist_ok=True)
    state_path = os.path.join(folder, "state.json")
    state = lw.load_state(state_path)
    state.update({"event": guid, "house": house, "venue": venue, "date": day, "manifest": manifest,
                  "term": target.get("term") or "", "area": target.get("area"),
                  "debate": target.get("note") or target.get("term") or ""})
    lw.save_state(state_path, state)
    conn = store()
    people = members(conn, house)
    local = threading.local()

    def conn_ro():
        if not hasattr(local, "conn"):
            local.conn = store()
        return local.conn
    pats = patterns_for([target.get("area")] if target.get("area") else [])
    secrets = publish.load_secrets()
    model = cfg.get("whisper_model") or "small.en"
    hh, mm = (cfg.get("until") or "23:00").split(":")
    stop = now.replace(hour=int(hh), minute=int(mm), second=0, microsecond=0)
    if args.minutes:
        stop = min(stop, now + datetime.timedelta(minutes=args.minutes))
    idle_limit = float(cfg.get("idle_minutes") or 12) * 60
    words_path = os.path.join(folder, "words.json")
    transcript = [tuple(w) for w in json.load(open(words_path))] if os.path.exists(words_path) else []
    last_end = datetime.datetime.fromtimestamp(state["listened_to"], tz=datetime.timezone.utc) \
        if state.get("listened_to") else None
    idle_since = None

    def cut_and_review(clip, member):
        try:
            files = render(folder, clip, member, cfg, yt, ff, manifest)
        except Exception as exc:                            # noqa: BLE001
            files = None
            print("  clip %s: cut failed: %s" % (clip["id"], exc))
        with LOCK:
            clip["files"] = files
            if not files:
                clip["status"] = "not cut"
                lw.save_state(state_path, state)
                return
        last = livedebate.last_vote_on_area(conn_ro(), member["id"], target["area"]) \
            if (member and target.get("area") and conn_ro() is not None) else None
        link = dp.offset_link(guid, datetime.datetime.fromtimestamp(clip["start"], tz=datetime.timezone.utc),
                              event_start)
        clip["link"] = link
        send_review(secrets, cfg, folder, clip, member, lw.record_line(last), house, state["debate"], link)
        with LOCK:
            clip["status"] = "in review"
            clip["in_review_at"] = datetime.datetime.now(datetime.timezone.utc).isoformat()
            lw.save_state(state_path, state)

    def poll():
        while not stop_polling.wait(APPROVAL_POLL_S):
            try:
                approvals_in(folder, cfg, secrets, state)
            except Exception as exc:                        # noqa: BLE001
                print("  approvals: %s" % exc)

    cutter = ThreadPoolExecutor(max_workers=1)
    stop_polling = threading.Event()
    poller = threading.Thread(target=poll, daemon=True)
    poller.start()
    print("listening to %s (%s), %d members known, until %s" % (venue, guid, len(people), stop.strftime("%H:%M")))
    while datetime.datetime.now(london()) < stop:
        span = lw.next_chunk(last_end, datetime.datetime.now(datetime.timezone.utc))
        if not span:
            time.sleep(10)
            continue
        a, b = span
        chunk = os.path.join(folder, "chunks", a.strftime("%H%M%S") + ".mp4")
        try:
            fetch_span(yt, ff, manifest, a, b, chunk, 180)
            rel = alignclip.transcribe(chunk, chunk[:-4] + ".wav", ff, model_size=model,
                                       words_json=chunk[:-4] + ".words.json", log=lambda *_x: None)
            idle_since = None
        except Exception as exc:                            # noqa: BLE001
            idle_since = idle_since or time.time()
            if time.time() - idle_since > idle_limit:
                print("stream silent for %d minutes: the sitting has ended" % (idle_limit // 60))
                break
            print("  %s: %s" % (a.strftime("%H:%M:%S"), exc))
            time.sleep(30)
            continue
        transcript = lw.append_words(transcript, lw.absolute_words(rel, a))
        last_end = b
        state["listened_to"] = b.timestamp()
        with open(words_path, "w") as fh:
            json.dump(transcript, fh)
        calls = lw.chair_calls(transcript, people)
        tail = transcript[-1][2] if transcript else 0
        for turn in lw.turns(transcript, calls):
            cand = lw.candidate(transcript, turn, pats, tail)
            if not cand or not cand["ready"]:
                continue
            cid = lw.clip_id(guid, transcript[turn["start_i"]][1], cand["passage"])
            if cid in state["clips"]:
                continue
            member = turn["member"]
            clip = dict(cand, id=cid, member=member, status="cutting",
                        found_at=datetime.datetime.now(datetime.timezone.utc).isoformat())
            with LOCK:
                state["clips"][cid] = clip
                lw.save_state(state_path, state)
            print("  clip %s: %s, %.0fs" % (cid, (member or {}).get("name") or "unnamed", cand["end"] - cand["start"]))
            # Cut in the background, so listening never stops for a cut.
            cutter.submit(cut_and_review, clip, member)
        with LOCK:
            lw.save_state(state_path, state)
    cutter.shutdown(wait=True)
    stop_polling.set()
    poller.join(timeout=60)
    approvals_in(folder, cfg, secrets, state)
    print("done: %d clip(s) in review" % sum(1 for c in state["clips"].values() if c.get("status") == "in review"))
    return 0


# -- approvals ---------------------------------------------------------------------------

def approvals_in(folder, cfg, secrets, state=None):
    """Read the ticks and crosses. With `state` (the watcher's own), changes go
    into it under LOCK; without, the folder's state file is read and saved."""
    state_path = os.path.join(folder, "state.json")
    if state is None:
        state = lw.load_state(state_path)
    with LOCK:
        pending = [c for c in state.get("clips", {}).values() if c.get("status") == "in review" and c.get("slack")]
    for clip in pending:
        with LOCK:
            changed = _approve_one(clip, state, cfg, secrets)
            if changed:
                lw.save_state(state_path, state)


def _approve_one(clip, state, cfg, secrets):
    changed = False
    approvers = cfg.get("approvers") or []
    if True:
        sl = clip["slack"]
        try:
            got = _slack(secrets, "reactions.get", get={"channel": sl["channel"], "timestamp": sl["ts"], "full": "true"})
        except Exception as exc:                            # noqa: BLE001
            print("  reactions.get: %s" % exc)
            return False
        verdict = lw.decision(((got.get("message") or {}).get("reactions")), approvers)
        if not clip.get("member"):
            try:
                rep = _slack(secrets, "conversations.replies", get={"channel": sl["channel"], "ts": sl["ts"]})
                name = lw.named_in_replies(rep.get("messages"), approvers)
            except Exception:                               # noqa: BLE001
                name = None
            if name and name != clip.get("named"):
                clip["named"] = name
                if x_on(cfg):
                    clip["post"] = xpost.tweet_text(name, clip["passage"], clip.get("link") or "",
                                                    credit=(cfg.get("x") or {}).get("credit") or "Footage: UK Parliament")
                else:
                    clip["post"] = lw.post_text({"name": name}, state.get("house"), state.get("debate"), clip["passage"],
                                                clip.get("link") or "", credit=cfg.get("credit") or lw.UK_CREDIT)
                changed = True
        if verdict == "approved":
            problems = lw.post_problems(clip.get("post") or "", clip.get("link") or "")
            if problems:
                if clip.get("refused") != problems:
                    clip["refused"] = problems
                    _slack(secrets, "chat.postMessage", {"channel": sl["channel"], "thread_ts": sl["ts"],
                                                         "text": "Not posted: " + "; ".join(problems)})
                    return True
                return False
            clip["status"] = "ready to post"
            clip["approved_at"] = datetime.datetime.now(datetime.timezone.utc).isoformat()
            say = "*Approved: ready to post.* Files are in this thread. Post text:\n```%s```" % clip["post"]
            if x_on(cfg):
                video = (clip.get("files") or {}).get((cfg.get("x") or {}).get("video") or "landscape")
                try:
                    url = xpost.post(clip["post"], video, secrets)
                    clip["status"] = "posted"
                    clip["x_url"] = url
                    clip["posted_at"] = datetime.datetime.now(datetime.timezone.utc).isoformat()
                    say = "*Posted to X:* %s" % url
                except Exception as exc:                    # noqa: BLE001
                    say = "*Approved, but X refused it:* %s\nPost it by hand from the files above:\n```%s```" % (
                        exc, clip["post"])
            print("  clip %s: %s" % (clip["id"], clip["status"]))
            _slack(secrets, "chat.postMessage", {"channel": sl["channel"], "thread_ts": sl["ts"], "reply_broadcast": True,
                                                 "text": say})
            changed = True
        elif verdict == "dropped":
            clip["status"] = "dropped"
            changed = True
    return changed


def approvals(_args):
    from src import publish
    cfg, secrets = settings("uk"), publish.load_secrets()
    for st in sorted(glob.glob(os.path.join(LIVE, "*", "state.json"))):
        approvals_in(os.path.dirname(st), cfg, secrets)
    return 0


def purge(args):
    days = args.days or int(settings("uk").get("keep_days") or 30)
    cutoff = time.time() - days * 86400
    gone = 0
    for d in glob.glob(os.path.join(LIVE, "*", "windows")) + glob.glob(os.path.join(LIVE, "*", "chunks")):
        for f in glob.glob(os.path.join(d, "*")):
            if os.path.isfile(f) and os.path.getmtime(f) < cutoff:
                os.remove(f)
                gone += 1
    print("purged %d fetched file(s) older than %d days" % (gone, days))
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
    sub.add_parser("approvals")
    p = sub.add_parser("purge")
    p.add_argument("--days", type=int)
    args = ap.parse_args(argv)
    return {"watch": watch, "approvals": approvals, "purge": purge}[args.cmd](args)


if __name__ == "__main__":
    sys.exit(main())
