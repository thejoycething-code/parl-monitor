'use strict';
// The staff website's sign-in, last step (lib/staff.js): the connector sent
// the browser here with a 60-second ticket for this address. Swap it for the
// pm_staff session cookie and go to the page the person asked for.
const { sign, verify } = require('../../lib/oauth');
const staff = require('../../lib/staff');

module.exports = async function handler(req, res) {
  res.setHeader('Cache-Control', 'no-store');
  res.setHeader('Referrer-Policy', 'no-referrer');
  res.setHeader('X-Content-Type-Options', 'nosniff');
  if (req.method !== 'GET') { res.status(405).send('method not allowed'); return; }
  const ticket = verify((req.query || {}).t, staff.TICKET_TYP);
  if (!ticket || !ticket.who || ticket.host !== staff.hostOf(req)) {
    res.setHeader('Content-Type', 'text/plain; charset=utf-8');
    res.status(400).send('This sign-in link has expired. Open the site again to sign in.');
    return;
  }
  const session = sign({ typ: staff.SESSION_TYP, who: ticket.who }, staff.SESSION_TTL);
  const local = /^(localhost|127\.0\.0\.1)(:\d+)?$/.test(staff.hostOf(req));
  console.log(JSON.stringify({ at: new Date().toISOString(), event: 'site_sign_in', who: ticket.who }));
  res.writeHead(302, {
    Location: staff.safePath(ticket.path),
    'Set-Cookie': `${staff.COOKIE}=${session}; Path=/; HttpOnly;${local ? '' : ' Secure;'} SameSite=Lax; Max-Age=${staff.SESSION_TTL}`,
  });
  res.end();
};
