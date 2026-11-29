// Live clips on the Key debate today page (Chris, 29 November 2026: "a place
// where I can automatically grab or download the video and share from there
// ... in the debate packs section ... transcribe and score live as the debate
// is happening").
//
// The Mac Mini listens to the live stream and puts, into the site's private
// Blob store (tools/live_publish.mjs):
//
//   live/<date>/index.json             the sittings it is following that day
//   live/<date>/<sitting>/state.json   speakers so far, their scores, the clips
//   live/<date>/<sitting>/<clip>-raw.mp4, -landscape, -vertical, -square,
//                                   -portrait (.mp4) and <clip>.srt
//
//   GET /api/live?date=2026-12-01            -> { sittings: [state, ...] }
//   GET /api/live?file=live/...mp4[&dl=1]     -> 302 to a one-hour signed address
//                                                for that file (dl: as a download)
//
// Reads only known paths (no listing on each poll), and the answer is cached
// for 15 seconds, so a room full of staff watching costs one read a quarter
// minute. Behind the site's password like every page (middleware.js).
import { get, issueSignedToken, presignUrl, getDownloadUrl } from "@vercel/blob";

const DATE = /^\d{4}-\d{2}-\d{2}$/;
const FILE = /^live\/\d{4}-\d{2}-\d{2}\/[A-Za-z0-9_-]{1,40}\/[A-Za-z0-9_-]{1,60}(-(raw|landscape|vertical|square|portrait)\.mp4|\.srt)$/;
const SITTING = /^[A-Za-z0-9_-]{1,40}$/;

async function readJson(pathname) {
  try {
    const got = await get(pathname, { access: "private", useCache: false });
    if (!got || !got.stream) return null;
    return JSON.parse(await new Response(got.stream).text());
  } catch {
    return null;
  }
}

export default async function handler(req, res) {
  const q = req.query || {};
  if (q.file) {
    const file = String(q.file);
    if (!FILE.test(file)) return res.status(400).json({ error: "Unknown file." });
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
  const date = String(q.date || "");
  if (!DATE.test(date)) return res.status(400).json({ error: "Give a date." });
  res.setHeader("Cache-Control", "s-maxage=15, stale-while-revalidate=30");
  const index = (await readJson(`live/${date}/index.json`)) || { sittings: [] };
  const sittings = [];
  for (const s of (index.sittings || []).slice(0, 6)) {
    if (!SITTING.test(String(s))) continue;
    const st = await readJson(`live/${date}/${s}/state.json`);
    if (st) sittings.push(st);
  }
  return res.status(200).json({ date, sittings });
}
