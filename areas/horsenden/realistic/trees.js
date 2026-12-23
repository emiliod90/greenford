// Trees and bushes. Each stands where the laser found one, at its real height. Near ones are full models, far ones are pictures of the same models.
import * as THREE from 'three';
import { X0, Z0, unzip, hook, GLSL } from './land.js';
const rnd = s => () => (s = s * 16807 % 2147483647) / 2147483647, V3 = THREE.Vector3;
const KINDS = 6, ANGLES = 8, BOX = 12.5; // shapes, directions photographed, metres across one photo

// a picture of a leafy twig; the colour goes on under the holes too, so edges never turn dark
function leafPicture(seed, lobes, n, size) {
  const N = 256, c = document.createElement('canvas'); c.width = c.height = N; const g = c.getContext('2d'), r = rnd(seed);
  g.strokeStyle = '#8a7a58'; g.lineWidth = 1.6; for (let i = 0; i < 9; i++) { const a = i / 7 * 6.28 + r(); g.beginPath(); g.moveTo(N / 2, N / 2); g.quadraticCurveTo(N / 2 + Math.cos(a) * 45, N / 2 + Math.sin(a) * 45, N / 2 + Math.cos(a + .35) * 98, N / 2 + Math.sin(a + .35) * 98); g.stroke(); }
  for (let i = 0; i < n; i++) {
    const a = r() * 6.28, d = Math.sqrt(r()) * 101, l = size * (.7 + r() * .6), k = 150 + r() * 105 | 0; g.save(); g.translate(N / 2 + Math.cos(a) * d, N / 2 + Math.sin(a) * d); g.rotate(a + (r() - .5) * 2.4); g.fillStyle = `rgb(${k * .93 | 0},${k},${k * .80 | 0})`; g.beginPath(); g.moveTo(-l, 0);
    for (let s = -1; s <= 1; s += 2) for (let q = 0; q <= lobes; q++) { const t = s < 0 ? q / lobes : 1 - q / lobes, w = Math.sin(Math.PI * Math.min(1, t * .85 + .1)) * l * .46, x = -l + 2 * l * t; g.quadraticCurveTo(x - l / lobes * -s * .2, s * w * 1.35, x + l / lobes * -s * .7, s * w * .72); }
    g.closePath(); g.fill(); g.strokeStyle = `rgba(255,255,230,.35)`; g.lineWidth = 1; g.beginPath(); g.moveTo(-l, 0); g.lineTo(l, 0); g.stroke(); g.restore();
  }
  const p = g.getImageData(0, 0, N, N); for (let i = 0; i < p.data.length; i += 4) if (p.data[i + 3] < 128) p.data.set([190, 205, 165, p.data[i + 3]], i);
  const t = new THREE.DataTexture(new Uint8Array(p.data.buffer), N, N); t.colorSpace = THREE.SRGBColorSpace; t.generateMipmaps = true; t.minFilter = THREE.LinearMipmapLinearFilter; t.magFilter = THREE.LinearFilter; t.anisotropy = 4; t.needsUpdate = true; return t;
}
export const twig = () => leafPicture(9, 3, 210, 8.5);

// grow one shape, 10 m tall. twist: how gnarled; open: how wide the limbs spread
function grow(seed, { trunk, limbs, twist, open, thick, leaf, per, base = 0 }) {
  const r = rnd(seed), wood = [], tips = [], up = new V3(0, 1, 0);
  function limb(p, d, len, rad, depth) {
    const n = depth ? 3 : 4, pts = [[p.clone(), rad]]; for (let i = 0; i < n; i++) { d.add(new V3(r() - .5, r() - .35, r() - .5).multiplyScalar(twist * (depth ? 1 : .35))).normalize(); p = p.clone().addScaledVector(d, len / n); pts.push([p, rad * (1 - (i + 1) / n * .45)]); if (depth > 1 || (depth == 1 && i > 0)) tips.push([p.clone(), depth]); }
    wood.push({ pts, depth }); if (depth >= 3) return;
    const k = limbs[depth], a0 = r() * 6.28; for (let i = 0; i < k; i++) { const a = a0 + i / k * 6.28 + (r() - .5) * .8, lean = open[depth] * (.75 + r() * .5), side = new V3(Math.cos(a), 0, Math.sin(a)); side.addScaledVector(d, -side.dot(d)).normalize(); const at = depth ? pts[i % 2 ? n : Math.max(1, n - 1)] : pts[i < 2 ? n - 1 : n]; limb(at[0].clone(), d.clone().multiplyScalar(Math.cos(lean)).addScaledVector(side, Math.sin(lean)), len * (depth ? .62 + r() * .2 : (.8 + r() * .35)), at[1] * .68, depth + 1); }
  }
  for (let i = 0; i < (trunk.n || 1); i++) limb(new V3((r() - .5) * base, -.35, (r() - .5) * base), new V3((r() - .5) * (trunk.n ? .9 : .12), 1, (r() - .5) * (trunk.n ? .9 : .12)).normalize(), trunk.len, thick, 0);
  let top = 0; for (const [p] of tips) top = Math.max(top, p.y); const k = 9.4 / top; for (const w of wood) for (const q of w.pts) { q[0].multiplyScalar(k); q[1] *= k; } const seen = new Set(); for (const t of tips) t[0].multiplyScalar(k);
  const c = new V3(); tips.forEach(t => c.add(t[0])); c.divideScalar(tips.length); c.y -= 1;
  const bark = (deep, sides) => { const P = [], N = [], X = []; for (const { pts, depth } of wood) { if (depth > deep) continue; const m = Math.max(3, sides - depth * 2), k0 = P.length / 3; pts.forEach(([p, rad], i) => { const d = (pts[i + 1]?.[0] ?? p).clone().sub(pts[i ? i - 1 : 0][0]).normalize(), a = new V3(1, 0, .3).cross(d).normalize(), b = d.clone().cross(a); const flare = !depth && !i ? 1.55 : 1; for (let s = 0; s < m; s++) { const t = s / m * 6.283, n = a.clone().multiplyScalar(Math.cos(t)).addScaledVector(b, Math.sin(t)); P.push(p.x + n.x * rad * flare, p.y + n.y * rad, p.z + n.z * rad * flare); N.push(n.x, n.y, n.z); } }); for (let i = 0; i < pts.length - 1; i++) for (let s = 0; s < m; s++) { const a = k0 + i * m + s, b = k0 + i * m + (s + 1) % m; X.push(a, b, a + m, b, b + m, a + m); } } const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(N, 3)); g.setIndex(X); return g; };
  const leaves = (many, size, sd) => { const q = rnd(sd), P = [], N = [], T = [], S = [], X = []; for (const [p, depth] of tips) for (let i = 0; i < many * (depth > 2 ? 1 : .55); i++) { if (many < 1 && q() > many * 1) continue; const o = p.clone().add(new V3(q() - .5, (q() - .5) * .8, q() - .5).multiplyScalar(size * (many < 1.2 ? .8 : 1.3))), a = new V3(q() - .5, q() - .5, q() - .5).normalize(), b = new V3(q() - .5, q() - .5, q() - .5).cross(a).normalize(), s = size * (.7 + q() * .55) * .5, k = P.length / 3, n = o.clone().sub(c); n.y *= 1.35; const rim = Math.min(1, n.length() / 4.2); n.normalize().addScaledVector(up, .35).normalize(); const sh = .38 + .62 * rim * (.72 + .28 * (n.y + 1) / 2) + (q() - .5) * .16; for (const [u, v] of [[-1, -1], [1, -1], [-1, 1], [1, 1]]) { P.push(o.x + (a.x * u + b.x * v) * s, o.y + (a.y * u + b.y * v) * s, o.z + (a.z * u + b.z * v) * s); N.push(n.x, n.y, n.z); T.push(u * .5 + .5, v * .5 + .5); S.push(sh); } X.push(k, k + 1, k + 2, k + 1, k + 3, k + 2); } const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(N, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(T, 2)); g.setAttribute('shade', new THREE.Float32BufferAttribute(S, 1)); g.setIndex(X); return g; };
  return { near: [bark(3, 8), leaves(per * 1.25, leaf * .95, seed + 1)], mid: [bark(2, 6), leaves(per * .34, leaf * 1.6, seed + 2)] };
}
const oak = { trunk: { len: 3.7 }, limbs: [5, 4, 3], twist: .62, open: [.98, .85, .8], thick: .235, leaf: 1.12, per: 3.2 };
const SHAPES = [[21, oak], [77, { ...oak, limbs: [4, 4, 3], open: [.86, .9, .8], twist: .7 }], [135, { ...oak, trunk: { len: 4.9 }, open: [.72, .8, .8], thick: .20 }], // three oaks
  [402, { trunk: { len: 5.2 }, limbs: [6, 3, 3], twist: .3, open: [.62, .6, .7], thick: .155, leaf: .98, per: 2.7 }], // ash or birch, slender
  [511, { trunk: { len: 2.6, n: 4 }, limbs: [3, 3, 2], twist: .5, open: [.6, .7, .8], thick: .14, leaf: 1.25, per: 3, base: .9 }], // hawthorn, hazel: several stems
  [640, { trunk: { len: 1.4, n: 7 }, limbs: [3, 3, 2], twist: .7, open: [.95, .9, .8], thick: .10, leaf: 2.3, per: 1.7, base: 5 }]]; // bush

export async function plant(L, scene, renderer, sun, sky, blocked) {
  const [tb, bb] = await Promise.all([unzip('trees.gz'), unzip('bushes.gz')]), all = [], r = rnd(31);
  for (const [buf, bush] of [[tb, 0], [bb, 1]]) { const v = new DataView(buf); for (let o = 0; o < buf.byteLength; o += 6) {
    let x = X0 + v.getUint16(o, true) / 10, z = Z0 + v.getUint16(o + 2, true) / 10; const h = v.getUint8(o + 4) / 8, bad = (x, z) => L.way(x, z, 0) > .25 || L.way(x, z, 1) > .15 || L.way(x, z, 2) > .15 || blocked(x, z, .4);
    if (bad(x, z)) { let ok = 0; for (let k = 0; k < 10 && !ok; k++) { const a = r() * 6.28, d = 1 + k * .35, nx = x + Math.cos(a) * d, nz = z + Math.sin(a) * d; if (!bad(nx, nz)) { x = nx; z = nz; ok = 1; } } if (!ok) continue; }
    const wide = bush ? 1 : .86 + r() * .34, big = bush ? Math.max(1.1, h * 1.05) : h, kind = bush ? 5 : h > 13 ? r() * 3 | 0 : h > 8 ? (r() < .5 ? r() * 3 | 0 : 3) : r() < .7 ? 4 : 3;
    all.push({ x, z, y: L.at(x, z), h: big, w: big * wide * (kind == 5 ? .8 : 1), kind, yaw: Math.floor(r() * 8) * Math.PI / 4, tone: r() });
  } }
  const leafT = twig(), wind = { value: 0 }, sunV = { value: sun.clone() };
  const shapes = SHAPES.map(([s, o]) => grow(s, o));
  const barkM = hook(new THREE.MeshLambertMaterial(), { nT: L.U.nT }, [['#include <common>', '#include <common>\nvarying vec3 vP; varying float vI;'], ['#include <begin_vertex>', `#include <begin_vertex>\nvP=position; vI=0.;\n#ifdef USE_INSTANCING\nvP=(instanceMatrix*vec4(position,1.)).xyz; vI=fract(instanceMatrix[3].x*.37+instanceMatrix[3].z*.71)*step(5.,length(instanceMatrix[1].xyz)*10.);\n#endif`]],
    [['#include <common>', '#include <common>\nvarying vec3 vP; varying float vI; uniform sampler2D nT;'], ['#include <map_fragment>', `float a=atan(vNormal.x,vNormal.z); vec4 n=texture(nT,vec2(vP.x+vP.z,vP.y*.22)*.9), m=texture(nT,vP.xz*.4+vP.y*.13); vec3 c=mix(vec3(.060,.046,.034),vec3(.190,.160,.125),n.b*.7+n.a*.3); c=mix(c,vec3(.075,.105,.045),smoothstep(.55,.8,m.g)*.6); c=mix(c,vec3(.045,.085,.022)*(.5+1.5*n.a),smoothstep(.35,.5,vI)*step(.42,m.b*.6+n.g*.4)); diffuseColor.rgb=c;`]], 'bark');
  const leafM = hook(new THREE.MeshLambertMaterial({ map: leafT, alphaTest: .42, side: THREE.DoubleSide }), { wind, sunV }, [['#include <common>', '#include <common>\nattribute float shade; varying float vS, vTone; varying vec3 vWp; uniform float wind;'], ['#include <begin_vertex>', `#include <begin_vertex>\nvS=shade; vTone=.5;\n#ifdef USE_INSTANCING\nvec3 at=instanceMatrix[3].xyz; vTone=fract(at.x*.173+at.z*.391); float ph=at.x*.21+at.z*.17; transformed.x+=(sin(wind*1.1+ph)*.018+sin(wind*3.1+position.y*2.+position.x*3.+ph)*.010)*position.y*.6; transformed.z+=cos(wind*2.3+position.x*2.5+ph)*.010*position.y*.6;\n#endif`], ['#include <project_vertex>', '#include <project_vertex>\nvWp=-mvPosition.xyz;']],
    [['#include <common>', '#include <common>\nvarying float vS, vTone; varying vec3 vWp; uniform vec3 sunV;'], ['#include <alphatest_fragment>', `diffuseColor.a*=1.+min(1.5,length(vWp)*.012);\n#include <alphatest_fragment>\nvec3 tone=mix(vec3(.068,.112,.026),vec3(.128,.158,.040),vTone*vTone); diffuseColor.rgb*=tone*vS*1.45;`], ['#include <normal_fragment_begin>', '#include <normal_fragment_begin>\nnormal=normalize(vNormal);'], ['#include <lights_fragment_end>', `#include <lights_fragment_end>\nvec3 sv=normalize((viewMatrix*vec4(sunV,0.)).xyz); float thru=pow(max(0.,-dot(normalize(vWp),sv)),2.)*.55+.12; reflectedLight.directDiffuse+=diffuseColor.rgb*vec3(1.15,1.2,.55)*thru*vS*vS*.95;`]], 'leaf');

  const depthM = new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking, map: leafT, alphaTest: .7, side: THREE.DoubleSide }); depthM.onBeforeCompile = s => { s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute float shade; varying float vS;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvS=shade;'); s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying float vS;').replace('#include <map_fragment>', 'if(fract(vS*61.7)>.27) discard;\n#include <map_fragment>'); }; // more holes, so sun reaches the wood floor

  // photograph each shape from 8 sides in the real sunlight
  const C = 256, RT = new THREE.WebGLRenderTarget(ANGLES * C, KINDS * C, { type: THREE.HalfFloatType, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter, magFilter: THREE.LinearFilter, samples: 4 }); RT.texture.anisotropy = 4;
  { const st = new THREE.Scene(), cam = new THREE.OrthographicCamera(-BOX / 2, BOX / 2, BOX - 1, -1, 1, 80), l = new THREE.DirectionalLight(sun.colour, sun.power); l.position.copy(sun); st.add(l, sky.clone()); const cc = new THREE.Color(), ca = renderer.getClearAlpha(); renderer.getClearColor(cc); renderer.setClearColor(new THREE.Color(.03, .05, .012), 0); renderer.setRenderTarget(RT); renderer.clear(); const auto = renderer.autoClear, sh = renderer.shadowMap.enabled; renderer.autoClear = false; renderer.shadowMap.enabled = false;
    shapes.forEach((s, k) => { const g = new THREE.Group(); g.add(new THREE.Mesh(s.near[0], barkM), new THREE.Mesh(s.near[1], leafM)); st.add(g); for (let a = 0; a < ANGLES; a++) { const t = a / ANGLES * 2 * Math.PI; cam.position.set(Math.sin(t) * 40, 0, Math.cos(t) * 40); cam.lookAt(0, 0, 0); RT.viewport.set(a * C, k * C, C, C); RT.scissor.set(a * C, k * C, C, C); RT.scissorTest = true; renderer.setRenderTarget(RT); renderer.render(st, cam); } st.remove(g); });
    RT.scissorTest = false; RT.viewport.set(0, 0, ANGLES * C, KINDS * C); renderer.setRenderTarget(null); renderer.autoClear = auto; renderer.shadowMap.enabled = sh; renderer.setClearColor(cc, ca); }

  const NEAR = 42, MID = 125, bank = shapes.map((s, k) => ['near', 'mid'].map(l => s[l].map((g, i) => { const m = new THREE.InstancedMesh(g, i ? leafM : barkM, l == 'near' ? 700 : 3200); m.castShadow = l == 'near' || i == 1; if (i) m.customDepthMaterial = depthM; m.receiveShadow = true; m.frustumCulled = false; m.count = 0; scene.add(m); return m; })));
  // far pictures: one flat card per tree
  const q = new THREE.InstancedBufferGeometry(); q.setAttribute('position', new THREE.Float32BufferAttribute([-.5, 0, 0, .5, 0, 0, -.5, 1, 0, .5, 1, 0], 3)); q.setIndex([0, 1, 2, 1, 3, 2]); const A = new Float32Array(all.length * 4), B = new Float32Array(all.length * 3);
  all.forEach((t, i) => { A.set([t.x, t.y, t.z, t.h / 10], i * 4); B.set([t.w / t.h, t.kind, t.tone], i * 3); }); q.setAttribute('at', new THREE.InstancedBufferAttribute(A, 4)); q.setAttribute('is', new THREE.InstancedBufferAttribute(B, 3)); q.instanceCount = all.length;
  const last = { value: new THREE.Vector2(1e9, 0) }, fm = new THREE.ShaderMaterial({ uniforms: { ...L.U, atlas: { value: RT.texture }, last, fogD: { value: scene.fog.density }, fogC: { value: scene.fog.color } }, side: THREE.DoubleSide,
    vertexShader: `${GLSL} attribute vec4 at; attribute vec3 is; uniform vec2 last; varying vec2 vU; varying float vD, vT; void main(){ vec2 d=eye.xz-at.xz; if(distance(last,at.xz)<${MID}.){ gl_Position=vec4(0.,0.,-9.,1.); return; } d=normalize(d); float a=floor(atan(d.x,d.y)/6.28318*${ANGLES}.+.5); a=mod(a+${ANGLES}.,${ANGLES}.);
      vec3 p=vec3(at.x,at.y-at.w,at.z)+vec3(d.y,0.,-d.x)*position.x*${BOX}*at.w*is.x+vec3(0.,1.,0.)*position.y*${BOX}*at.w; vU=vec2((a+clamp(position.x+.5,.004,.996))/${ANGLES}.,(is.y+clamp(position.y,.004,.996))/${KINDS}.); vT=.84+.36*is.z; vec4 mv=viewMatrix*vec4(p,1.); vD=-mv.z; gl_Position=projectionMatrix*mv; }`,
    fragmentShader: `uniform sampler2D atlas; uniform float fogD; uniform vec3 fogC; varying vec2 vU; varying float vD, vT; void main(){ vec4 c=texture2D(atlas,vU); if(c.a<.30) discard; c.rgb/=max(c.a,.5); float f=1.-exp(-fogD*fogD*vD*vD); gl_FragColor=vec4(mix(c.rgb*vT,fogC,f),1.); #include <tonemapping_fragment>\n#include <colorspace_fragment>\n}`.replace('1.); #include', '1.);\n#include') });
  const cards = new THREE.Mesh(q, fm); cards.frustumCulled = false; scene.add(cards);

  const grid = new Map(); for (const t of all) if (t.kind < 5) { const k = (t.x >> 3) + '_' + (t.z >> 3); (grid.get(k) ?? grid.set(k, []).get(k)).push(t); }
  const M = new THREE.Matrix4(), Q = new THREE.Quaternion(), Y = new V3(0, 1, 0), S = new V3(), P = new V3(), stats = { near: 0, mid: 0, all: all.length };
  return {
    stats, leafT, wind, all,
    refill(x, z, scale = 1) {
      if (Math.hypot(x - last.value.x, z - last.value.y) < 5) return false; last.value.set(x, z); const n = bank.map(() => [0, 0]); stats.near = stats.mid = 0;
      for (const t of all) { const d = Math.hypot(t.x - x, t.z - z); if (d >= MID) continue; const l = d < NEAR * scale ? 0 : 1, ms = bank[t.kind][l]; if (n[t.kind][l] >= ms[0].instanceMatrix.count) continue; M.compose(P.set(t.x, t.y, t.z), Q.setFromAxisAngle(Y, t.yaw), S.set(t.w / 10, t.h / 10, t.w / 10)); for (const m of ms) m.setMatrixAt(n[t.kind][l], M); n[t.kind][l]++; stats[l ? 'mid' : 'near']++; }
      bank.forEach((b, k) => b.forEach((ms, l) => ms.forEach(m => { m.count = n[k][l]; m.instanceMatrix.needsUpdate = true; }))); return true;
    },
    hit(x, z, r) { for (let i = -1; i < 2; i++) for (let j = -1; j < 2; j++) for (const t of grid.get(((x >> 3) + i) + '_' + ((z >> 3) + j)) ?? []) { const q = r + Math.min(.55, t.h * .026); if ((t.x - x) ** 2 + (t.z - z) ** 2 < q * q) return true; } return false; },
  };
}
