// Houses, bridges, boats and the things people put on the hill.
import * as THREE from 'three';
import { X0, Z0, W, D, unzip, hook } from './land.js';
const V2 = THREE.Vector2, rnd = s => () => (s = s * 16807 % 2147483647) / 2147483647;
const mat = (c, o) => new THREE.MeshLambertMaterial({ color: c, ...o });

export async function makeHouses(L, scene) {
  const { r: rects, b: blocks } = JSON.parse(new TextDecoder().decode(await unzip('houses.gz'))), q = rnd(17);
  const plan = document.createElement('canvas'); plan.width = W; plan.height = D; const pg = plan.getContext('2d', { willReadFrequently: true });
  const box = new THREE.BoxGeometry(1, 1, 1).translate(0, .5, 0), roof = new THREE.BufferGeometry();
  { const e = .32, A = [-.5, 0, -.5], B = [.5, 0, -.5], C = [.5, 0, .5], E = [-.5, 0, .5], R = [-e, 1, 0], S = [e, 1, 0]; roof.setAttribute('position', new THREE.Float32BufferAttribute([E, C, S, E, S, R, B, A, R, B, R, S, C, B, S, A, E, R].flat(), 3)); roof.computeVertexNormals(); }
  const wallM = mat(0xffffff); wallM.onBeforeCompile = s => {
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vL, vN0;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvL=position*vec3(length(instanceMatrix[0].xyz),length(instanceMatrix[1].xyz),length(instanceMatrix[2].xyz)); vN0=normal;');
    s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vL, vN0;').replace('#include <color_fragment>', `#include <color_fragment>
      float u=abs(vN0.x)>.5?vL.z:vL.x, y=vL.y-1.6; vec2 c=vec2(fract(u/3.1+.5),fract(y/2.7)); float lod=length(vViewPosition), win=step(.22,c.x)*step(c.x,.78)*step(.34,c.y)*step(c.y,.82)*step(0.,y), bar=max(step(abs(c.x-.5),.018),step(abs(c.y-.66),.02));
      float brick=mix(1.,.86+.14*step(.12,fract(vL.y*13.3))*step(.06,fract(u*4.4+floor(vL.y*13.3)*.5)),exp(-lod*.05)); diffuseColor.rgb*=brick; diffuseColor.rgb=mix(diffuseColor.rgb,mix(vec3(.05,.065,.08),vec3(.75),bar),win);`);
  };
  const roofM = mat(0xffffff, { side: THREE.DoubleSide }); roofM.onBeforeCompile = s => { s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vL;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvL=(instanceMatrix*vec4(position,1.)).xyz;'); s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vL;').replace('#include <color_fragment>', '#include <color_fragment>\ndiffuseColor.rgb*=.86+.14*step(.25,fract(vL.y*4.2));'); };
  const walls = new THREE.InstancedMesh(box, wallM, rects.length), roofs = new THREE.InstancedMesh(roof, roofM, rects.length), M = new THREE.Matrix4(), Q = new THREE.Quaternion(), Y = new THREE.Vector3(0, 1, 0), c = new THREE.Color();
  const WALL = [0xb9b2a4, 0xd8d3c6, 0x8d5a45, 0x9a6650, 0xa98770, 0xcfc6b2], ROOF = [0x7a4030, 0x84493a, 0x6b4438, 0x5f5a58, 0x8a5240];
  rects.forEach(([x, z, w, d, a, e, k], i) => {
    if (w < d) { [w, d] = [d, w]; a += 90; } const t = -a * Math.PI / 180, cs = Math.cos(t), sn = Math.sin(t), co = [[1, 1], [1, -1], [-1, -1], [-1, 1]].map(([u, v]) => [x + cs * u * w / 2 + sn * v * d / 2, z - sn * u * w / 2 + cs * v * d / 2]), lo = Math.min(...co.map(p => L.at(...p))), mid = L.at(x, z), eave = Math.max(2.3, Math.min(e, 12));
    Q.setFromAxisAngle(Y, t); M.compose(new THREE.Vector3(x, lo - .8, z), Q, new THREE.Vector3(w, mid - lo + .8 + eave, d)); walls.setMatrixAt(i, M); walls.setColorAt(i, c.set(WALL[q() * WALL.length | 0]));
    M.compose(new THREE.Vector3(x, mid + eave, z), Q, new THREE.Vector3(w + .7, Math.min(4.2, Math.max(k, d * .3)), d + .7)); roofs.setMatrixAt(i, M); roofs.setColorAt(i, c.set(ROOF[q() * ROOF.length | 0]));
    pg.beginPath(); co.forEach((p, j) => pg[j ? 'lineTo' : 'moveTo'](p[0] - X0, p[1] - Z0)); pg.fill();
  });
  for (const m of [walls, roofs]) { m.castShadow = m.receiveShadow = true; m.frustumCulled = false; scene.add(m); }
  const P = [], X = [], F = [], FX = [];
  for (const [h, p] of blocks) {
    const base = Math.min(...p.map(([x, z]) => L.at(x, z))) - .6, top = base + .6 + h, v = p.map(([x, z]) => new V2(x, z)); if (THREE.ShapeUtils.isClockWise(v)) { v.reverse(); }
    v.forEach((a, i) => { const b = v[(i + 1) % v.length], k = P.length / 3; P.push(a.x, base, a.y, b.x, base, b.y, a.x, top, a.y, b.x, top, b.y); X.push(k, k + 2, k + 1, k + 1, k + 2, k + 3); });
    const k = F.length / 3; v.forEach(a => F.push(a.x, top, a.y)); for (const t of THREE.ShapeUtils.triangulateShape(v, [])) FX.push(k + t[0], k + t[2], k + t[1]);
    pg.beginPath(); v.forEach((a, j) => pg[j ? 'lineTo' : 'moveTo'](a.x - X0, a.y - Z0)); pg.fill();
  }
  for (const [A, I, col] of [[P, X, 0x9d978c], [F, FX, 0x77756f]]) { const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(A, 3)); g.setIndex(I); const n = g.toNonIndexed(); n.computeVertexNormals(); const m = new THREE.Mesh(n, mat(col, { side: THREE.DoubleSide })); m.castShadow = m.receiveShadow = true; scene.add(m); }
  const D8 = pg.getImageData(0, 0, W, D).data;
  return (x, z, r = .3) => { for (const [a, b] of [[r, 0], [-r, 0], [0, r], [0, -r]]) { const i = Math.floor(x + a - X0), j = Math.floor(z + b - Z0); if (i >= 0 && j >= 0 && i < W && j < D && D8[(j * W + i) * 4 + 3] > 128) return true; } return false; };
}

// A bridge over the canal: ends, half width, extra length each end, height of the middle above the water, look
const BRIDGES = [[[237.1, -466.6], [219.8, -397.8], 6.5, 6, 4.6, 'road'], [[1335.8, -54.7], [1338.2, -44.0], 4.4, 17, 4.1, 'brick'], [[501, -310], [545, -326], 1.6, 3, 4.3, 'wood']];
export function makeBridges(L, scene, level) {
  const decks = [], brick = hook(mat(0xffffff, { side: THREE.DoubleSide }), { nT: L.U.nT }, [['#include <common>', '#include <common>\nvarying vec3 vW;'], ['#include <begin_vertex>', '#include <begin_vertex>\nvW=position;']], [['#include <common>', '#include <common>\nvarying vec3 vW; uniform sampler2D nT;'], ['#include <map_fragment>', `float u=vW.x+vW.z, r=floor(vW.y*12.); float joint=max(step(fract(vW.y*12.),.14),step(fract(u*3.9+r*.5),.05)); vec4 a=texture(nT,vec2(u*.10,vW.y*.10)), b=texture(nT,vec2(u*.05,vW.y*.05)); vec3 c=mix(vec3(.50,.47,.42),vec3(.36,.26,.20),smoothstep(.52,.72,a.g*.6+b.g*.4)); c*=.72+.5*texture(nT,vec2(floor(u*3.9+r*.5)*.13,r*.17)).a; c=mix(c,vec3(.13,.12,.10),smoothstep(.45,.8,b.g)*.55); diffuseColor.rgb=mix(c,c*mix(1.,.70,exp(-length(vW-cameraPosition)*.03)),joint);`]], 'brick'), tar = mat(0x4a4a4c), timber = mat(0x6d5a42, { side: THREE.DoubleSide }), stone = mat(0x86807a);
  for (const [p, q, half, more, up, look] of BRIDGES) {
    const a = new V2(...p), b = new V2(...q), u = b.clone().sub(a).normalize(), n = new V2(-u.y, u.x), A = a.clone().addScaledVector(u, -more), len = a.distanceTo(b) + more * 2, g0 = L.at(A.x, A.y), B = A.clone().addScaledVector(u, len), g1 = L.at(B.x, B.y), top = level + up, N = 32;
    const wide = look == 'wood' ? .9 : look == 'road' ? .55 : .8, y = s => { const t = s / len, e = g0 + (g1 - g0) * t; return Math.max(L.at(A.x + u.x * s, A.y + u.y * s) * (t < .02 || t > .98 ? 1 : 0), e + Math.max(0, top - (g0 + g1) / 2) * Math.pow(Math.sin(Math.PI * t), wide)); }, at = (s, o, h) => [A.x + u.x * s + n.x * o, h, A.y + u.y * s + n.y * o];
    const strip = (m, f) => { const P = [], X = []; for (let i = 0; i <= N; i++) { const s = i / N * len; P.push(...f(s)[0], ...f(s)[1]); if (i < N) { const k = i * 2; X.push(k, k + 1, k + 2, k + 1, k + 3, k + 2); } } const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setIndex(X); g.computeVertexNormals(); const o = new THREE.Mesh(g, m); o.castShadow = o.receiveShadow = true; scene.add(o); };
    const deckM = (look == 'wood' ? timber : tar).clone(); deckM.side = THREE.DoubleSide; strip(deckM, s => [at(s, -half, y(s)), at(s, half, y(s))]);
    const under = s => { const c = Math.abs(s - len / 2); return look == 'wood' ? y(s) - .45 : c < 5.4 ? level + .7 + 2.6 * Math.sqrt(1 - (c / 5.4) ** 2) : Math.min(level - .5, y(s) - 1); };
    if (look != 'wood') strip(brick, s => [at(s, -half, under(s)), at(s, half, under(s))]);
    for (const o of [-half, half]) {
      if (look == 'wood') { strip(timber, s => [at(s, o, y(s) - .5), at(s, o, y(s) + .06)]); for (const h of [.55, 1.15]) strip(timber, s => [at(s, o, y(s) + h), at(s, o, y(s) + h + .1)]); for (let s = 1; s < len; s += 1.8) { const m = new THREE.Mesh(new THREE.BoxGeometry(.1, 1.25, .1), timber); m.position.set(...at(s, o, y(s) + .6)); m.castShadow = true; scene.add(m); } }
      else { const w = Math.sign(o) * .38; strip(brick, s => [at(s, o, under(s)), at(s, o, y(s) + 1.1)]); strip(brick, s => [at(s, o - w, y(s)), at(s, o - w, y(s) + 1.1)]); strip(stone, s => [at(s, o + .05 * Math.sign(o), y(s) + 1.12), at(s, o - w * 1.15, y(s) + 1.12)]); }
    }
    decks.push({ A, u, n, len, half, y });
  }
  return (x, z, from) => { for (const d of decks) { const dx = x - d.A.x, dz = z - d.A.y, s = dx * d.u.x + dz * d.u.y, o = dx * d.n.x + dz * d.n.y; if (s >= 0 && s <= d.len && Math.abs(o) < d.half - .15) { const h = d.y(s); if (h < from + .7) return h; } } return -99; };
}

export function makeBoats(L, scene, { canal, level }) {
  const C = [[0x1f3d2b, 0x9c2f24], [0x20304f, 0xc9a24a], [0x5a1f22, 0x2f5a44], [0x2b2b2e, 0xc8702a], [0x274a5c, 0xb8b2a2]], len = [0]; for (let i = 1; i < canal.length; i++) len.push(len[i - 1] + Math.hypot(canal[i][0] - canal[i - 1][0], canal[i][1] - canal[i - 1][1]));
  const on = s => { let i = 1; while (i < len.length - 1 && len[i] < s) i++; const t = (s - len[i - 1]) / (len[i] - len[i - 1] || 1), a = canal[i - 1], b = canal[i], l = len[i] - len[i - 1] || 1; return [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, (b[0] - a[0]) / l, (b[1] - a[1]) / l]; };
  const near = (x, z) => { let k = 0, m = 1e9; for (let s = 0; s < len.at(-1); s += 4) { const p = on(s), d = Math.hypot(p[0] - x, p[1] - z); if (d < m) { m = d; k = s; } } return k; }, b0 = near(1337, -49), b1 = near(523, -318), shape = new THREE.Shape([[-8.6, -.7], [-8.6, .7], [-7.6, 1.02], [6.2, 1.02], [8.8, 0], [6.2, -1.02], [-7.6, -1.02]].map(p => new V2(...p)));
  [b0 + 42, b0 + 64, b0 + 88, b0 - 70, b1 + 40, b1 + 62, b1 - 55, b0 + 210, b0 + 233].forEach((s, i) => {
    const [x, z, ux, uz] = on(s), g = new THREE.Group(), [hull, cab] = C[i % C.length], h = new THREE.Mesh(new THREE.ExtrudeGeometry(shape, { depth: 1.0, bevelEnabled: false }).rotateX(-Math.PI / 2), mat(hull)); h.position.y = -.35; const c = new THREE.Mesh(new THREE.BoxGeometry(11.5, .95, 1.62), mat(cab)); c.position.set(-1, 1.1, 0); const t = new THREE.Mesh(new THREE.BoxGeometry(11.8, .08, 1.76), mat(0xcfc9b8)); t.position.set(-1, 1.6, 0); g.add(h, c, t);
    for (let k = -3; k <= 3; k++) for (const o of [-.82, .82]) { const w = new THREE.Mesh(new THREE.CylinderGeometry(.2, .2, .03, 14).rotateX(Math.PI / 2), mat(0x1c2226)); w.position.set(-1 + k * 1.6, 1.15, o); g.add(w); }
    const f = new THREE.Mesh(new THREE.CylinderGeometry(.07, .07, .5, 8), mat(0x222222)); f.position.set(-4.5, 1.85, .3); g.add(f); g.traverse(m => m.castShadow = m.receiveShadow = true); let o = 1; const side = [1, -1].map(k => { let d = 0; while (d < 12 && L.level(x - uz * k * d, z + ux * k * d) > 0) d += .5; return d; }); o = side[0] > side[1] ? 1 : -1; const off = (side[0] - side[1]) / 2 + (uz * 0 + (ux * o > 0 ? 1 : -1) * o * 0) + 3.1 * (ux > 0 ? 1 : -1);
    g.position.set(x - uz * off, level, z + ux * off); g.rotation.y = -Math.atan2(uz, ux); scene.add(g);
  });
}

export function makeLandmarks(L, scene) {
  const put = (m, x, y, z, r = 0) => { m.position.set(x, y, z); m.rotation.y = r; m.traverse(o => { o.castShadow = o.receiveShadow = true; }); scene.add(m); return m; }, wood = mat(0x6e5b45), old = mat(0x8a7a64), stone = mat(0xb5b0a4);
  // the trig pillar and its cobbles
  const tx = 1303, tz = -512, ty = L.at(tx, tz), pillar = new THREE.CylinderGeometry(.21 * Math.SQRT2, .33 * Math.SQRT2, 1.2, 4).rotateY(Math.PI / 4); put(new THREE.Mesh(pillar.toNonIndexed(), stone), tx, ty + .62, tz, .4).geometry.computeVertexNormals();
  const cob = new THREE.InstancedMesh(new THREE.DodecahedronGeometry(.11, 0), mat(0x7b766d), 220), M = new THREE.Matrix4(), q = rnd(5); let k = 0; for (let i = -7; i < 8; i++) for (let j = -7; j < 8; j++) { if (k >= 220 || Math.abs(i) < 2 && Math.abs(j) < 2) continue; const x = tx + i * .15, z = tz + j * .15; M.makeRotationY(q() * 6).scale(new THREE.Vector3(1, .55, 1)).setPosition(x, L.at(x, z) + .02, z); cob.setMatrixAt(k++, M); } cob.count = k; cob.receiveShadow = true; cob.frustumCulled = false; scene.add(cob);
  // benches that look at the views
  const bench = (x, z, to) => { const g = new THREE.Group(), b = (w, h, d, X, Y, Z) => { const m = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), old); m.position.set(X, Y, Z); g.add(m); }; for (const o of [-.17, 0, .17]) b(1.8, .05, .14, 0, .45, o); for (const o of [.62, .82]) b(1.8, .13, .04, 0, o, -.26); for (const s of [-.75, .75]) { b(.09, .47, .42, s, .22, 0); b(.08, .55, .06, s, .68, -.27); } put(g, x, L.at(x, z), z, Math.PI - to * Math.PI / 180); };
  bench(1322, -498, 105); bench(1290, -527, 350); bench(1311, -478, 190);
  // the green finger post
  { const g = new THREE.Group(), p = new THREE.Mesh(new THREE.BoxGeometry(.15, 2.5, .15), wood); p.position.y = 1.25; g.add(p); for (const [r, y] of [[.5, 2.3], [2.5, 2.05]]) { const a = new THREE.Mesh(new THREE.BoxGeometry(1.0, .17, .04).translate(.5, 0, 0), mat(0x1f6a3c)); a.position.y = y; a.rotation.y = r; g.add(a); } put(g, 1296, L.at(1296, -520), -520); }
  // Wembley's arch, at its real place and size, and the church on Harrow's hill
  { const x = 4485, z = -1648, y = L.far(x, z), pts = []; for (let i = 0; i <= 40; i++) { const t = i / 40 * 2 - 1; pts.push(new THREE.Vector3(t * 157, 133 * (1 - t * t), 26 * (1 - t * t))); } const a = new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts), 60, 5.5, 6), new THREE.MeshBasicMaterial({ color: 0xf4f7fa, fog: false })); a.position.set(x, y + 4, z); a.rotation.y = Math.PI / 2 - .35; scene.add(a); const b = new THREE.Mesh(new THREE.CylinderGeometry(150, 138, 46, 40), mat(0xb9bdc0)); b.position.set(x, y + 23, z); scene.add(b); const r = rnd(8); for (let i = 0; i < 26; i++) { const h = 25 + r() * 60, m = new THREE.Mesh(new THREE.BoxGeometry(22 + r() * 22, h, 22 + r() * 18), mat([0xa9a49a, 0xb9aea0, 0x8f8a86][i % 3])), X = x - 420 + r() * 700, Z = z + (r() < .5 ? -1 : 1) * (190 + r() * 260); m.position.set(X, L.far(X, Z) + h / 2, Z); scene.add(m); } }
  { const x = 461, z = -3524, y = L.far(x, z), t = new THREE.Mesh(new THREE.BoxGeometry(9, 24, 9), mat(0x8c867a)), s = new THREE.Mesh(new THREE.ConeGeometry(5, 32, 8), mat(0x6d7276)); t.position.set(x, y + 12, z); s.position.set(x, y + 40, z); scene.add(t, s); }
  return [{ x: tx, z: tz, r: .5 }];
}
