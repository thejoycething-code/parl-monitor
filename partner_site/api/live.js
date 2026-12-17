// Live clips on the Key debate today page (Chris, 29 November 2026: "a place
// where I can automatically grab or download the video and share from there
// ... in the debate packs section ... transcribe and score live as the debate
// is happening").
//
// The Mini listens to the live stream and puts, into the site's private Blob
// store (tools/live_publish.mjs):
//
//   live/<date>/index.json             the sittings it is following that day
//   live/<date>/archive.json           sections for clips cut from Parliament TV's archive
//   live/<date>/<sitting>/state.json   speakers so far, their scores, the clips,
//                                      and the page player's segments
//   live/<date>/<sitting>/own.json     the clips staff asked for of that sitting
//   live/<date>/<sitting>/<clip>-raw.mp4, -landscape, -vertical, -square,
//                                   -portrait (.mp4) and <clip>.srt
//   live/<date>/<sitting>/p-000123.ts  the page player's 360p copy, half a minute each
//   live/<date>/requests.json          how the clips staff asked for are getting on
//
//   GET /api/live?date=2026-12-01            -> { sittings: [state, ...], requests }
//   GET /api/live?clips=1                    -> { clips: [...] } the catalogue of every clip (live/clips.json)
//   GET /api/live?file=live/...mp4[&dl=1]    -> 302 to a one-hour signed address
//                                               for that file (dl: as a download)
//   GET /api/live?file=live/.../p-000123.ts  -> the player segment itself
//   GET /api/live?hls=2026-12-01/<sitting>   -> the player's playlist (HLS), so the
//        page plays our own copy (Chris, 29 November 2026: "The current embed
//        isn't working") and can scrub back through the whole sitting
//   POST /api/live                           -> asks the Mini for a clip in every format:
//        {kind: "live", date, sitting, start, end, name?}  (epoch seconds, from the player)
//        {kind: "archive", link, start_in?, end_in, name?} (any Parliament TV recording:
//        "cut speeches and video from parliament tv after we've deleted local copies")
//        The Mini (tools/live_clip.py serve) reads live/requests/latest.json every half
//        minute and lists the queue only when it changes.
//
// Reads only known paths on each poll, and the answer is cached for 15
// seconds. Behind the site's password like every page (middleware.js).
import { get, put, issueSignedToken, presignUrl, getDownloadUrl } from "@vercel/blob";

const DATE = /^\d{4}-\d{2}-\d{2}$/;
const FILE = /^live\/\d{4}-\d{2}-\d{2}\/[A-Za-z0-9_-]{1,40}\/(p-\d{6}\.ts|[A-Za-z0-9_-]{1,60}(-(raw|landscape|vertical|square|portrait)\.mp4|\.srt))$/;
const SEGMENT = /\/p-\d{6}\.ts$/;
const SITTING = /^[A-Za-z0-9_-]{1,40}$/;
const LINK = /^https:\/\/(www\.)?parliamentlive\.tv\/Event\/Index\/[0-9a-fA-F-]{36}(\?[A-Za-z0-9=&:%._-]{0,200})?$/;
const TIME = /^\d{1,2}:\d{2}(:\d{2})?$|^\d{1,6}$/;
// Oireachtas TV (1 December 2026): a day page, with the clip's start and end
// as Irish clock times (the page lists each item by its clock start). No
// query string: www.oireachtas.ie's robots.txt disallows them.
const IE_LINK = /^https:\/\/(www\.)?oireachtas\.ie\/(en|ga)\/oireachtas-tv\/video-on-demand\/(dail|seanad)\/\d{4}-\d{2}-\d{2}\/?$/;
const CLOCK = /^\d{1,2}:\d{2}(:\d{2})?$/;

async function readJson(pathname) {
  try {
    const got = await get(pathname, { access: "private", useCache: false });
    if (!got || !got.stream) return null;
    return JSON.parse(await new Response(got.stream).text());
  } catch {
    return null;
  }
}

async function body(req) {
  if (req.body && typeof req.body === "object") return req.body;
  const chunks = [];
  for await (const c of req) chunks.push(c);
  try { return JSON.parse(Buffer.concat(chunks).toString("utf8") || "{}"); } catch { return {}; }
}

export function playlist(state, date) {
  // HLS for the page's own player: every segment with its wall-clock time
  // (EXT-X-PROGRAM-DATE-TIME), a break marked where the Mini missed some.
  const segs = (state && state.proxy) || [];
  const lines = ["#EXTM3U", "#EXT-X-VERSION:3", "#EXT-X-TARGETDURATION:31", "#EXT-X-MEDIA-SEQUENCE:0",
                 "#EXT-X-PLAYLIST-TYPE:EVENT"];
  let prevEnd = null;
  for (const [at, secs, name] of segs) {
    const t = Date.parse(at);
    if (prevEnd !== null && Math.abs(t - prevEnd) > 1500) lines.push("#EXT-X-DISCONTINUITY");
    lines.push("#EXT-X-PROGRAM-DATE-TIME:" + new Date(t).toISOString());
    lines.push("#EXTINF:" + Number(secs).toFixed(3) + ",");
    lines.push("/api/live?file=" + encodeURIComponent(`live/${date}/${state.sitting}/${name}`));
    prevEnd = t + secs * 1000;
  }
  if (state && state.status !== "live") lines.push("#EXT-X-ENDLIST");
  return lines.join("\n") + "\n";
}

async function ask(req, res) {
  res.setHeader("Cache-Control", "no-store");
  const b = await body(req);
  const name = String(b.name || "").slice(0, 80);
  let rec;
  if (b.kind === "live") {
    const date = String(b.date || ""), sitting = String(b.sitting || "");
    const start = Number(b.start), end = Number(b.end);
    if (!DATE.test(date) || !SITTING.test(sitting)) return res.status(400).json({ error: "Unknown sitting." });
    if (!(start > 0 && end > start && end - start >= 5 && end - start <= 1200))
      return res.status(400).json({ error: "A clip runs from 5 seconds to 20 minutes, start before end." });
    rec = { kind: "live", date, sitting, start, end, name };
  } else if (b.kind === "archive") {
    const link = String(b.link || "").trim();
    const startIn = String(b.start_in || "").trim(), endIn = String(b.end_in || "").trim();
    if (IE_LINK.test(link)) {
      if (!CLOCK.test(startIn) || !CLOCK.test(endIn))
        return res.status(400).json({ error: "For Oireachtas TV give the start and end as Irish clock times, like 12:03:10." });
      rec = { kind: "archive", link, start_in: startIn, end_in: endIn, name };
    } else if (!LINK.test(link)) return res.status(400).json({ error: "Paste a Parliament TV link (parliamentlive.tv/Event/Index/...) or an Oireachtas TV day page (oireachtas.ie/en/oireachtas-tv/video-on-demand/dail/<date>/)." });
    if ((startIn && !TIME.test(startIn)) || !TIME.test(endIn))
      return res.status(400).json({ error: "Times look like 01:02:03." });
    if (!rec && !startIn && !/[?&]in=/.test(link))
      return res.status(400).json({ error: "Give a start time, or a link copied at the start." });
    rec = rec || { kind: "archive", link, start_in: startIn, end_in: endIn, name };
  } else {
    return res.status(400).json({ error: "Nothing to cut." });
  }
  const id = new Date().toISOString().replace(/[-:.TZ]/g, "").slice(0, 14) + Math.random().toString(36).slice(2, 8);
  const at = new Date().toISOString();
  try {
    await put(`live/requests/${id}.json`, JSON.stringify({ ...rec, at }),
      { access: "private", addRandomSuffix: false, contentType: "application/json" });
    await put("live/requests/latest.json", JSON.stringify({ id, at }),
      { access: "private", addRandomSuffix: false, allowOverwrite: true, contentType: "application/json" });
  } catch {
    return res.status(502).json({ error: "Couldn't reach the store. Try again in a moment." });
  }
  return res.status(200).json({ id });
}

export default async function handler(req, res) {
  const q = req.query || {};
  if (req.method === "POST") return ask(req, res);
  if (req.method && req.method !== "GET") return res.status(405).json({ error: "Use GET or POST." });
  if (q.hls) {
    const [date, sitting] = String(q.hls).split("/");
    if (!DATE.test(date || "") || !SITTING.test(sitting || "")) return res.status(400).json({ error: "Unknown sitting." });
    const st = await readJson(`live/${date}/${sitting}/state.json`);
    if (!st) return res.status(404).json({ error: "No recording yet." });
    res.setHeader("Cache-Control", "s-maxage=10, stale-while-revalidate=20");
    res.setHeader("Content-Type", "application/vnd.apple.mpegurl");
    return res.status(200).send(playlist(st, date));
  }
  if (q.file) {
    const file = String(q.file);
    if (!FILE.test(file)) return res.status(400).json({ error: "Unknown file." });
    if (SEGMENT.test(file)) {
      // A player segment is small (about 2.5 MB), so it comes from here, same
      // origin, with nothing for the player to ask another site for.
      try {
        const got = await get(file, { access: "private" });
        if (!got || !got.stream) return res.status(404).end();
        res.setHeader("Content-Type", "video/mp2t");
        res.setHeader("Cache-Control", "private, max-age=86400");
        return res.status(200).send(Buffer.from(await new Response(got.stream).arrayBuffer()));
      } catch {
        return res.status(502).end();
      }
    }
    // A clip is far bigger than a function may answer with, so the browser is
    // sent to the Blob store itself on a signed address good for one hour and
    // for this one file. It plays (with seeking) or, with dl, downloads.
    try {
      const validUntil = Date.now() + 3600 * 1000;
      const token = await issueSignedToken({ pathname: file, operations: ["get"], validUntil });
      const { presignedUrl } = await presignUrl(token, { operation: "get", pathname: file, access: "private", validUntil });
      res.setHeader("Cache-Control", "private, max-age=600");
      res.setHeader("Location", q.dl ? getDownloadUrl(presignedUrl) : presignedUrl);
      return res.status(302).end();
    } catch {
      return res.status(502).json({ error: "Couldn't open the clip just now." });
    }
  }
  if (q.clips) {
    // The clips catalogue (src/livewatch.py, 17 December 2026): every clip cut, newest first, for the Clips page.
    res.setHeader("Cache-Control", "s-maxage=30, stale-while-revalidate=60");
    const cat = await readJson("live/clips.json");
    return res.status(200).json({ clips: (cat && Array.isArray(cat.clips)) ? cat.clips : [] });
  }
  const date = String(q.date || "");
  if (!DATE.test(date)) return res.status(400).json({ error: "Give a date." });
  res.setHeader("Cache-Control", "s-maxage=15, stale-while-revalidate=30");
  const [index, archive, requests] = await Promise.all([
    readJson(`live/${date}/index.json`), readJson(`live/${date}/archive.json`), readJson(`live/${date}/requests.json`)]);
  const names = [...((index && index.sittings) || []).slice(0, 6), ...((archive && archive.sittings) || []).slice(0, 10)];
  const sittings = (await Promise.all(names.filter((s) => SITTING.test(String(s))).map(async (s) => {
    const [st, own] = await Promise.all([readJson(`live/${date}/${s}/state.json`),
      String(s).startsWith("arc-") ? null : readJson(`live/${date}/${s}/own.json`)]);
    if (st && own && Array.isArray(own.clips)) st.clips = [...own.clips, ...(st.clips || [])];
    return st;
  }))).filter(Boolean);
  return res.status(200).json({ date, sittings, requests: ((requests && requests.requests) || []).slice(-20) });
}
