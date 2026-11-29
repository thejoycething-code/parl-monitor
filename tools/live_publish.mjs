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
//   node live_publish.mjs purge <days>      delete live/<date>/ older than <days>
import { put, list, del } from "@vercel/blob";
import { readFile } from "node:fs/promises";

const PATH = /^live\/\d{4}-\d{2}-\d{2}\/[A-Za-z0-9._-]{1,120}(\/[A-Za-z0-9._-]{1,120})?$/;
const [cmd, a, b, c] = process.argv.slice(2);

if (cmd === "put") {
  if (!PATH.test(b || "")) { console.error("bad pathname: " + b); process.exit(2); }
  const body = await readFile(a);
  await put(b, body, { access: "private", addRandomSuffix: false, allowOverwrite: true,
                       contentType: c || "application/octet-stream" });
} else if (cmd === "purge") {
  const days = Number(a || 7);
  const cutoff = new Date(Date.now() - days * 86400000).toISOString().slice(0, 10);
  let cursor, gone = 0;
  do {
    const page = await list({ prefix: "live/", cursor, limit: 1000 });
    const old = page.blobs.filter((x) => (x.pathname.split("/")[1] || "9") < cutoff).map((x) => x.url);
    if (old.length) { await del(old); gone += old.length; }
    cursor = page.hasMore ? page.cursor : undefined;
  } while (cursor);
  console.log("live clips: removed " + gone + " file(s) from before " + cutoff);
} else {
  console.error("usage: put <file> <pathname> <type> | purge <days>");
  process.exit(2);
}
