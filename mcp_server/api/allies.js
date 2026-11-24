'use strict';
// The Parliamentary Monitor for allied organisations: the same MCP handler as
// /api/mcp, run for the allies' audience (lib/audience.js). Their own keys
// (pm_ally_tokens), their own SQL function (pm_sql_ally, as pm_ally_reader),
// their own tools and OAuth issuer; none of CitizenGO's financial or campaign
// data (src/ally_policy.py). docs/allies-connector.md.
const { withAudience } = require('../lib/audience');
const handler = require('./mcp');

module.exports = (req, res) => withAudience('allies', () => handler(req, res));
