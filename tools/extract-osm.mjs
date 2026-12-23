// One-off: squeeze raw OpenStreetMap tiles (folder given as argument) into data/osm.json, in metres on the shared grid.
import fs from 'fs'; import { toWorld } from './grid.mjs';
const dir = process.argv[2], N = new Map(), W = new Map(), r = v => Math.round(v * 100) / 100;
for (const f of fs.readdirSync(dir)) for (const e of JSON.parse(fs.readFileSync(dir + '/' + f)).elements) if (e.type == 'node') N.set(e.id, e); else if (e.type == 'way') W.set(e.id, e);
const keep = ['highway', 'building', 'railway', 'waterway', 'natural', 'leisure', 'landuse', 'name', 'building:levels', 'height', 'shop', 'amenity', 'tunnel', 'area', 'service', 'layer', 'bridge'];
const ways = [], trees = [], places = [];
for (const w of [...W.values()].sort((a, b) => a.id - b.id)) {
  const t = w.tags || {}; if (!['highway', 'building', 'railway', 'waterway', 'natural', 'leisure', 'landuse'].some(k => t[k])) continue;
  const p = w.nodes.map(i => N.get(i)).filter(Boolean).map(n => toWorld(n.lat, n.lon).map(r)); if (p.length < 2) continue;
  ways.push({ t: Object.fromEntries(keep.filter(k => t[k]).map(k => [k, t[k]])), p });
}
for (const n of N.values()) if (n.tags) { const p = toWorld(n.lat, n.lon).map(r); if (n.tags.natural == 'tree') trees.push(p); if (n.tags.name && (n.tags.railway == 'station' || n.tags.natural == 'peak')) places.push({ name: n.tags.name, p }); }
fs.writeFileSync('data/osm.json', '{"credit":"(c) OpenStreetMap contributors, ODbL",\n"places":' + JSON.stringify(places) + ',\n"trees":' + JSON.stringify(trees) + ',\n"ways":[\n' + ways.map(w => JSON.stringify(w)).join(',\n') + '\n]}\n');
console.log(ways.length, 'ways', trees.length, 'trees', places.length, 'places');
