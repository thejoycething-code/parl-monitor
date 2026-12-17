// Live clips to the staff site (tools/live_clip.py; docs/live-clip.md).
//
// Chris, 29 November 2026: "I want a place where I can automatically grab or
// download the video and share from there. Maybe in the existing monitor
// dashboard ... in the debate packs section." So the Mini puts the live
// debate's state and each finished clip into the site's own private Blob store
// (the one the onside choices use, partner_site/api/packs.js), and the Key
// debate today page reads them through /api/live, behind the site's password.
// No new key: the job takes BLOB_READ_WRITE_TOKEN from the site's settings
// with the Vercel token the deploy already uses (jobs/live-clip.sh).
//
//   node live_publish.mjs put <local file> <live/... pathname> <content type>
//   node live_publish.mjs purge <days>      delete live/<date>/ older than <days>, but the kept clip shapes
//   node live_publish.mjs list <date>       the files kept for that day (a check)
//   node live_publish.mjs peek live/requests/latest.json   the page's request stamp
//   node live_publish.mjs queue live/requests/             the clips asked for, as JSON
//   node live_publish.mjs del live/requests/<id>.json      one answered request
import { put, list, del, get } from "@vercel/blob";
import { readFile } from "node:fs/promises";

const PATH = /^live\/\d{4}-\d{2}-\d{2}\/[A-Za-z0-9._-]{1,120}(\/[A-Za-z0-9._-]{1,120})?$/;
// The clips catalogue (src/livewatch.py; 17 December 2026): one file, kept for good.
const CATALOGUE = "live/clips.json";
// What a purge keeps of a past day, for good (Chris's Asana task, 17 December 2026: every clip gets a permanent
// link): the day's page files and each clip's 4:5, 16:9 and captions. The player's segments and the other shapes
// (raw, 9:16, 1:1) go after <days>, as before.
const KEEP = /(\/(index|archive|requests)\.json|\/(state|own)\.json|-(portrait|landscape)\.mp4|\.srt)$/;
const [cmd, a, b, c] = process.argv.slice(2);

if (cmd === "put") {
  if (!PATH.test(b || "") && b !== CATALOGUE) { console.error("bad pathname: " + b); process.exit(2); }
  const body = await readFile(a);
  await put(b, body, { access: "private", addRandomSuffix: false, allowOverwrite: true,
                       contentType: c || "application/octet-stream" });
} else if (cmd === "purge") {
  const days = Number(a || 7);
  const cutoff = new Date(Date.now() - days * 86400000).toISOString().slice(0, 10);
  let cursor, gone = 0;
  do {
    const page = await list({ prefix: "live/", cursor, limit: 1000 });
    const old = page.blobs.filter((x) => (x.pathname.split("/")[1] || "9") < cutoff && !KEEP.test(x.pathname)).map((x) => x.url);
    if (old.length) { await del(old); gone += old.length; }
    cursor = page.hasMore ? page.cursor : undefined;
  } while (cursor);
  console.log("live clips: removed " + gone + " file(s) from before " + cutoff + " (clips' 4:5, 16:9, captions and page files kept)");
} else if (cmd === "list") {
  if (!/^\d{4}-\d{2}-\d{2}$/.test(a || "")) { console.error("list <date>"); process.exit(2); }
  const page = await list({ prefix: `live/${a}/`, limit: 1000 });
  for (const x of page.blobs) if (!/\/p-\d{6}\.ts$/.test(x.pathname)) console.log(x.pathname + "\t" + x.size);
} else if (cmd === "peek") {
  // one cheap read: the stamp the page writes with every request
  if (a !== "live/requests/latest.json") { console.error("bad path"); process.exit(2); }
  try {
    const got = await get(a, { access: "private", useCache: false });
    console.log(got && got.stream ? await new Response(got.stream).text() : "");
  } catch { console.log(""); }
} else if (cmd === "queue") {
  // the clips staff asked for, oldest first, as JSON
  if (a !== "live/requests/") { console.error("bad prefix"); process.exit(2); }
  const out = [];
  const page = await list({ prefix: a, limit: 100 });
  const asks = page.blobs.filter((x) => /^live\/requests\/[A-Za-z0-9]{8,40}\.json$/.test(x.pathname))
    .sort((x, y) => (x.pathname < y.pathname ? -1 : 1));
  for (const x of asks) {
    try {
      const got = await get(x.pathname, { access: "private", useCache: false });
      const r = JSON.parse(await new Response(got.stream).text());
      out.push({ ...r, id: x.pathname.slice(a.length, -5), pathname: x.pathname });
    } catch { /* half-written: read next time */ }
  }
  console.log(JSON.stringify(out));
} else if (cmd === "del") {
  if (!/^live\/requests\/[A-Za-z0-9]{8,40}\.json$/.test(a || "")) { console.error("bad path"); process.exit(2); }
  const page = await list({ prefix: a, limit: 1 });
  if (page.blobs.length) await del(page.blobs.map((x) => x.url));
} else {
  console.error("usage: put <file> <pathname> <type> | purge <days> | list <date> | peek | queue | del <path>");
  process.exit(2);
}
