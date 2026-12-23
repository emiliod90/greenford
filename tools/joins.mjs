// Where roads cross from one area into the next. Writes areas/joins.json. Both sides must keep the road as it is there.
import fs from 'fs';
const osm = JSON.parse(fs.readFileSync('data/osm.json')), ids = ['greenford', 'northolt', 'horsenden', 'sudbury-hill'], B = ids.map(i => [i, JSON.parse(fs.readFileSync(`areas/${i}/area.json`)).bounds]);
const at = ([x, z]) => B.find(([, b]) => x >= b.west && x < b.east && -z > b.south && -z <= b.north)?.[0], out = [];
for (const { t, p } of osm.ways) if (/^(trunk|primary|secondary|tertiary|residential|unclassified)$/.test(t.highway) && t.name && !t.tunnel) for (let i = 0; i + 1 < p.length; i++) {
  let a = p[i], b = p[i + 1]; const A = at(a), C = at(b); if (!A || !C || A == C) continue;
  for (let k = 0; k < 30; k++) { const m = [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2]; at(m) == A ? a = m : b = m; }
  out.push({ road: t.name, between: [A, C].sort(), at: a.map(v => +v.toFixed(1)) });
}
out.sort((a, b) => (a.between + a.road).localeCompare(b.between + b.road)); fs.writeFileSync('areas/joins.json', '[\n' + out.map(o => '  ' + JSON.stringify(o)).join(',\n') + '\n]\n'); console.log(out.length, 'joins'); for (const o of out) console.log(o.between.join(' + '), '|', o.road, o.at.join(', '));
