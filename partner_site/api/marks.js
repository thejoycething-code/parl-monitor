// Marks on the monitor's calls, made on the site (22 November 2026, monitor
// ideas board picks B3, F1 and F4):
//
//   edition  a thumbs up or down on an item of the week's edition (B3), and
//            "wrong" on its "Why this item" line (F1, saved as down)
//   check    the monthly five-minute check: right or wrong on 20 random
//            items (F4)
//
// Saved in the site's private Blob store, one tiny file per mark, so two
// people clicking at once never overwrite each other. The mark is in the
// file's path, so one list call reads a whole period:
//
//   marks/<kind>/<period>/<item key>~<v>
//
// <period> is the edition's week (YYYY-MM-DD) or the check's month (YYYY-MM);
// <item key> is the store's item id with ":" as "!". The deploy copies them
// into data/marks/marks.json (tools/pull_marks.mjs), and the Monday publish
// gives them to the judge evaluation (src/evalbank.py ingest_site_marks).
// Behind the site's password like every page (middleware.js).
import { list, put, del } from "@vercel/blob";

const KINDS = { edition: new Set(["up", "down"]), check: new Set(["right", "wrong"]) };
const PERIOD = /^\d{4}-\d{2}(-\d{2})?$/;
const KEY = /^[A-Za-z0-9._:-]{1,160}$/;
const enc = (k) => k.replace(/:/g, "!");
const dec = (k) => k.replace(/!/g, ":");

async function readPeriod(kind, period) {
  const marks = {};
  let cursor;
  do {
    const page = await list({ prefix: `marks/${kind}/${period}/`, cursor, limit: 1000 });
    for (const b of page.blobs) {
      const name = b.pathname.split("/").pop();
      const i = name.lastIndexOf("~");
      if (i > 0) marks[dec(name.slice(0, i))] = { v: name.slice(i + 1), at: b.uploadedAt };
    }
    cursor = page.hasMore ? page.cursor : undefined;
  } while (cursor);
  return { kind, period, marks };
}

async function body(req) {
  if (req.body && typeof req.body === "object") return req.body;
  const chunks = [];
  for await (const c of req) chunks.push(c);
  try { return JSON.parse(Buffer.concat(chunks).toString("utf8") || "{}"); } catch { return {}; }
}

export default async function handler(req, res) {
  res.setHeader("Cache-Control", "no-store");
  const q = req.query || {};
  const kind = String(q.kind || "");
  const period = String(q.period || "");
  if (!KINDS[kind]) return res.status(400).json({ error: "Unknown kind." });
  if (!PERIOD.test(period)) return res.status(400).json({ error: "Unknown period." });
  try {
    if (req.method === "GET") return res.status(200).json(await readPeriod(kind, period));
    if (req.method !== "POST") return res.status(405).json({ error: "Use GET or POST." });
    const b = await body(req);
    const key = String(b.key || "");
    const v = String(b.v || "");
    if (!KEY.test(key) || !(v === "" || KINDS[kind].has(v))) return res.status(400).json({ error: "Bad mark." });
    const prefix = `marks/${kind}/${period}/${enc(key)}~`;
    const old = await list({ prefix });
    if (old.blobs.length) await del(old.blobs.map((x) => x.url));
    if (v) await put(prefix + v, JSON.stringify({ title: String(b.title || "").slice(0, 300), at: new Date().toISOString() }),
      { access: "private", addRandomSuffix: false, allowOverwrite: true, contentType: "application/json" });
    return res.status(200).json(await readPeriod(kind, period));
  } catch (e) {
    return res.status(500).json({ error: "Couldn't reach the store. Try again in a moment." });
  }
}
