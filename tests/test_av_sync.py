"""Sound stays on picture through every cut and join (3 December 2026).

Chris: "lips and voice aren't synced too well. Fix this across all video
editing tools". Measured: Parliament TV archive cuts made with yt-dlp's
--download-sections had the sound up to a segment late (2.28 s on the first
speaker of a Lords supercut), because the audio rendition was copied from the
start of its segment while the video was re-encoded from the exact second; and
joining parts with the concat demuxer let the picture drift a little further
behind at every join (85 ms by the fourth speaker).

These tests build synthetic footage with a white flash and a beep at the same
instants, push it through the real ffmpeg commands, and find both again in
the output: they must line up within one frame (40 ms at 25 fps).
"""

import os
import shutil
import subprocess
import tempfile
import unittest

from src import avsync, hlsfetch
from src import livewatch as lw
from src import socialcut as sc
from src.ffmpegpick import find_ffmpeg

FF = find_ffmpeg()
HAVE_FF = bool(FF and (os.path.exists(FF) or shutil.which(FF)))
FRAME = 0.04
PULSE = "between(mod(t,2),1,1.04)"          # a 40 ms flash and beep at 1, 3, 5, ... s


def run(cmd):
    subprocess.run(cmd, check=True, capture_output=True, stdin=subprocess.DEVNULL)


def flashes(path):
    """Times of the white flashes (frames whose mean brightness jumps)."""
    out = subprocess.run([FF, "-v", "error", "-i", path, "-map", "0:v:0", "-vf", "scale=16:16,format=gray",
                          "-f", "rawvideo", "-"], capture_output=True, check=True).stdout
    probe = subprocess.run([FF, "-hide_banner", "-v", "info", "-i", path, "-map", "0:v:0", "-vf", "showinfo",
                            "-f", "null", "-"],
                           capture_output=True, text=True).stderr
    times = [float(x.split()[0]) for x in probe.split("pts_time:")[1:]]
    means = [sum(out[i * 256:(i + 1) * 256]) / 256.0 for i in range(len(out) // 256)]
    hits, last = [], -9
    for t, m in zip(times, means):
        if m > 128 and t - last > 1:
            hits.append(t)
            last = t
    return hits


def beeps(path, rate=8000):
    """Times of the beeps' onsets, on the file's own clock (start padded)."""
    import array
    out = subprocess.run([FF, "-v", "error", "-i", path, "-map", "0:a:0", "-af", "aresample=async=1:first_pts=0",
                          "-ac", "1", "-ar", str(rate), "-f", "s16le", "-"], capture_output=True, check=True).stdout
    samples = array.array("h", out)
    hits, last = [], -9.0
    for i, v in enumerate(samples):
        t = i / rate
        if abs(v) > 1500 and t - last > 1:
            hits.append(t)
            last = t
    return hits


def skews(path):
    """Beep minus flash, seconds, for each pulse in the file (positive: sound late)."""
    f = flashes(path)
    b = beeps(path)
    pairs = []
    for t in f:
        near = [x for x in b if abs(x - t) < 0.9]
        if near:
            pairs.append(min(near, key=lambda x: abs(x - t)) - t)
    return pairs


def source(path, seconds, audio_lead=0.0):
    """Footage with the pulse on both streams; `audio_lead` starts the sound that much early."""
    run([FF, "-y", "-v", "error",
         "-f", "lavfi", "-i", "color=c=black:s=320x180:r=25:d=%s,drawbox=c=white:t=fill:enable='%s'" % (seconds, PULSE),
         "-f", "lavfi", "-i", "sine=f=1000:r=48000:d=%s,volume=eval=frame:volume='%s'" % (seconds, PULSE),
         "-c:v", "libx264", "-g", "50", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", path])


@unittest.skipUnless(HAVE_FF, "needs ffmpeg")
class TheMeasure(unittest.TestCase):
    def test_finds_a_known_offset(self):
        with tempfile.TemporaryDirectory() as tmp:
            good, late = os.path.join(tmp, "good.mp4"), os.path.join(tmp, "late.mp4")
            source(good, 6)
            run([FF, "-y", "-v", "error", "-i", good, "-itsoffset", "0.2", "-i", good, "-map", "0:v", "-map", "1:a",
                 "-c", "copy", late])
            self.assertTrue(all(abs(s) <= FRAME for s in skews(good)), skews(good))
            self.assertTrue(all(abs(s - 0.2) <= FRAME for s in skews(late)), skews(late))


@unittest.skipUnless(HAVE_FF, "needs ffmpeg")
class Joins(unittest.TestCase):
    def test_parts_joined_stay_in_sync(self):
        with tempfile.TemporaryDirectory() as tmp:
            parts = []
            for i, secs in enumerate((4.3, 4.1, 4.7, 4.2)):             # odd lengths: the sound overruns
                p = os.path.join(tmp, "p%d.mp4" % i)
                source(p, secs)
                parts.append(p)
            out = os.path.join(tmp, "joined.mp4")
            run(sc.join_command(FF, parts, out, ["-c:v", "libx264", "-preset", "ultrafast"]))
            got = skews(out)
            self.assertGreaterEqual(len(got), 7)
            self.assertTrue(all(abs(s) <= FRAME for s in got), got)


@unittest.skipUnless(HAVE_FF, "needs ffmpeg")
class ArchiveCut(unittest.TestCase):
    """hlsfetch.cut_window against a fake Parliament TV archive: separate audio and video
    renditions in 2 s segments, the audio's clock starting 40 ms before the video's, as
    measured on the real archive."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        src = os.path.join(self.tmp, "src.mp4")
        source(src, 12)
        d = self.tmp
        run([FF, "-y", "-v", "error", "-i", src, "-map", "0:v", "-c", "copy", "-output_ts_offset", "100.04",
             "-f", "hls", "-hls_time", "2", "-hls_playlist_type", "vod",
             "-hls_segment_filename", os.path.join(d, "v%d.ts"), os.path.join(d, "vod-idx-video=1300000.m3u8")])
        run([FF, "-y", "-v", "error", "-i", src, "-map", "0:a", "-c", "copy", "-output_ts_offset", "100.04",
             "-f", "hls", "-hls_time", "2", "-hls_playlist_type", "vod",
             "-hls_segment_filename", os.path.join(d, "a%d.ts"), os.path.join(d, "vod-idx-audio_eng=64000.m3u8")])
        with open(os.path.join(d, "master.m3u8"), "w") as fh:
            fh.write('#EXTM3U\n#EXT-X-MEDIA:TYPE=AUDIO,GROUP-ID="a",URI="vod-idx-audio_eng=64000.m3u8"\n')
        self._get = hlsfetch._get

        def fake_get(url, *a, **k):
            with open(os.path.join(d, url.rsplit("/", 1)[1]), "rb") as fh:
                return fh.read()
        hlsfetch._get = fake_get

    def tearDown(self):
        hlsfetch._get = self._get
        shutil.rmtree(self.tmp)

    def test_a_cut_inside_a_segment_keeps_sound_on_picture(self):
        out = os.path.join(self.tmp, "cut.mp4")
        hlsfetch.cut_window("https://example.invalid/x/master.m3u8", 2.5, 9.5, out, FF, height=576,
                            video_args=["-c:v", "libx264", "-preset", "ultrafast"])
        got = skews(out)
        self.assertGreaterEqual(len(got), 3)
        self.assertTrue(all(abs(s) <= FRAME for s in got), got)
        self.assertLess(abs(flashes(out)[0] - 0.5), 2.5 * FRAME)    # the 3 s pulse, 0.5 s into a cut from 2.5 s


@unittest.skipUnless(HAVE_FF, "needs ffmpeg")
class MidFrameStarts(unittest.TestCase):
    """A cut starting between two frames: the picture rounds, the sound does not."""

    def test_the_grid_of_our_footage(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = os.path.join(tmp, "src.mp4")
            source(src, 4)
            offset, step = avsync.frame_grid(FF, src)
            self.assertAlmostEqual(step, 0.04, places=3)
            self.assertAlmostEqual(offset, 0.0, places=3)        # not the AAC priming's negative start
            self.assertAlmostEqual(avsync.on_frame(FF, src, 13.3, (offset, step)), 13.28, places=3)
            self.assertAlmostEqual(avsync.on_frame(FF, src, 13.31, (offset, step)), 13.32, places=3)

    def test_a_seek_from_a_snapped_start_stays_in_sync(self):
        with tempfile.TemporaryDirectory() as tmp:
            src, out = os.path.join(tmp, "src.mp4"), os.path.join(tmp, "out.mp4")
            source(src, 24)
            start = avsync.on_frame(FF, src, 13.3)               # unsnapped: the sound came out 41-57 ms early
            run([FF, "-y", "-v", "error", "-ss", "%.3f" % start, "-i", src, "-t", "8",
                 "-c:v", "libx264", "-preset", "ultrafast", "-c:a", "aac", out])
            got = skews(out)
            self.assertGreaterEqual(len(got), 3)
            self.assertTrue(all(abs(s) <= FRAME for s in got), got)


@unittest.skipUnless(HAVE_FF, "needs ffmpeg")
class LiveChunks(unittest.TestCase):
    """The live listener's chunks, each recorded as its own file, joined for a clip.
    Through the concat demuxer the sound fell 10 ms further behind at every join."""

    def test_chunks_joined_by_their_own_lengths_stay_in_sync(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = os.path.join(tmp, "src.mp4")
            source(src, 32)
            chunks = []
            for i in range(8):
                p = os.path.join(tmp, "c%d.mp4" % i)
                run([FF, "-y", "-v", "error", "-ss", str(i * 4), "-i", src, "-t", "4",
                     "-c:v", "libx264", "-preset", "ultrafast", "-c:a", "aac", p])
                chunks.append([100 + i * 4, 104 + i * 4, p])
            parts, offset = lw.concat_plan(chunks, 101.3, 130.7)
            joined = os.path.join(tmp, "joined.mp4")
            run(sc.join_command(FF, [p for p, _k in parts], joined, ["-c:v", "libx264", "-preset", "ultrafast"],
                                ends=[k for _p, k in parts]))
            got = skews(joined)
            self.assertGreaterEqual(len(got), 14)
            self.assertTrue(all(abs(s) <= FRAME for s in got), got)
            self.assertLess(max(got) - min(got), FRAME)           # and no drift from first to last


if __name__ == "__main__":
    unittest.main()


def hls(src, folder, name, stream, ts_offset, vf=None):
    """One rendition of `src` as HLS in 2 s segments, its clock starting at `ts_offset`."""
    codec = ["-vf", vf, "-c:v", "libx264", "-g", "50", "-preset", "ultrafast"] if vf else ["-c", "copy"]
    run([FF, "-y", "-v", "error", "-copyts", "-i", src, "-map", "0:%s" % stream] + codec
        + ["-output_ts_offset", str(ts_offset), "-f", "hls", "-hls_time", "2", "-hls_playlist_type", "vod",
           "-hls_segment_filename", os.path.join(folder, name + "%d.ts"), os.path.join(folder, name + ".m3u8")])
    return os.path.join(folder, name + ".m3u8")


@unittest.skipUnless(HAVE_FF, "needs ffmpeg")
class SplitRenditions(unittest.TestCase):
    """UN Web TV's Kaltura HLS and YouTube's DASH formats: the picture and the sound are separate
    renditions on one clock. UN Web TV's picture starts 66.7 ms after its sound (start_time 0.1677
    against 0.101; Dame Sarah MacIntosh, 5 December 2026). Here the picture starts 80 ms (two frames)
    after the sound, the pulses on the same instants of the shared clock."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        src = os.path.join(self.tmp, "src.mp4")
        source(src, 14)
        self.v = hls(src, self.tmp, "v", "v", 0.101, vf="trim=start_frame=2")
        self.a = hls(src, self.tmp, "a", "a", 0.101)

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def test_seeking_each_rendition_apart_puts_the_sound_off(self):
        out = os.path.join(self.tmp, "old.mp4")
        cmd = [FF, "-y", "-v", "error"]
        for u in (self.v, self.a):                       # the UN and YouTube fetchers before 5 December
            cmd += ["-ss", "4.30", "-i", u]
        run(cmd + ["-t", "6", "-map", "0:v:0", "-map", "1:a:0", "-c:v", "libx264", "-preset", "ultrafast",
                   "-c:a", "aac", out])
        got = skews(out)
        self.assertGreaterEqual(len(got), 2)
        self.assertTrue(all(abs(s) > FRAME for s in got), got)          # off by more than a frame

    def test_cut_on_one_clock_keeps_sound_on_picture(self):
        out = os.path.join(self.tmp, "new.mp4")
        avsync.cut_renditions(FF, self.v, self.a, 4.3, 10.3, out,
                              video_args=["-c:v", "libx264", "-preset", "ultrafast"])
        got = skews(out)
        self.assertGreaterEqual(len(got), 2)
        self.assertTrue(all(abs(s) <= FRAME for s in got), got)
        self.assertLess(abs(avsync.stream_offset(FF, out)), 2 * FRAME)   # the AAC encoder's priming aside


@unittest.skipUnless(HAVE_FF, "needs ffmpeg")
class MuxedStreamCopy(unittest.TestCase):
    """Holyrood (sp_tv) and Mexico's Canal del Congreso (mx_canal): one muxed HLS stream, its window
    copied from a seek (the picture from the keyframe before), then cut and re-encoded for the clip."""

    def test_a_copied_window_then_a_cut_stays_in_sync(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = os.path.join(tmp, "src.mp4")
            source(src, 20)
            run([FF, "-y", "-v", "error", "-i", src, "-c", "copy", "-f", "hls", "-hls_time", "2",
                 "-hls_playlist_type", "vod", "-hls_segment_filename", os.path.join(tmp, "m%d.ts"),
                 os.path.join(tmp, "m.m3u8")])
            window, out = os.path.join(tmp, "w.mp4"), os.path.join(tmp, "out.mp4")
            run([FF, "-y", "-v", "error", "-ss", "5.30", "-i", os.path.join(tmp, "m.m3u8"), "-t", "10",
                 "-map", "0:v:0", "-map", "0:a:0", "-c", "copy", "-bsf:a", "aac_adtstoasc", window])
            start = avsync.on_frame(FF, window, 1.0)
            run([FF, "-y", "-v", "error", "-ss", "%.3f" % start, "-i", window, "-t", "6",
                 "-c:v", "libx264", "-preset", "ultrafast", "-c:a", "aac", out])
            got = skews(out)
            self.assertGreaterEqual(len(got), 2)
            self.assertTrue(all(abs(s) <= FRAME for s in got), got)


@unittest.skipUnless(HAVE_FF, "needs ffmpeg")
class TheStartCheck(unittest.TestCase):
    """After every render: sound and picture starting apart are evened, their relation kept."""

    def test_a_late_sound_start_is_evened_and_stays_on_picture(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = os.path.join(tmp, "src.mp4")
            source(src, 6)
            # the sound from 0.2 s of the source, stamped from 0.2 s: in sync, but starting 200 ms late
            fixed = os.path.join(tmp, "fixed.mp4")
            run([FF, "-y", "-v", "error", "-i", src, "-filter_complex",
                 "[0:a]atrim=start=0.2[a]", "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", fixed])
            self.assertGreater(avsync.stream_offset(FF, fixed), 0.15)
            before = skews(fixed)
            off = avsync.even_starts(FF, fixed)
            self.assertGreater(off, 0.15)
            self.assertLess(abs(avsync.stream_offset(FF, fixed)), FRAME)
            after = skews(fixed)
            self.assertTrue(all(abs(s) <= FRAME for s in after), (before, after))

    def test_a_sound_that_starts_first_loses_its_head_and_stays_on_picture(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = os.path.join(tmp, "src.mp4")
            source(src, 8)
            # the picture from its fourth frame, stamped where it was: on picture by the file's times, but its
            # sound starts 120 ms first, so a player that starts both at zero plays the sound 120 ms early
            # (the renders of 5 December started their picture a frame late: Dame Sarah MacIntosh)
            f = os.path.join(tmp, "first.mp4")
            run([FF, "-y", "-v", "error", "-i", src, "-filter_complex", "[0:v]trim=start_frame=3[v]", "-map", "[v]",
                 "-map", "0:a", "-c:v", "libx264", "-c:a", "aac", f])
            before, logs = skews(f), []
            self.assertTrue(all(x < -0.09 for x in before), before)
            off = avsync.even_starts(FF, f, log=logs.append)
            self.assertLess(off, -0.04)
            self.assertIn("head trimmed", logs[0])
            # both start together now, and every flash still meets its beep
            self.assertLessEqual(abs(avsync.stream_offset(FF, f)), 0.025)
            after = skews(f)
            self.assertTrue(all(abs(x) <= FRAME for x in after), (before, after))

    def test_the_encoders_priming_is_not_the_sounds_start(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = os.path.join(tmp, "src.mp4")
            source(src, 3)
            out = os.path.join(tmp, "enc.mp4")
            run([FF, "-y", "-v", "error", "-i", src, "-c:v", "libx264", "-c:a", "aac", out])
            self.assertLess(abs(avsync.stream_offset(FF, out)), FRAME / 2)
