"""Fetch one window of a parliamentlive.tv sitting by pulling only its HLS segments.

Why this exists. The archive offers no file to download: `vod-idx.ism/.mp4` is 403 at
the CDN, and Unified Streaming's `?t=start-end` clipping answers 206 but is IGNORED --
the "clipped" playlist still lists all 1,684 segments of a 162-minute sitting (measured
2026-09-09). What the archive does offer is the segments themselves: sequential `.ts`
files on plain HTTPS, no authentication, individually addressable.

So a 40-second excerpt costs about 7 MB and two seconds instead of a 515 MB download of
the whole sitting, and only the window needs transcribing rather than the whole debate --
which is the difference between a job that needs a Mac with an hour of CPU and one that
runs on a CI runner.

Sync. Video and audio are separate renditions whose segment boundaries do not line up,
so the two streams are muxed on their own timestamps and the window is trimmed ONCE,
afterwards, on the muxed file. Trimming each stream by its own lead offset was the
obvious shortcut and it is exactly how audio drifts away from the picture.
"""

import gzip
import os
import re
import subprocess
import urllib.request

UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)"
HEIGHT_TO_VIDEO = {180: 300000, 360: 850000, 576: 1300000, 1080: 3000000}
MARGIN = 8.0          # seconds fetched either side, so the aligner has room to work


RETRIES = 3


def _get(url, timeout=45, retries=RETRIES, opener=None):
    """One fetch, retried on a truncated or failed read.

    The CDN closed a segment mid-body on 11 September 2026 (IncompleteRead: 570,404 of
    1,534,456 bytes) and a whole reel render died on it; a segment is a few hundred KB
    and the second attempt is almost always whole."""
    import http.client
    import socket
    import time
    import urllib.error
    opener = opener or urllib.request.urlopen
    last = None
    for attempt in range(retries):
        req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Encoding": "gzip"})
        try:
            with opener(req, timeout=timeout) as handle:
                data = handle.read()
            return gzip.decompress(data) if data[:2] == b"\x1f\x8b" else data
        except (http.client.IncompleteRead, urllib.error.URLError, socket.timeout, OSError) as exc:  # OSError covers 3.9's bare TimeoutError
            last = exc
            time.sleep(1.5 * (attempt + 1))
    raise last


def base_of(manifest_url):
    """The directory the media playlists and segments sit in."""
    return manifest_url.rsplit("/", 1)[0]


def video_playlist(height=1080, manifest_text=None):
    """The video rendition of a height, by its name in the master when given: a recording put up again is
    "vod-idx-2-video=..." (the Terminally Ill Adults Bill Committee of 11 March 2025, found 15 December 2026)."""
    rate = HEIGHT_TO_VIDEO.get(int(height))
    if rate is None:
        raise ValueError("no rendition for height %s; have %s" % (height, sorted(HEIGHT_TO_VIDEO)))
    m = re.search(r"^(?!#)(\S*video=%d\.m3u8)\s*$" % rate, manifest_text or "", re.M)
    return m.group(1) if m else "vod-idx-video=%d.m3u8" % rate


def audio_playlist(manifest_text=None):
    """The English audio rendition, read from the master when given."""
    if manifest_text:
        m = re.search(r'TYPE=AUDIO[^\n]*URI="([^"]+)"', manifest_text)
        if m:
            return m.group(1)
    return "vod-idx-audio_eng=64000.m3u8"


def segments_for(playlist_text, start_s, end_s):
    """(segment URIs covering [start_s, end_s], start time of the first of them).

    The second value matters: the fetched file begins at a segment boundary, not at
    `start_s`, so the caller must trim by the difference.
    """
    durations = [float(x) for x in re.findall(r"#EXTINF:([\d.]+)", playlist_text)]
    uris = [l.strip() for l in playlist_text.splitlines() if l.strip() and not l.startswith("#")]
    picked, clock, first = [], 0.0, None
    for dur, uri in zip(durations, uris):
        if clock + dur > start_s and clock < end_s:
            if first is None:
                first = clock
            picked.append(uri)
        clock += dur
    return picked, (first or 0.0)


def playlist_duration(playlist_text):
    return sum(float(x) for x in re.findall(r"#EXTINF:([\d.]+)", playlist_text))


def fetch_window(manifest_url, start_s, end_s, out_path, ffmpeg, height=1080,
                 margin=MARGIN, log=None):
    """Write `out_path` covering AT LEAST [start_s - margin, end_s + margin] of the sitting.

    Returns (file_start, bytes fetched), where `file_start` is the sitting time at which
    the written file begins. So for a time `t` measured inside the file,
    sitting time = t + file_start, and there is no other arithmetic to get wrong.

    The file is NOT trimmed to the requested window: it begins and ends on segment
    boundaries. Two reasons. Trimming is what desynchronises audio from picture, and the
    caller aligns the passage by its words inside the window anyway, so a few spare
    seconds either side are useful rather than waste. An earlier version returned the
    offset of the margin-extended start instead, and the caller's own conversion came out
    eight seconds wrong -- the same class of error that once put Tracy Gilbert's words
    under Shivani Raja's name.
    """
    base = base_of(manifest_url)
    master = _get(manifest_url).decode("utf-8", "replace")
    lo, hi = max(0.0, start_s - margin), end_s + margin
    v_txt = _get(base + "/" + video_playlist(height, master)).decode("utf-8", "replace")
    a_txt = _get(base + "/" + audio_playlist(master)).decode("utf-8", "replace")
    v_segs, v_first = segments_for(v_txt, lo, hi)
    a_segs, _a_first = segments_for(a_txt, lo, hi)
    if not v_segs or not a_segs:
        raise RuntimeError("no segments cover %.1f-%.1fs of a %.0fs recording"
                           % (lo, hi, playlist_duration(v_txt)))
    if log:
        log("segments: %d video, %d audio from %.1fs" % (len(v_segs), len(a_segs), v_first))
    stem = os.path.splitext(out_path)[0]
    raw = 0
    parts = {}
    for kind, segs in (("v", v_segs), ("a", a_segs)):
        parts[kind] = "%s-%s.ts" % (stem, kind)
        with open(parts[kind], "wb") as fh:
            for uri in segs:
                blob = _get(base + "/" + uri)
                raw += len(blob)
                fh.write(blob)
    # Mux on the streams' own timestamps and trim ONCE, afterwards: trimming each
    # stream by its own lead offset is how the audio drifts off the picture.
    muxed = "%s-muxed.mp4" % stem
    subprocess.run([ffmpeg, "-y", "-loglevel", "error", "-copyts", "-i", parts["v"], "-copyts", "-i", parts["a"],
                    "-map", "0:v:0", "-map", "1:a:0", "-c", "copy", "-muxpreload", "0", "-muxdelay", "0", muxed],
                   check=True, capture_output=True, stdin=subprocess.DEVNULL)
    subprocess.run([ffmpeg, "-y", "-loglevel", "error", "-i", muxed, "-c", "copy",
                    "-movflags", "+faststart", out_path], check=True, capture_output=True, stdin=subprocess.DEVNULL)
    for tmp in list(parts.values()) + [muxed]:
        if os.path.exists(tmp):
            os.remove(tmp)
    return v_first, raw


def cut_window(manifest_url, start_s, end_s, out_path, ffmpeg, height=1080, video_args=None, log=None):
    """Write `out_path` holding exactly [start_s, end_s] of an archive sitting, sound on picture.

    This replaces yt-dlp's `--download-sections` for archive recordings (3 December 2026).
    That route asks ffmpeg to seek the video and audio renditions as two separate inputs:
    the video is re-encoded from the exact second, but the audio is copied from the start
    of the segment holding it, so the sound came out as late as the cut fell inside a
    5.76 s segment (measured: 2.28 s on the first speaker of a Lords supercut; Chris:
    "lips and voice aren't synced too well"). Here the segments are muxed on their own
    timestamps (`fetch_window`) and the window is trimmed ONCE, both streams by the same
    offset, re-encoding both so the cut is frame- and sample-exact."""
    want = int(str(height or 576).lower().rstrip("p")) if str(height or "").lower().rstrip("p").isdigit() else 576
    height = max([h for h in HEIGHT_TO_VIDEO if h <= want] or [min(HEIGHT_TO_VIDEO)])
    tmp = os.path.splitext(out_path)[0] + "-segments.mp4"
    first, _raw = fetch_window(manifest_url, start_s, end_s, tmp, ffmpeg, height=height, margin=0, log=log)
    video_args = video_args or ["-c:v", "libx264", "-preset", "veryfast", "-crf", "17"]
    # Trimmed by the decoded clock, both streams from the SAME instant, rather than by
    # seeking the input: a seek lands each stream on its own frame or packet, and in a
    # synthetic test it left the picture 60 ms behind the sound.
    from src import avsync          # and from a frame start: mid-frame, the picture rounds and the sound does not
    a = avsync.on_frame(ffmpeg, tmp, max(0.0, start_s - first))
    b = a + (end_s - start_s)
    graph = ("[0:v:0]trim=start={a:.3f}:end={b:.3f},setpts=PTS-{a:.3f}/TB[v];"
             "[0:a:0]atrim=start={a:.3f}:end={b:.3f},asetpts=PTS-{a:.3f}/TB[a]").format(a=a, b=b)
    subprocess.run([ffmpeg, "-y", "-loglevel", "error", "-i", tmp, "-filter_complex", graph,
                    "-map", "[v]", "-map", "[a]", "-fps_mode", "passthrough"] + video_args +
                   ["-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", out_path],
                   check=True, capture_output=True, stdin=subprocess.DEVNULL)
    os.remove(tmp)
    return out_path
