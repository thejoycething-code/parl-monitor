# Broadcast clips for social: house style

How we turn a 16:9 TV news clip (GB News, BBC, EWTN, Parliament TV and similar) into a
4:5 video for Facebook and Instagram. Agreed with Chris on 28 Oct 2026 on the
Rees-Mogg / March for Life UK clip, after several rounds. Tool: `tools/broadcast_reframe.py`.

## The look

1. **Follow the speaker.** Every moment is a tight 4:5 crop on whoever is talking:
   the guest when they answer, each presenter when they ask. Never show a wide or
   split-screen frame floating on a blurred or black background, and never stack a
   still, listening face under the studio shot (Chris: "bugged", "non-moving video").
2. **Keep the broadcaster's real graphics.** Their lower-third strap (name or event bar,
   ticker, clock) and their corner logo stay in the video. Rebuilding the strap in our own
   style was rejected ("it has to be the actual GB News graphics").
   - The strap is scaled down to fit across the bottom of the 4:5 frame.
   - Clean out the broadcast's own background: any strip above the bars goes (keep only
     the poppy or similar logo), and a see-through bar is made solid with its text kept.
     Otherwise a strip of the original wide shot sits over our zoomed picture and looks
     like stuck pixels.
   - If the strap is still flying in at the start, hold a complete copy of the bars until
     it has landed, with the live ticker running underneath.
   - The corner logo is keyed out (coloured logo only, solid boxes kept) and shown for the
     whole clip, including presenter shots where the broadcast had it elsewhere.
3. **Captions**: white Roboto Bold with a thin black outline, no box, up to about five words a
   line, sitting just above the strap. Built from YouTube auto-captions or a transcript,
   tidied by hand (UK spelling, names fixed, ">>" speaker marks removed), and the unclear
   lines flagged for a listen.
4. **No CitizenGO logo, intro or outro** on outside footage.
5. **Two lengths**: the whole interview for Facebook, a short cut (around 45-60 s, the
   strongest answer or two) for Instagram and X.

## How to make one

1. Download the clip (`yt-dlp`, a current version: `uvx --from "yt-dlp[default]" yt-dlp
   --js-runtimes node ...` if the installed one is too old) with its English auto-captions.
2. Find the shot changes: `ffmpeg -i src.mp4 -vf "crop=1920:800:0:0,select='gt(scene,0.08)',showinfo" -an -f null -`
   (crop off the strap so its ticker doesn't count). Split-screen wipes are animated, so
   check the boundaries on a contact sheet.
3. Work out who is speaking in each stretch: the transcript's ">>" marks, then mouth movement
   (`crop` a box round each mouth, `tblend=all_mode=difference,signalstats`, compare YAVG).
4. Measure the crops on a full-size frame with a grid (`drawgrid`): each person's 4:5 box in
   each layout (full screen, studio, split-screen boxes), the strap's bars, and the logo.
5. Write a recipe (JSON, see the tool's docstring) and render:
   `python3 tools/broadcast_reframe.py recipe.json --stills`. Check the contact sheets and the
   first and last seconds, where straps animate.
6. Footage rights: TV footage belongs to the broadcaster. Note it on the draft for a human to
   decide; never post it automatically. Parliament's own feed is under the PRU's terms.

A worked recipe: the content engine's `videos/recipes/uk-20261028-rees-mogg.json` (3:37 source, two outputs: about 10 minutes on the laptop, most of it the strap clean-up).
