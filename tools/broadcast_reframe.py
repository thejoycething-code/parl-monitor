#!/usr/bin/env python3
"""Reframe a 16:9 TV news clip to 4:5 for social, keeping the broadcaster's own graphics.

    python3 tools/broadcast_reframe.py RECIPE.json            # render every output in the recipe
    python3 tools/broadcast_reframe.py RECIPE.json --stills   # also write a contact sheet per output

The house style (Chris, 28 Oct 2026; docs/broadcast-clip-style.md):
- The picture follows whoever is speaking: a tight 4:5 crop on each person, never a
  wide or split-screen frame floating on a blurred or black background.
- The broadcaster's real lower-third strap (name/event bar, ticker, clock) stays,
  scaled to fit inside the 4:5 frame. Its see-through parts are cleaned so our moving
  picture shows around it rather than a strip of the broadcast's own background.
  While the strap is still animating in at the start, a complete copy is held in place.
- The broadcaster's corner logo is cut out cleanly and shown for the whole clip.
- Captions: white Roboto Bold, thin black outline, no box, sitting just above the strap.
- No CitizenGO logo, intro or outro on outside clips.

The recipe is JSON; every number is in SOURCE pixels and SOURCE seconds:
{
  "source": "videos/x.mp4",
  "size": [1080, 1350],
  "default_crop": [w, h, x, y],                 # used wherever no shot covers the time
  "shots": [{"from": 0, "to": 3.8, "crop": [w, h, x, y], "who": "presenter"}, ...],
  "strap": {"crop": [w, h, x, y], "width": 1000, "x": 40, "y": 1185,
            "drop_above": 36,                   # rows above the bars: keep only red (a poppy)
            "drop_below": 228,                  # rows below the ticker: transparent
            "solid_band": [y0, y1, x_end, [r, g, b]],  # a see-through bar made solid, text kept
            "hold_until": 5.3, "hold_frame_at": 5.6},  # optional: freeze the bars while they fly in
  "bug": {"still_at": 60, "crop": [w, h, x, y], "width": 320, "x": 40, "y": 46,
          "logo_rows": 49,                      # rows of coloured logo, keyed on saturation
          "boxes": [[x0, y0, x1, y1], [x0, y0, x1, y1, [r, g, b]]]},  # opaque boxes; with a colour = solid fill, text kept
  "captions": {"srt": "captions.srt", "margin_v": 200, "size": 62},   # SRT in source time
  "outputs": [{"file": "out-full.mp4", "keep": [[0, 217.04]]},
              {"file": "out-short.mp4", "keep": [[101.6, 130.9], [166.0, 183.45]]}]
}
Paths are relative to the recipe file. Fonts come from docs/fonts (Roboto).
"""

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONTS = os.path.join(ROOT, "docs", "fonts")
sys.path.insert(0, ROOT)


def ffmpeg():
    ff = shutil.which("ffmpeg")
    if not ff:
        try:
            import imageio_ffmpeg
            ff = imageio_ffmpeg.get_ffmpeg_exe()
        except Exception:                                   # noqa: BLE001
            sys.exit("ffmpeg not found (install it or pip install imageio-ffmpeg)")
    return ff


def run(args):
    r = subprocess.run(args, capture_output=True, text=True, stdin=subprocess.DEVNULL)
    if r.returncode:
        sys.exit("ffmpeg failed:\n" + r.stderr[-2000:])


def crop(c):
    w, h, x, y = c
    return f"crop={w}:{h}:{x}:{y}"


def fill(c, size):
    W, H = size
    return f"{crop(c)},scale={W}:{H}:flags=lanczos,unsharp=5:5:0.6,setsar=1"


LUM = "(0.3*r(X,Y)+0.59*g(X,Y)+0.11*b(X,Y))"


def strap_clean(s, hold=False):
    """geq chain that removes the broadcast background from the strap crop."""
    y0, y1, xe, (r, g, b) = s["solid_band"]
    a = f"clip(({LUM}-115)/105,0,1)"
    band = f"between(Y,{y0},{y1})*lt(X,{xe})"
    col = lambda ch, v: f"if({band},{v}*(1-{a})+255*{a},{ch}(X,Y))"
    above = s.get("drop_above", 0)
    below = s.get("drop_below", 10 ** 6)
    red = "gt(r(X,Y),g(X,Y)+45)*gt(r(X,Y),100)"
    alpha = f"if(lt(Y,{above}),255*{red},{'255' if hold else f'if(gte(Y,{below}),0,255)'})"
    return (f"format=gbrp,geq=r='{col('r', r)}':g='{col('g', g)}':b='{col('b', b)}',"
            f"format=rgba,geq=r='r(X,Y)':g='g(X,Y)':b='b(X,Y)':a='{alpha}'")


def bug_png(ff, src, b, out):
    mx = "max(max(r(X,Y),g(X,Y)),b(X,Y))"
    mn = "min(min(r(X,Y),g(X,Y)),b(X,Y))"
    sat = f"clip(({mx}-{mn}-35)/50,0,1)"
    rgb = {"r": "r(X,Y)", "g": "g(X,Y)", "b": "b(X,Y)"}
    inbox = []
    for box in b["boxes"]:
        x0, y0, x1, y1 = box[:4]
        cond = f"between(X,{x0},{x1})*between(Y,{y0},{y1})"
        inbox.append(cond)
        if len(box) > 4:                                    # see-through box: solid fill, white text kept
            a = f"clip(({LUM}-165)/60,0,1)"
            for i, ch in enumerate("rgb"):
                rgb[ch] = f"if({cond},{box[4][i]}*(1-{a})+255*{a},{rgb[ch]})"
    alpha = f"if(lt(Y,{b['logo_rows']}),255*{sat},if({'+'.join(inbox)},255,0))"
    vf = (f"{crop(b['crop'])},format=gbrp,geq=r='{rgb['r']}':g='{rgb['g']}':b='{rgb['b']}',"
          f"format=rgba,geq=r='r(X,Y)':g='g(X,Y)':b='b(X,Y)':a='{alpha}'")
    run([ff, "-loglevel", "error", "-y", "-ss", str(b["still_at"]), "-i", src, "-frames:v", "1", "-vf", vf, out])


def master(ff, R, base, tmp):
    src = os.path.join(base, R["source"])
    size = R.get("size", [1080, 1350])
    shots = R.get("shots", [])
    inputs = ["-i", src]
    n = len(shots) + 1
    g = [f"[0:v]split={n + 1}" + "".join(f"[s{i}]" for i in range(n + 1)) + ";",
         f"[s0]{fill(R['default_crop'], size)}[base];"]
    last = "base"
    for i, sh in enumerate(shots, 1):
        g.append(f"[s{i}]{fill(sh['crop'], size)}[c{i}];")
        g.append(f"[{last}][c{i}]overlay=0:0:enable='between(t,{sh['from']},{sh['to']})'[o{i}];")
        last = f"o{i}"
    s = R["strap"]
    g.append(f"[s{n}]{crop(s['crop'])},{strap_clean(s)}[strapl];")
    strap = "strapl"
    if s.get("hold_until"):
        still = os.path.join(tmp, "hold.png")
        run([ff, "-loglevel", "error", "-y", "-ss", str(s["hold_frame_at"]), "-i", src, "-frames:v", "1", still])
        inputs += ["-loop", "1", "-t", "100000", "-i", still]
        w, h, x, y = s["crop"]
        bars_h = s["solid_band"][1] + 1
        g.append(f"[1:v]crop={w}:{bars_h}:{x}:{y},{strap_clean(s, hold=True)}[bars];")
        g.append(f"[strapl][bars]overlay=0:0:enable='lt(t,{s['hold_until']})'[straph];")
        strap = "straph"
    g.append(f"[{strap}]scale={s['width']}:-2[strap];")
    if R.get("bug"):
        bp = os.path.join(tmp, "bug.png")
        bug_png(ff, src, R["bug"], bp)
        inputs += ["-loop", "1", "-t", "100000", "-i", bp]
        k = len([i for i in inputs if i == "-i"]) - 1
        g.append(f"[{k}:v]scale={R['bug']['width']}:-2[bug];")
        g.append(f"[{last}][bug]overlay={R['bug']['x']}:{R['bug']['y']}[wb];")
        last = "wb"
    g.append(f"[{last}][strap]overlay={s['x']}:{s['y']}:shortest=1[ov]")
    script = os.path.join(tmp, "master.txt")
    open(script, "w").write("\n".join(g))
    out = os.path.join(tmp, "master.mp4")
    run([ff, "-loglevel", "error", "-y", *inputs, "-filter_complex_script", script, "-map", "[ov]", "-map", "0:a",
         "-c:v", "libx264", "-preset", "medium", "-crf", "16", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
         "-shortest", out])
    return out


def read_srt(path):
    def t(s):
        h, m, rest = s.split(":")
        sec, ms = rest.split(",")
        return int(h) * 3600 + int(m) * 60 + int(sec) + int(ms) / 1000
    cues = []
    for blk in open(path, encoding="utf-8").read().strip().split("\n\n"):
        lines = blk.strip().split("\n")
        m = re.match(r"(\S+) --> (\S+)", lines[1]) if len(lines) > 2 else None
        if m:
            cues.append((t(m.group(1)), t(m.group(2)), " ".join(lines[2:])))
    return cues


def ass_for(cues, keep, cap, size, path):
    W, H = size
    out, off = [], 0.0
    for a, b in keep:
        for s, e, txt in cues:
            if e > a and s < b:
                out.append((max(s, a) - a + off, min(e, b) - a + off, txt))
        off += b - a
    ts = lambda x: f"{int(x // 3600)}:{int(x % 3600 // 60):02d}:{x % 60:05.2f}"
    size_px = cap.get("size", 62)
    head = ("[Script Info]\nScriptType: v4.00+\nPlayResX: %d\nPlayResY: %d\nWrapStyle: 0\n\n[V4+ Styles]\n"
            "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, "
            "Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, "
            "MarginR, MarginV, Encoding\n"
            "Style: Cap,Roboto,%d,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,-1,0,0,0,100,100,0,0,1,2,0,2,60,60,%d,1\n\n"
            "[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n"
            % (W, H, size_px, cap.get("margin_v", 200)))
    open(path, "w", encoding="utf-8").write(head + "".join(
        f"Dialogue: 0,{ts(a)},{ts(b)},Cap,,0,0,0,,{x}\n" for a, b, x in out))


def render(ff, R, base, tmp, m, o, i):
    keep = o["keep"]
    parts, con = [], ""
    for j, (a, b) in enumerate(keep):
        parts.append(f"[0:v]trim={a}:{b},setpts=PTS-STARTPTS[v{j}];"
                     f"[0:a]atrim={a}:{b},asetpts=PTS-STARTPTS,afade=t=in:d=0.12,"
                     f"afade=t=out:st={max(0, round(b - a - 0.25, 2))}:d=0.25[a{j}];")
        con += f"[v{j}][a{j}]"
    g = "".join(parts) + f"{con}concat=n={len(keep)}:v=1:a=1[cv][ca];\n[cv]"
    cap = R.get("captions")
    if cap:
        ass = os.path.join(tmp, f"cap{i}.ass")
        ass_for(read_srt(os.path.join(base, cap["srt"])), keep, cap, R.get("size", [1080, 1350]), ass)
        g += f"subtitles={ass}:fontsdir='{FONTS}'[ov]"
    else:
        g += "null[ov]"
    script = os.path.join(tmp, f"out{i}.txt")
    open(script, "w").write(g)
    out = os.path.join(base, o["file"])
    run([ff, "-loglevel", "error", "-y", "-i", m, "-filter_complex_script", script, "-map", "[ov]", "-map", "[ca]",
         "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k",
         "-movflags", "+faststart", out])
    return out


def main(argv):
    if not argv or argv[0].startswith("-"):
        sys.exit(__doc__)
    path = os.path.abspath(argv[0])
    R, base, ff = json.load(open(path)), os.path.dirname(path), ffmpeg()
    with tempfile.TemporaryDirectory() as tmp:
        m = master(ff, R, base, tmp)
        for i, o in enumerate(R["outputs"]):
            out = render(ff, R, base, tmp, m, o, i)
            print("wrote", out)
            from src import speakercrop                     # the face check every cutter makes
            said = speakercrop.verify(ff, out, *R.get("size", [1080, 1350]), log=lambda *_a: None)
            print("  " + (said or "every speaker centred"))
            if "--stills" in argv:
                sheet = os.path.splitext(out)[0] + "-sheet.jpg"
                run([ff, "-loglevel", "error", "-y", "-i", out, "-vf", "fps=1/4,scale=216:-2,tile=8x8",
                     "-frames:v", "1", sheet])
                print("wrote", sheet)


if __name__ == "__main__":
    main(sys.argv[1:])
