// Password-only gate: one box, no username (Christopher, 2026-08-05).
// Fails closed -- no PARTNER_PASSPHRASE env var, no access.
export const config = { matcher: ["/((?!favicon.ico).*)"] };

const FORM = (retry) => `<!doctype html>
<html lang="en-GB"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Parliamentary Monitor</title>
<link href="https://fonts.googleapis.com/css2?family=Roboto:wght@400;500;700&display=swap" rel="stylesheet">
<style>
body { font: 15px/1.6 Roboto, sans-serif; color:#52575C; display:flex; min-height:90vh;
       align-items:center; justify-content:center; margin:0; padding:1rem; }
.card { border:1px solid #EEEEEE; border-radius:8px; padding:2rem; max-width:24rem; width:100%; }
h1 { font-size:1.15rem; color:#52575C; border-bottom:4px solid #4285f4;
     padding-bottom:.4rem; margin:0 0 .3rem; }
p { font-size:.9em; }
input { width:100%; padding:.6rem; font:inherit; border:1px solid #C8D0DC;
        border-radius:4px; box-sizing:border-box; }
button { margin-top:.7rem; width:100%; padding:.6rem; font:inherit; font-weight:700;
         background:#4285f4; color:#FFF; border:0; border-radius:4px; cursor:pointer; }
.err { color:#DB544F; font-size:.86em; font-weight:700; }
</style></head><body>
<div class="card">
<h1>Parliamentary Monitor</h1>
<p>CitizenGO staff edition. Please enter the password you were given.</p>
${retry ? '<p class="err">That password was not recognised.</p>' : ''}
<form method="POST">
<input type="password" name="password" placeholder="Password" autofocus autocomplete="current-password">
<button type="submit">Open the monitor</button>
</form>
</div></body></html>`;

// The site's address since 19 October 2026; the old one forwards here,
// path and query kept, before the password box.
const HOME = "parliamentary-monitor.vercel.app";
const OLD = ["parl-monitor-partner.vercel.app"];

// Constant-time key check: both sides hashed to 32 bytes first, so neither
// the length nor the first differing character shows in the timing.
async function sameKey(given, expected) {
  const enc = new TextEncoder();
  const [a, b] = await Promise.all([given, expected].map(
    (s) => crypto.subtle.digest("SHA-256", enc.encode(s))));
  const x = new Uint8Array(a), y = new Uint8Array(b);
  let diff = 0;
  for (let i = 0; i < x.length; i++) diff |= x[i] ^ y[i];
  return diff === 0;
}

export default async function middleware(request) {
  const url = new URL(request.url);
  if (OLD.includes(url.hostname)) {
    url.hostname = HOME;
    return Response.redirect(url.toString(), 308);
  }
  // The campaigns calendar feed (src/moments.py; 22 November 2026, Chris:
  // "build 5"): a calendar app cannot type the password, so /calendar.ics
  // opens with ?key= matching CALENDAR_KEY. Only that one file; the key
  // opens nothing else. A missing or wrong key (or no CALENDAR_KEY set) gets
  // a plain 401, never the password page: a calendar app cannot use the page
  // and would only store it as a broken feed (22 November 2026).
  // The tracker's feeds too, /tracker/calendar.ics and each country's
  // /<code>/tracker/calendar.ics, with the same key; and a browser already
  // signed in opens any of them, so the tracker's own links download the
  // file (22 November 2026, Chris: "fix the tracker calendar.ics links too").
  // The what-changed RSS, /tracker/feed.xml and /<code>/tracker/feed.xml,
  // opens the same way: a feed reader cannot type the password either
  // (23 November 2026, Chris: "open the RSS feed with the key too").
  const phrase = process.env.PARTNER_PASSPHRASE;
  const cookie = request.headers.get("cookie") || "";
  const unlocked = !!phrase && cookie.split(/;\s*/).includes("pm_access=" + encodeURIComponent(phrase));
  const p = url.pathname;
  const trackerFeed = (p.endsWith("/tracker/calendar.ics") || p.endsWith("/tracker/feed.xml")) && p.split("/").length <= 4;
  if (p === "/calendar.ics" || trackerFeed) {
    const ckey = process.env.CALENDAR_KEY;
    if (ckey && ckey.length >= 16 && await sameKey(url.searchParams.get("key") || "", ckey)) {
      return; // serve the static feed
    }
    if (unlocked) {
      return; // a signed-in browser
    }
    return new Response("Unauthorized", {
      status: 401,
      headers: { "content-type": "text/plain; charset=utf-8", "cache-control": "no-store" },
    });
  }
  if (!phrase) {
    return new Response("Access is not configured.", { status: 503 });
  }
  if (unlocked) {
    return; // already unlocked: serve the static page
  }
  if (request.method === "POST") {
    const body = await request.formData().catch(() => null);
    if (body && body.get("password") === phrase) {
      return new Response(null, {
        status: 303,
        headers: {
          location: new URL(request.url).pathname,
          "set-cookie": "pm_access=" + encodeURIComponent(phrase) +
            "; Path=/; HttpOnly; Secure; SameSite=Lax; Max-Age=7776000",
        },
      });
    }
    return new Response(FORM(true), {
      status: 401, headers: { "content-type": "text/html; charset=utf-8" },
    });
  }
  return new Response(FORM(false), {
    status: 401, headers: { "content-type": "text/html; charset=utf-8" },
  });
}
