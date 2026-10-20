// Copy the choices made on the site (partner_site/api/packs.js) into the repo:
// data/packs/<pack>/site-inputs.json for every pack with any, so the pack
// tools (checklist.md, via `python3 tools/make_debate_packs.py --apply-site`)
// and the content engine (DAILY.md 2d) can read them.
//
//   BLOB_READ_WRITE_TOKEN=… node tools/pull_pack_inputs.mjs data/packs
//
// The deploy gets the token with `vercel env pull`; it is never printed.
import { list, get } from "@vercel/blob";
import fs from "node:fs";
import path from "node:path";

const root = process.argv[2] || "data/packs";
const packs = {};
let cursor;
do {
  const page = await list({ prefix: "packs/", cursor, limit: 1000 });
  for (const b of page.blobs) {
    const parts = b.pathname.split("/");
    const p = (packs[parts[1]] ||= { onside: {}, requests: [] });
    if (parts[2] === "onside" && parts.length === 5) p.onside[parts[3]] = { v: parts[4], at: b.uploadedAt };
    if (parts[2] === "requests" && parts.length === 4) {
      let detail = {};
      try {
        const got = await get(b.pathname, { access: "private", useCache: false });
        detail = JSON.parse(await new Response(got.stream).text());
      } catch { /* the path alone still says what was asked */ }
      const [at, kind, key] = parts[3].split("~");
      p.requests.push({ at, kind, key: key === "-" ? null : key, ...detail });
    }
  }
  cursor = page.hasMore ? page.cursor : undefined;
} while (cursor);

let n = 0;
for (const [slug, data] of Object.entries(packs)) {
  const dir = path.join(root, slug);
  if (!fs.existsSync(dir)) continue;
  data.requests.sort((a, b) => (a.at < b.at ? -1 : 1));
  fs.writeFileSync(path.join(dir, "site-inputs.json"), JSON.stringify(data, null, 1) + "\n");
  n++;
}
console.log(`pull-pack-inputs: ${n} pack(s) with choices from the site`);
