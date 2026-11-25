#!/usr/bin/env node
'use strict';
// One deployment, two audiences (lib/audience.js, 24 Nov 2026): /api/mcp for
// staff and /api/allies for allied organisations. Walks both end to end against
// a mock Supabase that serves the two key tables and the two SQL functions, and
// proves that nothing crosses: keys, OAuth codes and tokens, SQL function and
// tool list, including under concurrent requests.

const http = require('http');
const crypto = require('crypto');

const PORT = 5830;
const ORIGIN = `http://localhost:${PORT}`;
const SPORT = 5831;

const STAFF_ENV = 'pmon_STAFFENV_9Wq4Xz7Rm2LtV5nBq';
const STAFF_DB = 'pmon_STAFFDB_4Hk8Pq2Zx7Lm3Vn9w';
const ALLY_KEY = 'pmally_FACLTEST_7Rt2Yb9Kq4Wz8Lx';
process.env.GUARD_DURABLE = 'off';
process.env.MCP_TOKENS = `chris:${STAFF_ENV}`;
process.env.OAUTH_SIGNING_SECRET = 'test-signing-secret-not-production';
process.env.SUPABASE_URL = `http://localhost:${SPORT}`;
process.env.SUPABASE_SERVICE_KEY = 'unused';
process.env.TOKEN_CACHE_MS = '60000';
delete process.env.MCP_AUDIENCE;
delete process.env.TOKEN_STORE;
// Google sign-in on, as on the real deployment: staff consent is Google only.
process.env.GOOGLE_CLIENT_ID = 'test-client';
process.env.GOOGLE_CLIENT_SECRET = 'test-secret';
process.env.ALLOWED_GOOGLE_DOMAINS = 'citizengo.net';

const sha = (t) => crypto.createHash('sha256').update(t).digest('hex');
const rpcLog = [];
const supa = http.createServer((req, res) => {
  const u = new URL(req.url, 'http://x');
  let body = '';
  req.on('data', (c) => { body += c; });
  req.on('end', () => {
    res.setHeader('Content-Type', 'application/json');
    if (req.method === 'PATCH') { res.statusCode = 204; return res.end(); }
    if (u.pathname === '/rest/v1/pm_access_tokens') return res.end(JSON.stringify([{ name: 'carlo', token_hash: sha(STAFF_DB), expires_at: null }]));
    if (u.pathname === '/rest/v1/pm_ally_tokens') return res.end(JSON.stringify([{ name: 'facl-test--jane', token_hash: sha(ALLY_KEY), expires_at: null }]));
    const m = u.pathname.match(/^\/rest\/v1\/rpc\/(pm_sql|pm_sql_ally)$/);
    if (m) {
      const q = JSON.parse(body || '{}').q || '';
      rpcLog.push({ fn: m[1], q });
      // Simulate a slow database so concurrent requests interleave.
      return setTimeout(() => res.end(JSON.stringify([{ fn: m[1] }])), 5 + Math.floor(Math.random() * 20));
    }
    res.statusCode = 404; res.end('[]');
  });
});

const routes = {
  '/api/oauth/metadata': require('../api/oauth/metadata.js'),
  '/api/oauth/register': require('../api/oauth/register.js'),
  '/api/oauth/authorize': require('../api/oauth/authorize.js'),
  '/api/oauth/token': require('../api/oauth/token.js'),
  '/api/oauth/allies/authorize': require('../api/oauth/allies/authorize.js'),
  '/api/oauth/allies/token': require('../api/oauth/allies/token.js'),
  '/api/mcp': require('../api/mcp.js'),
  '/api/allies': require('../api/allies.js'),
};

let passed = 0; let failed = 0;
function check(name, ok, detail = '') {
  if (ok) { passed += 1; console.log(`  PASS  ${name}`); } else { failed += 1; console.log(`  FAIL  ${name}  ${detail}`); }
}
const b64url = (b) => Buffer.from(b).toString('base64').replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
const CB = 'https://claude.ai/api/mcp/auth_callback';

async function rpc(path, bearer, method, params = {}, id = 1) {
  const r = await fetch(`${ORIGIN}${path}`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', Accept: 'application/json, text/event-stream', ...(bearer ? { Authorization: `Bearer ${bearer}` } : {}) },
    body: JSON.stringify({ jsonrpc: '2.0', id, method, params }),
  });
  const text = await r.text();
  let json = null; try { json = JSON.parse(text); } catch (e) { /* not json */ }
  return { status: r.status, json, headers: r.headers };
}
const toolNames = (r) => ((r.json && r.json.result && r.json.result.tools) || []).map((t) => t.name);

async function oauth(prefix, key, resource) {
  const reg = await (await fetch(`${ORIGIN}/api/oauth/register`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ redirect_uris: [CB], client_name: 'Claude' }) })).json();
  const verifier = b64url(crypto.randomBytes(32));
  const challenge = b64url(crypto.createHash('sha256').update(verifier).digest());
  const params = { client_id: reg.client_id, redirect_uri: CB, response_type: 'code', code_challenge: challenge, code_challenge_method: 'S256', state: 's', resource };
  const page = await fetch(`${ORIGIN}/api/oauth/${prefix}authorize?${new URLSearchParams(params)}`);
  const pageText = await page.text();
  const post = await fetch(`${ORIGIN}/api/oauth/${prefix}authorize`, { method: 'POST', redirect: 'manual', headers: { 'Content-Type': 'application/x-www-form-urlencoded' }, body: new URLSearchParams({ ...params, team_token: key }).toString() });
  const loc = post.headers.get('location');
  const code = loc ? new URL(loc).searchParams.get('code') : null;
  return { reg, verifier, page, pageText, post, code };
}
async function exchange(prefix, code, verifier) {
  return (await fetch(`${ORIGIN}/api/oauth/${prefix}token`, { method: 'POST', headers: { 'Content-Type': 'application/x-www-form-urlencoded' }, body: new URLSearchParams({ grant_type: 'authorization_code', code, code_verifier: verifier, redirect_uri: CB }).toString() })).json();
}

async function main() {
  const server = http.createServer((req, res) => {
    const u = new URL(req.url, ORIGIN);
    req.query = Object.fromEntries(u.searchParams);
    res.status = (c) => { res.statusCode = c; return res; };
    res.json = (o) => { res.setHeader('Content-Type', 'application/json'); res.end(JSON.stringify(o)); };
    res.send = (t) => res.end(t);
    const h = routes[u.pathname];
    if (!h) { res.statusCode = 404; return res.end('no route'); }
    h(req, res);
  });
  await new Promise((r) => server.listen(PORT, r));
  await new Promise((r) => supa.listen(SPORT, r));

  console.log('\nDiscovery');
  const sp = await (await fetch(`${ORIGIN}/api/oauth/metadata?doc=protected-resource`)).json();
  check('staff resource unchanged', sp.resource === `${ORIGIN}/api/mcp` && sp.authorization_servers[0] === ORIGIN, JSON.stringify(sp));
  const ap = await (await fetch(`${ORIGIN}/api/oauth/metadata?doc=protected-resource&aud=allies`)).json();
  check('allies resource and issuer', ap.resource === `${ORIGIN}/api/allies` && ap.authorization_servers[0] === `${ORIGIN}/allies`, JSON.stringify(ap));
  const aa = await (await fetch(`${ORIGIN}/api/oauth/metadata?doc=authorization-server&aud=allies`)).json();
  check('allies authorization server', aa.issuer === `${ORIGIN}/allies` && aa.authorization_endpoint === `${ORIGIN}/api/oauth/allies/authorize`
    && aa.token_endpoint === `${ORIGIN}/api/oauth/allies/token`, JSON.stringify(aa));
  const sa = await (await fetch(`${ORIGIN}/api/oauth/metadata?doc=authorization-server`)).json();
  check('staff authorization server unchanged', sa.issuer === ORIGIN && sa.authorization_endpoint === `${ORIGIN}/api/oauth/authorize`);

  console.log('\nKeys');
  const un = await rpc('/api/allies', null, 'tools/list');
  check('allies 401 points at the allies discovery document', un.status === 401
    && (un.headers.get('www-authenticate') || '').includes('/.well-known/oauth-protected-resource/api/allies'));
  const a1 = await rpc('/api/allies', ALLY_KEY, 'tools/list');
  check('an ally key opens /api/allies', a1.status === 200 && toolNames(a1).length > 0, `HTTP ${a1.status}`);
  check('the allies see no drafted responses, and do see the roadmap', !toolNames(a1).includes('get_response_draft') && toolNames(a1).includes('get_roadmap'));
  check('an ally key does not open /api/mcp', (await rpc('/api/mcp', ALLY_KEY, 'tools/list')).status === 401);
  check('a staff table key does not open /api/allies', (await rpc('/api/allies', STAFF_DB, 'tools/list')).status === 401);
  check('a staff MCP_TOKENS key does not open /api/allies', (await rpc('/api/allies', STAFF_ENV, 'tools/list')).status === 401);
  const s1 = await rpc('/api/mcp', STAFF_DB, 'tools/list');
  check('a staff key still opens /api/mcp with every tool', s1.status === 200 && toolNames(s1).includes('get_response_draft'));
  check('staff MCP_TOKENS still works on /api/mcp', (await rpc('/api/mcp', STAFF_ENV, 'tools/list')).status === 200);

  console.log('\nData');
  rpcLog.length = 0;
  await rpc('/api/allies', ALLY_KEY, 'tools/call', { name: 'query_sql', arguments: { sql: 'select 1 as ally_one' } });
  await rpc('/api/mcp', STAFF_DB, 'tools/call', { name: 'query_sql', arguments: { sql: 'select 1 as staff_one' } });
  check('allies query through pm_sql_ally', rpcLog.some((r) => r.q.includes('ally_one') && r.fn === 'pm_sql_ally'), JSON.stringify(rpcLog));
  check('staff query through pm_sql', rpcLog.some((r) => r.q.includes('staff_one') && r.fn === 'pm_sql'), JSON.stringify(rpcLog));

  rpcLog.length = 0;
  const jobs = [];
  for (let i = 0; i < 40; i++) {
    jobs.push(rpc('/api/allies', ALLY_KEY, 'tools/call', { name: 'query_sql', arguments: { sql: `select ${i} as ally_${i}` } }, i));
    jobs.push(rpc('/api/mcp', STAFF_DB, 'tools/call', { name: 'query_sql', arguments: { sql: `select ${i} as staff_${i}` } }, i));
  }
  await Promise.all(jobs);
  const wrong = rpcLog.filter((r) => (r.q.includes('ally_') && r.fn !== 'pm_sql_ally') || (r.q.includes('staff_') && r.fn !== 'pm_sql'));
  check('80 interleaved requests: every query went to its own function', rpcLog.length === 80 && wrong.length === 0, `${rpcLog.length} calls, ${wrong.length} crossed`);

  console.log('\nOAuth');
  const af = await oauth('allies/', ALLY_KEY, `${ORIGIN}/api/allies`);
  check('allies consent page offers the key form, not Google', af.page.status === 200 && af.pageText.includes('<form') && !af.pageText.includes('Continue with Google'), `HTTP ${af.page.status}`);
  check('an ally key gets a code', af.post.status === 302 && !!af.code, `HTTP ${af.post.status}`);
  const at = await exchange('allies/', af.code, af.verifier);
  check('the allies token endpoint issues a token', !!at.access_token, JSON.stringify(at));
  check('the allies token opens /api/allies', (await rpc('/api/allies', at.access_token, 'tools/list')).status === 200);
  check('the allies token does not open /api/mcp', (await rpc('/api/mcp', at.access_token, 'tools/list')).status === 401);

  const af2 = await oauth('allies/', ALLY_KEY, `${ORIGIN}/api/allies`);
  const cross = await exchange('', af2.code, af2.verifier);
  check('an allies code is refused at the staff token endpoint', !cross.access_token && cross.error === 'invalid_grant', JSON.stringify(cross));

  const sf = await oauth('allies/', STAFF_DB, `${ORIGIN}/api/allies`);
  check('a staff key is refused on the allies consent page', sf.post.status === 401 && !sf.code, `HTTP ${sf.post.status}`);
  const se = await oauth('allies/', STAFF_ENV, `${ORIGIN}/api/allies`);
  check('a staff MCP_TOKENS key is refused on the allies consent page', se.post.status === 401 && !se.code, `HTTP ${se.post.status}`);

  const wr = await oauth('allies/', ALLY_KEY, `${ORIGIN}/api/mcp`);
  check('the allies consent page refuses the staff resource', wr.page.status === 400 && !wr.code, `HTTP ${wr.page.status}`);
  const st = await oauth('', ALLY_KEY, `${ORIGIN}/api/allies`);
  check('the staff consent page refuses the allies resource', st.page.status === 400 && !st.code, `HTTP ${st.page.status}`);
  const sk = await oauth('', ALLY_KEY, `${ORIGIN}/api/mcp`);
  check('the staff consent page still takes Google only (no key form)', !sk.code && !sk.pageText.includes('<form'), `HTTP ${sk.post.status}`);

  console.log(`\n${passed} passed, ${failed} failed`);
  server.close(); supa.close();
  process.exit(failed ? 1 : 0);
}

main().catch((e) => { console.error(e); process.exit(1); });
