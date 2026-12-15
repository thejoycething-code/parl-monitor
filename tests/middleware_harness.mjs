// Runs partner_site/middleware.js (or the file given) against a list of
// requests and prints one JSON result per request. Used by
// tests/test_partner.py (the staff sign-in gate, 15 December 2026).
// Usage: node tests/middleware_harness.mjs <middleware.js> <cases.json>
import { readFileSync, writeFileSync, mkdtempSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { pathToFileURL } from "node:url";

const [, , file, casesFile] = process.argv;
const dir = mkdtempSync(join(tmpdir(), "mw-"));
const copy = join(dir, "middleware.mjs");
writeFileSync(copy, readFileSync(file, "utf8"));
const { default: middleware } = await import(pathToFileURL(copy).href);
const { env, cases } = JSON.parse(readFileSync(casesFile, "utf8"));
Object.assign(process.env, env);
const out = [];
for (const c of cases) {
  const req = new Request(c.url, { method: c.method || "GET", headers: c.headers || {} });
  const res = await middleware(req);
  out.push(res === undefined
    ? { pass: true }
    : { status: res.status, location: res.headers.get("location"), rewrite: res.headers.get("x-middleware-rewrite") });
}
console.log(JSON.stringify(out));
