#!/usr/bin/env node
'use strict';
// The staff website's sign-in (lib/staff.js, 15 Dec 2026): login parks the
// return address and goes to Google without the consent prompt; the callback
// turns a verified citizengo.net identity into a 60-second ticket for that
// address only; the session endpoint swaps the ticket for the pm_staff cookie.
// Google itself is stubbed: lib/google.js's own verification is test-oauth's.
const assert = require('assert');

process.env.OAUTH_SIGNING_SECRET = 'test-signing-secret-not-production';
process.env.GOOGLE_CLIENT_ID = 'test-client';
process.env.GOOGLE_CLIENT_SECRET = 'test-secret';
process.env.PUBLIC_ORIGIN = 'https://parl-monitor-mcp.vercel.app';
process.env.GUARD_DURABLE = 'off';

const google = require('../lib/google');
const { verify, sign } = require('../lib/oauth');
const staff = require('../lib/staff');
let googleSays = { email: 'a.person@citizengo.net' };
google.exchangeCode = async () => ({ idToken: 'stub', refreshToken: 'never-kept' });
google.verifyIdToken = async (tok, { nonce }) => {
  if (googleSays instanceof Error) throw googleSays;
  return { ...googleSays, nonce };
};

const login = require('../api/staff/login');
const session = require('../api/staff/session');
const callback = require('../api/oauth/google/callback');

function call(handler, { method = 'GET', query = {}, host = 'parl-monitor-mcp.vercel.app' } = {}) {
  return new Promise((resolve) => {
    const out = { status: 200, headers: {}, body: '' };
    const res = {
      setHeader(k, v) { out.headers[k.toLowerCase()] = v; },
      status(s) { out.status = s; return res; },
      send(b) { out.body = b; resolve(out); },
      writeHead(s, h) { out.status = s; for (const [k, v] of Object.entries(h || {})) out.headers[k.toLowerCase()] = v; },
      end() { resolve(out); },
    };
    const req = { method, query, headers: { host }, socket: { remoteAddress: '10.0.0.1' } };
    Promise.resolve(handler(req, res)).catch((e) => { out.status = 500; out.body = String(e); resolve(out); });
  });
}

(async () => {
  const next = 'https://parliamentary-monitor.vercel.app/debate-packs/x.html?y=1';

  // 1. login: only our own addresses; Google without the consent prompt.
  let r = await call(login, { query: { next } });
  assert.strictEqual(r.status, 302);
  const g = new URL(r.headers.location);
  assert.strictEqual(g.searchParams.get('redirect_uri'), 'https://parl-monitor-mcp.vercel.app/api/oauth/google/callback');
  assert.strictEqual(g.searchParams.get('prompt'), 'select_account');
  assert.strictEqual(g.searchParams.get('access_type'), null);
  const state = g.searchParams.get('state');
  assert.ok(verify(state, staff.STATE_TYP));
  assert.strictEqual(verify(state, 'gstate'), null, 'a site state is never a connector state');
  for (const bad of ['https://evil.example/x', 'http://parliamentary-monitor.vercel.app/', 'javascript:alert(1)',
    'https://user:pw@parliamentary-monitor.vercel.app/', 'https://parliamentary-monitor.vercel.app.evil.example/', '']) {
    r = await call(login, { query: { next: bad } });
    assert.strictEqual(r.status, 400, bad);
  }
  r = await call(login, { query: { next: 'https://parl-monitor-abc12-citizen-go-teammates.vercel.app/a' } });
  assert.strictEqual(r.status, 302, 'a team deployment address is allowed');

  // 2. callback: a verified person gets a ticket for that address only.
  r = await call(callback, { query: { state, code: 'c' } });
  assert.strictEqual(r.status, 302, r.body);
  const back = new URL(r.headers.location);
  assert.strictEqual(back.origin + back.pathname, 'https://parliamentary-monitor.vercel.app/api/staff/session');
  const t = back.searchParams.get('t');
  const ticket = verify(t, staff.TICKET_TYP);
  assert.strictEqual(ticket.who, 'a.person@citizengo.net');
  assert.strictEqual(ticket.path, '/debate-packs/x.html?y=1');
  assert.ok(ticket.exp - ticket.iat <= 60);
  assert.ok(!JSON.stringify(ticket).includes('never-kept'), 'no Google refresh token rides along');

  // A refused Google identity gets no ticket.
  googleSays = Object.assign(new Error('x'), { code: 'GOOGLE_REFUSED', reason: 'hosted domain not allowed' });
  r = await call(callback, { query: { state, code: 'c' } });
  assert.strictEqual(r.status, 403);
  assert.ok(!r.headers.location);
  googleSays = { email: 'a.person@citizengo.net' };

  // 3. session: the ticket opens only the address it was made for.
  r = await call(session, { query: { t }, host: 'parl-monitor-mcp.vercel.app' });
  assert.strictEqual(r.status, 400, 'a ticket for the website is refused on the connector');
  r = await call(session, { query: { t: sign({ typ: 'code', who: 'x' }, 60) }, host: 'parliamentary-monitor.vercel.app' });
  assert.strictEqual(r.status, 400, 'an OAuth code is not a ticket');
  r = await call(session, { query: { t }, host: 'parliamentary-monitor.vercel.app' });
  assert.strictEqual(r.status, 302);
  assert.strictEqual(r.headers.location, '/debate-packs/x.html?y=1');
  const cookie = r.headers['set-cookie'];
  assert.match(cookie, /^pm_staff=[^;]+; Path=\/; HttpOnly; Secure; SameSite=Lax; Max-Age=604800$/);
  const sess = verify(cookie.split(';')[0].slice('pm_staff='.length), staff.SESSION_TYP);
  assert.strictEqual(sess.who, 'a.person@citizengo.net');

  // safePath never leaves the site.
  for (const p of ['//evil.example', '/\\evil.example', 'https://evil.example', '']) assert.strictEqual(staff.safePath(p), '/');

  console.log('staff sign-in: all checks passed');
})().catch((e) => { console.error(e); process.exit(1); });
