// Debate packs: onside choices and post/card requests made on the site
// (Christopher, 20 October 2026, debate packs items 1 and 2).
//
// Saved in the site's private Blob store (parl-monitor-packs), one tiny file
// per choice, so two people clicking at once never overwrite each other. The
// choice itself is in the file's path, so one list call reads a whole pack:
//
//   packs/<pack>/onside/<speaker key>/<yes|no>       one per speaker
//   packs/<pack>/requests/<time>~<kind>~<speaker key>   body: the request
//
// The deploy copies these into the pack's checklist.md and site-inputs.json
// (tools/pull_pack_inputs.mjs), where the pack tools and the content engine
// read them. Behind the site's password like every page (middleware.js).
import { list, put, del } from "@vercel/blob";

const SLUG = /^\d{4}-\d{2}-\d{2}-[a-z0-9-]{1,120}$/;
const KEY = /^[A-Za-z0-9_-]{1,60}$/;
const KINDS = new Set(["posts", "card"]);

async function readPack(pack) {
  const onside = {}, requests = [];
  let cursor;
  do {
    const page = await list({ prefix: `packs/${pack}/`, cursor, limit: 1000 });
    for (const b of page.blobs) {
      const parts = b.pathname.split("/");
      if (parts[2] === "onside" && parts.length === 5) onside[parts[3]] = { v: parts[4], at: b.uploadedAt };
      if (parts[2] === "requests" && parts.length === 4) {
        const [at, kind, key] = parts[3].split("~");
        requests.push({ at, kind, key: key === "-" ? null : key, path: b.pathname });
      }
    }
    cursor = page.hasMore ? page.cursor : undefined;
  } while (cursor);
  requests.sort((a, b) => (a.at < b.at ? 1 : -1));
  return { onside, requests };
}

async function body(req) {
  if (req.body && typeof req.body === "object") return req.body;
  const chunks = [];
  for await (const c of req) chunks.push(c);
  try { return JSON.parse(Buffer.concat(chunks).toString("utf8") || "{}"); } catch { return {}; }
}

export default async function handler(req, res) {
  res.setHeader("Cache-Control", "no-store");
  const pack = String((req.query && req.query.pack) || "");
  if (!SLUG.test(pack)) return res.status(400).json({ error: "Unknown pack." });
  try {
    if (req.method === "GET") return res.status(200).json(await readPack(pack));
    if (req.method !== "POST") return res.status(405).json({ error: "Use GET or POST." });
    const b = await body(req);
    if (b.type === "onside") {
      if (!KEY.test(String(b.key || "")) || !["yes", "no", ""].includes(b.v)) return res.status(400).json({ error: "Bad choice." });
      const prefix = `packs/${pack}/onside/${b.key}/`;
      const old = await list({ prefix });
      if (old.blobs.length) await del(old.blobs.map((x) => x.url));
      if (b.v) await put(prefix + b.v, JSON.stringify({ name: String(b.name || "").slice(0, 120) }),
        { access: "private", addRandomSuffix: false, allowOverwrite: true, contentType: "application/json" });
      return res.status(200).json(await readPack(pack));
    }
    if (b.type === "request") {
      if (!KINDS.has(b.kind)) return res.status(400).json({ error: "Bad request kind." });
      const key = KEY.test(String(b.key || "")) ? b.key : "-";
      const at = new Date().toISOString().replace(/[:.]/g, "-");
      await put(`packs/${pack}/requests/${at}~${b.kind}~${key}`, JSON.stringify({
        kind: b.kind, quote: String(b.quote || "").slice(0, 2000), speaker: String(b.speaker || "").slice(0, 120),
        note: String(b.note || "").slice(0, 500), at: new Date().toISOString() }),
        { access: "private", addRandomSuffix: false, contentType: "application/json" });
      return res.status(200).json(await readPack(pack));
    }
    return res.status(400).json({ error: "Nothing to save." });
  } catch (e) {
    return res.status(500).json({ error: "Couldn't reach the store. Try again in a moment." });
  }
}

