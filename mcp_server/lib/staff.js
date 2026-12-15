'use strict';
// Sign-in for the staff website (15 Dec 2026, Chris: one Vercel project houses
// the website and the connector; partners get access another way, staff sign
// in with their CitizenGO Google account). Replaces the shared passphrase.
//
// The website and the connector are one deployment with two addresses. Google
// only knows the connector's callback (api/oauth/google/callback), so the
// website sends a signed-out visitor to the connector's /api/staff/login,
// Google returns there, and the connector hands the browser back to the
// website's /api/staff/session with a 60-second ticket. That endpoint sets the
// pm_staff cookie, which the website's middleware.js checks on every request.
// All three tokens are this server's HMAC tokens (lib/oauth.js sign), each
// with its own typ, so none can stand in for another or for an MCP token.

const SESSION_TYP = 'staff-site';
const TICKET_TYP = 'staff-ticket';
const STATE_TYP = 'sstate';
const COOKIE = 'pm_staff';
const SESSION_TTL = 7 * 24 * 3600;   // a week; the cookie lasts as long

function siteOrigin() {
  return String(process.env.SITE_ORIGIN || 'https://parliamentary-monitor.vercel.app').replace(/\/+$/, '');
}

// Where a signed-in browser may be sent back to: the website's address, or
// one of this team's own deployment addresses (a preview or a production
// deployment's unique URL), never anywhere else.
const TEAM_HOST = /^[a-z0-9-]+-citizen-go-teammates\.vercel\.app$/;

function nextAllowed(next) {
  let u;
  try { u = new URL(String(next || '')); } catch (e) { return null; }
  const home = new URL(siteOrigin());
  const local = u.protocol === 'http:' && /^(localhost|127\.0\.0\.1)$/.test(u.hostname) && u.host === home.host;
  if (u.protocol !== 'https:' && !local) return null;
  if (u.username || u.password) return null;
  if (u.host !== home.host && !TEAM_HOST.test(u.hostname)) return null;
  return u;
}

// A path to land on after sign-in: same-site only.
function safePath(p) {
  const s = String(p || '/');
  return s.startsWith('/') && !s.startsWith('//') && !s.startsWith('/\\') ? s : '/';
}

function hostOf(req) {
  return String(req.headers['x-forwarded-host'] || req.headers.host || '').toLowerCase();
}

module.exports = { SESSION_TYP, TICKET_TYP, STATE_TYP, COOKIE, SESSION_TTL, siteOrigin, nextAllowed, safePath, hostOf };
