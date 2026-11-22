// The debate-day screen (debate packs 8B, Christopher, 20 October 2026):
// who has spoken so far in today's key debate, read from Hansard, and the
// Parliament TV stream to watch it on. The browser can't ask Hansard itself
// (no CORS), so this does, behind the site's password.
//
//   GET /api/today?date=2026-10-22&house=Lords&q=<the debate's title>
//   -> { title, pack, location, event, speakers: [{ key, name, party, time, chair }] }
//
// `pack` is the name the evening check gives the pack (src/debatepack.py
// slug()), so onside choices made during the debate land in its pack.
const HANSARD = "https://hansard-api.parliament.uk";
const CHAIR = /\b(Speaker|Chair|Chairman|Deputy Speaker|Lord Speaker|in the Chair)\b/i;

const slug = (t) => ((t || "debate").toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-+|-+$/g, "")).slice(0, 60);
const words = (t) => (t || "").toLowerCase().replace(/[^a-z0-9 ]+/g, " ").split(/\s+/).filter((w) => w.length > 3);

async function json(url) {
  const r = await fetch(url, { headers: { Accept: "application/json" } });
  if (!r.ok) throw new Error(url + " " + r.status);
  return r.json();
}

function flatten(node, out) {
  if (Array.isArray(node)) node.forEach((n) => flatten(n, out));
  else if (node && typeof node === "object") {
    if (node.ExternalId && node.Title) out.push(node);
    flatten(node.SectionTreeItems || [], out);
  }
  return out;
}

async function findDebate(date, house, q) {
  const want = new Set(words(q));
  let best = null, score = 0;
  const sections = await json(`${HANSARD}/overview/sectionsforday.json?house=${house}&date=${date}`);
  for (const sec of sections || []) {
    const tree = await json(`${HANSARD}/overview/sectiontrees.json?section=${encodeURIComponent(sec)}&date=${date}&house=${house}`);
    for (const n of flatten(tree, [])) {
      const s = words(n.Title).filter((w) => want.has(w)).length;
      if (s > score) { best = n; score = s; }
    }
  }
  return score >= Math.min(2, want.size) ? best : null;
}

function parse(attributed) {
  // "Jim Shannon (Strangford) (DUP)" -> name, party
  const parts = (attributed || "").split(" (");
  const party = parts.length > 2 ? parts[parts.length - 1].replace(/\)$/, "") : "";
  return { name: parts[0].trim(), party };
}

async function liveEvent(house, location) {
  try {
    const r = await fetch(`https://parliamentlive.tv/${house === "Lords" ? "Lords" : "Commons"}`, { headers: { "User-Agent": "Mozilla/5.0" } });
    const html = await r.text();
    const venue = (location || (house === "Lords" ? "House of Lords" : "House of Commons")).toLowerCase();
    const parts = html.split("Event/Index/").slice(1);
    for (const p of parts) {
      const m = p.match(/^([0-9a-f-]{36})([\s\S]{0,600})/i);
      if (!m) continue;
      const label = m[2].replace(/<[^>]+>/g, " ").replace(/\s+/g, " ").toLowerCase();
      if (label.includes(venue.replace("commons chamber", "house of commons").replace("lords chamber", "house of lords")) && !label.includes("bsl")) return m[1];
    }
  } catch { /* the page still works without the stream */ }
  return null;
}

export default async function handler(req, res) {
  res.setHeader("Cache-Control", "s-maxage=60, stale-while-revalidate=60");
  const q = req.query || {};
  const date = String(q.date || ""), house = q.house === "Lords" ? "Lords" : "Commons";
  if (!/^\d{4}-\d{2}-\d{2}$/.test(date) || !q.q) return res.status(400).json({ error: "Give a date and a title." });
  try {
    const node = await findDebate(date, house, String(q.q));
    if (!node) return res.status(200).json({ title: null, pack: null, event: await liveEvent(house), speakers: [] });
    const debate = await json(`${HANSARD}/debates/debate/${node.ExternalId}.json`);
    const title = (debate.Overview && debate.Overview.Title) || node.Title;
    const location = debate.Overview && debate.Overview.Location;
    const seen = new Map();
    for (const it of debate.Items || []) {
      if (it.ItemType !== "Contribution" || !it.MemberId || seen.has(it.MemberId)) continue;
      const p = parse(it.AttributedTo);
      seen.set(it.MemberId, { key: String(it.MemberId), name: p.name, party: p.party, chair: CHAIR.test(it.AttributedTo || ""),
        time: it.Timecode ? String(it.Timecode).slice(11, 16) : "" });
    }
    return res.status(200).json({ title, location, pack: `${date}-${slug(title)}`, event: await liveEvent(house, location), speakers: [...seen.values()] });
  } catch (e) {
    return res.status(502).json({ error: "Hansard didn't answer. Try again in a minute." });
  }
}
