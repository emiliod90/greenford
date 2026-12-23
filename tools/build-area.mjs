// Build the base of an area (ground, roads, houses, parks, rails) from data/osm.json.
//   node tools/build-area.mjs northolt
// The result in areas/<id>/base is generated: never edit it by hand. Greenford is richer and has its own builder (pack-greenford.mjs).
import fs from 'fs'; import earcut from 'earcut'; import { pack } from './pack.mjs';
const id = process.argv[2], area = JSON.parse(fs.readFileSync(`areas/${id}/area.json`)), osm = JSON.parse(fs.readFileSync('data/osm.json'));
const [X0, X1, S0, S1] = [area.bounds.west, area.bounds.east, -area.bounds.north, -area.bounds.south];
let seed = 7; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647, pick = a => a[Math.floor(rnd() * a.length)];
const bag = {}, softBag = {}, trees = [];
const tri = (m, a, b, c, B = bag) => (B[m] ??= []).push(...a, ...b, ...c);
const quad = (m, a, b, c, d, B) => { tri(m, a, b, c, B); tri(m, a, c, d, B); };
const inside = ([x, z]) => x >= X0 && x < X1 && z >= S0 && z < S1;

// taken: a 1 m map of what already stands where, so made-up houses never land on a road or in a park
const GW = X1 - X0, GH = S1 - S0, taken = new Uint8Array(GW * GH);
const mark = (x, z, r) => { for (let i = Math.floor(x - r); i <= x + r; i++) for (let k = Math.floor(z - r); k <= z + r; k++) if (i >= X0 && i < X1 && k >= S0 && k < S1) taken[(k - S0) * GW + i - X0] = 1; };
const free = (x, z) => x >= X0 + 1 && x < X1 - 1 && z >= S0 + 1 && z < S1 - 1 && !taken[(Math.floor(z) - S0) * GW + Math.floor(x) - X0];
const inPoly = (x, z, p) => { let c = false; for (let i = 0, j = p.length - 1; i < p.length; j = i++) if ((p[i][1] > z) != (p[j][1] > z) && x < (p[j][0] - p[i][0]) * (z - p[i][1]) / (p[j][1] - p[i][1]) + p[i][0]) c = !c; return c; };
const eachIn = (p, step, f) => { const xs = p.map(q => q[0]), zs = p.map(q => q[1]); for (let x = Math.max(X0, Math.min(...xs)); x <= Math.min(X1, Math.max(...xs)); x += step) for (let z = Math.max(S0, Math.min(...zs)); z <= Math.min(S1, Math.max(...zs)); z += step) if (inPoly(x, z, p)) f(x, z); };

// cut lines and shapes at the area's border, so neighbours meet exactly
function clipLine(p, [X0, X1, S0, S1]) {
  const out = []; let cur = [];
  for (let i = 0; i + 1 < p.length; i++) {
    let [x, z] = p[i], dx = p[i + 1][0] - x, dz = p[i + 1][1] - z, t0 = 0, t1 = 1, ok = true;
    for (const [q, d] of [[x - X0, -dx], [X1 - x, dx], [z - S0, -dz], [S1 - z, dz]]) { if (!d) { if (q < 0) ok = false; } else { const t = q / d; if (d > 0) t1 = Math.min(t1, t); else t0 = Math.max(t0, t); } }
    if (!ok || t0 >= t1) { if (cur.length) out.push(cur); cur = []; continue; }
    if (!cur.length || t0 > 0) { if (cur.length) out.push(cur); cur = [[x + dx * t0, z + dz * t0]]; }
    cur.push([x + dx * t1, z + dz * t1]); if (t1 < 1) { out.push(cur); cur = []; }
  }
  if (cur.length) out.push(cur); return out.filter(l => l.length > 1);
}
function clipPoly(p) {
  for (const [ax, v, s] of [[0, X0, 1], [0, X1, -1], [1, S0, 1], [1, S1, -1]]) {
    const o = []; for (let i = 0; i < p.length; i++) { const a = p[i], b = p[(i + 1) % p.length], da = (a[ax] - v) * s, db = (b[ax] - v) * s; if (da >= 0) o.push(a); if (da * db < 0) { const t = da / (da - db); o.push([a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t]); } } p = o;
  } return p;
}
// Greenford's own roads stop 6 m short of its border, so its neighbours also lay the last 7 m on their side of the join.
const own = [X0, X1, S0, S1], G = 650, strip = [Math.max(X0 - 7, -G), Math.min(X1 + 7, G), Math.max(S0 - 7, -G), Math.min(S1 + 7, G)];
const rects = strip[0] < strip[1] && strip[2] < strip[3] ? [own, strip] : [own];
const ring = p => p.length > 3 && p[0][0] == p.at(-1)[0] && p[0][1] == p.at(-1)[1];
const areaOf = p => p.reduce((s, a, i) => { const b = p[(i + 1) % p.length]; return s + a[0] * b[1] - b[0] * a[1]; }, 0) / 2;
function flat(m, p, y) { const I = earcut(p.flat()); for (let i = 0; i < I.length; i += 3) { const [a, b, c] = [p[I[i]], p[I[i + 1]], p[I[i + 2]]], up = (b[1] - a[1]) * (c[0] - a[0]) - (b[0] - a[0]) * (c[1] - a[1]) > 0, v = q => [q[0], y, q[1]]; up ? tri(m, v(a), v(b), v(c)) : tri(m, v(a), v(c), v(b)); } }
function ribbon(m, p, half, y, B) {
  const side = p.map((q, i) => { const a = p[Math.max(0, i - 1)], b = p[Math.min(p.length - 1, i + 1)]; let nx = -(b[1] - a[1]), nz = b[0] - a[0], l = Math.hypot(nx, nz) || 1; nx /= l; nz /= l; let k = 1; if (i && i < p.length - 1) { const ux = q[0] - a[0], uz = q[1] - a[1], ul = Math.hypot(ux, uz) || 1; k = Math.min(1.8, 1 / Math.max(.3, Math.abs((-uz * nx + ux * nz) / ul))); } return [nx * half * k, nz * half * k]; });
  const h = typeof y == 'function' ? y : () => y;
  for (let i = 0; i + 1 < p.length; i++) { const a = p[i], b = p[i + 1], s = side[i], t = side[i + 1], ya = h(a), yb = h(b); quad(m, [a[0] - s[0], ya, a[1] - s[1]], [a[0] + s[0], ya, a[1] + s[1]], [b[0] + t[0], yb, b[1] + t[1]], [b[0] - t[0], yb, b[1] - t[1]], B); }
}
const along = (p, step, f) => { let d = step / 2; for (let i = 0; i + 1 < p.length; i++) { const [a, b] = [p[i], p[i + 1]], l = Math.hypot(b[0] - a[0], b[1] - a[1]); if (!l) continue; const u = [(b[0] - a[0]) / l, (b[1] - a[1]) / l]; for (; d < l; d += step) f(a[0] + u[0] * d, a[1] + u[1] * d, u); d -= l; } };

const WALL = ['brick_red', 'brick_brown', 'render_white', 'brick_red', 'brick_yellow', 'render_white'], ROOF = ['roof_tile', 'roof_tile', 'slate'];
function walls(p, h, m, levels, shop) { // p runs so that walls face outwards
  const doorAt = p.reduce((best, a, i) => { const b = p[(i + 1) % p.length]; return Math.hypot(b[0] - a[0], b[1] - a[1]) > best[0] ? [Math.hypot(b[0] - a[0], b[1] - a[1]), i] : best; }, [0, 0])[1];
  p.forEach((a, i) => {
    const b = p[(i + 1) % p.length], l = Math.hypot(b[0] - a[0], b[1] - a[1]); if (l < .05) return;
    const u = [(b[0] - a[0]) / l, (b[1] - a[1]) / l], n = [u[1] * .04, -u[0] * .04], at = (d, y, o = 1) => [a[0] + u[0] * d + n[0] * o, y, a[1] + u[1] * d + n[1] * o];
    quad(m, at(0, 0, 0), at(0, h, 0), at(l, h, 0), at(l, 0, 0));
    if (l < 3.2 || h < 3) return; const c = Math.min(14, Math.floor(l / 3.2)), step = l / c;
    for (let k = 0; k < levels; k++) for (let w = 0; w < c; w++) {
      const d = step * (w + .5), y = k * 2.8; if (y + 2.4 > h) continue; const ground = shop && !k, dr = !k && i == doorAt && w == (c >> 1) && !shop;
      const [hw, y0, y1, mat] = ground ? [step * .42, .4, 2.5, 'glass'] : dr ? [.5, 0, 2.1, 'door'] : [.65, y + 1, y + 2.2, 'glass'];
      quad(mat, at(d - hw, y0), at(d - hw, y1), at(d + hw, y1), at(d + hw, y0));
    }
  });
}
function hipRoof(p, h, m) { // p: 4 corners
  const d = (a, b) => Math.hypot(a[0] - b[0], a[1] - b[1]); if (d(p[0], p[1]) < d(p[1], p[2])) p = [p[1], p[2], p[3], p[0]];
  const w = d(p[1], p[2]), mid = (a, b, t = .5) => [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t], L = d(p[0], p[1]), k = Math.min(.45, w / 2 / L), top = h + Math.min(3, w * .38);
  const e0 = mid(p[3], p[0]), e1 = mid(p[1], p[2]), r0 = mid(e0, e1, k), r1 = mid(e0, e1, 1 - k), lo = q => [q[0], h, q[1]], hi = q => [q[0], top, q[1]];
  quad(m, lo(p[0]), hi(r0), hi(r1), lo(p[1])); quad(m, lo(p[2]), hi(r1), hi(r0), lo(p[3])); tri(m, lo(p[1]), hi(r1), lo(p[2])); tri(m, lo(p[3]), hi(r0), lo(p[0]));
}
function building(p, levels, wall, shop) { if (areaOf(p) < 0) p = p.slice().reverse(); const A = areaOf(p), h = A < 28 ? 2.5 : levels * 2.8; walls(p, h, wall, levels, shop); if (p.length == 4 && A > 28 && A < 420 && levels < 4) hipRoof(p, h, pick(ROOF)); else flat('roof_flat', p, h); }
const simple = p => p.filter((q, i) => { const a = p[(i + p.length - 1) % p.length], b = p[(i + 1) % p.length], x = (q[0] - a[0]) * (b[1] - q[1]) - (q[1] - a[1]) * (b[0] - q[0]); return Math.abs(x) > .25 * Math.hypot(b[0] - a[0], b[1] - a[1]); });

// 1. ground, green spaces, water
quad('grass', [X0, 0, S0], [X0, 0, S1], [X1, 0, S1], [X1, 0, S0]);
const GREEN = { wood: 'grass_dark', forest: 'grass_dark', park: 'grass_light', golf_course: 'grass_light', pitch: 'pitch', nature_reserve: 'grass_light', recreation_ground: 'grass_light', meadow: 'meadow', farmland: 'meadow', allotments: 'meadow', garden: 'grass_light', water: 'water' }, LAYER = { meadow: .02, grass_light: .03, grass_dark: .04, pitch: .05, water: .06 };
for (const { t, p } of osm.ways) {
  const kind = GREEN[t.natural] || GREEN[t.leisure] || GREEN[t.landuse]; if (!kind || t.building || t.highway || !ring(p)) continue;
  const q = clipPoly(p.slice(0, -1)); if (q.length < 3) continue; flat(kind, q, LAYER[kind]); eachIn(q, 1, (x, z) => mark(x, z, 0));
  if (kind == 'grass_dark') eachIn(q, 9, (x, z) => { if (trees.length < 1500) trees.push([x + rnd() * 6 - 3, z + rnd() * 6 - 3]); });
}
// 2. roads, pavements, paths, rails
const HALF = { motorway: 7, trunk: 7, primary: 5, secondary: 4.5, tertiary: 4, residential: 3.2, unclassified: 3.2, living_street: 3, motorway_link: 3.5, trunk_link: 3.5, primary_link: 3.5, service: 1.8 }, streets = [], PATH = ['footway', 'path', 'cycleway', 'steps', 'pedestrian', 'track', 'bridleway'];
for (const { t, p } of osm.ways) {
  if (t.tunnel || t.area == 'yes' || t.building) continue;
  for (const rect of rects) for (const l of clipLine(p, rect)) {
    if (HALF[t.highway]) {
      const half = HALF[t.highway], main = half >= 3, paved = main && half < 7 && !t.highway.endsWith('_link');
      if (paved) ribbon('pavement', l, half + 2, .06); ribbon('asphalt', l, half, main ? .1 : .08); along(l, 1, (x, z) => mark(x, z, half + 2.5));
      if (half >= 4) along(l, 8, (x, z, u) => ribbon('road_marking', [[x - u[0], z - u[1]], [x + u[0], z + u[1]]], .07, .13));
      if (t.name && rect == own) streets.push({ name: t.name, half, p: l, kind: t.highway });
    } else if (PATH.includes(t.highway)) { ribbon('paving', l, 1, .07); along(l, 1, (x, z) => mark(x, z, 1.5)); }
    else if (/^(rail|subway|light_rail)$/.test(t.railway)) { // Greenford's line is 6.5 m up: slope down over 400 m from its border
      const fine = []; along(l, 12, (x, z) => fine.push([x, z])); const q = [l[0], ...fine, l.at(-1)], y = ([x, z]) => .15 + 6.35 * Math.max(0, 1 - Math.hypot(Math.max(0, Math.abs(x) - 650), Math.max(0, Math.abs(z) - 650)) / 400);
      ribbon('rail_ballast', q, 2, y, softBag); for (const o of [-.72, .72]) ribbon('rail_steel', q.map((c, i) => { const a = q[Math.max(0, i - 1)], b = q[Math.min(q.length - 1, i + 1)], L = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1; return [c[0] - (b[1] - a[1]) / L * o, c[1] + (b[0] - a[0]) / L * o]; }), .05, c => y(c) + .12, softBag); along(l, 1, (x, z) => mark(x, z, 6));
    } else if (t.waterway) { const half = t.waterway == 'canal' ? 6 : 2; ribbon('water', l, half, .055); along(l, 1, (x, z) => mark(x, z, half + 2)); }
  }
}
// 3. mapped buildings
let mapped = 0, made = 0;
for (const { t, p } of osm.ways) if (t.building && ring(p)) {
  let q = p.slice(0, -1); const c = q.reduce((s, a) => [s[0] + a[0] / q.length, s[1] + a[1] / q.length], [0, 0]); if (!inside(c)) continue; q = simple(q); if (q.length < 3) continue;
  const A = Math.abs(areaOf(q)), shop = !!(t.shop || /retail|commercial|supermarket/.test(t.building)), levels = Math.min(14, +t['building:levels'] || (t.height ? Math.max(1, Math.round(parseFloat(t.height) / 2.9)) : A < 28 ? 1 : /apartments/.test(t.building) ? 4 : /industrial|warehouse/.test(t.building) ? 3 : 2));
  building(q, levels, pick(WALL), shop); eachIn(q, 1, (x, z) => mark(x, z, 1)); mapped++;
}
// 4. pairs of houses along streets where the map has none
for (const s of streets) if (/residential|tertiary|unclassified|living/.test(s.kind)) for (const side of [-1, 1]) along(s.p, 18, (x, z, u) => {
  const n = [-u[1] * side, u[0] * side], c = [x + n[0] * (s.half + 13), z + n[1] * (s.half + 13)], at = (a, b) => [c[0] + u[0] * a + n[0] * b, c[1] + u[1] * a + n[1] * b];
  for (let a = -7; a <= 7; a += 1) for (let b = -5; b <= 5; b += 1) if (!free(...at(a, b))) return;
  building([at(-7, -4), at(7, -4), at(7, 4), at(-7, 4)], 2, pick(WALL)); for (let a = -8; a <= 8; a++) for (let b = -5; b <= 5; b++) mark(...at(a, b), 0); made++;
  if (rnd() < .3) { const g = at(rnd() * 12 - 6, -8); trees.push(g); }
});
for (const t of osm.trees) if (inside(t)) trees.push(t);
const L = b => Object.entries(b), n = b => L(b).reduce((s, [, t]) => s + t.length / 9, 0);
area.base = pack(id, L(bag), L(softBag)); area.trees = trees.filter(inside).map(([x, z]) => [+x.toFixed(1), +z.toFixed(1), +(4.5 + rnd() * 5).toFixed(1)]);
const { trees: T, ...rest } = area; fs.writeFileSync(`areas/${id}/base/trees.json`, JSON.stringify(T)); fs.writeFileSync(`areas/${id}/area.json`, JSON.stringify(rest, null, 2) + '\n');
console.log(id, 'triangles', n(bag) + n(softBag), 'mapped buildings', mapped, 'made houses', made * 2, 'trees', T.length, 'files', area.base.length);
