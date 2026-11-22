// Copy the marks made on the site (partner_site/api/marks.js: edition thumbs,
// "wrong" calls and the monthly check) into the repo as one file,
// data/marks/marks.json, for the judge evaluation (src/evalbank.py
// ingest_site_marks) and the check page's history (src/judge_check.py).
//
//   BLOB_READ_WRITE_TOKEN=… node tools/pull_marks.mjs data/marks
//
// The deploy gets the token with `vercel env pull`; it is never printed.
import { list } from "@vercel/blob";
import fs from "node:fs";
import path from "node:path";

const root = process.argv[2] || "data/marks";
const out = [];
let cursor;
do {
  const page = await list({ prefix: "marks/", cursor, limit: 1000 });
  for (const b of page.blobs) {
    const parts = b.pathname.split("/");
    if (parts.length !== 4) continue;
    const i = parts[3].lastIndexOf("~");
    if (i <= 0) continue;
    out.push({ kind: parts[1], period: parts[2], key: parts[3].slice(0, i).replace(/!/g, ":"),
               v: parts[3].slice(i + 1), at: b.uploadedAt });
  }
  cursor = page.hasMore ? page.cursor : undefined;
} while (cursor);
out.sort((a, b) => (a.kind + a.period + a.key < b.kind + b.period + b.key ? -1 : 1));
fs.mkdirSync(root, { recursive: true });
fs.writeFileSync(path.join(root, "marks.json"), JSON.stringify({ marks: out }, null, 1) + "\n");
console.log(`marks: ${out.length} pulled`);
