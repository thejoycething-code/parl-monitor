// Staff sign-in gate for the Political Monitor website (src/partner.py MIDDLEWARE).
// Generated: edit src/partner.py, not this file.
export const config = { matcher: ["/((?!favicon.ico).*)"] };

const HOME = "parliamentary-monitor.vercel.app";
const OLD = ["parl-monitor-partner.vercel.app"];
const CONNECTOR = "parl-monitor-mcp.vercel.app";
const CONNECTOR_PATHS = [
  /^\/api\/(mcp|allies)(\/|$)/,
  /^\/api\/oauth\//,
  /^\/api\/staff\/(login|session)$/,
  /^\/\.well-known\//,
  /^\/allies\/\.well-known\//,
];

const enc = new TextEncoder();

// Constant-time key check: both sides hashed to 32 bytes first, so neither
// the length nor the first differing character shows in the timing.
async function sameKey(given, expected) {
  const [a, b] = await Promise.all([given, expected].map(
    (s) => crypto.subtle.digest("SHA-256", enc.encode(s))));
  const x = new Uint8Array(a), y = new Uint8Array(b);
  let diff = 0;
  for (let i = 0; i < x.length; i++) diff |= x[i] ^ y[i];
  return diff === 0;
}

function b64url(bytes) {
  let s = "";
  for (const c of new Uint8Array(bytes)) s += String.fromCharCode(c);
  return btoa(s).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
}

// The pm_staff cookie: this server's own HS256 token (mcp_server/lib/oauth.js).
async function staffSession(cookieHeader) {
  const secret = process.env.OAUTH_SIGNING_SECRET;
  if (!secret) return null;
  const pair = cookieHeader.split(/;\s*/).find((c) => c.startsWith("pm_staff="));
  if (!pair) return null;
  const parts = pair.slice("pm_staff=".length).split(".");
  if (parts.length !== 3) return null;
  const key = await crypto.subtle.importKey("raw", enc.encode(secret),
    { name: "HMAC", hash: "SHA-256" }, false, ["sign"]);
  const sig = b64url(await crypto.subtle.sign("HMAC", key, enc.encode(parts[0] + "." + parts[1])));
  if (!(await sameKey(sig, parts[2]))) return null;
  let claims;
  try {
    claims = JSON.parse(atob(parts[1].replace(/-/g, "+").replace(/_/g, "/")));
  } catch (e) {
    return null;
  }
  if (claims.typ !== "staff-site" || !claims.who) return null;
  if (!claims.exp || claims.exp < Math.floor(Date.now() / 1000)) return null;
  return claims;
}

function rewrite(url, path) {
  const to = new URL(path, url);
  return new Response(null, { headers: { "x-middleware-rewrite": to.toString() } });
}

export default async function middleware(request) {
  const url = new URL(request.url);
  const p = url.pathname;
  if (OLD.includes(url.hostname)) {
    url.hostname = HOME;
    return Response.redirect(url.toString(), 308);
  }
  if (CONNECTOR_PATHS.some((re) => re.test(p))) {
    return; // the connector's own endpoints: they do their own sign-in
  }
  if (url.hostname === CONNECTOR) {
    if (p === "/" || p === "/connector.html") return rewrite(url, "/connector.html");
    url.hostname = HOME;
    return Response.redirect(url.toString(), 308);
  }
  const signedIn = await staffSession(request.headers.get("cookie") || "");
  // The campaigns calendar feed (src/moments.py; 22 November 2026) and the
  // tracker's feeds: a calendar app or feed reader cannot sign in, so they
  // open with ?key= matching CALENDAR_KEY. Only those files; the key opens
  // nothing else. A wrong or missing key gets a plain 401, never the sign-in
  // page, which a calendar app would only store as a broken feed.
  const trackerFeed = (p.endsWith("/tracker/calendar.ics") || p.endsWith("/tracker/feed.xml")) && p.split("/").length <= 4;
  if (p === "/calendar.ics" || trackerFeed) {
    const ckey = process.env.CALENDAR_KEY;
    if (ckey && ckey.length >= 16 && await sameKey(url.searchParams.get("key") || "", ckey)) {
      return; // serve the static feed
    }
    if (signedIn) return; // a signed-in browser
    return new Response("Unauthorized", {
      status: 401,
      headers: { "content-type": "text/plain; charset=utf-8", "cache-control": "no-store" },
    });
  }
  if (signedIn) return; // serve the page
  if (request.method !== "GET" && request.method !== "HEAD") {
    return new Response("Sign in first.", {
      status: 401,
      headers: { "content-type": "text/plain; charset=utf-8", "cache-control": "no-store" },
    });
  }
  // Signed out: sign in with Google on the connector's address (the only one
  // Google knows), then come back here.
  const login = new URL("https://" + CONNECTOR + "/api/staff/login");
  login.searchParams.set("next", url.toString());
  return new Response(null, {
    status: 302,
    headers: { location: login.toString(), "cache-control": "no-store" },
  });
}
